import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.real_data import collect

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    today = datetime.now(timezone(timedelta(hours=8))).date()
    parser.add_argument("--output", type=Path, default=ROOT / "data/real" / today.isoformat())
    parser.add_argument("--start", default="2023-01-01")
    parser.add_argument("--end", default=(today-timedelta(days=1)).isoformat())
    parser.add_argument("--funds-only", action="store_true")
    parser.add_argument("--sectors-only", action="store_true")
    args = parser.parse_args()
    collect(args.output, args.start, args.end, funds_only=args.funds_only, sectors_only=args.sectors_only)
