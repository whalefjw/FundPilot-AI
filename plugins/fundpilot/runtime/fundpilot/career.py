"""Manager tenures and matched-window comparisons, separate from the allocation gate."""
import hashlib
import math
import re
from datetime import date
from pathlib import Path
from .data import FundSeries
from .metrics import summarize
from .validation import ValidationError, load_json


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_careers(snapshot, supplement_digest, today):
    root=snapshot.parent.parent/"manager-inputs"/snapshot.name
    for seal in sorted(root.glob("*/sealed.json"),reverse=True):
        data=load_json(seal)
        if data["as_of"]>today or data["snapshot"]!=digest(snapshot/"sealed.json") or data["supplement"]!=supplement_digest:
            continue
        for name,expected in data["files"].items():
            p=(seal.parent/name).resolve()
            if seal.parent not in p.parents or not p.is_file() or digest(p)!=expected:
                raise ValidationError("Manager file mismatch: "+name)
        if "careers.json" not in data["files"]:
            raise ValidationError("Missing career file")
        paths={Path(k).stem:load_json(seal.parent/k) for k in data["files"] if k.startswith("paths/") and k.endswith(".json")}
        return data["as_of"],digest(seal),load_json(seal.parent/"careers.json"),paths
    return None


def period_metrics(code,series,start,end):
    rows=[(date.fromisoformat(d),v) for d,v in series if start<=d<=end]
    if len(rows)<3:
        return None
    dates,values=zip(*rows)
    result=summarize(FundSeries(code,dates,values))
    if (dates[-1]-dates[0]).days<365:
        result["annualized_return"]=None
    return result


def sample_term(row,name,product,cut):
    """Never assign performance outside a manager's tenure or to an unrelated namesake."""
    if row["code"]!=product["code"]:
        raise ValidationError("Sample code conflict")
    end=row["end"] or cut
    start=row["start"]
    entries=[dict(zip(product["history"]["columns"],r)) for r in product["history"]["rows"]]
    overlaps=[e for e in entries if e["起始期"]<=end and (e["截止期"]=="至今" or e["截止期"]>=start)]
    verified=[e for e in overlaps if name in re.split(r"[、,\s，]+",e["基金经理"])]
    if not verified:
        return None
    start=max(start,min(e["起始期"] for e in verified))
    end=min(end,max(cut if e["截止期"]=="至今" else e["截止期"] for e in verified))
    if any(e["起始期"]<end and (e["截止期"]=="至今" or e["截止期"]>start)
           for e in overlaps if e not in verified):
        return None
    metrics=period_metrics(row["code"],product["series"],start,end)
    if not metrics:
        return None
    span=(date.fromisoformat(metrics["end_date"])-date.fromisoformat(metrics["start_date"])).days
    metrics["sparse"]=metrics["return_periods"]*365/span<210
    if metrics["sparse"]:
        metrics["annualized_volatility"]=None
    metrics["joint"]=any(len(re.split(r"[、,\s，]+",e["基金经理"].strip()))>1 for e in verified)
    metrics["history_url"]=f'https://fundf10.eastmoney.com/jjjl_{row["code"]}.html'
    return metrics


def compare_paths(code,paths,after=None):
    """All peer values use exactly the same observation dates, including rolling tests."""
    dates=sorted(set.intersection(*(set(p) for p in paths.values())))
    if after:
        dates=[d for d in dates if d>=after]
    if len(dates)<3:
        return {}
    result={}
    base=paths[code]
    ends=list(range(len(dates)-1,251,-21))
    for other,path in paths.items():
        stats=period_metrics(other,[(d,path[d]) for d in dates],dates[0],dates[-1])
        if other!=code:
            differences=[base[dates[i]]/base[dates[i-252]]-path[dates[i]]/path[dates[i-252]] for i in ends]
            stats.update(windows=len(ends),wins=sum(v>1e-12 for v in differences),
                         ties=sum(abs(v)<=1e-12 for v in differences))
        result[other]=stats
    return result


def fee_sum(profile):
    rates=[re.search(r"(\d+(?:\.\d+)?)%",profile.get(field,"")) for field in ("管理费率","托管费率","销售服务费率")]
    return sum(float(v[1])/100 for v in rates) if all(rates) else None


def prepare_profiles(roster,paths,cut):
    by_fund={}
    for key,person in roster.items():
        if not re.fullmatch(r"\d+",key) or person["url"]!=f"https://fund.eastmoney.com/manager/{key}.html":
            raise ValidationError("Unexpected manager identity")
        for code in person["products"]:
            by_fund.setdefault(code,[]).append(key)
        for row in person.get("records",[]):
            if not re.fullmatch(r"\d{6}",row["code"]) or not date.fromisoformat(row["start"])<=date.fromisoformat(row["end"] or cut)<=date.fromisoformat(cut):
                raise ValidationError("Invalid tenure")
            gain=row["reported"]
            if gain is not None and (not math.isfinite(gain) or gain < -1):
                raise ValidationError("Invalid tenure return")
            row["annual"]=None
            if row["end"] and gain is not None:
                days=(date.fromisoformat(row["end"])-date.fromisoformat(row["start"])).days
                if days>=365:
                    row["annual"]=(1+gain)**(365/days)-1
            product=paths.get(row["code"])
            if product and product["peer_group"]=="career":
                row["audit"]=sample_term(row,person["name"],product,cut)
        person["verified"]=sorted({r["code"] for r in person.get("records",[]) if not r["end"] and r["code"] in person["products"]})
    return by_fund


def peer_cases(dataset,presentation,weights,paths,by_fund,roster):
    funds={r["fund_id"]:r for r in presentation["funds"]}
    result={}
    for code in list(weights)+[c for c,f in funds.items() if c not in weights and f["peer_group"].startswith("active_")]:
        group=funds[code]["peer_group"]
        peers={c:r for c,r in funds.items() if r["peer_group"]==group}
        values={c:{d.isoformat():v for d,v in zip(dataset.series[c].dates,dataset.series[c].values)} for c in peers}
        details={}
        for c,r in peers.items():
            details[c]=dict(name=r["name"],fee=r["annual_recurring_fee"],status=r["subscription"]["source_text"],
                since=(r["file"].get("manager_assessment") or {}).get("since"),
                extra=False,selected=c in weights,base_vol=r["metrics"]["annualized_volatility"],
                base_return=r["metrics"]["cumulative_return"],profile_url=r["source_url"])
        for c,p in paths.items():
            if p["peer_group"]!=group or c in values:
                continue
            values[c]=dict(p["series"])
            current=next((row[0] for row in p["history"]["rows"] if row[1]=="至今"),None)
            status=p["subscription"]["source_text"]
            if p.get("income_status"):
                status+="。万份收益页 "+p["income_status"]+"，交易前核实"
            details[c]=dict(name=p["profile"]["基金简称"],fee=fee_sum(p["profile"]),status=status,
                            extra=True,selected=False,since=current,base_vol=None,base_return=None,
                            profile_url=f"https://fundf10.eastmoney.com/jbgk_{c}.html")
        common=compare_paths(code,values)
        if not common:
            continue
        for c,item in details.items():
            item.update(metrics=common[c])
            if c==code:
                continue
            item["team_window"]=None
            if details[code]["since"] and item["since"]:
                both=compare_paths(code,{code:values[code],c:values[c]},max(details[code]["since"],item["since"]))
                if both and both[code]["observations"]>=63:
                    item["team_window"]=dict(start=both[code]["start_date"],end=both[code]["end_date"],
                        difference=both[code]["cumulative_return"]-both[c]["cumulative_return"])
        result[code]=dict(group=group,rows=details)
    return result


def attach_careers(snapshot,today,dataset,presentation,weights,facts):
    source=load_careers(snapshot,facts["investor.market_entry"].get("inputs_sha256"),today)
    if not source:
        return
    cut,seal,roster,paths=source
    by_fund=prepare_profiles(roster,paths,cut)
    cases=peer_cases(dataset,presentation,weights,paths,by_fund,roster)
    sample_count=sum(bool(r.get("audit")) for p in roster.values() for r in p.get("records",[]))
    records=[r for p in roster.values() for r in p.get("records",[])]
    presentation["careers"]=dict(as_of=cut,people=roster,by_fund=by_fund,cases=cases)
    facts["career.scope"]=dict(as_of=cut,seal=seal,people=len(roster),funds=len(by_fund),rows=len(records),
        completed=sum(bool(r["end"]) for r in records),reported=sum(r["reported"] is not None for r in records),
        matched=sum(len(p["verified"]) for p in roster.values()),links=sum(map(len,by_fund.values())),
        recalculated_terms=sample_count,recalculated_codes=len({r["code"] for r in records if r.get("audit")}),
        scope="Shares and tenures, not distinct portfolios. Published returns may include co-managers. Additional peers are challenges only. Current returns have no confirmed last NAV date. Windows overlap.")
    for code in list(weights)+["110022","005827","516310"]:
        if code not in by_fund:
            continue
        summaries=[]
        for key in by_fund[code]:
            p=roster[key]
            others=[r for r in p.get("records",[]) if r["code"]!=code and r.get("audit")]
            def brief(r):
                return {k:r[k] for k in ("code","title","kind","start","end","reported","audit")}
            summaries.append(dict(name=p["name"],url=p["url"],confirmed=code in p["verified"],
                examples=[brief(r) for r in sorted(others,key=lambda r:(not r["end"],r["start"]))[:2]]))
        facts["career."+code]=summaries
        if code in cases:
            facts["peers."+code]={c:dict(name=r["name"],extra=r["extra"],fee=r["fee"],status=r["status"],
                **{k:r["metrics"][k] for k in ("start_date","end_date","annualized_return","cumulative_return","max_drawdown","wins","windows") if k in r["metrics"]})
                for c,r in cases[code]["rows"].items()}
