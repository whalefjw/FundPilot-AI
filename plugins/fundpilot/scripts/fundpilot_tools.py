"""Installed plugin entrypoint; project data remains in the selected workspace."""

import sys
from pathlib import Path

PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN / "runtime"))
from fundpilot.research import main

if __name__ == "__main__":
    if sys.argv[1:2] == ["strategy"]:
        from fundpilot.evolution_cli import main as evolution
        raise SystemExit(evolution(sys.argv[2:], plugin=PLUGIN))
    if sys.argv[1:2] == ["review-period"]:
        from fundpilot.review_cli import main as review_period
        raise SystemExit(review_period(sys.argv[2:]))
    if sys.argv[1:2] == ["ledger"]:
        from fundpilot.ledger_cli import main as ledger
        raise SystemExit(ledger(sys.argv[2:]))
    if sys.argv[1:2] == ["backtest"]:
        from fundpilot.backtest_report import main as backtest
        raise SystemExit(backtest())
    if len(sys.argv) > 1 and sys.argv[1] in {"report", "profile", "start", "resume", "status", "pause", "cancel", "accept"}:
        from fundpilot.controller import main as workflow
        raise SystemExit(workflow(plugin_root=PLUGIN))
    raise SystemExit(main(plugin_root=PLUGIN))
