"""Closing observations for a conditional research decision, never an execution price."""
import json
from datetime import date
from math import ceil, sqrt
from statistics import mean, median, stdev

from .validation import ValidationError, load_json


def compare(value, history):
    if value is None or len(history) < 8:
        return None
    return sum(v <= value for v in history) / len(history)


def fundamentals(f, name):
    end, days = f["as_of"], f["dates"]
    codes = f["members"].get(name, [])
    pb = name in ("银行", "保险")
    if len(codes) != len(set(codes)):
        raise ValidationError("Duplicate issuer")
    statements = [f["statements"][c] for c in codes]
    for c, row in zip(codes, statements):
        if (row["SECURITY_CODE"] != c or row["REPORTDATE"][:10] != f["period"]
                or not f["period"] <= row["NOTICE_DATE"][:10] <= end
                or row["PUBLISHNAME"] not in f["groups"][name]):
            raise ValidationError("Issuer identity, peer group or publication mismatch")
    growth = [r["SJLTZ"]/100 for r in statements if r.get("SJLTZ") is not None]
    profits = [r["PARENT_NETPROFIT"] for r in statements if r.get("PARENT_NETPROFIT") is not None]
    roes = [r["WEIGHTAVG_ROE"]/100 for r in statements if r.get("WEIGHTAVG_ROE") is not None]
    observations = []
    for day in days:
        sample = [f["values"][day][c][int(pb)] for c in codes if c in f["values"][day]]
        positive = [v for v in sample if v is not None and v > 0]
        observations.append((len(positive),median(positive) if positive else None))
    minimum = max(3,ceil(len(codes)*.5))
    history = [value for count,value in observations[:-1] if count >= minimum]
    n, current = observations[-1]
    return dict(peers=f["groups"].get(name,[]),companies=len(codes),growth_n=len(growth),
                growth=median(growth) if growth else None,roe=median(roes) if roes else None,
                profitable=sum(v>0 for v in profits)/len(profits) if profits else None,
                improving=sum(v>0 for v in growth)/len(growth) if growth else None,
                measure="PB" if pb else "PE",multiple=current,valid=n,quarters=len(history),
                percentile=compare(current,history) if n>=minimum else None)


def market_context(market, sh, f, today):
    days, end = f["dates"], market["as_of_date"]
    if not days or days != sorted(set(days)) or end!=days[-1] or end!=f["as_of"] or sh["end"]!=end:
        raise ValidationError("Market or valuation cutoff mismatch")
    if any(day[5:7] not in ("03","06","09","12") or day[:7]>=end[:7] for day in days[:-1]):
        raise ValidationError("Invalid quarter sample")
    universe = market["sectors"]
    def above(n):
        return sum(r["values"][-1]>mean(r["values"][-n:]) for r in universe)
    short, long, total = above(20), above(126), len(universe)
    bench = market["benchmark"]["values"]
    ma = mean(bench[-60:])
    pe = f["market"][end]["median_pe"]
    rank = compare(pe,[f["market"][d]["median_pe"] for d in days[:-1]])
    reasons = []
    if not 0 <= (date.fromisoformat(today)-date.fromisoformat(end)).days <= 3:
        reasons.append("更新至最近完整收盘")
    if sh["close"]<=sh["ma60"]:
        reasons.append(f'上证收复60日线（本期 {sh["ma60"]:,.2f} 点）')
    if bench[-1]<=ma:
        reasons.append(f'沪深300收复60日线（本期 {ma:,.2f} 点）')
    if short/total<.5:
        reasons.append(f'站上20日线的行业至少 {ceil(total*.5)} 个')
    if long/total<.3:
        reasons.append(f'站上126日线的行业至少 {ceil(total*.3)} 个')
    if rank is None or rank>.75:
        reasons.append("全市场正市盈率中位数的历史分位可核且不高于75%")
    if sh["chase"]:
        reasons.append("上证解除高位追涨警报")
    return dict(end=end,total=total,above20=short,above126=long,sh=sh["close"],sh_ma=sh["ma60"],
                sh_rank=sh["percentile"],csi=bench[-1],csi_ma=ma,pe=pe,pe_rank=rank,
                pe_count=f["market"][end]["positive"],universe=f["market"][end]["total"],
                quarters=len(days)-1,wait=reasons)


def technical(vals, rows, summary):
    ma20 = mean(vals[-20:])
    changes = [b-a for a,b in zip(vals[-15:],vals[-14:])]
    total = sum(map(abs,changes))
    rsi = 100*sum(max(v,0) for v in changes)/total if total else None
    vol = stdev(b/a-1 for a,b in zip(vals[-21:],vals[-20:]))*sqrt(252)
    amounts = [row.get("成交额") for row in rows[-25:]]
    ratio = mean(amounts[-5:])/mean(amounts[:-5]) if all(v and v>0 for v in amounts) else None
    flow = breadth = None
    if (summary and summary.get("涨跌幅") is not None and summary.get("总成交额") is not None
            and amounts[-1] and abs((vals[-1]/vals[-2]-1)*100-summary["涨跌幅"]) <= .011
            and abs(amounts[-1]/1e8-summary["总成交额"]) <= .011):
        flow = summary.get("净流入")
        up, down = summary.get("上涨家数"),summary.get("下跌家数")
        if up is not None and down is not None and up+down>0:
            breadth = up/(up+down)
    votes = sum((ratio is not None and ratio>=1,flow is not None and flow>0,breadth is not None and breadth>=.5))
    return dict(close=vals[-1],ma20=ma20,gap=vals[-1]/ma20-1,above_yesterday=vals[-2]>mean(vals[-21:-1]),
                rsi=rsi,vol=vol,ratio=ratio,flow=flow,advancing=breadth,votes=votes)


def conditions(r):
    waits = []
    if r["gain"]<=0:
        waits.append("近63日涨幅转正")
    if r["gap"]<=0 or not r["above_yesterday"]:
        waits.append(f'连续两日站上20日线（本期 {r["ma20"]:,.2f} 点）')
    if r["gap"]>.05:
        waits.append(f'距20日线的涨幅回到5%以内（本期上限 {1.05*r["ma20"]:,.2f} 点）')
    if r["rsi"] is None or r["rsi"]>70:
        waits.append("14日相对强弱指标可核且不超过70")
    if r["vol"]>.4:
        waits.append("20日年化波动降到40%以内")
    if r["votes"]<2:
        waits.append("成交、上涨家数和净流入至少两项确认")
    if r["percentile"] is None:
        waits.append("正估值样本至少3家且覆盖一半，取得至少8个有效季末后再评估分位")
    if r["percentile"] is None or r["percentile"]>.75:
        waits.append(r["measure"]+"历史分位不高于75%")
    if (r["growth_n"]<max(3,ceil(r["companies"]*.7)) or r["growth"] is None or r["growth"]<0
            or r["improving"]<.5 or r["profitable"] is None or r["profitable"]<.5 or r["stale"]):
        waits.append("以新财报确认净利同比中位数非负，至少半数企业盈利且至少半数净利增长")
    return waits


def apply_timing(snapshot, rotation, sh, factors, etfs, today):
    market = load_json(snapshot/"market.json")
    if rotation["as_of_date"]!=market["as_of_date"]:
        raise ValidationError("Timing and rotation dates differ")
    env = market_context(market,sh,factors,today)
    summaries = load_json(snapshot/"industry-summary.json")
    live = {r["板块"]:r for r in summaries["rows"]}
    sources = {s["id"]:s for s in json.loads((snapshot/"sectors-source.json").read_bytes())}
    decisions = []
    for signal in rotation["sectors"]:
        if not signal["watchlist_eligible"]:
            continue
        name, key = signal["name"],signal["sector_id"]
        raw = sources[key]
        by_date = {r["日期"][:10]:r for r in raw["rows"]}
        rows = [by_date[d] for d in market["dates"]]
        vals = next(s["values"] for s in market["sectors"] if s["id"]==key)
        if raw["name"]!=name or vals!=[r["收盘价"] for r in rows] or len(by_date)!=len(raw["rows"]):
            raise ValidationError("Sector history mismatch")
        r = dict(name=name,id=key,rank=signal["rank"],prior=signal["prior_rank"],
                 gain=signal["momentum_63"],excess=signal["relative_momentum_63"],
                 stale=(date.fromisoformat(env["end"])-date.fromisoformat(factors["period"])).days>155,
                 **technical(vals,rows,live.get(name)),**fundamentals(factors,name))
        r["wait"] = conditions(r)
        related = [e for e in etfs if name in e["sectors"]]
        valid = [e["code"] for e in related if e["mapping"]=="same_industry" and not e["reasons"]]
        r["products"] = valid
        r["vehicle_wait"] = "" if valid else ("补齐同业 ETF 的交易筛查条件" if any(
            e["mapping"]=="same_industry" for e in related) else "核实有同一行业标的且通过筛查的 ETF，宽口径产品不能直接替代")
        r["ready"] = bool(valid and not r["wait"] and not env["wait"])
        r["label"] = ("可进入额度试算" if r["ready"] else "等待盈利或估值证据" if r["percentile"] is None
                      else "等趋势修复" if r["gain"]<=0 else "等价格降温" if r["gap"]>.05 or (r["rsi"] or 0)>70
                      else "等行业确认" if r["wait"] else "等产品核实" if not valid else "等大盘确认")
        decisions.append(r)
    for e in etfs:
        relevant = [r for r in decisions if r["name"] in e["sectors"]]
        if not any(r["ready"] for r in relevant) and not e["reasons"]:
            e["reasons"].append("暂缓新增，市场或行业择时条件未齐，详见买入条件")
    return dict(market=env,industries=decisions,period=factors["period"],flow_at=summaries["observed_at_utc"],
                source=factors["source"],valuation_dates=factors["dates"],
                method="THS signal, Eastmoney peer proxies. Current positive multiples vs prior quarterly medians. Common market AND industry AND product gates. Not validated or executable.")
