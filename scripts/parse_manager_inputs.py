"""Turn dated, public manager pages into share-class-level records."""
import argparse
from pathlib import Path
from datetime import date
import sys
import re
from bs4 import BeautifulSoup
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from fundpilot.sources import dump_json
from fundpilot.validation import ValidationError,load_json

FOCUS=set("110020 006409 006491 050025 002610 000198 000051 516310 515020 110022 005827 163406 161005 005911 000083 161725".split())


def pct(raw):
    if raw in ("","-","--","—"):
        return None
    if not re.fullmatch(r"[+-]?(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?%",raw):
        raise ValidationError("Unexpected return format "+raw)
    return float(raw[:-1].replace(",",""))/100


def parse(raw,name,day):
    soup=BeautifulSoup(raw,"lxml",from_encoding="utf8")
    if soup.title.get_text().split("_")[0].strip()!=name:
        raise ValidationError("Name conflict")
    tables=soup.find_all("table")
    career=next(t for t in tables if "管理过的基金一览" in t.get_text() and "任职回报" in t.get_text())
    year={}
    for t in tables:
        if '现任基金业绩与排名详情' not in t.get_text():
            continue
        heads=[th.get_text(strip=True) for th in t.find_all('th')]
        if '近一年' not in heads:
            continue
        i=heads.index('近一年')
        for row in t.find_all("tr"):
            cols=[x.get_text(strip=True) for x in row.find_all('td')]
            if len(cols)<=i+1 or not re.fullmatch(r"\d{6}",cols[0]):
                continue
            rank=re.fullmatch(r"(\d+)\|(\d+)",cols[i+1])
            if rank and 0<int(rank[1])<=int(rank[2]) and pct(cols[i]) is not None:
                year[cols[0]]=dict(gain=pct(cols[i]),rank=int(rank[1]),total=int(rank[2]))
    rows=[]
    for tr in career.find_all("tr"):
        cells=[x.get_text(strip=True) for x in tr.find_all("td")]
        if not cells:
            continue
        if len(cells)!=8 or not re.fullmatch(r"\d{6}",cells[0]):
            raise ValidationError("Unexpected career row "+str(cells[:2]))
        code,title,_,kind,_,term,days,gain=cells
        a,b=map(str.strip,term.split("~"))
        end=None if b=="至今" else b
        if not date.fromisoformat(a)<=date.fromisoformat(end or day)<=date.fromisoformat(day):
            raise ValidationError("Invalid dates "+term)
        rows.append(dict(code=code,title=title,kind=kind,start=a,end=end,reported=pct(gain),
                         year=year.get(code) if not end else None))
    if not rows:
        raise ValidationError("No manager records")
    return rows


def family(name):
    return re.sub(r"(?:[A-Z](?:类)?(?:人民币)?|[A-Z]/[A-Z])$","",name)


def process(folder,partial=False,focus=None):
    if (folder/"sealed.json").exists():
        raise ValidationError("Already sealed")
    roster=load_json(folder/"roster.json")
    focus=FOCUS if focus is None else set(focus)
    if not focus or not all(re.fullmatch(r"[0-9]{6}",c) for c in focus):
        raise ValidationError("Use verified six digit fund codes")
    chosen={}
    for key,r in roster.items():
        path=folder/"raw"/("manager-"+key+".raw")
        if not path.is_file():
            print(key,r["name"],"missing")
            continue
        try:
            rows=parse(path.read_bytes(),r["name"],folder.name)
        except Exception as exc:
            print(key,r["name"],str(exc)[:110])
            continue
        active=[i for i in rows if i["code"] in r["products"] and not i["end"]]
        r["verified"]=[i["code"] for i in active]
        r["records"]=rows
        if set(r["verified"])!=set(r["products"]):
            print(key,"unmatched",set(r["products"])-set(r["verified"]))
        if not focus.intersection(r["verified"]):
            continue
        base={family(i["title"]) for i in active}
        kinds={i["kind"] for i in active if i["code"] in focus}
        for closed in [True,False]:
            choices=[i for i in rows if i["reported"] is not None and bool(i["end"])==closed
                     and family(i["title"]) not in base and "货币" not in i["kind"]
                     and not re.search(r"美元|港币|美元现钞",i["title"])
                     and i["start"]>="2010-01-01" and i["start"]<="2025-12-11"]
            if choices:
                def order(i):
                    length=(date.fromisoformat(i["end"] or folder.name)-date.fromisoformat(i["start"])).days
                    return i["kind"] not in kinds,-length,i["code"]
                product=min(choices,key=order)
                chosen[product["code"]]="career"
    print("People",len(roster),"Parsed",sum("records" in r for r in roster.values()),
          "Rows",sum(len(r.get("records",[])) for r in roster.values()),"sample",len(chosen))
    if not partial:
        dump_json(folder/"careers.json",roster)
        dump_json(folder/"sample.json",chosen)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    parser.add_argument("--partial",action="store_true")
    parser.add_argument("--focus",nargs="+",help="Optional priority fund codes for additional NAV collection")
    args=parser.parse_args()
    process(args.folder,args.partial,args.focus)
