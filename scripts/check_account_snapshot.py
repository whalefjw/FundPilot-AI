"""Independent arithmetic for the published step 11 course case, using the raw CSV."""
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path


def check(root, evidence_path):
    evidence = json.loads(evidence_path.read_bytes())
    a = evidence["facts"]["client.account"]
    p = evidence["facts"]["client.topups"]
    assert evidence["request"]["is_fictional"] and evidence["data_kind"]=="real"
    assert a["unit"]==p["unit"]=="CNY cents"
    assert a["net_assets"]==(350000-80000)*100
    assert a["investable_cash"]==(135000-30000-15000-10000)*100
    assert a["capital"]==10000000 and a["loss_budget"]==1500000 and not p["pauses"]
    original = {"110020":8000,"000051":5000,"006409":4000,"050025":3000}
    target = {"110020":30000,"006409":20000,"006491":20000,"002610":10000,"000198":5000,"050025":15000}
    additions = dict(target)
    additions["110020"] -= original["110020"] + original["000051"]
    additions["006409"] -= original["006409"]
    additions["000051"] = additions["050025"] = 0
    assert set(p["rows"]) == set(additions)
    final = {}
    for k,v in additions.items():
        row = p["rows"][k]
        final[k] = original.get(k,0) + v
        assert row["current"]==original.get(k,0)*100 and row["target"]==target.get(k,0)*100
        assert row["buy"]==100*v and row["after"]==100*final[k] <= p["cap"]
        assert row["status"] == ("suspended" if k=="050025" else "open")
    assert sum(additions.values())*100==p["buy_total"]==6800000
    assert (100000-sum(final.values()))*100==p["cash_left"]==1200000
    values = {k:{} for k in additions}
    with (root/"values.csv").open(encoding="utf8",newline="") as stream:
        for row in csv.DictReader(stream):
            if row["fund_id"] in values:
                values[row["fund_id"]][row["date"]] = Decimal(row["value"])
    dates = sorted(set.intersection(*(set(records) for records in values.values())))
    assert len(dates)==956
    def drawdown(positions):
        cash = 100000 - sum(positions.values())
        peak = loss = Decimal(0)
        for d in dates:
            wealth = cash + sum(v * values[k][d] / values[k][dates[0]] for k,v in positions.items())
            peak = max(peak,wealth)
            loss = max(loss,1-wealth/peak)
        return float(loss)
    before, after = drawdown(original),drawdown(final)
    assert abs(before-p["before_drawdown"])<1e-12
    assert abs(after-p["after_drawdown"])<1e-12 and after<=.15
    return dict(evidence_sha256=evidence["evidence_sha256"], course_example=True, amounts_unit="CNY",
                buy=additions, cash=12000, first=dates[0],last=dates[-1], observations=len(dates),
                before_drawdown=before, after_drawdown=after)


if __name__=="__main__":
    result=check(Path(sys.argv[1]),Path(sys.argv[2]))
    with Path(sys.argv[3]).open("w",encoding="utf8",newline="\n") as output:
        json.dump(result,output,indent=2)
        output.write("\n")
    print("Account reconciliation and drawdowns verified.")
