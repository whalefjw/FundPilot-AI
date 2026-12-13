"""Offline second calculation. Read raw public HTML and paths without importing the research engine."""
import argparse
import csv
import hashlib
import json
import math
import re
from datetime import date
from pathlib import Path
from lxml import html


def read(path):
    return json.loads(path.read_bytes())


def check(a,b):
    if not math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-10):
        raise ValueError((a,b))


def verify(rows,stats):
    if len(rows)!=stats["observations"] or rows[0][0]!=stats["start_date"] or rows[-1][0]!=stats["end_date"]:
        raise ValueError("Calendar disagreement")
    gain=rows[-1][1]/rows[0][1]-1
    peak=loss=0.
    for _,level in rows:
        peak=max(peak,level)
        loss=max(loss,(peak-level)/peak)
    check(gain,stats["cumulative_return"])
    check(loss,stats["max_drawdown"])
    days=(date.fromisoformat(rows[-1][0])-date.fromisoformat(rows[0][0])).days
    if days>=365:
        check((1+gain)**(365/days)-1,stats["annualized_return"])


def audit(evidence,root,snapshot):
    data=read(evidence)
    scope=data["facts"]["career.scope"]
    pack=data["presentation"]["careers"]
    digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if digest(root/"sealed.json")!=scope["seal"]:
        raise ValueError("Unbound manager source")
    seal=read(root/"sealed.json")
    if seal["snapshot"]!=digest(snapshot/"sealed.json") or seal["supplement"]!=data["facts"]["investor.market_entry"]["inputs_sha256"]:
        raise ValueError("Mismatched snapshots")
    for key,value in seal["files"].items():
        if digest(root/key)!=value:
            raise ValueError("Hash mismatch "+key)
    products={p.stem:read(p) for p in (root/"paths").glob("*.json")}
    terms=[]
    raw_count=0
    for mid,p in pack["people"].items():
        tree=html.fromstring((root/"raw"/("manager-"+mid+".raw")).read_text(encoding="utf8"))
        if tree.xpath("string(//title)").split("_")[0].strip()!=p["name"]:
            raise ValueError("Manager mismatch")
        rows=tree.xpath("//table[.//th[contains(.,'任职回报')]]//tr[count(td)=8]")
        if len(rows)!=len(p["records"]):
            raise ValueError("Missing records "+mid)
        raw_count+=len(rows)
        for tr,r in zip(rows,p["records"]):
            cells=[td.text_content().strip() for td in tr.xpath("./td")]
            period=[d.strip() for d in cells[5].split("~")]
            if cells[0]!=r["code"] or period!=[r["start"],r["end"] or "至今"]:
                raise ValueError("Period mismatch")
            if r["reported"] is not None:
                check(float(cells[-1].strip("%").replace(",",""))/100,r["reported"])
            elif re.search(r"\d",cells[-1]):
                raise ValueError("Lost numeric field "+cells[-1])
            if not r.get("audit"):
                continue
            m=r["audit"]
            if not r["start"]<=m["start_date"]<=m["end_date"]<=(r["end"] or pack["as_of"]):
                raise ValueError("Outside tenure")
            path=products[r["code"]]["series"]
            verify([(d,v) for d,v in path if m["start_date"]<=d<=m["end_date"]],m)
            terms.append({"manager":p["name"],"code":r["code"],"disclosed":r["reported"],**m})
    if raw_count!=scope["rows"] or len(terms)!=scope["recalculated_terms"]:
        raise ValueError("Scope mismatch")
    paths={k:dict(p["series"]) for k,p in products.items()}
    with (snapshot/"values.csv").open(encoding="utf8",newline="") as fp:
        for r in csv.DictReader(fp):
            paths.setdefault(r["fund_id"],{})[r["date"]]=float(r["value"])
    cases=[]
    for code,case in pack["cases"].items():
        dates=sorted(set.intersection(*(set(paths[k]) for k in case["rows"])))
        for k,row in case["rows"].items():
            m=row["metrics"]
            verify([(d,paths[k][d]) for d in dates],m)
            if k==code:
                continue
            results=[]
            for end in range(len(dates)-1,251,-21):
                a,b=dates[end-252],dates[end]
                results.append(paths[code][b]/paths[code][a]-paths[k][b]/paths[k][a])
            check(len(results),m["windows"])
            check(sum(v>1e-12 for v in results),m["wins"])
            cases.append({"focus":code,"peer":k,"wins":m["wins"],"windows":len(results),
                          "first":dates[0],"last":dates[-1],"extra":row["extra"]})
    return {"evidence_sha256":data["evidence_sha256"],"raw_records":raw_count,
            "manager_file_count":len(seal["files"]),"terms":terms,"pair_checks":cases}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for key in ["evidence","root","snapshot","output"]:
        parser.add_argument("--"+key,type=Path,required=True)
    args=parser.parse_args()
    result=audit(args.evidence,args.root,args.snapshot)
    args.output.parent.mkdir(exist_ok=True,parents=True)
    args.output.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(result["raw_records"],len(result["terms"]),len(result["pair_checks"]))
