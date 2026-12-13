"""Personal balance sheet and cash-only top-ups. All ledger amounts are integer fen."""
import re
from decimal import Decimal

from .data import FundSeries
from .metrics import summarize
from .portfolio import buy_and_hold
from .validation import ValidationError, mapping, number, required

TIERS = ("conservative", "moderate", "growth")
FIELDS = ("total_assets", "liabilities", "cash", "emergency", "debt_due", "planned_spending")


def cents(value, field):
    number(value, field, 0, 1e12)
    raw = Decimal(str(value)) * 100
    if raw != raw.to_integral_value():
        raise ValidationError(f"{field} 金额最多保留两位小数")
    return int(raw)


def balance_sheet(intake):
    accepted = {"account", "request_id", "is_fictional", "capital", "liquidity_reserve_ratio",
                "investment_horizon_years", "risk_preference", "historical_drawdown_review_threshold",
                "original_request_text", "excluded_asset_classes", "unsupported_constraints",
                "max_single_fund_weight", "sector_budget_ratio", "sector_loss_budget_ratio",
                "exchange_etf_access", "focus_fund_codes"}
    if set(intake) - accepted:
        raise ValidationError("存在未识别的个人约束，请核对 " + ", ".join(sorted(set(intake)-accepted)))
    account = mapping(intake["account"], "account")
    extra = set(account) - set(FIELDS) - {"holdings", "cash_limit", "loss_budget", "observed_loss", "holding_days"}
    if extra:
        raise ValidationError("未识别的账户约束 " + ", ".join(sorted(extra)))
    a = {field: cents(required(account, field), field) for field in FIELDS}
    holdings = {}
    for code, value in mapping(required(account, "holdings"), "holdings").items():
        if not isinstance(code, str) or not re.fullmatch("[0-9]{6}", code):
            raise ValidationError("持仓请使用六位基金代码和人民币市值")
        holdings[code] = cents(value, code)
        if not holdings[code]:
            raise ValidationError("持仓市值应为正，无持仓请传空对象")
    days = mapping(account.get("holding_days", {}), "holding_days")
    for code,n in days.items():
        if code not in holdings or type(n) is not int or n<0:
            raise ValidationError("持有天数须为已有持仓的非负整数，分批买入填最短持有天数")
    observed = cents(account["observed_loss"], "observed_loss") if "observed_loss" in account else None
    held = sum(holdings.values())
    if a["cash"] + held > a["total_assets"]:
        raise ValidationError("现金加持仓超过总资产，检查是否重复计入")
    if a["debt_due"] > a["liabilities"]:
        raise ValidationError("本次需预留的到期债务本金超过负债总额")
    protected = a["emergency"] + a["debt_due"] + a["planned_spending"]
    free = max(0, a["cash"] - protected)
    limit = cents(account["cash_limit"], "cash_limit") if "cash_limit" in account else free
    cash = min(limit, free)
    capital = held + cash
    if not capital:
        raise ValidationError(f"扣除预留后没有可配置资产，现金缺口 {max(0, protected-a['cash'])/100:,.2f} 元，暂停配置")
    if "capital" in intake and cents(intake["capital"], "capital") != capital:
        raise ValidationError("本金与可投入现金加持仓不一致")
    if "liquidity_reserve_ratio" in intake and number(intake["liquidity_reserve_ratio"], "reserve") != 0:
        raise ValidationError("账户模式请用应急金金额，勿再重复预留比例")
    threshold = intake.get("historical_drawdown_review_threshold")
    if threshold is None and "loss_budget" not in account:
        raise ValidationError("请说明本组合的历史回撤复核比例或可承受亏损金额")
    rate = number(threshold, "drawdown", 0, 1) if threshold is not None else 1
    budget = int(Decimal(str(rate)) * capital)
    if "loss_budget" in account:
        budget = min(budget, cents(account["loss_budget"], "loss_budget"))
    years = number(required(intake, "investment_horizon_years"), "期限", .01)
    preference = required(intake, "risk_preference")
    if preference not in TIERS:
        raise ValidationError("请确认风险偏好")
    tier = TIERS[min(TIERS.index(preference), 0 if years < 3 else 1 if years < 5 else 2)]
    return dict(**a, holding_days=days, observed_loss=observed, holdings=holdings, held=held, protected=protected, investable_cash=cash,
                shortfall=max(0, protected-a["cash"]), outside_cash=free-cash,
                other_assets=a["total_assets"]-a["cash"]-held, net_assets=a["total_assets"]-a["liabilities"],
                capital=capital, loss_budget=budget, horizon_tier=tier, unit="CNY cents")


def choose_template(dataset, profiles, request, intake, normalize, select):
    """Try only tiers at or below the client's risk and time limits."""
    a = request["account_cents"]
    attempts = []
    for tier in reversed(TIERS[:TIERS.index(a["horizon_tier"])+1]):
        trial = normalize(intake, tier=tier)
        candidate = select(dataset, profiles, trial)
        path = buy_and_hold(dataset.series, candidate["weights"])
        dd = summarize(path)["max_drawdown"]
        attempts.append(dict(tier=tier, drawdown=dd))
        if dd <= trial["historical_drawdown_review_threshold"]:
            break
    trial["policy_trials"] = attempts
    return trial, candidate


def distribute(amount, needs):
    """Largest integer remainders, with deterministic ties by fund code."""
    total = sum(needs.values())
    if not total:
        return {k: 0 for k in needs}
    amount = min(amount, total)
    result = {k: amount*v//total for k, v in needs.items()}
    order = sorted(needs, key=lambda k: (-(needs[k]*amount % total), k))
    for k in order[:amount-sum(result.values())]:
        result[k] += 1
    return result


def replay(series, positions, capital):
    if any(k not in series for k in positions):
        return None
    dates = next(iter(series.values())).dates
    cash = capital - sum(positions.values())
    if cash < 0:
        raise ValidationError("申购超出可用现金")
    paths = {k: series[k] for k in positions}
    paths["cash"] = FundSeries("cash", dates, (1.,)*len(dates))
    weights = {k: v/capital for k, v in positions.items()}
    weights["cash"] = cash/capital
    return summarize(buy_and_hold(paths, weights))["max_drawdown"]


def topups(request, presentation, series):
    a = request["account_cents"]
    held, total = a["holdings"], a["capital"]
    funds = {r["fund_id"]: r for r in presentation["funds"]}
    targets = {r["fund_id"]: r["budget_cents"] for r in presentation["allocations"]["strategy"]}
    cap = int(Decimal(str(request["constraints"]["max_single_fund_weight"])) * total)
    reasons = []
    if a.get("observed_loss") is not None and a["observed_loss"] >= a["loss_budget"]:
        reasons.append("实际组合亏损已达复核预算，先核对资金需求与风险承受力")
    if a["shortfall"]:
        reasons.append("应急金、到期还款或计划支出尚有缺口")
    if a["net_assets"] <= 0:
        reasons.append("净资产非正，请先复核负债与偿还能力")
    if request["investment_horizon_years"] < 1:
        reasons.append("期限不足一年，先保留现金并确认用款日期")
    if not a["loss_budget"] or request["policy_trials"][-1]["drawdown"] > request["historical_drawdown_review_threshold"]:
        reasons.append("无可用亏损预算或最低风险档仍超过复核线")
    buckets = {}
    rows = {}
    for k in dict.fromkeys([*targets, *held]):
        f = funds.get(k, {})
        asset = f.get("asset_class", "unknown")
        current, target = held.get(k, 0), targets.get(k, 0)
        if asset not in request["illustrative_asset_class_targets"]:
            reasons.append(f"{k} 缺少完整净值或可映射的资产类别")
        elif current and request["illustrative_asset_class_targets"][asset] == 0:
            reasons.append(f"{k} 与排除的资产类别冲突")
        if current > cap:
            reasons.append(f"{k} 现有市值已超过单只上限，先人工复核")
        b = buckets.setdefault(asset, {"current": 0, "target": 0})
        b["target"] += target
        b["current"] += current
        rows[k] = dict(name=f.get("name", "待补资料"), asset=asset, current=current, target=target,
                       gap=target-current, status=f.get("subscription", {}).get("subscription_status","unknown"))
    possible = {}
    for asset, b in buckets.items():
        needs = {k: max(0, min(row["target"], cap)-row["current"])
                 for k, row in rows.items() if row["asset"] == asset}
        # Reserve each restricted shortfall before allocating to open products.
        possible.update(distribute(max(0, b["target"]-b["current"]), needs))
    amounts = distribute(a["investable_cash"], possible)
    buys = {k: v if rows[k]["status"] == "open" else 0 for k, v in amounts.items()}
    before = replay(series, held, total)
    trial = replay(series, {k: held.get(k,0)+v for k,v in buys.items()}, total)
    threshold = request["historical_drawdown_review_threshold"]
    if before is None or trial is None:
        reasons.append("持仓净值不全，无法检验风险")
    elif max(before, trial) > threshold:
        reasons.append("现有或拟补仓组合的历史回撤超过复核线")
    for k, row in rows.items():
        buy = 0 if reasons else buys[k]
        row.update(category_room=possible[k], cash_share=amounts[k], buy=buy, after=row["current"]+buy)
    spent = sum(r["buy"] for r in rows.values())
    cash_left = a["investable_cash"] - spent
    if cash_left < 0 or sum(r["after"] for r in rows.values()) + cash_left != total:
        raise ValidationError("账户资金不守恒")
    for asset, b in buckets.items():
        b["buy"] = sum(r["buy"] for r in rows.values() if r["asset"] == asset)
    return dict(rows=rows, buckets=buckets, cap=cap, buy_total=spent, cash_left=cash_left,
                before_drawdown=before, trial_drawdown=trial, after_drawdown=before if reasons else trial,
                pauses=reasons, unit="CNY cents", rule="no sales; class shortfalls then pro rata cash; closed or unknown subscriptions stay in cash")
