import sys
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.data import FundSeries
from fundpilot.investor_decision import (
    compact_valuation, industry_scenario, load_inputs, manager_record,
    portfolio_risk, price_position, sector_screen, tracking_reading,
)
from fundpilot.metrics import summarize
from fundpilot.real_data import fund_index
from fundpilot.sources import SnapshotClient
from fundpilot.validation import ValidationError


class InvestorDecisionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snapshot = ROOT / "data/real/2026-12-10-expanded"
        cls.inputs, cls.seal = load_inputs(snapshot, "2026-12-12")
        cls.raw = {row["code"]: row for row in cls.inputs["etfs"]}
        cls.series = {}
        for code in ("512700", "512800", "515290"):
            dates, values = zip(*cls.raw[code]["nav_total_return"])
            cls.series[code] = FundSeries(code, tuple(map(date.fromisoformat, dates)), values)

    def test_annualized_return_uses_elapsed_calendar_days(self):
        series = FundSeries("test", (date(2021,1,1), date(2021,1,5), date(2023,1,1)),
                            (100, 96, 121))
        metrics = summarize(series)
        self.assertAlmostEqual(metrics["annualized_return"], .10)
        self.assertAlmostEqual(metrics["cumulative_return"], .21)

    def test_market_and_product_positions_are_independent(self):
        market = price_position(self.inputs["shanghai"])
        bank = price_position(self.raw["512800"]["nav_total_return"])
        wine = price_position(self.raw["512690"]["nav_total_return"])
        self.assertLess(market["percentile"], .07)
        self.assertGreater(bank["percentile"], .93)
        self.assertFalse(bank["chase"])
        self.assertTrue(wine["chase"])
        self.assertIsNone(price_position(self.inputs["shanghai"][-251:]))
        with self.assertRaises(ValidationError):
            price_position(self.inputs["shanghai"][-252:-1] + [self.inputs["shanghai"][-2]])

    def test_first_day_of_published_bank_split(self):
        raw = ROOT / "data/decision-inputs/2026-12-10-expanded/2026-12-12/raw"
        client = SnapshotClient(raw)
        with patch.object(client.session, "get", side_effect=AssertionError("expected frozen source")):
            path, method = fund_index(client, "512800", "2023-01-03", "2026-12-09")
        split = next(a for a in method["corporate_actions"] if a["date"] == "2025-07-04")
        self.assertEqual(split["new_units_per_old_unit"], 2)
        frozen = dict(self.raw["512800"]["nav_total_return"])
        prices = dict(path)
        split_day_growth = prices["2025-07-04"]/prices["2025-07-03"]
        self.assertAlmostEqual(split_day_growth, frozen["2025-07-04"]/frozen["2025-07-03"])
        self.assertGreater(split_day_growth, .9)

    def test_valuation_and_manager_history_do_not_extrapolate(self):
        code = "515290"
        row = self.raw[code]
        valuation = compact_valuation(self.inputs["valuations"][row["index"]])
        self.assertLess(valuation["pe_samples"], 252)
        self.assertIsNone(valuation["pe_percentile"])
        manager = manager_record(row["manager_history"], self.series[code], list(self.series.values()))
        self.assertGreaterEqual(manager["overlap_metrics"]["start_date"], manager["since"])
        self.assertLess(manager["overlap_metrics"]["observations"], 63)
        tracking = tracking_reading(self.series[code], self.inputs["index_prices"][row["index"]])
        self.assertEqual(tracking["observations"], 126)
        self.assertIsNone(tracking_reading(self.series[code], []))

    def scenario(self, blocked=(), **overrides):
        request = {"capital": 100000, "exchange_etf_access": True, "sector_budget_ratio": .05,
                   "sector_loss_budget_ratio": .01, "constraints": {"max_single_fund_weight": 1}}
        bank = self.series["512800"]
        row = {"code":"512800", "reasons":[], "rank":1, "fee":.006, "amount20":10000000,
               "premium":0, "tracking":{"active_volatility":.015}, "metrics":summarize(bank),
               "trend":price_position(self.raw["512800"]["nav_total_return"])}
        return industry_scenario({**request, **overrides}, {"512700":{"asset_class":"domestic_equity"}},
                                 {"512700":1}, [row], self.series, {"threshold_breached":False,"threshold":1}, blocked)

    def test_high_position_halves_cap_and_risk_budget_can_further_reduce_it(self):
        ordinary = self.scenario()
        self.assertEqual(ordinary["amount"], 2500)
        capped = self.scenario(sector_loss_budget_ratio=.0005)
        self.assertLess(capped["weight"], ordinary["weight"])
        self.assertAlmostEqual(capped["sector_drawdown_impact"], .0005)
        self.assertAlmostEqual(sum(capped["weights"].values()), 1)

    def test_permissions_and_zero_loss_authorization(self):
        for settings in ({"exchange_etf_access": False}, {"exchange_etf_access": None},
                         {"sector_loss_budget_ratio": 0}, {"sector_budget_ratio": 0}):
            with self.subTest(settings=settings):
                self.assertEqual(self.scenario(**settings)["weight"], 0)

    def test_joint_cash_path_uses_remaining_exposure(self):
        result = self.scenario(blocked=("512700",))
        joint = result["with_restricted_cash"]
        self.assertAlmostEqual(joint["weights"]["UNINVESTED_CASH"], .975)
        self.assertAlmostEqual(joint["metrics"]["cumulative_return"],
                               .025*summarize(self.series["512800"])["cumulative_return"])
        self.assertLess(joint["risk"]["drawdown"], result["risk"]["drawdown"])

    def test_price_and_nav_inputs_reproduce_premium_and_reject_invalid_pe(self):
        raw = self.raw["512800"]
        position = price_position(self.inputs["shanghai"])
        value = compact_valuation(self.inputs["valuations"][raw["index"]])
        for invalid in ({"pe":-1}, {"date":"2027-01-01"}):
            row = sector_screen(raw, {}, position, self.series["512800"], None, {**value,**invalid}, None)
            self.assertTrue(any("市盈率" in reason for reason in row["reasons"]))
            inputs = row["premium_inputs"]
            self.assertEqual(inputs["nav_date"], inputs["close_date"])
            self.assertAlmostEqual(row["premium"], inputs["exchange_close"]/inputs["unit_nav"]-1)
            self.assertAlmostEqual(row["trend"]["percentile"], row["trend"]["count_at_or_below"]/252)

    def test_rising_path_does_not_report_negative_losses(self):
        dates = self.series["512800"].dates[:40]
        risk = portfolio_risk(FundSeries("rising",dates,tuple(range(1,41))),1000,.15)
        self.assertEqual(risk["worst21_loss"],0)
