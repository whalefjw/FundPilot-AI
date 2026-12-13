"""Point-in-time entry, position review and cash controls. No brokerage operations."""
from datetime import date, datetime, timedelta, timezone
from math import ceil, isclose
from statistics import mean

from .account import distribute, replay
from .cli import sha256
from .sources import js_json
from .validation import load_json, ValidationError

# Limits are proposal rules, not fitted estimates. Positive values are magnitudes.
# Order: 5-period gain, premium to MA20, cooling threshold, trim, exit.
LIMITS = {"bond": (.003, .003, .01, .015, .03),
          "domestic_equity": (.04, .05, .15, .12, .20),
          "overseas_equity": (.04, .05, .15, .12, .20),
          "gold": (.035, .045, .18, .15, .25)}
RULES = "staged-1"


def quotes_for(snapshot, today):
    root = snapshot.parent.parent/"execution-inputs"/snapshot.name
    matches = []
    for path in root.glob("*/sealed.json"):
        seal = load_json(path)
        if seal["snapshot"] == sha256(snapshot/"sealed.json") and seal["as_of"] <= today:
            matches.append((seal["as_of"], len(seal["files"]), path))
    if not matches:
        return {}, None
    stamp, _, path = max(matches)
    seal = load_json(path)
    if "quotes.json" not in seal["files"]:
        raise ValidationError("Unsealed execution quotes")
    for name, expected in seal["files"].items():
        p = (path.parent/name).resolve()
        if path.parent not in p.parents or not p.is_file() or sha256(p)!=expected:
            raise ValidationError("Execution source changed: "+name)
    quotes = load_json(path.parent/"quotes.json")
    for code, quote in quotes.items():
        key = f"raw/quote-{code}.raw"
        meta = f"raw/quote-{code}.json"
        if meta not in seal["files"] or load_json(path.parent/meta)["parameters"]["fundCode"]!=code:
            raise ValidationError("Wrong quote identity")
        if key not in seal["files"]:
            raise ValidationError("Missing raw fund status")
        raw = load_json(path.parent/key)["Data"]["LSJZList"]
        latest = max(raw, key=lambda row: row["FSRQ"])
        if any(quote.get(k)!=latest.get(k) for k in ("FSRQ","DWJZ","JZZZL","SGZT","SHZT")):
            raise ValidationError("Fund status does not match source")
    return quotes, dict(as_of=stamp, end=seal["end"], seal=sha256(path), count=len(quotes))


def indicators(history):
    if len(history)<252:
        return None
    values = [v for _,v in history[-252:]]
    def gap(n, end):
        return values[end-1]/mean(values[end-n:end])-1
    return dict(end=history[-1][0], gain5=values[-1]/values[-6]-1,
                gain20=values[-1]/values[-21]-1, gap20=gap(20,252), prev20=gap(20,251),
                gap60=gap(60,252), prev60=gap(60,251),
                pullback=1-values[-1]/max(values[-60:]),
                rank=sum(v<=values[-1] for v in values)/len(values))


def check_quote(snapshot, code, history, quote, market_day):
    if not quote or not history:
        return ["缺少最新净值或交易状态的交叉核对"]
    stamp = quote["FSRQ"]
    if stamp != history[-1][0] or not quote.get("DWJZ"):
        return ["接口日期或净值不一致，刷新后再评估"]
    if code=="000198":
        basis = (history[-1][1]/history[-2][1]-1)*10000
    else:
        raw = (snapshot/"raw"/f"nav-{code}.raw").read_text(encoding="utf8")
        rows = js_json(raw,"Data_netWorthTrend")
        basis = next((item["y"] for item in reversed(rows)
                      if datetime.fromtimestamp(item["x"]/1000, timezone(timedelta(hours=8))).date().isoformat()==stamp),None)
    reasons = []
    if basis is None or not isclose(float(quote["DWJZ"]),float(basis),abs_tol=1e-7):
        reasons.append("单位净值或万份收益与封存原始值不一致")
    if stamp != market_day:
        reasons.append("最新披露未对齐市场日期，等净值更新后重算")
    if quote["SGZT"]!="开放申购" or quote["SHZT"]!="开放赎回":
        reasons.append("接口未同时确认开放申购与赎回")
    return reasons


def entry_checks(asset, m, market, sh):
    if not m:
        return ["缺少252期完整数据"]
    if asset=="cash":
        return [] if m["gain5"]>=0 else ["近5期累计收益为负，先复核流动性"]
    if asset not in LIMITS:
        return ["没有适用的分批规则"]
    five, premium, cooling, _, _ = LIMITS[asset]
    reasons = []
    if asset=="domestic_equity":
        if not market or not sh or sh.get("end")!=market["end"]:
            reasons.append("大盘行情不完整")
        else:
            reasons.extend(market["wait"])
            if sh.get("chase") is not False:
                reasons.append("大盘追高风险尚未排除")
    if min(m["gap20"],m["prev20"]) < 0:
        reasons.append("尚未连续两期站在各自20期均线上或上方")
    if m["gain5"] > five:
        reasons.append("近5期涨幅超过防追高上限")
    if m["gap20"] > premium:
        reasons.append("高于20期均线太多")
    if m["pullback"] >= cooling:
        reasons.append("距近60期高点跌幅过大，等趋势修复")
    if asset!="bond" and m["rank"]>=.90 and m["gain20"]>.08:
        reasons.append("位置在近252期前10%且20期涨幅超过8%")
    return reasons


def tranches(amount, asset):
    if not amount:
        return []
    if asset=="cash":
        return [amount]
    n = 2 if asset=="bond" else 4
    if amount<n:
        return []
    if n==2:
        return [amount//2,amount-amount//2]
    unit = amount//4
    return [unit, unit, amount-2*unit]


def exit_signal(asset, m):
    if not m or asset not in LIMITS:
        return "review" if not m or asset!="cash" or m["gain5"]<0 else "hold"
    trim, full = LIMITS[asset][-2:]
    if max(m["gap20"],m["prev20"])>=0:
        return "hold"
    if m["pullback"]>=full and max(m["gap60"],m["prev60"])<0:
        return "exit"
    return "trim" if m["pullback"]>=trim else "hold"


def rebalance_review(plan, total):
    """Handle single-fund excess first, without selling the same excess twice."""
    amounts = {}
    for asset, bucket in plan["buckets"].items():
        held = {k:r["current"] for k,r in plan["rows"].items() if r["asset"]==asset}
        excess = {k:max(0,v-plan["cap"]) for k,v in held.items()}
        left = {k:v-excess[k] for k,v in held.items()}
        over = bucket["current"]-bucket["target"]
        reduce_by = max(0,over-sum(excess.values())) if over*100>3*total else 0
        split = distribute(reduce_by,left)
        amounts.update({k:split[k]+v for k,v in excess.items()})
    return amounts


def stress(series, positions, total):
    if any(c not in series for c,v in positions.items() if v):
        return None
    held = {k:v for k,v in positions.items() if v}
    worst = 0.
    for code, amount in held.items():
        values = series[code].values
        if len(values)<22:
            return None
        worst += amount*max(0.,max(1-y/x for x,y in zip(values,values[21:])))
    dd = replay(series,held,total)
    return dict(drawdown=dd, drawdown_cents=ceil(dd*total), adverse21_cents=ceil(worst))


def next_weekday(day):
    day += timedelta(days=1)
    while day.weekday()>=5:
        day += timedelta(days=1)
    return day


def build_execution(snapshot, today, facts, profiles, series):
    account, plan = facts["client.account"], facts["client.topups"]
    quotes, source = quotes_for(snapshot,today)
    market = facts.get("market.timing",{}).get("market",{})
    sh = facts.get("investor.market_entry",{}).get("shanghai",{})
    day = market.get("end")
    locked = list(plan["pauses"])
    age = (date.fromisoformat(today)-date.fromisoformat(day)).days if day else None
    if age is None or not 0<=age<=3 or not source or source["end"]!=day or source["as_of"]!=today:
        locked.append("最新行情或当日交易状态未核齐，先更新数据")
    total = account["capital"]
    rebalance = rebalance_review(plan,total)
    rows = {}
    for code, row in plan["rows"].items():
        asset, current = row["asset"], row["current"]
        profile = profiles.get(code,{})
        q = quotes.get(code)
        history = profile.get("series",[])
        m = indicators(history)
        waits = check_quote(snapshot,code,history,q,day) if m else ["缺少完整净值记录"]
        if q and q.get("FSRQ")!=day and current:
            waits.append("现有仓位的减仓信号也需用新披露复核")
        if row["status"]!="open":
            waits.append("产品档案未明确开放申购")
        waits.extend(entry_checks(asset,m,market,sh))
        signal = exit_signal(asset,m)
        review = max(rebalance[code], current if signal=="exit" else ceil(current/4) if signal=="trim" else 0)
        if current and (signal!="hold" or review):
            waits.append("先复核现有仓位，停止追加")
        if not row["cash_share"]:
            waits.append("没有可分配的新增额度")
        steps = tranches(row["cash_share"],asset)
        if row["cash_share"] and not steps:
            waits.append("金额不足以按分分批")
        first = min(steps[0],row["buy"]) if steps and not waits and not locked else 0
        rows[code]=dict(holding_days=account.get("holding_days",{}).get(code),name=row["name"],asset=asset,current=current,available=row["buy"],
                        quota=row["cash_share"],steps=steps, first=first, waits=waits,
                        signal=signal, rebalance=rebalance[code], sale_review=review, metrics=m, quote=q,
                        limits=LIMITS.get(asset), fees=[table["rows"] for table in profile.get("fee_tables",[])
                        if "赎回费率" in table["columns"]][:1])
    def scenario(field):
        return stress(series,{k:r["current"]+r[field] for k,r in rows.items()},total)
    if any(r["sale_review"] for r in rows.values()):
        locked.append("已有持仓触发减仓或退出复核，重新核对全组合后再买入")
        for r in rows.values():
            r["first"]=0
    trial = scenario("first")
    limit = account["loss_budget"]
    if not trial or max(trial["drawdown_cents"],trial["adverse21_cents"])>limit:
        locked.append("首批试算超出亏损复核预算或无法重放")
    if locked:
        for r in rows.values():
            r["first"]=0
    first = sum(r["first"] for r in rows.values())
    if not 0<=first<=plan["buy_total"]<=account["investable_cash"]:
        raise ValidationError("Invalid staged cash allocation")
    check = next_weekday(date.fromisoformat(today))
    return dict(version=RULES, unit="CNY cents", reviewed_on=today, market_day=day,
                check_date=check.isoformat(), next_review=(check+timedelta(days=7)).isoformat(),
                quote_source=source, rows=rows, pauses=locked, first_total=first,
                deferred=plan["buy_total"]-first, unallocated=plan["cash_left"],
                remaining_cash=account["investable_cash"]-first, loss_budget=limit,
                trial=trial, first_risk=scenario("first"), ceiling_risk=scenario("available"),
                sale_credit=0, industry_first=0,
                cash_rule="100% of settled net proceeds to cash first. Cover reserve shortfall and planned liabilities, "
                "then re-evaluate underweights, liquidity and risk with a fresh snapshot. Do not reuse pending proceeds.",
                rules="Review only, no automatic trades. Steps conditional on fresh data and remaining room. "
                "Bonds 50/50 at least 5 new NAVs apart. Equity/gold 25/25/50, 5 then 10 new NAVs apart, "
                "MA60 required for additions. Cash one tranche. Never finance buys with projected sales. "
                "Stress sums each fund's worst 21-period loss at assigned principal, not synchronous or forecast. "
                "Limits: max gain5, max gap20, max pullback (strict), trim, exit. Sell review only.")
