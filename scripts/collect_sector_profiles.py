"""First stage of the sector collector. Cache matching public profiles for resumable verification."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.discovery import search_catalogue, vehicle
from fundpilot.real_data import profile
from fundpilot.rotation import sector_rotation
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.validation import ValidationError, load_json


def collect_profiles(snapshot, output):
    if (output/"sealed.json").exists():
        raise ValidationError("Use a new folder for updated inputs")
    rotation = sector_rotation(snapshot/"market.json")
    catalogue = load_json(snapshot/"fund-catalogue.json")["rows"]
    leads = search_catalogue(rotation, catalogue)
    client = SnapshotClient(output/"raw", minimum_interval=1.0)
    print(len(rotation["sectors"]), "sectors", len(catalogue), "entries", len(leads), "leads", flush=True)
    order = sorted(leads, key=lambda c: ("保险" not in leads[c]["sectors"], "ETF" not in leads[c]["name"], c))
    for code in order:
        row = leads[code]
        row["source"] = f"https://fundf10.eastmoney.com/jbgk_{code}.html"
        try:
            fields = profile(client,code)
            if code != fields["基金代码"][:6]:
                raise ValidationError("Share class identity mismatch")
            row.update(profile=fields, vehicle=vehicle(fields), mandate=fields.get("跟踪标的"))
        except Exception as exc:
            row["error"] = type(exc).__name__ + ": " + str(exc)[:120]
        print(code, row.get("mandate"), row.get("error",""), flush=True)
    dump_json(output/"profiles.json", leads)
    return leads


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    collect_profiles(args.snapshot.resolve(), args.output.resolve())
