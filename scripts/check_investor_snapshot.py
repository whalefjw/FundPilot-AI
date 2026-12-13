"""Independently reproduce the investor report from disclosed quotes and frozen paths."""

import argparse
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean, median


def json_file(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(actual, expected, field):
    if not math.isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-10):
        raise ValueError(f"{field}: {actual} differs from report value {expected}")


def check_discovery(snapshot, supplement, evidence):
    """Recheck the watchlist and top-ten insurance weights outside the selection engine."""
    market = json_file(snapshot / "market.json")
    benchmark = market["benchmark"]["values"]
    if market["as_of_date"] != evidence["rotation"]["as_of_date"]:
        raise ValueError("Signal date mismatch")
    watch = set()
    for sector in market["sectors"]:
        prices = sector["values"]
        if (prices[-1] > mean(prices[-126:]) and
                prices[-1]/prices[-64] > benchmark[-1]/benchmark[-64]):
            watch.add(sector["id"])
    groups = evidence["presentation"]["discovery"]
    if {g["signal"]["sector_id"] for g in groups} != watch:
        raise ValueError("Different watchlist from raw index levels")
    ranks = []
    if len(benchmark) >= 148:
        def prior_score(sector):
            # Benchmark is identical across sectors, so ranks of gains and excess gains agree.
            scores = []
            for window, weight in ((21,.2),(63,.5),(126,.3)):
                def gain(row):
                    return row["values"][-22]/row["values"][-22-window]
                peers = [gain(row) for row in market["sectors"]]
                value = gain(sector)
                midrank = sum(v < value for v in peers) + (peers.count(value)-1)/2
                scores.append(weight*100*midrank/(len(peers)-1))
            return sum(scores)
        previous = sorted(market["sectors"],key=lambda s:(-prior_score(s),s["id"]))
        prior_ranks = {s["id"]:i for i,s in enumerate(previous,1)}
        for group in groups:
            row = group["signal"]
            if prior_ranks[row["sector_id"]] != row["prior_rank"]:
                raise ValueError("Historical rank differs for "+row["sector_id"])
            ranks.append({k:row[k] for k in ("sector_id","name","prior_rank","rank")})
    profiles = json_file(supplement / "profiles.json")
    verified = set()
    weights = {}
    for group in groups:
        for product in group["products"]:
            for share in product["classes"]:
                code = share["code"]
                fields = profiles[code]["profile"]
                if (not fields["基金代码"].startswith(code) or fields["基金全称"] != product["title"]
                        or fields.get("跟踪标的") != product["mandate"]):
                    raise ValueError("Mismatched product identity " + code)
                verified.add(code)
            position = product.get("exposure")
            if not position or position["weight"] is None:
                continue
            code = position["code"]
            period = date.fromisoformat(position["period"])
            records = json_file(supplement / "raw" / f"holdings-{code}-{period.year}.normalized.json")
            quarter = f"{period.year}年{period.month//3}季度"
            holdings = [r for r in records if quarter in r["季度"]]
            top = sorted(holdings, key=lambda r:float(r["占净值比例"]),reverse=True)[:10]
            names = {"中国平安","中国太保","中国人寿","新华保险","中国人保"}
            weight = sum(float(r["占净值比例"]) for r in top if r["股票名称"] in names)/100
            compare(weight, position["weight"], code+" identified insurer weight")
            weights[code] = weight
    if verified != {code for code, row in profiles.items() if not row.get("error")}:
        raise ValueError("Missing or unverified share classes in discovery")
    return {"watchlist":sorted(watch),"verified_codes":len(verified),"identified_insurer_weights":weights,
            "rank_dates":[market["dates"][-22],market["as_of_date"]],"watchlist_ranks":ranks}


def check_timing(snapshot, supplement, facts):
    audit = facts["market.timing"]
    market = json_file(snapshot / "market.json")
    end = market["as_of_date"]
    context = audit["market"]
    if context["end"] != end or end != audit["valuation_dates"][-1]:
        raise ValueError("Timing calendar mismatch")
    for n in (20,126):
        count = sum(s["values"][-1]*n > sum(s["values"][-n:]) for s in market["sectors"])
        compare(count,context[f"above{n}"],"market breadth")
    compare(mean(market["benchmark"]["values"][-60:]),context["csi_ma"],"CSI 300 MA60")
    def records(pattern):
        return {r["SECURITY_CODE"]:r for p in (supplement/"raw").glob(pattern)
                for r in json_file(p)["result"]["data"]}
    financial = records("reports*.raw")
    prices = {d:records("values-"+d+"-*.raw") for d in audit["valuation_dates"]}
    compare(median(r["PE_TTM"] for r in prices[end].values() if (r["PE_TTM"] or 0)>0),
            context["pe"],"market median PE")
    verified = []
    for sector in audit["industries"]:
        codes = [k for k,v in financial.items() if v["PUBLISHNAME"] in sector["peers"]
                 and v["NOTICE_DATE"] and v["NOTICE_DATE"][:10]<=end and v["REPORTDATE"][:10]==audit["period"]]
        compare(len(codes),sector["companies"],"issuer count")
        if codes:
            growth = [financial[k]["SJLTZ"] for k in codes if financial[k]["SJLTZ"] is not None]
            if growth:
                compare(median(growth)/100,sector["growth"],"earnings change")
        field = "PB_MRQ" if sector["name"] in ("银行","保险") else "PE_TTM"
        observations = []
        for day,rows in prices.items():
            valid = [rows[k][field] for k in codes if k in rows and (rows[k][field] or 0)>0]
            if day==end:
                compare(len(valid),sector["valid"],"positive values")
                if valid:
                    compare(median(valid),sector["multiple"],field)
            if len(valid)>=3 and len(valid)*2>=len(codes):
                observations.append((day,median(valid)))
        if observations and observations[-1][0]==end and len(observations)>=9:
            compare(sum(v<=observations[-1][1] for _,v in observations[:-1])/(len(observations)-1),
                    sector["percentile"],"historical rank")
        elif sector["percentile"] is not None:
            raise ValueError("Insufficient sample should not have a rank")
        if sector["ready"]!=bool(sector["products"] and not sector["wait"] and not context["wait"]):
            raise ValueError("Invalid entry status")
        verified.append({k:sector[k] for k in ("name","growth","multiple","percentile","ready","wait")})
    if context["wait"] and facts["investor.industry_scenario"]["weight"]:
        raise ValueError("Market veto ignored")
    return {"market":context,"verified":verified,"report_rows":len(financial),
            "valuation_observations":sum(map(len,prices.values()))}


def check(snapshot, supplement, evidence):
    facts = evidence["facts"]
    index = json_file(supplement / "inputs.json")
    seal = json_file(supplement / "sealed.json")
    if (seal["snapshot_sha256"] != digest(snapshot / "sealed.json")
            or facts["investor.market_entry"]["inputs_sha256"] != digest(supplement / "sealed.json")):
        raise ValueError("Mismatched frozen sources")
    for name, expected in seal["files"].items():
        if digest(supplement / name) != expected:
            raise ValueError(f"Source hash changed: {name}")

    series = defaultdict(dict)
    with (snapshot / "values.csv").open(encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            series[row["fund_id"]][row["date"]] = float(row["value"])
    listings = {row["code"]:row for row in index["etfs"]}
    for row in facts["investor.sector_etfs"]:
        code = row["code"]
        original = listings[code]
        quote = original["quotes"][-1]
        compare(quote["close"]/quote["unit_nav"]-1, row["premium"], code+" premium")
        prices = [v for _,v in original["nav_total_return"][-252:]]
        compare(sum(v <= prices[-1] for v in prices)/252, row["trend"]["percentile"], code+" percentile")
        compare(prices[-1]/mean(prices[-60:])-1, row["trend"]["ma60_gap"], code+" MA60")
        series[code] = dict(original["nav_total_return"])

    dates = json_file(snapshot / "manifest.json")["expected_dates"]
    elapsed = (date.fromisoformat(dates[-1])-date.fromisoformat(dates[0])).days
    series["UNINVESTED_CASH"] = dict.fromkeys(dates,1.0)
    p = evidence["presentation"]
    paths = {mode:({r["fund_id"]:r["weight"] for r in rows}, p["paths"][mode]["metrics"])
             for mode,rows in p["allocations"].items()}
    sector = facts["investor.industry_scenario"]
    if sector and sector["weight"]:
        paths["sector"] = (sector["weights"], sector["metrics"])
        joint = sector.get("with_restricted_cash")
        if joint:
            paths["sector_with_restricted_cash"] = (joint["weights"], joint["metrics"])
    results = {}
    for name,(weights, published) in paths.items():
        compare(sum(weights.values()), 1, name+" weights")
        values = [sum(w*series[c][day]/series[c][dates[0]] for c,w in weights.items()) for day in dates]
        peak, drawdown = values[0], 0.0
        for value in values:
            peak = max(peak,value)
            drawdown = max(drawdown,1-value/peak)
        growth = values[-1]/values[0]
        observed = {"cumulative_return":growth-1, "annualized_return":growth**(365/elapsed)-1,
                    "max_drawdown":drawdown}
        for field,value in observed.items():
            compare(value,published[field],name+" "+field)
        results[name] = observed
    discovery = {}
    if "market.timing" in facts:
        discovery["timing_check"] = check_timing(snapshot,supplement,facts)
    if "discovery" in index:
        discovery["discovery_check"] = check_discovery(snapshot,supplement,evidence)
    return {**discovery,"observations":len(dates),"calendar_days":elapsed,"start":dates[0],"end":dates[-1],
            "verified_etfs":sorted(listings),"verified_source_files":len(seal["files"]),
            "period_results":results,"evidence_sha256":evidence["evidence_sha256"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("snapshot", "supplement", "evidence"):
        parser.add_argument("--"+field, type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = json.dumps(check(args.snapshot, args.supplement, json_file(args.evidence)), indent=2)
    if args.output:
        args.output.parent.mkdir(exist_ok=True,parents=True)
        args.output.write_bytes((result+"\n").encode())
    print(result)
