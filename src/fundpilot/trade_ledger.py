"""Replay confirmed CNY cash and fund movements using integer cents and shares."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import re

from .validation import ValidationError, iso_date, mapping, required, text

FLOWS = {"buy", "sell", "dividend", "deposit", "withdrawal", "fee"}
PRODUCT_FLOWS = {"buy", "sell", "dividend"}
SHARE_SCALE = 100_000_000


def amount(value, label, scale=100):
    """Decimal string input keeps amounts as stated on a confirmation slip."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValidationError(f"{label}需要数字")
    try:
        decimal = Decimal(str(value))
        if decimal.is_finite() and 0 <= decimal <= 10**12:
            units = decimal * scale
            if units == units.to_integral_value():
                return int(units)
    except InvalidOperation:
        pass
    raise ValidationError(f"{label}不能为负，金额最多两位小数，份额最多八位小数")


def optional_amount(value, label, scale=100):
    return None if value is None else amount(value, label, scale)


def fund_code(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]{6}", value):
        raise ValidationError("基金代码需要保留六位数字")
    return value


def transaction_day(value, demo):
    day = iso_date(value, "交易日期")
    today = datetime.now(timezone(timedelta(hours=8))).date()
    if not demo and day > today:
        raise ValidationError("交易日期在未来，请核对已成交日期")
    return day.isoformat()


def opening(data, demo):
    positions = {}
    for code, row in mapping(data.get("positions", {}), "期初持仓").items():
        row = mapping(row, "期初持仓")
        shares = optional_amount(row.get("shares"), "期初份额", SHARE_SCALE)
        basis = optional_amount(row.get("cost"), "期初总成本")
        if shares == 0:
            raise ValidationError("零份额无需列为期初持仓")
        positions[fund_code(code)] = dict(shares=shares, cost=basis)
    return dict(
        day=transaction_day(required(data, "date"), demo),
        cash=amount(required(data, "cash"), "期初可用现金"),
        positions=positions,
        demo=demo,
    )


def event_fields(data, demo, plan=None):
    kind = data.get("kind")
    if kind not in FLOWS | {"settle"}:
        raise ValidationError("请选择买入、卖出、现金分红、转入、转出、费用或到账")
    day = transaction_day(required(data, "date"), demo)
    reason = text(required(data, "reason"), "已发生事项的原因").strip()
    row = dict(kind=kind, day=day, reason=reason)
    if kind == "settle":
        return dict(
            row,
            target=text(required(data, "target"), "待到账记录编号"),
            received=optional_amount(data.get("cash"), "到账金额"),
        )
    cash = amount(required(data, "cash"), "实扣或实收金额")
    if not cash:
        raise ValidationError("现金金额须大于零")
    row["cash"] = cash
    if kind not in PRODUCT_FLOWS:
        return row
    code = fund_code(required(data, "code"))
    fee = optional_amount(data.get("fee"), "费用")
    if kind == "buy" and fee is not None and fee >= cash:
        raise ValidationError("买入费用应小于实扣金额")
    shares = optional_amount(data.get("shares"), "实际成交份额", SHARE_SCALE)
    if shares == 0 or (kind == "dividend" and shares is not None):
        raise ValidationError("成交份额应大于零，现金分红无份额变动")
    settled = data.get("settled")
    if settled is not None and (kind not in {"sell", "dividend"} or not isinstance(settled, bool)):
        raise ValidationError("到账字段只适用于卖出和现金分红")
    row.update(code=code, fee=fee, shares=shares, settled=settled is True)
    stage = data.get("stage")
    if stage not in (None, "first") or (stage and (kind != "buy" or not plan)):
        raise ValidationError("只有与计划关联的首笔买入可标为首批")
    if plan:
        row["plan"] = plan_reference(plan, code, day, demo)
        row["stage"] = stage
    return row


def plan_reference(plan, code, day, demo):
    if plan["is_fictional"] is not demo:
        raise ValidationError("课程计划与个人账本须各自使用")
    if day < plan["reviewed_on"]:
        raise ValidationError("成交日期早于对应计划，请核对关联")
    fund = plan["funds"].get(code)
    return dict(
        id=plan["plan_id"],
        strategy=plan["strategy_id"],
        first=None if fund is None else fund["first"],
        limit=None if fund is None else fund["quota"],
        sale_review=None if fund is None else fund["sale_review"],
    )


class Position:
    def __init__(self, shares=0, cost=0):
        self.shares = shares
        self.cost_lots = deque([(shares, cost)] if shares else [])
        self.total_unknown = shares is None
        self.net_change = 0
        self.change_known = True

    def buy(self, shares, cash):
        if shares is None:
            self.total_unknown = True
            self.change_known = False
        else:
            self.net_change += shares
            self.cost_lots.append((shares, cash))

    def sell(self, shares):
        if shares is None:
            self.total_unknown = True
            self.change_known = False
            return None
        self.net_change -= shares
        if self.total_unknown:
            return None
        if self.shares + self.net_change < 0:
            raise ValidationError("卖出份额超过账面持仓，请核对期初或补录成交")
        unknown = False
        total = 0
        while shares:
            units, basis = self.cost_lots.popleft()
            used = min(units, shares)
            shares -= used
            portion = None if basis is None else (basis * used + units // 2) // units
            if portion is None:
                unknown = True
            else:
                total += portion
            if units != used:
                self.cost_lots.appendleft(
                    (units - used, None if portion is None else basis - portion)
                )
        return None if unknown else total

    def snapshot(self):
        basis = [basis for _, basis in self.cost_lots]
        return dict(
            shares=None if self.total_unknown else self.shares + self.net_change,
            cost=None if self.total_unknown or None in basis else sum(basis),
            net_shares=self.net_change if self.change_known else None,
        )


def plan_difference(record, cumulative):
    plan = record.get("plan")
    if not plan:
        return None
    if plan["first"] is None:
        return "计划未列该基金"
    if record["kind"] == "buy":
        key = (plan["id"], record["code"])
        cumulative["buy", key] += record["cash"]
        if plan["limit"] == 0:
            return "计划无新增额度"
        if record.get("stage") == "first":
            cumulative["first", key] += record["cash"]
            diff = cumulative["first", key] - plan["first"]
            if diff > 0:
                return f"累计首笔超出确认上限 {diff/100:,.2f} 元"
            if diff < 0:
                return f"距首笔上限还有 {-diff/100:,.2f} 元"
            return "累计首笔等于计划上限"
        if cumulative["buy", key] > plan["limit"]:
            return "同一计划累计买入超出分批参考额度"
        return "已关联计划，批次未指定"
    if record["kind"] == "sell":
        return "已关联减持复核金额，成交按实收记录" if plan["sale_review"] else "计划无减持复核金额"
    return "已关联计划"


def replay(baseline, records):
    """Apply in transaction-date order. Records include their stable submission sequence."""
    cash = baseline["cash"]
    positions = {code: Position(**row) for code, row in baseline["positions"].items()}
    pending = {}
    timeline = []
    cumulative = defaultdict(int)
    for record in sorted(records, key=lambda r: (r["day"], r["sequence"])):
        kind = record["kind"]
        if record["day"] < baseline["day"]:
            raise ValidationError("事项早于期初日期")
        value = record.get("cash", 0)
        movement = realized = None
        if kind in PRODUCT_FLOWS:
            # Dividend receipts do not create holdings.
            if kind in {"buy", "sell"}:
                pos = positions.setdefault(record["code"], Position())
                if kind == "buy":
                    pos.buy(record["shares"], value)
                else:
                    basis = pos.sell(record["shares"])
                    realized = None if basis is None else value - basis
            if kind == "buy":
                movement = -value
            elif record["settled"]:
                movement = value
            else:
                pending[record["record_id"]] = record
        elif kind == "settle":
            source = pending.pop(record["target"], None)
            if source is None:
                raise ValidationError("找不到待到账记录，核对编号、日期或重复入账")
            movement = source["cash"]
            if record["received"] is not None and record["received"] != movement:
                raise ValidationError("实收与待到账金额不同，请同时更正原记录金额")
        elif kind == "deposit":
            movement = value
        else:
            movement = -value
        if movement is not None:
            cash += movement
        if cash < 0:
            raise ValidationError(f'{record["day"]} 账面可用现金为负，请核对期初、转入或到账')
        timeline.append(
            dict(
                record,
                movement=movement,
                balance=cash,
                realized=realized,
                difference=plan_difference(record, cumulative),
            )
        )
    return dict(
        cash=cash,
        pending=sum(r["cash"] for r in pending.values()),
        unsettled=list(pending),
        positions={code: p.snapshot() for code, p in positions.items()},
        timeline=timeline,
    )
