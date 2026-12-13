"""Read current manager links and public career tables, without executing site scripts."""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.validation import ValidationError, load_json
from fundpilot.cli import sha256
from bs4 import BeautifulSoup


def managers(path):
    soup=BeautifulSoup(path.read_bytes(),"lxml",from_encoding="utf-8")
    field=next(th for th in soup.find_all("th") if th.get_text(strip=True)=="基金经理人")
    result={}
    for a in field.find_next_sibling("td").find_all("a"):
        key=re.fullmatch(r"(?:https?:)?//fund\.eastmoney\.com/manager/(\d+)\.html",a.get("href",""))
        if key:
            result[key[1]]=a.get_text(strip=True)
    if not result:
        raise ValidationError("Manager links absent "+path.name)
    return result


def fetch(snapshot, supplement, output):
    if (output/'sealed.json').exists():
        raise ValidationError("Use fresh folder")
    client=SnapshotClient(output/'raw',minimum_interval=1.4)
    inputs=load_json(supplement/'inputs.json')
    if inputs['snapshot_sha256']!=sha256(snapshot/'sealed.json'):
        raise ValidationError("Inconsistent snapshot")
    files={f.stem:snapshot/'raw'/('profile-'+f.stem+'.raw') for f in (snapshot/'funds').glob('*.json')}
    files.update({e["code"]:supplement/'raw'/('profile-'+e["code"]+'.raw') for e in inputs['etfs']})
    roster={}
    for code,path in sorted(files.items()):
        for key,name in managers(path).items():
            row=roster.setdefault(key,dict(name=name,products=[],url="https://fund.eastmoney.com/manager/"+key+".html"))
            if row['name']!=name:
                raise ValidationError("Manager identity conflict")
            row['products'].append(code)
    dump_json(output/'roster.json',roster)
    priority={'110020','006409','006491','050025','002610','000198','516310','515020','110022','005827'}
    for key,r in sorted(roster.items(),key=lambda t:not priority.intersection(t[1]['products'])):
        try:
            raw=client.get("manager-"+key,r['url'])
            print(key,r["name"],len(raw),flush=True)
        except Exception as e:
            print(key,type(e).__name__,flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for field in ("snapshot","supplement","output"):
        parser.add_argument("--"+field,required=True,type=Path)
    args=parser.parse_args()
    fetch(args.snapshot,args.supplement,args.output)
