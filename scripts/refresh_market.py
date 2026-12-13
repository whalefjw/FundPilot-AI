"""Refresh market, product identities and NAVs, preserving dated disclosures from a sealed base."""
import argparse
import shutil
import sys
from pathlib import Path
from datetime import date

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from fundpilot.real_data import verify_snapshot, fund_index, profile, normalize
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.validation import load_json, ValidationError
from fundpilot.cli import sha256
from collect_real_data import collect_catalogue


def refresh(base, out, end):
    import akshare as ak
    verify_snapshot(base)
    if (out/"sealed.json").exists() or date.fromisoformat(end) > date.today():
        raise ValidationError("Use a new directory and a completed close")
    scope = load_json(base/"snapshot-request.json")
    scope.update(end=end, inherited_seal=sha256(base/"sealed.json"),
                 inherited_fields="quarterly reports, lookthrough, macro, fees, manager tables and CSI300 month-end factsheet")
    if (out/"snapshot-request.json").exists() and load_json(out/"snapshot-request.json") != scope:
        raise ValidationError("Changed refresh inputs")
    dump_json(out/"snapshot-request.json", scope)
    c = SnapshotClient(out/"raw", minimum_interval=1.15)
    collect_catalogue(out)
    for code in sorted(scope["fund_codes"]):
        old = load_json(base/"funds"/(code+".json"))
        fields = profile(c,code)
        if not fields["基金代码"].startswith(code) or fields["基金全称"] != old["profile"]["基金全称"]:
            raise ValidationError("Identity changed for "+code)
        series, method = fund_index(c,code,scope["start"],end)
        old.update(profile=fields,series=series,return_method=method,name=fields["基金简称"])
        dump_json(out/"funds"/(code+".json"),old)
        print(code,series[-1][0],flush=True)
    for file in ("lookthrough.json","macro.json","official/csi300-factsheet.pdf"):
        (out/file).parent.mkdir(exist_ok=True)
        shutil.copyfile(base/file,out/file)
    names = c.ak_call("names",ak.stock_board_industry_name_ths)
    summary = c.ak_call("summary",ak.stock_board_industry_summary_ths)
    if len(names)!=90 or len(summary)!=len(names) or {r["板块"] for r in summary}!={r["name"] for r in names}:
        raise ValidationError("Sector coverage changed")
    dump_json(out/"sector-catalogue.json",names)
    dump_json(out/"industry-summary.json",dict(rows=summary,classification="Tonghuashun",
        observed_at_utc=max(load_json(f)["fetched_at_utc"] for f in (out/"raw").glob("summary-*.json")),
        timing="live snapshot; match sector return and turnover before use",flow_semantics="provider-defined flow, not subscriptions"))
    sectors=[]
    for n in names:
        rows=c.ak_call("sector-"+n["code"],ak.stock_board_industry_index_ths,symbol=n["name"],
                       start_date=max("20260101",str(int(end[:4])-1)+"0101"),end_date=end.replace("-",""))
        if rows[-1]["日期"][:10]!=end:
            raise ValidationError("Incomplete "+n["name"])
        sectors.append(dict(id="THS_"+n["code"],name=n["name"],rows=rows))
    dump_json(out/"sectors-source.json",sectors)
    bench=c.ak_call("sh000300",ak.stock_zh_index_daily,symbol="sh000300")
    if bench[-1]["date"][:10]!=end:
        raise ValidationError("Benchmark date mismatch")
    dump_json(out/"benchmark.json",bench)
    manifest=normalize(out,start=scope["start"],end=end)
    print("Sealed",manifest["as_of_date"],end)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--base",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--end",required=True)
    args=parser.parse_args()
    refresh(args.base,args.output,args.end)
