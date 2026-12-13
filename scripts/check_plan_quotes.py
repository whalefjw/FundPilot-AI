"""Cross-check latest public NAV and trading status without transmitting user positions."""
import argparse
import sys
from pathlib import Path
import re
from datetime import date

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.cli import sha256
from fundpilot.validation import load_json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--codes",nargs="+",required=True)
    args=parser.parse_args()
    end=load_json(args.snapshot/"snapshot-request.json")["end"]
    out=args.output
    if (out/"sealed.json").exists():
        raise ValueError("Use a fresh directory")
    client=SnapshotClient(out/"raw", minimum_interval=1.2)
    result={}
    for code in sorted(set(args.codes)):
        if not re.fullmatch("[0-9]{6}",code):
            raise ValueError("Invalid code")
        payload=client.json("quote-"+code,"https://api.fund.eastmoney.com/f10/lsjz",
                            {"fundCode":code,"pageIndex":1,"pageSize":10,"endDate":end},
                            {"Referer":f"https://fundf10.eastmoney.com/jjjz_{code}.html"})
        values=payload["Data"]["LSJZList"]
        latest=max(values,key=lambda r:r["FSRQ"])
        if date.fromisoformat(latest["FSRQ"])>date.fromisoformat(end):
            raise ValueError("Future NAV")
        result[code]={k:latest.get(k) for k in ("FSRQ","DWJZ","JZZZL","SGZT","SHZT")}
        print(code,result[code],flush=True)
    dump_json(out/"quotes.json",result)
    dump_json(out/"sealed.json",dict(snapshot=sha256(args.snapshot/"sealed.json"),as_of=date.today().isoformat(),
              end=end,files={p.relative_to(out).as_posix():sha256(p) for p in sorted(out.rglob("*")) if p.is_file()}))


if __name__=="__main__":
    main()
