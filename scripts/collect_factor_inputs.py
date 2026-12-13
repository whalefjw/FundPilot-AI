"""Collect public financial statements and same-company valuation observations."""
import argparse
import sys
import json
from datetime import date
from statistics import median
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from fundpilot.sources import SnapshotClient,dump_json
from fundpilot.validation import ValidationError
from fundpilot.rotation import sector_rotation

URL="https://datacenter-web.eastmoney.com/api/data/v1/get"
GROUPS={"银行":["银行Ⅱ"],"保险":["保险Ⅱ"],"白酒":["白酒Ⅱ"],"黑色家电":["黑色家电"],
        "小家电":["小家电"],"饮料制造":["饮料乳品"],"食品加工制造":["食品加工","休闲食品"],
        "公路铁路运输":["铁路公路"],"旅游及酒店":["旅游及景区","酒店餐饮"],"养殖业":["养殖业"],"影视院线":["影视院线"]}


def pages(client,key,params):
    by_code={}
    for i in range(1,31):
        part=client.json(key+str(i),URL,dict(params,source="WEB",client="WEB",pageNumber=str(i),
                                           sortColumns="SECURITY_CODE",sortTypes="1"))
        if not part.get("result"):
            raise ValidationError(key+" unavailable: "+str(part.get("message"))[:100])
        result=part["result"]
        for row in result["data"]:
            code=row["SECURITY_CODE"]
            if code in by_code:
                raise ValidationError("Duplicate observation "+code)
            by_code[code]=row
        if i==int(result["pages"]):
            if len(by_code)!=int(result["count"]):
                raise ValidationError("Incomplete pages")
            return by_code
    raise ValidationError("Page limit exceeded")


def peer_groups(names, labels):
    # Start with the current watchlist. Never broaden a new sector by fuzzy substring matching.
    mapped = {k:list(v) for k,v in GROUPS.items() if k in names}
    for name in sorted(set(names)-set(mapped)):
        mapped[name] = [label for label in (name,name+"Ⅱ") if label in labels]
    return mapped


def collect_factors(client,calendar,period,names):
    end=calendar[-1]
    if (date.fromisoformat(period)>=date.fromisoformat(end) or calendar!=sorted(set(calendar))
            or period[5:] not in ("03-31","06-30","09-30","12-31")):
        raise ValidationError("Invalid reporting period")
    reports=pages(client,"reports",dict(reportName="RPT_LICO_FN_CPD",pageSize="500",
        columns="SECURITY_CODE,SECURITY_NAME_ABBR,PARENT_NETPROFIT,YSTZ,SJLTZ,NOTICE_DATE,REPORTDATE,PUBLISHNAME,WEIGHTAVG_ROE",
        filter=f"(REPORTDATE='{period}')"))
    mapping=peer_groups(names,{r["PUBLISHNAME"] for r in reports.values()})
    members={k:[code for code,r in reports.items() if r["PUBLISHNAME"] in groups and r["NOTICE_DATE"]
                and r["NOTICE_DATE"][:10]<=end and r["REPORTDATE"][:10]==period] for k,groups in mapping.items()}
    selected=set().union(*members.values())
    dates=sorted({d[:7]:d for d in sorted(calendar) if d[:7]<end[:7] and d[5:7] in ("03","06","09","12")}.values())[-12:]+[end]
    values={}
    market={}
    for day in [end]+dates[:-1]:
        rows=pages(client,"values-"+day+"-",dict(reportName="RPT_VALUEANALYSIS_DET",pageSize="5000",
            columns="SECURITY_CODE,TRADE_DATE,PE_TTM,PB_MRQ",filter=f"(TRADE_DATE='{day}')"))
        if any(r["TRADE_DATE"][:10]!=day for r in rows.values()):
            raise ValidationError("Unexpected valuation date")
        values[day]={code:[r["PE_TTM"],r["PB_MRQ"]] for code,r in rows.items() if code in selected}
        valid=[r["PE_TTM"] for r in rows.values() if (r["PE_TTM"] or 0)>0]
        market[day]={"total":len(rows),"positive":len(valid),"median_pe":median(valid)}
        print(day,len(rows),len(values[day]),flush=True)
    return dict(source=URL,as_of=end,period=period,groups=mapping,members=members,dates=dates,market=market,
                statements={k:reports[k] for k in sorted(selected)},values=values)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--benchmark",type=Path,required=True)
    parser.add_argument("--period",required=True)
    args=parser.parse_args()
    if (args.output/"sealed.json").exists():
        raise ValidationError("Use fresh output")
    rotation=sector_rotation(args.benchmark.parent/"market.json")
    watch=[r["name"] for r in rotation["sectors"] if r["watchlist_eligible"]]
    calendar=[i["date"][:10] for i in json.loads(args.benchmark.read_bytes()) if i["date"][:10]<=rotation["as_of_date"]]
    if not calendar or calendar[-1]!=rotation["as_of_date"]:
        raise ValidationError("Benchmark is missing the industry close")
    dump_json(args.output/"factors.json",collect_factors(SnapshotClient(args.output/"raw",minimum_interval=1.2),
        calendar,args.period,watch))
