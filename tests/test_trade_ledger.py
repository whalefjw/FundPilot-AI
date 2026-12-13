"""Exercise confirmation, partial fills and corrections through the real store."""

import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fundpilot.ledger_cli import initialize, load_plan, update
from fundpilot.ledger_page import render
from fundpilot.trade_ledger import SHARE_SCALE
from fundpilot.validation import ValidationError


class TradeLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "ledger.sqlite3"
        self.opening = {
            "date": "2026-12-14",
            "cash": 80000,
            "positions": {"110020": {"shares": None, "cost": None}},
        }
        initialize(self.path, self.opening, True)
        self.plan = load_plan(ROOT / "examples/outputs/step14/plan.json")

    def event(self, uid, kind="buy", **values):
        return {
            "id": uid,
            "kind": kind,
            "date": "2026-12-14",
            "code": "006409",
            "reason": "<示例>",
            **values,
        }

    def apply(self, *events, save=True, plan=None):
        return update(self.path, {"events": list(events)}, plan, save)

    def test_partial_buy_confirmation_and_retry(self):
        parts = [
            self.event("buy-a", cash=3000, shares=2500, fee=1.5, stage="first"),
            self.event("buy-b", cash=5000, shares=4000, fee=2.5, stage="first"),
        ]
        self.assertEqual(self.apply(*parts, save=False, plan=self.plan)["cash"], 7200000)
        self.assertEqual(update(self.path)["cash"], 8000000)
        state = self.apply(*parts, plan=self.plan)
        self.assertEqual(state["cash"], 7200000)
        self.assertIn("累计首笔等于", state["timeline"][-1]["difference"])
        self.assertEqual(state["positions"]["006409"]["shares"], 6500 * SHARE_SCALE)
        self.assertFalse(self.apply(*parts, plan=self.plan)["new_ids"])
        with self.assertRaises(ValidationError):
            self.apply(self.event("buy-b", cash=6000))
        page = render(self.path.parent, state, "course").read_text(encoding="utf8")
        self.assertIn("&lt;示例&gt;", page)
        self.assertNotIn("<示例>", page)

    def test_pending_sell_and_fifo(self):
        self.apply(
            self.event("buy-a", cash="600.00", shares=300, fee=1),
            self.event("buy-b", cash=800, shares=200, fee=0),
        )
        sold = self.event("sell-a", "sell", cash=950, shares=350, fee=3)
        result = self.apply(sold)
        self.assertEqual(result["cash"], 7860000)
        self.assertEqual(result["pending"], 95000)
        self.assertEqual(result["timeline"][-1]["realized"], 15000)
        self.assertEqual(result["positions"]["006409"]["cost"], 60000)
        with self.assertRaises(ValidationError):
            self.apply(self.event("receive", "settle", target="sell-a", cash=949))
        result = self.apply(self.event("receive", "settle", target="sell-a", cash=950))
        self.assertEqual(result["cash"], 7955000)
        self.assertEqual(result["pending"], 0)
        with self.assertRaises(ValidationError):
            self.apply(self.event("repeat", "settle", target="sell-a", cash=950))

    def test_correction_replays_and_keeps_original(self):
        self.apply(self.event("b", cash=100, shares=100, stage="first"), plan=self.plan)
        corrected = self.event("ignored", cash=101, shares=99)
        corrected.pop("id")
        state = self.apply(
            {
                "id": "c",
                "kind": "correct",
                "target": "b",
                "reason": "回单金额更新",
                "replacement": corrected,
            }
        )
        timeline = state["timeline"]
        self.assertEqual(timeline[0]["record_id"], "b")
        self.assertEqual(timeline[0]["plan"]["id"], self.plan["plan_id"])
        self.assertEqual(timeline[0]["stage"], "first")
        self.assertEqual(state["audit"][0]["event"]["cash"], 10000)
        self.assertEqual(state["cash"], 7989900)
        state = self.apply({"id": "v", "kind": "void", "target": "b", "reason": "重复登记"})
        self.assertEqual(state["cash"], 8000000)
        self.assertEqual(len(state["audit"]), 3)

    def test_unknown_opening_and_later_reconciliation(self):
        sold = self.event("sell-a", "sell", code="110020", cash=450, shares=200, settled=True)
        state = self.apply(sold)
        self.assertIsNone(state["positions"]["110020"]["shares"])
        self.assertIsNone(state["timeline"][0]["realized"])
        state = self.apply(
            {
                "kind": "opening",
                "id": "opening-corrected",
                "reason": "补齐期初对账单",
                "replacement": {
                    **self.opening,
                    "positions": {"110020": {"shares": 500, "cost": 750}},
                },
            }
        )
        self.assertEqual(state["positions"]["110020"]["shares"], 300 * SHARE_SCALE)
        self.assertEqual(state["timeline"][0]["realized"], 15000)

    def test_invalid_batch_preserves_old_ledger(self):
        with self.assertRaises(ValidationError):
            self.apply(
                self.event("buy-a", cash=800, shares=800),
                self.event("sell-a", "sell", cash=500, shares=900),
            )
        self.assertFalse(update(self.path)["audit"])
        with self.assertRaises(ValidationError):
            self.apply(self.event("withdraw", "withdrawal", cash=80001))
        self.assertEqual(update(self.path)["cash"], 8000000)

    def test_real_and_demo_plans_are_separated(self):
        other = self.path.parent / "other.sqlite3"
        initialize(other, {"date": "2026-01-01", "cash": 80000}, False)
        with self.assertRaises(ValidationError):
            update(other, {"events": [self.event("buy-a", cash=500)]}, self.plan, True)
