"""Period review of confirmed trades and a frozen first-tranche scenario."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import json

from .cli import sha256
from .real_data import verify_snapshot
from .sources import js_json
from .trade_ledger import SHARE_SCALE, PRODUCT_FLOWS, amount, fund_code, replay
from .validation import ValidationError, iso_date, mapping

CHINA = timezone(timedelta(hours=8))
ORDINARY_NAV = "公开单位净值"
BROKER_VALUE = "用户确认的同日市值"
BROKER_PRICE = "用户确认的单位价格"
EXTERNAL = {"deposit", "withdrawal"}


def price(value):
    if not isinstance(value, (str, float, int)) or isinstance(value, bool):
        raise ValidationError("估值价格应为正数")
    from decimal import InvalidOperation

    try:
        number = Decimal(str(value))
        if number.is_finite() and 0 < number < 10**9:
            return number
    except InvalidOperation:
        pass
    raise ValidationError("估值价格应为正数")


class Marks:
    def __init__(self, snapshot, overrides=None):
        self.snapshot = snapshot
        self.cache = {}
        self.manual = {}
        for date, rows in (overrides or {}).items():
            iso_date(date, "估值日期")
            for code, row in mapping(rows, "按代码填写估值").items():
                fund_code(code)
                row = mapping(row, "对账单估值")
                if not row or set(row) - {"value", "price"}:
                    raise ValidationError("对账单估值需要 value 市值或 price 单位价格")
                self.manual[date, code] = {
                    "value": amount(row["value"], "对账单市值") if "value" in row else None,
                    "price": price(row["price"]) if "price" in row else None,
                }
        self.seal = verify_snapshot(snapshot)["files"] if snapshot else {}
        self.benchmark = {}
        if "benchmark.json" in self.seal:
            for entry in json.loads((snapshot / "benchmark.json").read_bytes()):
                self.benchmark[entry["date"][:10]] = price(entry["close"])

    def product(self, code):
        fund_code(code)
        if code not in self.cache:
            values, actions = {}, []
            profile, raw = f"funds/{code}.json", f"raw/nav-{code}.raw"
            if profile in self.seal:
                fund = json.loads((self.snapshot / profile).read_bytes())
                actions = fund["return_method"]["corporate_actions"]
                name = fund["name"].upper()
                # On-exchange holdings need exchange closing prices or a broker statement.
                exchange = "LOF" in name or ("ETF" in name and "联接" not in name)
                if raw in self.seal and fund["asset_class"] != "cash" and not exchange:
                    content = (self.snapshot / raw).read_text(encoding="utf-8-sig")
                    for row in js_json(content, "Data_netWorthTrend"):
                        day = datetime.fromtimestamp(row["x"] / 1000, CHINA).date().isoformat()
                        values[day] = price(row["y"])
            self.cache[code] = values, actions
        return self.cache[code]

    def quote(self, code, day):
        override = self.manual.get((day, code), {})
        if override.get("price") is not None:
            return override["price"], BROKER_PRICE
        values, _ = self.product(code)
        return (values[day], ORDINARY_NAV) if day in values else (None, None)

    def actions(self, code, start, end):
        return [r for r in self.product(code)[1] if start < r["date"] <= end]


def cents(value):
    return int(value.to_integral_value(rounding=ROUND_HALF_UP))


def valuation(marks, day, cash, pending, positions, split_codes=(), allow_statement=True):
    table = {}
    gaps = []
    for code, shares in sorted(positions.items()):
        manual = marks.manual.get((day, code), {})
        nav, source = marks.quote(code, day) if shares else (None, None)
        if shares == 0:
            table[code] = dict(value=0, source="账面空仓")
            continue
        if allow_statement and manual.get("value") is not None:
            table[code] = dict(value=manual["value"], source=BROKER_VALUE)
            continue
        if code in split_codes:
            gaps.append(f"{code} 区间内有份额折算，期末请以对账单市值核对")
        elif shares is None:
            gaps.append(f"{code} 缺少可核对份额，请补齐成交或提供对账单市值")
        elif nav is None:
            gaps.append(f"{code} 缺少 {day} 当日价格或市值")
        else:
            table[code] = dict(
                value=cents(nav * shares * 100 / SHARE_SCALE), source=source, price=str(nav)
            )
    net = None if gaps else cash + pending + sum(row["value"] for row in table.values())
    return dict(day=day, cash=cash, pending=pending, equity=net, funds=table, gaps=gaps)


def returns(start, end, flows):
    gaps = list(dict.fromkeys(start["gaps"] + end["gaps"]))
    if gaps:
        return dict(pnl=None, rate=None, gaps=gaps)
    paid_in = sum(movement for _, movement in flows)
    profit = end["equity"] - start["equity"] - paid_in
    span = (iso_date(end["day"], "期末") - iso_date(start["day"], "期初")).days
    weighted = sum(
        Fraction((iso_date(end["day"], "期末") - iso_date(day, "资金流日期")).days, span) * movement
        for day, movement in flows
    )
    capital = start["equity"] + weighted
    if capital <= 0:
        return dict(pnl=profit, rate=None, gaps=["修正迪茨法的加权本金非正，区间收益率不可算"])
    return dict(pnl=profit, rate=float(profit / capital), gaps=[])


def exposures(state):
    return {code: item["shares"] for code, item in state["positions"].items()}


def compare_plan(marks, plan, start, end, initial, events, start_value, flows):
    if plan is None:
        return dict(gaps=["未选择原计划"])
    result = dict(id=plan["plan_id"], strategy=plan["strategy_id"], assumed_day=plan["check_date"])
    result["execution"] = []
    for code, row in sorted(plan["funds"].items()):
        linked = [
            r
            for r in events
            if r.get("plan", {}).get("id") == plan["plan_id"]
            and r["kind"] == "buy"
            and r["code"] == code
        ]
        actual = sum(r["cash"] for r in linked if r.get("stage") == "first")
        result["execution"].append(
            dict(
                code=code,
                first=row["first"],
                actual=actual,
                other=sum(r["cash"] for r in linked) - actual,
                dates=sorted({r["day"] for r in linked if r.get("stage") == "first"}),
            )
        )
    if not start <= plan["reviewed_on"] <= end or not start < plan["check_date"] <= end:
        return dict(result, gaps=["计划生成日和首笔复核日须落在复盘区间内，且复核日晚于期初"])
    if start_value["gaps"]:
        return dict(result, gaps=["缺少共同起点估值"])
    cash = initial["cash"]
    pending = initial["pending"]
    shares = exposures(initial)
    buy_day = plan["check_date"]
    fills = {code: row["first"] for code, row in plan["funds"].items() if row["first"]}
    invested = [code for code, n in shares.items() if n != 0]
    if any(marks.actions(code, start, end) for code in {*invested, *fills}):
        return dict(result, gaps=["对照持仓涉及分红或份额折算，这次暂缺完整对照路径"])
    movements = [
        (r["day"], r["sequence"], r["movement"], r["kind"] == "settle")
        for r in events
        if r["kind"] in EXTERNAL or (r["kind"] == "settle" and r["target"] in initial["unsettled"])
    ]
    movements.append((buy_day, float("inf"), -sum(fills.values()), False))
    for day, _, movement, settlement in sorted(movements):
        if cash + movement < 0:
            return dict(result, gaps=[f"{day} 对照情景可用现金不足"])
        cash += movement
        if settlement:
            pending -= movement
    for code, budget in fills.items():
        nav, _ = marks.quote(code, buy_day)
        if nav is None or shares.get(code, 0) is None:
            return dict(result, gaps=[f"{code} 缺首笔当日价格或期初份额"])
        shares[code] = shares.get(code, 0) + int(Decimal(budget) * SHARE_SCALE / (nav * 100))
    end_value = valuation(marks, end, cash, pending, shares, allow_statement=False)
    basis = valuation(
        marks, start, initial["cash"], initial["pending"], exposures(initial), allow_statement=False
    )
    if basis["equity"] != start_value["equity"]:
        return dict(result, gaps=["期初对账单市值与按份额计价结果不一致，无法使用同一个起点"])
    if basis["equity"] is None:
        return dict(result, gaps=["缺少期初份额和同日单位价格"])
    return dict(result, **returns(basis, end_value, flows), start=basis, end=end_value)


def review_period(baseline, records, start, end, marks, plan=None):
    if not baseline["day"] <= start < end:
        raise ValidationError("复盘期初不能早于账本期初，期末须晚于期初")
    if plan and plan["is_fictional"] is not baseline["demo"]:
        raise ValidationError("复盘计划与账本类型不符")
    first = replay(baseline, [r for r in records if r["day"] <= start])
    last = replay(baseline, [r for r in records if r["day"] <= end])
    events = [r for r in last["timeline"] if start < r["day"]]
    flows = [(r["day"], r["movement"]) for r in events if r["kind"] in EXTERNAL]
    initial_shares, ending_shares = exposures(first), exposures(last)
    code_flows = defaultdict(int)
    realized = defaultdict(int)
    unknown_cost = set()
    for r in events:
        if r["kind"] in PRODUCT_FLOWS:
            code_flows[r["code"]] += r["cash"] * (-1 if r["kind"] == "buy" else 1)
        if r["kind"] == "sell":
            if r["realized"] is None:
                unknown_cost.add(r["code"])
            else:
                realized[r["code"]] += r["realized"]
    codes = sorted({*initial_shares, *ending_shares, *code_flows})
    actions = {k: marks.actions(k, start, end) for k in codes}
    split = {k for k in codes if any("new_units_per_old_unit" in a for a in actions[k])}
    start_value = valuation(marks, start, first["cash"], first["pending"], initial_shares)
    end_value = valuation(marks, end, last["cash"], last["pending"], ending_shares, split)
    actual = dict(**returns(start_value, end_value, flows), start=start_value, end=end_value)
    contribution = []
    for code in codes:
        open_value = (
            start_value["funds"]
            .get(code, {})
            .get("value", 0 if code not in initial_shares else None)
        )
        end_mark = (
            end_value["funds"].get(code, {}).get("value", 0 if code not in ending_shares else None)
        )
        pnl = (
            end_mark - open_value + code_flows[code] if None not in (open_value, end_mark) else None
        )
        contribution.append(
            dict(
                code=code,
                start=open_value,
                end=end_mark,
                trade_cash=code_flows[code],
                pnl=pnl,
                realized=None if code in unknown_cost else realized[code],
                actions=actions[code],
            )
        )
    fee = sum(r["cash"] for r in events if r["kind"] == "fee")
    trade_fees = sum(r["fee"] or 0 for r in events if r["kind"] in PRODUCT_FLOWS)
    fee_gaps = sum(r["fee"] is None for r in events if r["kind"] in PRODUCT_FLOWS)
    if actual["pnl"] is not None and all(r["pnl"] is not None for r in contribution):
        if actual["pnl"] != sum(r["pnl"] for r in contribution) - fee:
            raise ValidationError("现金流与净资产变动不一致，请检查账本")
    shadow = compare_plan(marks, plan, start, end, first, events, start_value, flows)
    if shadow.get("pnl") is not None:
        budgets = {row["code"]: row["first"] for row in shadow["execution"]}
        left, right = shadow["start"]["funds"], shadow["end"]["funds"]
        covered = {row["code"] for row in contribution}
        contribution.extend(
            dict(code=k, start=0, end=0, trade_cash=0, pnl=0, realized=0, actions=[])
            for k in sorted(set(right) - covered)
        )
        for row in contribution:
            code = row["code"]
            opening = left.get(code, {}).get("value", 0)
            ending = right.get(code, {}).get("value", 0)
            row["plan_pnl"] = ending - opening - budgets.get(code, 0)
        if sum(r["plan_pnl"] for r in contribution) != shadow["pnl"]:
            raise ValidationError("按计划情景的基金贡献未能加总")
    idx = marks.benchmark
    benchmark = float(idx[end] / idx[start] - 1) if start in idx and end in idx else None
    return dict(
        schema="fundpilot-review-1",
        demo=baseline["demo"],
        start=start,
        end=end,
        actual=actual,
        plan=shadow,
        benchmark=dict(name="沪深300价格指数", rate=benchmark),
        contribution=contribution,
        deposits=sum(v for _, v in flows if v > 0),
        withdrawals=-sum(v for _, v in flows if v < 0),
        trade_fees=trade_fees,
        separate_fees=fee,
        missing_fees=fee_gaps,
        events=events,
        snapshot_sha256=sha256(marks.snapshot / "sealed.json") if marks.snapshot else None,
    )
