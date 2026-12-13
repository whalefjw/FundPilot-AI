"""Independent cash/position reconstruction and checks for the saved course replay."""

import sys
import json
import math
import unittest
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.backtest import INITIAL, CASES, TARGET, Portfolio, compile_signals, exit_rate
from fundpilot.backtest_report import load_panel, technology
from fundpilot.backtest_run import simulate


class HistoricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p, cls.market, cls.sha = load_panel(ROOT)
        cls.r = json.loads((ROOT / "examples/outputs/step13/results.json").read_bytes())

    def test_coverage(self):
        self.assertEqual(self.r["panel"], self.sha)
        self.assertEqual(self.r["labels"], CASES)
        self.assertEqual(self.r["target"], TARGET)
        self.assertEqual(
            (len(self.r["days"]), len(self.p["sectors"]), len(self.p["etfs"])), (954, 90, 24)
        )
        self.assertEqual(self.r["tech"], technology(self.market))
        self.assertGreater(self.r["asof"], self.r["days"][-1])
        self.assertEqual(len(self.r["windows"]), 36)
        self.assertEqual(len(self.r["long_windows"]), 24)
        self.assertEqual(min(self.r["coverage"]), 71)
        self.assertEqual(max(self.r["coverage"]), 90)
        self.assertTrue(all(x["signal"] < x["date"] for x in self.r["months"]))

    def test_rebuild_all_daily_wealth(self):
        p = self.p
        days = self.r["days"]
        for key, run in self.r["runs"].items():
            events = {}
            for e in run["events"]:
                events.setdefault(e["date"], []).append(e)
                self.assertLess(e["signal"], e["date"])
                self.assertGreaterEqual(e["fee"], 0)
                if e["code"] == "050025":
                    self.assertGreaterEqual(
                        p["days"].index(e["date"]) - p["days"].index(e["signal"]), 3
                    )
            cash = peak = INITIAL
            worst = 0
            positions = {}
            for i, d in enumerate(days, p["start"]):
                for k in positions.keys() & p["etfs"].keys():
                    act = p["etfs"][k]["actions"].get(d, {})
                    cash += positions[k] * act.get("dividend", 0)
                    positions[k] *= act.get("split", 1)

                def price(k):
                    if k in p["etfs"]:
                        return p["etfs"][k]["close"][i]
                    return p["funds"][k]["path"][i]

                for e in events.get(d, []):
                    k = e["code"]
                    g = e["gross"]
                    fee = e["fee"]
                    if k in p["funds"]:
                        state = p["funds"][k]["status"][i]
                        self.assertEqual(state[1], "开放赎回")
                        if e["side"] == "申购":
                            self.assertEqual(state[0], "开放申购")
                    if e["side"] == "申购":
                        cash -= g
                        delta = g - fee
                    elif e["side"] == "买入":
                        cash -= g + fee
                        delta = g
                    else:
                        cash += g - fee
                        delta = -g
                    positions[k] = positions.get(k, 0) + delta / price(k)
                    self.assertGreaterEqual(positions[k], -0.001)
                    self.assertGreaterEqual(cash, -0.01)
                value = cash + sum(q * price(k) for k, q in positions.items())
                peak = max(value, peak)
                worst = max(worst, 1 - value / peak)
                self.assertAlmostEqual(value, run["nav"][i - p["start"]], delta=0.01, msg=key)
            self.assertAlmostEqual(worst, run["stats"]["dd"], delta=1e-7)
            self.assertAlmostEqual(
                math.prod(1 + x for x in run["regimes"].values()), value / INITIAL, delta=1e-7
            )
            span = (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days
            self.assertAlmostEqual(
                (value / INITIAL) ** (365 / span) - 1, run["stats"]["annual"], delta=1e-7
            )

    def test_no_future_close_in_signal(self):
        p = self.p
        i = p["days"].index("2023-02-01")
        short = {**p, "days": p["days"][: i + 1], "start": i}
        current = compile_signals(short)
        self.assertEqual(current[i]["pick"]["code"], "159869")
        short["csi"] = p["csi"][:i] + [0]
        short["sectors"] = {k: v[:i] + [None] for k, v in p["sectors"].items()}
        short["funds"] = {k: dict(v, path=v["path"][:i] + [None]) for k, v in p["funds"].items()}
        self.assertEqual(compile_signals(short), current)

    def test_fifo_pending_and_closed_orders(self):
        p = self.p
        i = p["start"]
        b = Portfolio(p, i, False, 1)
        self.assertTrue(b.buy("110020", i, i - 1, 3000, "首笔"))
        self.assertTrue(b.buy("110020", i + 10, i + 9, 2000, "加仓"))
        self.assertTrue(b.sell("110020", i + 11, i + 10, 0.25, "减仓"))
        self.assertEqual(b.cash, 95000)
        self.assertEqual(b.pending[0][0], i + 14)
        self.assertAlmostEqual(b.events[-1]["fee"], b.events[-1]["gross"] * 0.005, places=3)
        self.assertEqual(exit_rate("110020", 6), 0.015)
        self.assertFalse(b.buy("050025", len(p["days"]) - 1, len(p["days"]) - 4, 1000, "试算"))
        self.assertEqual(b.cash, 95000)

    def test_replay_real_prefix(self):
        p = self.p
        short = {**p, "days": p["days"][: p["start"] + 40]}
        signals = compile_signals(short)
        for key in ("full", "hold", "dca", "noheat", "split"):
            current = simulate(short, signals, key)
            self.assertEqual(current["nav"], self.r["runs"][key]["nav"][:40])
            self.assertEqual(simulate(short, signals, key, cost=0)["stats"]["fee"], 0)
