"""As-of market context, listed-sector ETF selection and a constrained what-if allocation."""

import hashlib
import math
import re
from datetime import date
from statistics import mean, median, stdev

from .data import FundSeries
from .discovery import research_discovery
from .metrics import summarize
from .timing import apply_timing
from .portfolio import buy_and_hold, validate_weights
from .validation import ValidationError, load_json


def price_position(rows):
    window = rows[-252:]
    if len(window) < 252:
        return None
    dates, prices = zip(*window)
    if list(dates) != sorted(set(dates)) or any(not math.isfinite(x) or x <= 0 for x in prices):
        raise ValidationError("Price history must have unique sorted dates and positive closes")
    close = prices[-1]
    count = sum(v <= close for v in prices)
    rank = count / len(prices)
    average = mean(prices[-60:])
    gap = close / average - 1
    return {"start":dates[0], "end":dates[-1], "close":close, "low":min(prices), "high":max(prices),
            "observations":len(prices), "count_at_or_below":count, "ma60":average,
            "percentile":rank, "from_high":close/max(prices)-1, "ma60_gap":gap,
            "gain21":close/prices[-22]-1, "chase": gap >= .10 or (rank >= .90 and gap >= .05),
            "price_zone":"低位区" if rank <= .20 else "高位区" if rank >= .80 else "中间区"}


def manager_record(history, series, peers):
    if not history or not history.get("rows"):
        return None
    entries = [dict(zip(history["columns"], row)) for row in history["rows"]]
    current = next((r for r in entries if r.get("截止期") == "至今"), None)
    if not current:
        return None
    since = str(current["起始期"])
    usable = [i for i,d in enumerate(series.dates) if d.isoformat() >= since]
    result = {"team":current["基金经理"], "since":since, "reported_return":current.get("任职回报"),
              "prior_team":next(({"team":r["基金经理"], "start":r["起始期"], "end":r["截止期"],
                                  "reported_return":r.get("任职回报")} for r in entries if r is not current), None)}
    if len(usable) < 3:
        return result
    i = usable[0]
    result["overlap_metrics"] = summarize(FundSeries(series.fund_id,series.dates[i:],series.values[i:]))
    returns = [p.values[-1]/p.values[i]-1 for p in peers if p.fund_id != series.fund_id and p.dates == series.dates]
    result["other_peers"] = len(returns)
    result["vs_other_peer_median"] = result["overlap_metrics"]["cumulative_return"] - median(returns) if returns else None
    return result


def load_inputs(snapshot, today):
    root = snapshot.parent.parent / "decision-inputs" / snapshot.name
    for file in sorted(root.glob("*/sealed.json"),reverse=True):
        seal = load_json(file)
        if seal["snapshot_sha256"] != hashlib.sha256((snapshot/"sealed.json").read_bytes()).hexdigest():
            continue
        for name, digest in seal["files"].items():
            item = (file.parent/name).resolve()
            if file.parent not in item.parents or hashlib.sha256(item.read_bytes()).hexdigest() != digest:
                raise ValidationError("Investor input digest mismatch")
        data = load_json(file.parent/"inputs.json")
        if data["observed_on"] <= today and data["snapshot_sha256"] == seal["snapshot_sha256"]:
            return data, hashlib.sha256(file.read_bytes()).hexdigest()
    return None, None


def compact_valuation(value):
    if not value:
        return None
    history = value["pe1_history"]
    result = {k:v for k,v in value.items() if k != "pe1_history"}
    result.update(pe_samples=len(history), pe_history_start=history[0][0] if history else None,
                  pe_history_end=history[-1][0] if history else None, pe_percentile=None)
    if len(history) >= 252:
        result["pe_percentile"] = sum(v <= history[-1][1] for _, v in history)/len(history)
    return result


def stated_rate(profile, field):
    found = re.search(r"(\d+(?:\.\d+)?)%", str(profile.get(field, "")))
    return float(found[1])/100 if found else None


def tracking_reading(series, levels):
    prices = dict(levels)
    aligned = [(d.isoformat(),v) for d,v in zip(series.dates,series.values) if prices.get(d.isoformat(),0)>0][-127:]
    if len(aligned) != 127 or aligned[-1][0] != series.dates[-1].isoformat():
        return None
    dates, values = zip(*aligned)
    gaps = [values[i]/values[i-1] - prices[dates[i]]/prices[dates[i-1]] for i in range(1,127)]
    return {"start":dates[0],"end":dates[-1],"observations":126,
            "active_volatility":stdev(gaps)*math.sqrt(252),
            "return_difference":values[-1]/values[0]-prices[dates[-1]]/prices[dates[0]]}


def sector_screen(raw, rotations, position, series, manager, valuation, tracking):
    code, profile = raw["code"], raw["profile"]
    quotes = raw["quotes"]
    last = quotes[-1] if quotes else {}
    premium = last["close"]/last["unit_nav"]-1 if last.get("unit_nav") and last.get("close") else None
    amounts = [r["amount"] for r in quotes[-20:] if r.get("amount") and r["amount"] > 0]
    liquidity = median(amounts) if len(amounts)==20 else None
    # Use the split/dividend-adjusted path for trend. Use unadjusted close and unit NAV for premium.
    trend = price_position(raw["nav_total_return"])
    related = [rotations[n] for n in raw["sectors"] if n in rotations]
    signal = min(related, key=lambda r:r["rank"]) if related else None
    fees = [stated_rate(profile,k) for k in ("管理费率","托管费率")]
    fee = sum(fees) if None not in fees else None
    reasons = []
    if not signal or not signal["watchlist_eligible"]:
        reasons.append("行业未同时站上126期均线且63期跑赢沪深300")
    if raw["mapping"] == "broader_proxy":
        reasons.append("行业信号只覆盖标的指数的一部分，须复核成分")
    if not trend or trend["chase"] or position["chase"]:
        reasons.append("大盘或基金触发高位追涨条件，或价格位置证据不足")
    if not trend or trend["end"] != position["end"] or last.get("date") != position["end"]:
        reasons.append("行情与信号日期未对齐")
    if premium is None or abs(premium) > .005:
        reasons.append("收盘折溢价绝对值超过0.5%，或缺少同日净值")
    if liquidity is None or liquidity < 10_000_000:
        reasons.append("近20日成交额中位数低于1000万元或数据不全")
    if (not valuation or any((valuation.get(k) or 0) <= 0 for k in ("pe","pb"))
            or not 0 <= (date.fromisoformat(position["end"])-date.fromisoformat(valuation["date"])).days <= 62):
        reasons.append("缺少近期标的指数的正市盈率或市净率")
    elif valuation.get("pe_percentile") is not None and valuation["pe_percentile"] >= .90:
        reasons.append("同口径市盈率处于自身历史最高一成")
    if fee is None:
        reasons.append("管理与托管费未核齐")
    if not tracking or tracking["active_volatility"] > .03:
        reasons.append("缺126期标的指数对照或主动波动超过3%")
    if not manager or not manager.get("overlap_metrics") or manager["overlap_metrics"]["observations"] < 63:
        reasons.append("现任管理团队的可比净值记录不足63个观测")
    return {"code":code, "name":profile["基金简称"], "index":raw["index"], "mandate":profile["跟踪标的"],
            "sectors":raw["sectors"], "mapping":raw["mapping"], "rank":signal["rank"] if signal else None,
            "rs63":signal["relative_momentum_63"] if signal else None, "eligible_signal": bool(signal and signal["watchlist_eligible"]),
            "metrics":summarize(series), "trend":trend, "premium":premium, "quote_date":last.get("date"),
            "premium_inputs":{"exchange_close":last.get("close"),"close_date":last.get("date"),
                              "unit_nav":last.get("unit_nav"),"nav_date":last.get("date") if last.get("unit_nav") else None,
                              "nav_url":f"https://fund.eastmoney.com/pingzhongdata/{code}.js"},
            "amount20":liquidity, "fee":fee, "aum":profile.get("净资产规模"),"manager":manager,
            "valuation":valuation, "tracking":tracking, "reasons":reasons,
            "source_url":raw["source_url"],"quote_url":raw["quote_url"]}


def portfolio_risk(series, capital, threshold):
    values = series.values
    valley = min(range(21,len(values)), key=lambda i:values[i]/values[i-21])
    worst = max(0.0, 1-values[valley]/values[valley-21])
    drawdown = summarize(series)["max_drawdown"]
    return {"window_start":series.dates[valley-21].isoformat(),"window_end":series.dates[valley].isoformat(),
            "worst21_loss":worst, "worst21_cny":capital*worst,
            "drawdown":drawdown,"drawdown_cny":capital*drawdown,"threshold":threshold,
            "threshold_cny":capital*threshold, "threshold_breached":drawdown > threshold}


def industry_scenario(request, funds, weights, rows, series, base_risk, blocked=()):
    budget = request.get("sector_budget_ratio")
    venue = request.get("exchange_etf_access")
    result = {"budget":budget, "venue":venue, "weight":0, "code":None, "reasons":[]}
    domestic = {c:w for c,w in weights.items() if funds[c]["asset_class"] == "domestic_equity"}
    if not budget or venue is not True or not domestic:
        result["reasons"].append("需有明确的场内权限、正的行业额度以及可转出的境内股票预算")
    if base_risk["threshold_breached"]:
        result["reasons"].append("核心组合样本回撤已经超过本次复核线")
    if result["reasons"]:
        return result
    candidates = [row for row in rows if not row["reasons"]]
    if not candidates:
        result["reasons"].append("所有已核对产品均有待解决的观察条件，行业配置为零")
        return result
    # Industry signals decide the direction; identical mandates compete on implementation.
    candidates.sort(key=lambda r:(r["rank"],r["fee"],r["tracking"]["active_volatility"],-r["amount20"],abs(r["premium"]),r["code"]))
    domestic_total = sum(domestic.values())
    for row in candidates:
        code = row["code"]
        shift = min(budget,domestic_total,request["constraints"]["max_single_fund_weight"])
        high_zone = row["trend"]["percentile"] >= .80
        if high_zone:
            shift *= .5
        loss_limit = request.get("sector_loss_budget_ratio")
        if loss_limit is not None and row["metrics"]["max_drawdown"] > 0:
            shift = min(shift, loss_limit/row["metrics"]["max_drawdown"])
        if shift <= 0:
            result["reasons"].append("行业风险预算为零")
            return result
        test = {c:(w*(1-shift/domestic_total) if c in domestic else w) for c,w in weights.items()}
        test = {c:w for c,w in test.items() if w>1e-12}
        test[code] = shift
        validate_weights(test,request["constraints"]["max_single_fund_weight"])
        path = buy_and_hold(series,test)
        risk = portfolio_risk(path,request["capital"],base_risk["threshold"])
        if risk["threshold_breached"]:
            result["reasons"].append(code+" 替代后的历史回撤超线")
            continue
        restricted = {c:w for c,w in test.items() if c in blocked}
        cash_metrics = None
        if restricted:
            cash_weight = sum(restricted.values())
            cash_id = "UNINVESTED_CASH"
            cash = FundSeries(cash_id, path.dates, (1.0,)*len(path.dates))
            executable = {c:w for c,w in test.items() if c not in restricted}
            executable[cash_id] = cash_weight
            joint = buy_and_hold({**series,cash_id:cash}, executable)
            joint_risk = portfolio_risk(joint, request["capital"], base_risk["threshold"])
            if joint_risk["threshold_breached"]:
                result["reasons"].append(code+" 替代并将申购受限份额留现金后的历史回撤超线")
                continue
            cash_metrics = {"weights":executable,"metrics":summarize(joint),"risk":joint_risk}
        return {**result,"weight":shift,"code":code,"weights":test,"metrics":summarize(path),
                "with_restricted_cash":cash_metrics,
                "loss_limit":loss_limit, "high_zone_halved":high_zone,
                "sector_drawdown_impact":shift*row["metrics"]["max_drawdown"],
                "risk":risk,"amount":round(request["capital"]*shift,2)}
    return result


def investor_evidence(dataset, presentation, request, weights, snapshot, today):
    funds = {r["fund_id"]:r for r in presentation["funds"]}
    managers = {c:manager_record(f["file"]["manager_history"],dataset.series[c],
                [dataset.series[k] for k,row in funds.items() if row["peer_group"]==f["peer_group"]])
                for c,f in funds.items()}
    for c,f in funds.items():
        f["file"]["manager_assessment"] = managers[c]
    base_risk = portfolio_risk(buy_and_hold(dataset.series,weights),request["capital"],request["historical_drawdown_review_threshold"])
    data, digest = load_inputs(snapshot,today)
    result = {"base_risk":base_risk, "managers":managers, "etfs":[], "signal_date":presentation["rotation"]["as_of_date"]}
    if not data:
        result["discovery"] = research_discovery(presentation, None, [])
        return result
    position = price_position(data["shanghai"])
    if not position or position["end"] != result["signal_date"] or data["signal_date"] != result["signal_date"]:
        raise ValidationError("Shanghai Composite must end on sector signal date")
    result.update(shanghai=position, shanghai_url=data["shanghai_url"], retrieved=data["observed_on"],
                  inputs_sha256=digest, unavailable=data["unavailable"])
    result["research_rules"] = {
        "market_and_fund_chase":"defer if gap above MA60 >=10%, or 252-close percentile >=90% AND gap >=5%",
        "sizing":"halve initial industry cap at fund percentile >=80%; then apply stated sector stress-loss budget divided by fund historical max drawdown",
        "product_filters":"exact industry mapping; trend/RS63; abs(close/NAV-1)<=0.5%; median 20-session amount>=CNY10m; positive recent index P/E and P/B; management+custody rates; >=63 same-team observations; tracking proxy volatility<=3%",
        "ordering":"industry rank, disclosed management+custody, 126-period proxy active volatility, higher traded amount, absolute premium, code",
        "reproduction":"premium = exchange_close/unit_nav - 1 for the identical market date. Trend uses the split- and dividend-adjusted NAV total-return index, not exchange close. price percentile = count_at_or_below / observations; ma60_gap = trend.close / trend.ma60 - 1. Raw dates/series/quotes are in the sealed inputs.json etfs[] entry matching each code. Annualized return = (1+cumulative_return)^(365/elapsed_calendar_days)-1; volatility uses simple return sample SD times sqrt(252).",
        "scope":"research heuristics. 252-observation price position is not an economic bottom. Same-period manager returns do not identify skill. Short P/E series insufficient for long-term valuation rank. Commissions, live spread and holdings must be confirmed."}
    series = dict(dataset.series)
    dates = next(iter(series.values())).dates
    etfs = []
    for raw in data["etfs"]:
        values = dict(raw["nav_total_return"])
        if any(d.isoformat() not in values for d in dates):
            result["unavailable"][raw["code"]] = "净值未覆盖完整共同样本"
            continue
        series[raw["code"]] = FundSeries(raw["code"],dates,tuple(values[d.isoformat()] for d in dates))
        etfs.append(raw)
    rankings = {r["name"]:r for r in presentation["rotation"]["sectors"]}
    for raw in etfs:
        item = series[raw["code"]]
        manager = manager_record(raw["manager_history"],item,[series[r["code"]] for r in etfs if r["index"]==raw["index"]])
        row = sector_screen(raw,rankings,position,item,manager,compact_valuation(data["valuations"].get(raw["index"])),
                            tracking_reading(item,data["index_prices"].get(raw["index"],[])))
        row["feeders"] = [{"code":c,"name":f["name"],"status":f["subscription"]["source_text"],
                           "date":f["file"]["report_source"].get("as_of_date"),"url":f["file"]["report_source"].get("source_url")}
                          for c,f in funds.items() if any(edge["fund_id"] == row["code"] for edge in f["file"]["target_edges"])]
        result["etfs"].append(row)
    if data.get("factors"):
        result["timing"] = apply_timing(snapshot,presentation["rotation"],position,data["factors"],result["etfs"],today)
    else:
        for row in result["etfs"]:
            row["reasons"].append("缺行业财务与估值资料，更新后再评估")
    result["etfs"].sort(key=lambda r:(bool(r["reasons"]),r["rank"] or 999,r["fee"] if r["fee"] is not None else math.inf,-(r["amount20"] or 0),r["code"]))
    blocked = [row["fund_id"] for row in presentation["allocations"]["strategy"] if row["blocked"]]
    result["scenario"] = industry_scenario(request,funds,weights,result["etfs"],series,base_risk,blocked)
    result["discovery"] = research_discovery(presentation,data,result["etfs"])
    result["unmapped_signals"] = [r["name"] for r in rankings.values() if r["watchlist_eligible"] and not any(r["name"] in e["sectors"] for e in result["etfs"])]
    return result
