"""Frozen course account. Signals use closed sessions only, fees use FIFO lots."""

from datetime import date
from math import sqrt
from statistics import median, stdev
from .execution import LIMITS, indicators, entry_checks, exit_signal, tranches
from .rotation import rank_sectors

INITIAL = 100000.0
TARGET = {
    "110020": 30000,
    "006409": 20000,
    "006491": 20000,
    "050025": 15000,
    "002610": 10000,
    "000198": 5000,
}
OLD = {"110020": 8000, "000051": 5000, "006409": 4000, "050025": 3000}
BUY = {
    "110020": 0.0012,
    "000051": 0.0012,
    "006409": 0.0005,
    "006491": 0.0006,
    "050025": 0.0012,
    "002610": 0.0006,
    "000198": 0.0,
}
# Only distinct policies are compared. Removing one filter never changes the scoring weights.
CASES = {
    "passive": "八成买入＋两成现金",
    "hold": "一次买入持有",
    "dca": "12个月等额定投",
    "split": "仅分批",
    "trend": "分批＋趋势",
    "guard": "再加防追高",
    "stop": "再加回撤退出",
    "base": "再加超配减持",
    "cash5": "留5%现金对照",
    "full": "完整规则近似",
    "noheat": "去防追高",
    "nostop": "去回撤退出",
    "notrim": "去超配减持",
    "profit": "另试盈利20%止盈",
}
TECH = ("半导体", "软件开发", "消费电子", "通信设备", "计算机设备", "游戏")


def exit_rate(code, days):
    if code == "000198":
        return 0.0
    if days < 7:
        return 0.015
    if code in ("006409", "006491"):
        return 0.001 if days < 30 else 0.0
    if code == "002610":
        return 0.001 if days < 365 else 0.0005 if days < 730 else 0.0
    if code == "050025":
        return 0.005 if days < 730 else 0.0025 if days < 1095 else 0.0
    if code == "000051":
        return 0.005 if days < 365 else 0.0
    return 0.005 if days < 365 else 0.0025 if days < 730 else 0.0


def drawdown(values):
    peak = values[0]
    worst = 0.0
    for v in values:
        peak = max(v, peak)
        worst = max(worst, 1 - v / peak)
    return worst


def hot(path):
    gap = path[-1] * 60 / sum(path[-60:]) - 1
    return gap >= 0.10 or (gap >= 0.05 and sum(v <= path[-1] for v in path) >= 0.9 * len(path))


def candidates(panel, t, heat=True):
    """Available universe at t, excluding any gaps in the past 127 closes."""
    csi = panel["csi"]
    rows = []
    for name, values in panel["sectors"].items():
        xs = values[t - 126 : t + 1]
        if len(xs) != 127 or None in xs:
            continue
        r = dict(
            name=name,
            sector_id=name,
            ma20=xs[-1] * 20 / sum(xs[-20:]) - 1,
            ma126=xs[-1] * 126 / sum(xs[-126:]) - 1,
        )
        for n in (21, 63, 126):
            r[f"relative_momentum_{n}"] = xs[-1] / xs[-1 - n] - csi[t] / csi[t - n]
        rows.append(r)
    if len(rows) < 2:
        return [], False
    sh = panel["sh"][t - 251 : t + 1]
    ok = (
        len(rows) >= 60
        and sh[-1] > sum(sh[-60:]) / 60
        and csi[t] > sum(csi[t - 59 : t + 1]) / 60
        and sum(r["ma20"] > 0 for r in rows) >= 0.5 * len(rows)
        and sum(r["ma126"] > 0 for r in rows) >= 0.3 * len(rows)
        and (not heat or not hot(sh))
    )
    return rank_sectors(rows), ok


def pick(panel, t, ranked, heat):
    products = {e["theme"]: k for k, e in panel["etfs"].items()}
    for rank, r in enumerate(ranked, 1):
        k = products.get(r["name"])
        if not k or r["ma126"] <= 0 or r["relative_momentum_63"] <= 0:
            continue
        x = panel["sectors"][r["name"]][t - 63 : t + 1]
        if x[-1] <= x[0] or r["ma20"] <= 0 or x[-2] * 20 <= sum(x[-21:-1]):
            continue
        delta = [b - a for a, b in zip(x[-15:], x[-14:])]
        magnitude = sum(map(abs, delta))
        if not magnitude:
            continue
        rsi = sum(max(0, d) for d in delta) / magnitude
        if heat and (rsi > 0.70 or r["ma20"] > 0.05):
            continue
        if stdev(b / a - 1 for a, b in zip(x[-21:], x[-20:])) * sqrt(252) > 0.40:
            continue
        etf = panel["etfs"][k]
        prices = etf["nav"][t - 251 : t + 1]
        amounts = etf["amount"][t - 19 : t + 1]
        if None in prices or not all(amounts) or median(amounts) < 1e7:
            continue
        unit = etf["unit"][t]
        if not unit or abs(etf["close"][t] / unit - 1) > 0.005 or (heat and hot(prices)):
            continue
        dd = drawdown(prices)
        amount = min(5000, 1000 / dd) if dd > 0 else 0
        return dict(code=k, rank=rank, limit=amount, dd=dd, score=r["relative_strength_score"])
    return None


def compile_signals(panel):
    days = panel["days"]
    signals = {}
    for i in range(panel["start"], len(days)):
        t = i - 1
        rows, market = candidates(panel, t)
        sh = panel["sh"][i - 252 : i]
        open_trend = market or (hot(sh) and candidates(panel, t, False)[1])
        monthly = days[t][:7] != days[i][:7]
        env = {"end": days[t], "wait": [] if market else ["wait"]}
        state = dict(
            coverage=len(rows),
            market=market,
            monthly=monthly,
            trend=open_trend,
            regime=regime(panel["csi"][t] / panel["csi"][t - 63] - 1),
            funds={},
        )
        if monthly or (i > panel["start"] and signals[t]["monthly"]):
            state["pick"] = pick(panel, t, rows, True) if market else None
            state["unfiltered"] = pick(panel, t, rows, False) if open_trend else None
        for code, fund in panel["funds"].items():
            j = i - 3 if code == "050025" else t
            values = fund["path"][j - 251 : j + 1]
            asset = fund["asset"]
            if code == "000198":
                # Keep money-market carry separate from stock/bond momentum.
                good = bool(values[-6] and values[-1] >= values[-6])
                state["funds"][code] = (good, good, good, "hold", j)
                continue
            if None in values:
                values = [v for v in fund["path"][: j + 1] if v is not None][-252:]
            if len(values) < 252:
                state["funds"][code] = (False, False, False, "review", j)
                continue
            m = indicators(list(zip(days[j - 251 : j + 1], values)))
            trend = (
                min(m["gap20"], m["prev20"]) >= 0
                and m["pullback"] < LIMITS[asset][2]
                and (asset != "domestic_equity" or open_trend)
            )
            allowed = not entry_checks(asset, m, env, {"end": days[t], "chase": hot(sh)})
            state["funds"][code] = (
                trend,
                allowed,
                asset == "bond" or m["gap60"] >= 0,
                exit_signal(asset, m),
                j,
            )
        signals[i] = state
    return signals


def regime(value):
    return "上涨" if value > 0.05 else "下跌" if value < -0.05 else "震荡"


def summary(path, days, initial=INITIAL):
    net = path[-1] / initial
    length = (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days
    daily = [b / a - 1 for a, b in zip([initial] + path, path)]
    return dict(
        gain=net - 1,
        annual=net ** (365 / length) - 1,
        dd=drawdown([initial] + path),
        vol=stdev(daily) * sqrt(252),
        end=path[-1],
    )


class Portfolio:
    def __init__(self, panel, start, legacy, cost):
        self.p = panel
        self.days = panel["days"]
        self.scale = cost
        self.events = []
        self.cash = INITIAL
        self.pending = []
        self.q = {k: 0.0 for k in panel["funds"]}
        self.lots = {k: [] for k in self.q}
        self.blocked = 0
        self.start = start
        if legacy:
            for k, value in OLD.items():
                self.cash -= value
                self.q[k] = value / self.price(k, start - 1)
                self.lots[k].append([self.q[k], self.days[start - 1], value])
        self.etf = None
        self.switch = None
        self.shares = 0
        self.reserve = 0

    def price(self, k, t):
        return self.p["funds"][k]["path"][t]

    def log(self, i, t, k, side, gross, fee, reason):
        self.events.append(
            dict(
                date=self.days[i],
                signal=self.days[t],
                code=k,
                side=side,
                gross=round(gross, 4),
                fee=round(fee, 4),
                reason=reason,
            )
        )

    def value(self, i):
        return (
            self.cash
            + self.reserve
            + sum(v for _, v in self.pending)
            + sum(v * self.price(k, i) for k, v in self.q.items() if v)
            + (self.shares * self.p["etfs"][self.etf]["close"][i] if self.etf else 0)
        )

    def buy(self, k, i, t, budget, reason):
        fund = self.p["funds"][k]
        if fund["status"][i] != ["开放申购", "开放赎回"]:
            self.blocked += 1
            return False
        if budget < 1 or self.cash + 1e-6 < budget:
            return False
        net = budget / (1 + BUY[k] * self.scale)
        q = net / self.price(k, i)
        self.q[k] += q
        self.lots[k].append([q, self.days[i], budget])
        self.cash -= budget
        self.log(i, t, k, "申购", budget, budget - net, reason)
        return True

    def sell(self, k, i, t, frac, reason):
        if self.p["funds"][k]["status"][i][1] != "开放赎回":
            self.blocked += 1
            return False
        quantity = self.q[k] * min(1, frac)
        gross = quantity * self.price(k, i)
        if gross < 1:
            return False
        remain = quantity
        fee = 0.0
        while remain > 1e-9:
            lot = self.lots[k][0]
            part = min(remain, lot[0])
            age = (date.fromisoformat(self.days[i]) - date.fromisoformat(lot[1])).days
            fee += part * self.price(k, i) * exit_rate(k, age) * self.scale
            lot[2] *= 1 - part / lot[0]
            lot[0] -= part
            remain -= part
            if lot[0] < 1e-9:
                self.lots[k].pop(0)
        self.q[k] = max(0.0, self.q[k] - quantity)
        if not self.lots[k]:
            self.q[k] = 0.0
        self.pending.append((i + (7 if k == "050025" else 3), gross - fee))
        self.log(i, t, k, "赎回", gross, fee, reason)
        return True

    def rotate(self, i, chosen, review):
        t = i - 1
        if self.etf:
            etf = self.p["etfs"][self.etf]
            action = etf["actions"].get(self.days[i], {})
            self.reserve += self.shares * action.get("dividend", 0)
            self.shares *= action.get("split", 1)
        target = chosen["code"] if chosen else None
        if not review and not self.switch:
            return
        if self.switch:
            expected = self.switch
            self.switch = None
            if expected != target:
                return
        if self.etf and self.etf != target:
            gross = self.shares * etf["close"][i]
            fee = (max(5, gross * 0.0003) + gross * 0.0005) * self.scale
            self.reserve += gross - fee
            self.log(i, t, self.etf, "卖出", gross, fee, "行业退出")
            self.etf = None
            self.shares = 0
            self.switch = target  # Recheck tomorrow. Do not recycle proceeds at this close.
            return
        if not target or self.etf:
            return
        etf = self.p["etfs"][target]
        unit = etf["close"][t] / etf["actions"].get(self.days[i], {}).get("split", 1)
        size = (
            int((min(self.reserve, chosen["limit"]) - 5 * self.scale) / (100 * unit * 1.01)) * 100
        )
        gross = size * etf["close"][i]
        fee = (max(5, gross * 0.0003) + gross * 0.0005) * self.scale
        if size <= 0 or gross + fee > min(self.reserve, chosen["limit"]):
            return
        self.reserve -= gross + fee
        self.etf = target
        self.shares = size
        self.log(i, t, target, "买入", gross, fee, "行业轮动")
