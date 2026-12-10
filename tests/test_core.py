"""Hand-calculated finance cases, bad-input gates, and an offline CLI round trip."""

import copy
import csv
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fundpilot.cli import analyze, sha256
from fundpilot.data import FundSeries, load_dataset
from fundpilot.metrics import summarize
from fundpilot.portfolio import allocate_cents, buy_and_hold, validate_candidate, validate_request, validate_weights
from fundpilot.validation import ValidationError, load_json


def series(values, fund_id="TEST"):
    dates = tuple(date(2024, 1, 2) + timedelta(days=i) for i in range(len(values)))
    return FundSeries(fund_id, dates, tuple(values))


class MetricsTests(unittest.TestCase):
    def test_hand_calculated_gain_loss_and_volatility(self):
        # +10%, then -10%: cumulative -1%, not zero. Sample stdev = sqrt(.02).
        result = summarize(series([100, 110, 99]))
        self.assertAlmostEqual(result["cumulative_return"], -0.01)
        self.assertAlmostEqual(result["max_drawdown"], 0.10)
        self.assertAlmostEqual(result["annualized_volatility"], math.sqrt(0.02 * 252))

    def test_drawdown_uses_running_peak_and_first_observation(self):
        result = summarize(series([100, 80, 120, 90, 130]))
        self.assertAlmostEqual(result["max_drawdown"], 0.25)
        self.assertAlmostEqual(result["cumulative_return"], 0.30)

    def test_constant_series(self):
        result = summarize(series([100, 100, 100]))
        self.assertEqual(result["max_drawdown"], 0)
        self.assertEqual(result["annualized_volatility"], 0)
        self.assertEqual(result["cumulative_return"], 0)

    def test_annualization_is_explicit(self):
        daily = summarize(series([100, 110, 99]), 252)
        weekly = summarize(series([100, 110, 99]), 52)
        self.assertAlmostEqual(daily["annualized_volatility"] / weekly["annualized_volatility"], math.sqrt(252 / 52))

    def test_bad_values_and_short_samples_fail(self):
        for values in ([1, 0, 2], [1, -1, 2], [1, float("nan"), 2],
                       [1, float("inf"), 2], [1, True, 2], [1, 2], [1, 2, "3"]):
            with self.subTest(values=values), self.assertRaises(ValidationError):
                summarize(series(values))

    def test_duplicate_unsorted_and_mismatched_dates_fail(self):
        original = series([100, 110, 99])
        for dates in ((original.dates[0],) * 3, original.dates[::-1], original.dates[:2]):
            with self.subTest(dates=dates), self.assertRaises(ValidationError):
                summarize(FundSeries("TEST", dates, original.values))

    def test_overflowing_return_fails_cleanly(self):
        with self.assertRaises(ValidationError):
            summarize(series([1e-300, 1e300, 1e300]))

    def test_dividend_reinvestment_requires_adjusted_input(self):
        # Ex-dividend NAV 100 -> 90 with cash distribution 10 is not a -10% total return.
        # The validated adjusted path remains 100, then earns 10% on reinvested capital.
        adjusted = summarize(series([100, 100, 110]))
        raw_nav = summarize(series([100, 90, 99]))
        self.assertAlmostEqual(adjusted["cumulative_return"], 0.10)
        self.assertAlmostEqual(raw_nav["cumulative_return"], -0.01)


class PortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = load_dataset(ROOT / "data/synthetic/manifest.json")

    def setUp(self):
        self.request = load_json(ROOT / "examples/client_request.json")
        self.candidate = load_json(ROOT / "examples/portfolio.json")

    def test_buy_and_hold_does_not_daily_rebalance(self):
        # A doubles then halves; B stays flat. Buy-and-hold ends at 1, while daily
        # 50/50 rebalancing would end at 1.5 * .75 = 1.125.
        data = {"A": series([100, 200, 100], "A"), "B": series([100, 100, 100], "B")}
        result = buy_and_hold(data, {"A": 0.5, "B": 0.5})
        self.assertEqual(result.values, (1, 1.5, 1))
        self.assertAlmostEqual(summarize(result)["max_drawdown"], 1 / 3)

    def test_weight_sum_negative_nonfinite_boolean_and_cap_fail(self):
        for weights in ({"A": 0.4, "B": 0.5}, {"A": -0.1, "B": 1.1},
                        {"A": float("nan")}, {"A": True}, {}):
            with self.subTest(weights=weights), self.assertRaises(ValidationError):
                validate_weights(weights)
        with self.assertRaises(ValidationError):
            validate_weights({"A": 0.6, "B": 0.4}, maximum=0.5)

    def test_rounding_conserves_odd_cent_budget(self):
        cents = allocate_cents(0.05, {"A": 1 / 3, "B": 1 / 3, "C": 1 / 3})
        self.assertEqual(cents, {"A": 2, "B": 2, "C": 1})
        self.assertEqual(sum(allocate_cents(100000.01, self.candidate["weights"]).values()), 10000001)

    def test_valid_initial_targets(self):
        classes = validate_candidate(self.request, self.candidate, self.dataset)
        self.assertAlmostEqual(classes["bond"], 0.4)
        self.assertAlmostEqual(classes["cash"], 0.05)

    def test_target_mismatch_and_unknown_fund_fail(self):
        self.candidate["weights"]["SYN_EQ_A"] += 0.01
        self.candidate["weights"]["SYN_BOND_A"] -= 0.01
        with self.assertRaises(ValidationError):
            validate_candidate(self.request, self.candidate, self.dataset)
        self.candidate["weights"]["UNKNOWN"] = self.candidate["weights"].pop("SYN_EQ_A")
        with self.assertRaises(ValidationError):
            validate_candidate(self.request, self.candidate, self.dataset)

    def test_reserve_hard_constraints_and_false_guarantee_fail(self):
        mutations = [
            lambda r: r.update(liquidity_reserve_ratio=0.06),
            lambda r: r.update(drawdown_threshold_is_future_guarantee=True),
            lambda r: r.update(human_acceptance_required=False),
            lambda r: r.update(capital=0),
            lambda r: r.update(capital=10.001),
            lambda r: r["constraints"].update(allow_leverage=True),
            lambda r: r["constraints"].update(allow_short_selling=True),
            lambda r: r["constraints"].update(unimplemented_constraint=True),
            lambda r: r.pop("investment_horizon_years"),
        ]
        for mutation in mutations:
            request = copy.deepcopy(self.request)
            mutation(request)
            with self.subTest(request=request), self.assertRaises(ValidationError):
                validate_request(request)

    def test_wrong_request_and_strategy_fail(self):
        for key, value in (("request_id", "different"), ("strategy", "daily_rebalanced")):
            candidate = copy.deepcopy(self.candidate)
            candidate[key] = value
            with self.subTest(key=key), self.assertRaises(ValidationError):
                validate_candidate(self.request, candidate, self.dataset)

    def test_calendar_mismatch_is_not_filled(self):
        a = series([1, 2, 3], "A")
        b = series([1, 2, 3, 4], "B")
        with self.assertRaises(ValidationError):
            buy_and_hold({"A": a, "B": b}, {"A": 0.5, "B": 0.5})


class DatasetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = load_json(ROOT / "data/synthetic/manifest.json")
        self.manifest["expected_dates"] = ["2024-01-02", "2024-01-03", "2024-01-04"]
        self.manifest["as_of_date"] = "2024-01-04"
        self.manifest["funds"] = self.manifest["funds"][:1]
        self.fund_id = self.manifest["funds"][0]["fund_id"]
        self.rows = [[self.fund_id, day, value] for day, value in zip(self.manifest["expected_dates"], [100, 110, 99])]

    def load(self):
        (self.root / "manifest.json").write_text(json.dumps(self.manifest), encoding="utf-8")
        with (self.root / "values.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(["fund_id", "date", "value"])
            writer.writerows(self.rows)
        return load_dataset(self.root / "manifest.json")

    def test_good_snapshot_and_declared_asof(self):
        dataset = self.load()
        self.assertEqual(dataset.series[self.fund_id].values, (100, 110, 99))

    def test_missing_duplicate_extra_date_and_unknown_fund_fail(self):
        good = copy.deepcopy(self.rows)
        bad_cases = [good[:2], good + [good[-1]],
                     good[:2] + [[self.fund_id, "2024-01-05", 100]],
                     [["UNKNOWN", *good[0][1:]], *good[1:]]]
        for rows in bad_cases:
            self.rows = rows
            with self.subTest(rows=rows), self.assertRaises(ValidationError):
                self.load()

    def test_blank_nonpositive_and_nonfinite_value_fail(self):
        for value in ("", "bad", 0, -1, "nan", "inf"):
            self.rows[1][2] = value
            with self.subTest(value=value), self.assertRaises(ValidationError):
                self.load()

    def test_unit_nav_cumulative_nav_and_unverified_real_data_rejected(self):
        for kind in ("unit_nav", "cumulative_nav"):
            self.manifest["series_kind"] = kind
            with self.subTest(kind=kind), self.assertRaises(ValidationError):
                self.load()
        self.manifest["series_kind"] = "total_return_index"
        self.manifest["data_kind"] = "real"
        with self.assertRaises(ValidationError):
            self.load()

    def test_asof_mismatch_and_duplicate_fund_fail(self):
        self.manifest["as_of_date"] = "2024-01-03"
        with self.assertRaises(ValidationError):
            self.load()
        self.manifest["as_of_date"] = "2024-01-04"
        self.manifest["funds"] *= 2
        with self.assertRaises(ValidationError):
            self.load()

    def test_json_duplicate_keys_and_nan_rejected(self):
        path = self.root / "bad.json"
        for content in ('{"weight": 0.5, "weight": 1}', '{"weight": NaN}', '{"weight": Infinity}'):
            path.write_text(content, encoding="utf-8")
            with self.subTest(content=content), self.assertRaises(ValidationError):
                load_json(path)

    def test_dataset_file_cannot_escape_snapshot(self):
        self.manifest["values_file"] = "../outside.csv"
        with self.assertRaises(ValidationError):
            self.load()


class IntegrationTests(unittest.TestCase):
    def test_reproducible_metrics_and_input_hashes(self):
        paths = (ROOT / "examples/client_request.json", ROOT / "examples/portfolio.json", ROOT / "data/synthetic/manifest.json")
        first, series_a = analyze(*paths)
        second, series_b = analyze(*paths)
        self.assertEqual(first, second)
        self.assertEqual(series_a, series_b)
        self.assertEqual(sum(first["initial_budget_cents"].values()), 10000000)
        self.assertEqual(first["input_sha256"]["request"], sha256(paths[0]))
        self.assertEqual(first["status"], "CALCULATIONS_ONLY_NOT_AGENT_REVIEWED")

    def test_historical_threshold_is_review_flag(self):
        with tempfile.TemporaryDirectory() as tmp:
            request = load_json(ROOT / "examples/client_request.json")
            request["historical_drawdown_review_threshold"] = 0
            path = Path(tmp) / "request.json"
            path.write_text(json.dumps(request), encoding="utf-8")
            result, _ = analyze(path, ROOT / "examples/portfolio.json", ROOT / "data/synthetic/manifest.json")
            self.assertTrue(result["historical_drawdown_threshold_exceeded"])
            self.assertNotEqual(result["status"], "ACCEPTED")

    def test_generator_matches_committed_fixture(self):
        spec = importlib.util.spec_from_file_location("synthetic_generator", ROOT / "scripts/generate_synthetic_data.py")
        generator = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(generator)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(generator.generate(tmp), (7, 253))
            generated = load_dataset(Path(tmp) / "manifest.json")
            committed = load_dataset(ROOT / "data/synthetic/manifest.json")
            self.assertEqual(generated.manifest, committed.manifest)
            self.assertEqual(generated.manifest_path.read_bytes(), committed.manifest_path.read_bytes())
            self.assertNotIn(b"\r\n", generated.manifest_path.read_bytes())
            self.assertNotIn(b"\r\n", generated.values_path.read_bytes())
            for fund_id in generated.series:
                for actual, expected in zip(generated.series[fund_id].values, committed.series[fund_id].values):
                    self.assertAlmostEqual(actual, expected, places=8)

    def test_cli_success_failure_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "good"
            cmd = [sys.executable, str(ROOT / "scripts/run_demo.py"), "--output", str(output)]
            completed = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            payload = (output / "metrics.json").read_bytes()
            self.assertNotIn(b"\r\n", payload)
            self.assertTrue((output / "report.md").exists())
            self.assertTrue((output / "portfolio_index.csv").exists())
            repeated = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True)
            self.assertEqual(repeated.returncode, 2)
            self.assertEqual(payload, (output / "metrics.json").read_bytes())
            bad = load_json(ROOT / "examples/portfolio.json")
            bad["weights"]["SYN_EQ_A"] = 0.99
            bad_path = Path(tmp) / "bad.json"
            bad_path.write_text(json.dumps(bad), encoding="utf-8")
            rejected_output = Path(tmp) / "rejected"
            failed = subprocess.run([sys.executable, str(ROOT / "scripts/run_demo.py"), "--candidate", str(bad_path), "--output", str(rejected_output)], capture_output=True, text=True)
            self.assertEqual(failed.returncode, 2)
            self.assertFalse(rejected_output.exists())


if __name__ == "__main__":
    unittest.main()
