"""Hand-calculated diagnostic tests; these are not production market inputs."""

import json
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.data import FundSeries
from fundpilot.diagnostics import correlation_matrix, disclosed_positions, holding_overlap, trading_disclosure
from fundpilot.validation import ValidationError
from fundpilot.real_research import candidate_for, normalize_request
from fundpilot.data import load_dataset
from fundpilot.real_data import latest_snapshot


class DiagnosticTests(unittest.TestCase):
    def test_correlation_identity_opposition_and_undefined(self):
        dates = tuple(date(2026, 1, 1) + timedelta(days=i) for i in range(4))
        result = correlation_matrix({
            "a": FundSeries("a", dates, (100, 110, 99, 108.9)),
            "b": FundSeries("b", dates, (100, 90, 99, 89.1)),
            "c": FundSeries("c", dates, (100, 100, 100, 100))})
        self.assertAlmostEqual(result["matrix"]["a"]["a"], 1)
        self.assertAlmostEqual(result["matrix"]["a"]["b"], -1)
        self.assertIsNone(result["matrix"]["c"]["c"])

    def test_correlation_rejects_calendar_mismatch(self):
        days = (date(2026, 1, 1), date(2026, 1, 2), date(2026, 1, 3))
        with self.assertRaises(ValidationError):
            correlation_matrix({"a": FundSeries("a", days, (1, 2, 3)),
                                "b": FundSeries("b", tuple(d + timedelta(days=1) for d in days), (1, 2, 3))})

    def test_partial_overlap_and_missing_are_distinct(self):
        def profile(code, weight, period="2026年3季度债券投资明细"):
            return {"reported_holdings": [{"债券代码": code, "占净值比例": weight, "季度": period}]}
        result = holding_overlap({"a": profile("250205", 20), "b": profile("250205.IB", 10),
                                  "c": {"reported_holdings": []}}, {"a": .4, "b": .3, "c": .3})
        self.assertAlmostEqual(result["pairs"][0]["disclosed_direct_overlap_nav"], .1)
        self.assertIsNone(result["pairs"][1]["disclosed_direct_overlap_nav"])
        self.assertAlmostEqual(result["portfolio_disclosed_repeated_exposure_nav"], .03)

    def test_mixed_reporting_periods_are_not_combined(self):
        profiles = {key: {"reported_holdings": [{"股票代码": "600519", "占净值比例": 5, "季度": period}]}
                    for key, period in (("a", "2026Q1"), ("b", "2026Q3"))}
        result = holding_overlap(profiles, {"a": .5, "b": .5})
        self.assertIsNone(result["pairs"][0]["disclosed_direct_overlap_nav"])
        self.assertEqual(result["portfolio_disclosed_repeated_exposure_nav"], 0)

    def test_duplicate_security_blocks_quantification(self):
        row = {"股票代码": "600519", "占净值比例": 5, "季度": "2026Q3"}
        with self.assertRaises(ValidationError):
            disclosed_positions({"reported_holdings": [row, row]})

    def test_actual_qdii_disclosure_does_not_assume_buyability(self):
        result = trading_disclosure(ROOT / "data/real/2026-12-10", "050025")
        self.assertEqual(result["subscription_status"], "suspended")
        self.assertEqual(result["published_daily_cap_cny"], 100)

    def test_actual_bond_dividend_is_per_unit_not_per_ten(self):
        source = json.loads((ROOT / "data/real/2026-12-10/funds/003358.json").read_text(encoding="utf-8"))
        event = next(row for row in source["return_method"]["corporate_actions"] if row["date"] == "2026-12-07")
        self.assertAlmostEqual(event["cash_per_unit"], .0085)

    def test_conservative_real_pool_meets_cap_without_long_duration(self):
        snapshot = latest_snapshot(ROOT)
        profiles = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (snapshot / "funds").glob("*.json")}
        intake = json.loads((ROOT / "examples/requests/verification_request.json").read_text(encoding="utf-8"))
        intake.update(risk_preference="conservative", investment_horizon_years=2)
        candidate = candidate_for(load_dataset(snapshot / "manifest.json"), profiles, normalize_request(intake))
        self.assertNotIn("003358", candidate["weights"])
        self.assertLessEqual(max(candidate["weights"].values()), .30)
        self.assertAlmostEqual(sum(candidate["weights"].values()), 1)

    def test_incomplete_customer_input_has_no_tutorial_defaults(self):
        with self.assertRaisesRegex(ValidationError, "Missing client input"):
            normalize_request({"investment_horizon_years": 5})

    def test_unsupported_customer_constraints_are_not_silently_dropped(self):
        intake = json.loads((ROOT / "examples/requests/verification_request.json").read_text(encoding="utf-8"))
        intake["unsupported_constraints"] = ["only buy a specified sector"]
        with self.assertRaisesRegex(ValidationError, "Unsupported client constraints"):
            normalize_request(intake)

    def test_overseas_core_does_not_silently_switch_to_nasdaq(self):
        snapshot=ROOT/'data/real/2026-12-10-v2'
        profiles={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (snapshot/'funds').glob('*.json')}
        # A deliberate unit counterexample: even a zero-fee Nasdaq fund cannot
        # replace the broad-US benchmark just because its test fee is cheaper.
        for key in ['管理费率','托管费率','销售服务费率']:
            profiles['270042']['profile'][key]='0.00%'
        intake=json.loads((ROOT/'examples/requests/verification_request.json').read_text(encoding='utf-8'))
        candidate=candidate_for(load_dataset(snapshot/'manifest.json'),profiles,normalize_request(intake))
        self.assertIn('050025',candidate['weights'])
        self.assertNotIn('270042',candidate['weights'])


if __name__ == "__main__":
    unittest.main()
