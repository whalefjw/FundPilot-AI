import argparse
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.real_data import collect
from fundpilot.sources import SnapshotClient, dump_json
from fundpilot.validation import ValidationError


def collect_supplements(root):
    """Collect report-required sources before the core seals the snapshot."""
    import akshare as ak
    root = Path(root)
    if (root / "sealed.json").exists():
        raise ValidationError("Sealed snapshots are immutable; use a new directory")
    client = SnapshotClient(root / "raw")
    if not (root / "industry-summary.json").exists():
        rows = client.ak_call("industry-summary", ak.stock_board_industry_summary_ths)
        catalogue = client.ak_call("ths-catalogue", ak.stock_board_industry_name_ths)
        expected = {row["name"] for row in catalogue}
        if len(rows) < 30 or len({row["板块"] for row in rows}) != len(rows) or {row["板块"] for row in rows} != expected:
            raise ValidationError("Industry summary has incomplete or duplicate coverage")
        import json
        metadata = [json.loads(file.read_text(encoding="utf-8")) for file in (root / "raw").glob("industry-summary-*.json")]
        observed = max(item["fetched_at_utc"] for item in metadata if "fetched_at_utc" in item)
        dump_json(root / "industry-summary.json", {"observed_at_utc": observed, "classification": "Tonghuashun",
            "rows": rows, "timing": "live snapshot, not assumed to be prior-day close",
            "flow_semantics": "provider-defined net inflow, not fund investor subscriptions"})
    if not (root / "official/csi300-factsheet.pdf").exists():
        raw = client.get("official-csi300-factsheet", "https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/000300factsheet.pdf")
        if not raw.startswith(b"%PDF-") or len(raw) < 1000:
            raise ValidationError("Official valuation source did not return a PDF")
        destination = root / "official/csi300-factsheet.pdf"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(raw)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    today = datetime.now(timezone(timedelta(hours=8))).date()
    parser.add_argument("--output", type=Path, default=ROOT / "data/real" / today.isoformat())
    parser.add_argument("--start", default="2023-01-01")
    parser.add_argument("--end", default=(today-timedelta(days=1)).isoformat())
    parser.add_argument("--funds-only", action="store_true")
    parser.add_argument("--sectors-only", action="store_true")
    args = parser.parse_args()
    if not args.funds_only and not args.sectors_only:
        collect_supplements(args.output)
    collect(args.output, args.start, args.end, funds_only=args.funds_only, sectors_only=args.sectors_only)
