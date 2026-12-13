"""Additional peer checks and independently reconstructed career samples."""
import sys
import argparse
from datetime import date, timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from fundpilot.real_data import profile, fund_index, html_tables
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.validation import ValidationError, load_json
from fundpilot.diagnostics import trading_disclosure

EXTRA={"017028":"sp500","018064":"sp500","017641":"sp500","000009":"money_market","000748":"money_market"}


def income(client,code,start,end):
    url="https://api.fund.eastmoney.com/f10/lsjz"
    daily={}
    for page in range(1,101):
        packet=client.json(f"income-{code}-{page}",url,
            dict(fundCode=code,pageIndex=page,pageSize=200,startDate=start,endDate=end),
            {"Referer":f"https://fundf10.eastmoney.com/jjjz_{code}.html"})
        rows=packet["Data"]["LSJZList"]
        for r in rows:
            day=r["FSRQ"]
            if not start<=day<=end or day in daily:
                raise ValidationError("Income date mismatch")
            daily[day]=float(r["DWJZ"])
        if len(daily)==int(packet["TotalCount"]):
            break
        if not rows:
            raise ValidationError("Incomplete income")
    if not daily or len(daily)!=int(packet["TotalCount"]):
        raise ValidationError("Income incomplete")
    result=[]
    value=100
    for d in sorted(daily):
        if result and date.fromisoformat(d)-date.fromisoformat(result[-1][0])!=timedelta(days=1):
            raise ValidationError("Nonconsecutive income")
        value*=1+daily[d]/10000
        result.append([d,value])
    return result,dict(method="daily income per 10000 compounded",source_rows=len(daily))


def collect(output,start,end,products):
    if (output/"sealed.json").exists():
        raise ValidationError("Output sealed")
    client=SnapshotClient(output/"raw",minimum_interval=1.3)
    for code,group in products.items():
        try:
            fields=profile(client,code)
            if not fields['基金代码'].startswith(code):
                raise ValidationError("Wrong fund")
            if group=="sp500" and fields["跟踪标的"] not in ("标普500指数","标准普尔500指数"):
                raise ValidationError("Not direct S&P500")
            if group=="money_market" and '货币' not in fields["基金类型"]:
                raise ValidationError("Not money market")
            series,method=(income if group=="money_market" else fund_index)(client,code,start,end)
            managers=html_tables(client,"managers-"+code,f"https://fundf10.eastmoney.com/jjjl_{code}.html")
            table=next(t for t in managers if "基金经理" in t["columns"] and "起始期" in t["columns"])
            dump_json(output/"paths"/(code+".json"),dict(code=code,peer_group=group,profile=fields,
                history=table,method=method,series=series,subscription=trading_disclosure(output,code)))
            print(code,len(series),series[-1][0],fields["基金简称"],flush=True)
        except Exception as exc:
            dump_json(output/"gaps"/(code+".json"),{"error":type(exc).__name__,"code":code})
            print(code,type(exc).__name__,str(exc)[:100],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",required=True,type=Path)
    parser.add_argument("--end",required=True)
    parser.add_argument("--career",action="store_true")
    parser.add_argument("--sp500",action="store_true")
    args=parser.parse_args()
    if args.career:
        collect(args.output,"2010-01-01",args.end,load_json(args.output/"sample.json"))
    elif args.sp500:
        collect(args.output,"2023-01-01",args.end,{k:v for k,v in EXTRA.items() if v=="sp500"})
    else:
        collect(args.output,"2023-01-01",args.end,EXTRA)
