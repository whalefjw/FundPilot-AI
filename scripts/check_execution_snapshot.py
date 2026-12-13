"""Independent Decimal reconciliation of the published course plan. No model calls."""
import argparse
import csv
from decimal import Decimal as D, ROUND_CEILING
import hashlib
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_bytes(), parse_float=D)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(snapshot, quotes, evidence):
    facts=evidence["facts"]
    plan=facts["client.execution"]
    assert evidence["request"]["is_fictional"] and evidence["data_kind"]=="real"
    assert sha(snapshot/"sealed.json")==evidence["snapshot_sha256"]
    sealed=load(quotes/"sealed.json")
    assert sha(quotes/"sealed.json")==plan["quote_source"]["seal"]
    assert sealed["snapshot"]==evidence["snapshot_sha256"]
    for key,value in sealed["files"].items():
        assert sha(quotes/key)==value
    actual=load(quotes/"quotes.json")
    assert len(actual)==50
    for code, row in actual.items():
        meta=load(quotes/"raw"/f"quote-{code}.json")
        assert meta["parameters"]["fundCode"]==code and meta["tls_verified"]
        latest=max(load(quotes/"raw"/f"quote-{code}.raw")["Data"]["LSJZList"],key=lambda q:q["FSRQ"])
        assert row=={key:latest[key] for key in row}
    held={"000051":5000,"110020":8000,"050025":3000,"006409":4000}
    tranche={"000051":[],"110020":[4250,4250,8500],"050025":[3000,3000,6000],
             "006409":[8000,8000],"006491":[10000,10000],"000198":[5000],"002610":[2500,2500,5000]}
    panel=facts["market.timing"]["market"]
    assert panel["csi"]<panel["csi_ma"] and panel["sh"]<panel["sh_ma"]
    assert panel["above126"]<panel["total"]*D(".3")
    first={}
    checks={}
    for code,steps in tranche.items():
        row=plan["rows"][code]
        assert row["current"]==held.get(code,0)*100
        assert row["steps"]==[100*v for v in steps]
        assert row["quote"]==actual[code]
        series=load(snapshot/"funds"/(code+".json"))["series"]
        assert series[-1][0]==actual[code]["FSRQ"]
        nav=[v for _,v in series]
        last=nav[-1]
        gains=last/nav[-6]-1
        gap=last*20/sum(nav[-20:])-1
        prev=nav[-2]*20/sum(nav[-21:-1])-1
        pullback=1-last/max(nav[-60:])
        metrics={"gain5":gains,"gap20":gap,"prev20":prev,"pullback":pullback,
                 "gap60":last*60/sum(nav[-60:])-1, "gain20":last/nav[-21]-1,
                 "rank":D(sum(v<=last for v in nav[-252:]))/252}
        for key,value in metrics.items():
            assert abs(row["metrics"][key]-value)<D("1e-12")
        approved=False
        if code in ("006409","006491"):
            approved=min(gap,prev)>=0 and max(gap,gains)<=D(".003") and pullback<D(".01")
        if code=="000198":
            approved=gains>=0
        if code=="002610":
            assert min(gap,prev)<0
        if code=="050025":
            assert actual[code]["SGZT"]=="暂停申购"
        if approved:
            assert actual[code]["SGZT"]=="开放申购" and actual[code]["SHZT"]=="开放赎回"
            assert actual[code]["FSRQ"]==panel["end"]
        first[code]=steps[0] if approved else 0
        assert row["first"]==100*first[code] and row["sale_review"]==0
        checks[code]={k:float(v) for k,v in metrics.items()}
    assert sum(first.values())*100==plan["first_total"]==1300000
    assert plan["deferred"]+plan["unallocated"]==plan["remaining_cash"]==6700000
    assert plan["sale_credit"]==0 and plan["industry_first"]==0
    positions={k:held.get(k,0)+v for k,v in first.items()}
    assert sum(positions.values())+67000==100000
    paths={code:{} for code in positions}
    with (snapshot/"values.csv").open(encoding="utf8",newline="") as stream:
        for r in csv.DictReader(stream):
            if r["fund_id"] in paths:
                paths[r["fund_id"]][r["date"]]=D(r["value"])
    dates=sorted(set.intersection(*(set(v) for v in paths.values())))
    assert len(dates)==956
    peak=dd=adverse=D(0)
    for day in dates:
        value=67000+sum(quantity*paths[k][day]/paths[k][dates[0]] for k,quantity in positions.items())
        peak=max(peak,value)
        dd=max(dd,1-value/peak)
    windows={}
    for k,v in positions.items():
        worst=max((1-paths[k][dates[i]]/paths[k][dates[i-21]],i) for i in range(21,len(dates)))
        loss=max(0,worst[0])*v
        adverse+=loss
        windows[k]=dict(start=dates[worst[1]-21],end=dates[worst[1]],loss_cny=float(loss))
    assert abs(plan["first_risk"]["drawdown"]-dd)<D("1e-12")
    assert (adverse*100).to_integral_value(rounding=ROUND_CEILING)==plan["first_risk"]["adverse21_cents"]
    return dict(evidence_sha256=evidence["evidence_sha256"],scope="course example",quote_count=len(actual),
                first_cny=first, remaining_cash_cny=67000,drawdown=float(dd), stress_loss_cny=float(adverse),
                worst_individual_windows=windows,signals=checks)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("snapshot","quotes","evidence","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    result=check(args.snapshot,args.quotes,load(args.evidence))
    with args.output.open("w",encoding="utf8",newline="\n") as out:
        json.dump(result,out,ensure_ascii=False,indent=2)
        out.write("\n")
    print("Verified 50 public quotes, 7 schedules, cash ledger and portfolio risks.")
