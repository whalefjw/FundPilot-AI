"""Use the effective ledger and market seals to produce a dated review."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import sys

from .ledger_cli import connect, database_path, latest, ledger_state, load_plan, query
from .real_data import latest_snapshot
from .research import canonical_hash
from .review_page import page
from .review_period import Marks, review_period
from .sources import dump_json
from .trade_ledger import transaction_day
from .validation import ValidationError, load_json


def main(argv=None):
    parser = argparse.ArgumentParser(description="FundPilot 投资复盘")
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--account", default="personal")
    parser.add_argument("--start", required=True, help="期初估值日期")
    parser.add_argument("--end", required=True, help="期末估值日期")
    parser.add_argument("--plan", type=Path, help="原始计划文件")
    parser.add_argument("--snapshot", type=Path, help="公开行情快照目录")
    parser.add_argument("--marks", type=Path, help="同日对账单估值")
    args = parser.parse_args(argv)
    try:
        root = args.project_root.resolve()
        path = database_path(root, args.account)
        if not path.is_file():
            raise ValidationError("找不到该账户的交易账本")
        with closing(connect(path)) as conn, conn:
            conn.execute("BEGIN")
            baseline, journal = query(conn)
        state = ledger_state(baseline, journal)
        baseline = state["baseline"]
        start = transaction_day(args.start, baseline["demo"])
        end = transaction_day(args.end, baseline["demo"])
        snapshot = args.snapshot
        if snapshot is None and (root / "data/real/latest.json").is_file():
            snapshot = latest_snapshot(root)
        marks = Marks(snapshot, load_json(args.marks) if args.marks else None)
        result = review_period(
            baseline, list(latest(journal).values()), start, end, marks, load_plan(args.plan)
        )
        result["ledger_fingerprint"] = canonical_hash(dict(baseline=baseline, journal=journal))
        tag = f"{start}_{end}_{canonical_hash(result)[:12]}"
        folder = path.parent / "reviews" / tag
        if not folder.resolve().is_relative_to(path.parent):
            raise ValidationError("复盘目录须位于私人账本内")
        folder.mkdir(parents=True, exist_ok=True)
        data, report = folder / "review.json", folder / "report.html"
        dump_json(data, result)
        report.write_bytes(page(result).encode("utf-8"))
        print(f"HTML {report}\nJSON {data}")
        return 0
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as exc:
        print(f"复盘失败。{exc}", file=sys.stderr)
        return 2
