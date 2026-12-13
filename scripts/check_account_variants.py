"""Rebuild the same public course case under different time and loss budgets."""
import argparse
import copy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.cli import sha256
from fundpilot.html_account import ledger
from fundpilot.real_research import prepare_real
from fundpilot.research import verify_evidence
from fundpilot.sources import dump_json
from fundpilot.validation import load_json


def compare(snapshot, baseline, output):
    source = ROOT/"examples/requests/account-verification.json"
    case = load_json(source)
    result = {"course_examples_only": True, "request_sha256":sha256(source),
              "snapshot_sha256":sha256(snapshot/"sealed.json"), "amounts_unit":"CNY",
              "method":"deterministic recalculation, no separate model review of alternative scenarios",
              "scenarios":[]}
    original = load_json(baseline)
    verify_evidence(original)
    assert case["is_fictional"] and original["request"]["is_fictional"]
    assert original["snapshot_sha256"] == result["snapshot_sha256"]
    for years,limit,tier,paused in ((5,15000,"moderate",False), (2,15000,"conservative",False),
                                    (5,10000,"conservative",False), (5,11800,"moderate",True)):
        test = copy.deepcopy(case)
        test["investment_horizon_years"] = years
        test["account"]["loss_budget"] = limit
        test["original_request_text"] = (case["original_request_text"].replace("期限5年",f"期限{years}年")
                                         .replace("亏损1.5万元",f"亏损{limit}元"))
        if years==5 and limit==15000:
            e = original
        else:
            with tempfile.TemporaryDirectory(dir=ROOT/"tmp") as folder:
                e = prepare_real(snapshot,folder,test)
                verify_evidence(e)
        facts = e["facts"]
        req,p = e["request"], facts["client.topups"]
        assert req["effective_risk"]==tier and bool(p["pauses"])==paused, (years,limit,tier,p)
        assert p["buy_total"]+p["cash_left"]==8000000
        assert p["rows"]["050025"]["buy"]==0 and p["rows"]["050025"]["after"]==300000
        assert sum(r["after"] for r in p["rows"].values()) + p["cash_left"]==10000000
        assert all(f'id="plan-{k}"' in ledger(facts) for k in p["rows"])
        assert (p["buy_total"]==0) if paused else (p["after_drawdown"]*100000<=limit)
        result["scenarios"].append(dict(years=years,loss_budget=limit, tier=tier, pauses=p["pauses"],
                buy_total=p["buy_total"]/100,cash_left=p["cash_left"]/100,
                trial_drawdown=p["trial_drawdown"],after_drawdown=p["after_drawdown"],
                purchases={k:r["buy"]/100 for k,r in p["rows"].items()}))
        print(years,limit,tier,p["buy_total"]/100,p["cash_left"]/100,p["after_drawdown"],flush=True)
    dump_json(output,result)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    for name in ("snapshot","baseline","output"):
        parser.add_argument(name,type=Path)
    args=parser.parse_args()
    (ROOT/"tmp").mkdir(exist_ok=True)
    compare(args.snapshot,args.baseline,args.output)
