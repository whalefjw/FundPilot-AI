"""Export the full signal calendar's sector rows and distinguish leads from checked profiles."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.discovery import search_catalogue
from fundpilot.research import verify_evidence
from fundpilot.sources import dump_json
from fundpilot.validation import load_json


def sector_map(evidence):
    verify_evidence(evidence)
    view = evidence["presentation"]
    rotation = view["rotation"]
    leads = search_catalogue(rotation, view["catalogue"], watch_only=False)
    verified = {group["signal"]["sector_id"]:group for group in view["discovery"]}
    rows = []
    for signal in rotation["sectors"]:
        group = verified.get(signal["sector_id"])
        row = {**signal, "catalogue_matches":[code for code, lead in leads.items()
                                              if signal["name"] in lead["sectors"]]}
        if group:
            row.update(verified_products=group["products"], unverified_codes=group["missing"])
        rows.append(row)
    return {"signal_date":rotation["as_of_date"],"prior_date":rotation["prior_rank_date"],
            "evidence_sha256":evidence["evidence_sha256"], "method":rotation["method"],
            "scope":"catalogue_matches are unverified leads. Only watchlist sectors receive product research.",
            "sectors":rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = sector_map(load_json(args.evidence))
    dump_json(args.output, result)
    print(len(result["sectors"]), "sectors /", sum(s["watchlist_eligible"] for s in result["sectors"]), "on watch")
