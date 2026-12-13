"""Numerical regressions for the investment review."""

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fundpilot.ledger_cli import initialize, update, connect, latest, query, load_plan
from fundpilot.review_page import page
from fundpilot.review_period import Marks, review_period, returns
from fundpilot.validation import load_json

SNAPSHOT = ROOT / "data/real/2026-12-13-market"
FIXTURE = ROOT / "examples/review"


class ReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "ledger.sqlite3"
            initialize(path, load_json(FIXTURE / "opening.json"), True)
            cls.plan = load_plan(FIXTURE / "plan.json")
            update(path, load_json(FIXTURE / "orders.json"), cls.plan, True)
            update(path, load_json(FIXTURE / "followup.json"), save=True)
            with connect(path) as conn:
                cls.baseline, journal = query(conn)
            conn.close()
            cls.records = list(latest(journal).values())
        cls.marks = Marks(SNAPSHOT)

    def run_review(self, end="2026-12-10", plan=None, start="2026-11-02", marks=None):
        return review_period(self.baseline, self.records, start, end, marks or self.marks, plan)

    def test_real_marks_flows_and_attribution(self):
        result = self.run_review(plan=self.plan)
        a = result["actual"]
        self.assertEqual(a["start"]["equity"], 9194027)
        self.assertEqual(a["end"]["cash"], 7601000)
        self.assertEqual(result["deposits"], 500000)
        self.assertEqual(result["trade_fees"], 753)
        self.assertEqual(a["pnl"], a["end"]["equity"] - 9194027 - 500000)
        self.assertEqual(sum(r["pnl"] for r in result["contribution"]), a["pnl"])
        self.assertAlmostEqual(a["rate"], a["pnl"] / (9194027 + 500000 * 20 / 38))
        self.assertAlmostEqual(result["benchmark"]["rate"], 4016.948 / 4016.918 - 1)
        (line,) = result["plan"]["execution"]
        self.assertEqual((line["actual"], line["first"]), (750000, 800000))
        self.assertAlmostEqual(
            result["plan"]["rate"], result["plan"]["pnl"] / (9194027 + 500000 * 20 / 38)
        )
        self.assertNotEqual(result["plan"]["rate"], a["rate"])

    def test_pending_is_asset_and_missing_quote_not_imputed(self):
        sold = self.run_review(end="2026-11-12")
        self.assertEqual(sold["actual"]["end"]["pending"], 201000)
        self.assertIsNotNone(sold["actual"]["pnl"])
        received = self.run_review(start="2026-11-12", end="2026-11-16")
        self.assertEqual(received["actual"]["end"]["pending"], 0)
        self.assertTrue(all(r["trade_cash"] == 0 for r in received["contribution"]))
        missing = self.run_review(end="2026-12-13", plan=self.plan)
        self.assertIsNone(missing["actual"]["rate"])
        self.assertIsNone(missing["benchmark"]["rate"])
        self.assertIn("2026-12-13", " ".join(missing["actual"]["gaps"]))

    def test_manual_statements_for_unknown_product(self):
        marks = Marks(
            None,
            {
                "2026-11-02": {"110020": {"value": "10.00"}, "006409": {"value": "2.00"}},
                "2026-12-10": {
                    "110020": {"value": "11.00"},
                    "006409": {"value": "3.00"},
                    "002610": {"value": "4.00"},
                },
            },
        )
        r = self.run_review(marks=marks, plan=self.plan)
        self.assertEqual(r["actual"]["start"]["equity"], 8001200)
        self.assertIsNotNone(r["actual"]["rate"])
        self.assertIsNone(r["plan"].get("rate"))
        self.assertIn("用户确认的同日市值", page(r))

    def test_end_of_period_contribution_does_not_change_returns(self):
        start = dict(day="2026-11-01", equity=10000, gaps=[])
        end = dict(day="2026-11-11", equity=14500, gaps=[])
        got = returns(start, end, [("2026-11-11", 4000)])
        self.assertEqual(got["pnl"], 500)
        self.assertAlmostEqual(got["rate"], 0.05)
