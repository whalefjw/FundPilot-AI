"""Finalize the dated career supplement only after all source attempts finish."""
import sys
import json
import argparse
from pathlib import Path
from datetime import date
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from fundpilot.sources import dump_json
from fundpilot.validation import ValidationError,load_json
from fundpilot.cli import sha256
from collect_peer_paths import EXTRA


def seal(snapshot,supplement,output):
    day=date.fromisoformat(output.name)
    if day>date.today() or (output/"sealed.json").exists():
        raise ValidationError("Invalid date or sealed directory")
    if load_json(supplement/"sealed.json")["snapshot_sha256"]!=sha256(snapshot/"sealed.json"):
        raise ValidationError("Mismatched inputs")
    roster=load_json(output/"careers.json")
    missing=[]
    for code in sorted(set(load_json(output/"sample.json"))|set(EXTRA)):
        path=output/"paths"/(code+".json")
        if not path.exists():
            if not (output/"gaps"/(code+".json")).exists():
                raise ValidationError("Incomplete attempts: "+code)
            missing.append(code)
            continue
        p=load_json(path)
        if p["code"]!=code or not p["profile"]["基金代码"].startswith(code):
            raise ValidationError("Wrong share class")
        if p["peer_group"]=="money_market":
            row=json.loads((output/"raw"/("income-"+code+"-1.raw")).read_bytes())["Data"]["LSJZList"][0]
            p["income_status"]=row["FSRQ"]+" "+str(row["SGZT"])
            dump_json(path,p)
    for f in (output/"raw").glob("*.raw"):
        meta=load_json(f.with_suffix(".json"))
        if meta["sha256"]!=sha256(f) or meta["fetched_at_utc"][:10]>output.name:
            raise ValidationError("Raw source mismatch")
    files={p.relative_to(output).as_posix():sha256(p) for p in sorted(output.rglob("*")) if p.is_file()}
    dump_json(output/"sealed.json",dict(as_of=output.name,snapshot=sha256(snapshot/"sealed.json"),
        supplement=sha256(supplement/"sealed.json"),files=files,missing_paths=missing,
        missing_people=[key for key,row in roster.items() if not row.get("records")]))
    print(len(files),"sealed files; unavailable paths",missing)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for field in ("snapshot","supplement","output"):
        parser.add_argument("--"+field,type=Path,required=True)
    args=parser.parse_args()
    seal(args.snapshot,args.supplement,args.output)
