"""Exercise the personal ledger against the same sealed history used in the report."""
from pathlib import Path
import sys
import unittest
from random import Random

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.account import balance_sheet, choose_template, distribute, topups
from fundpilot.data import load_dataset
from fundpilot.html_account import ledger
from fundpilot.real_research import normalize_request, candidate_for
from fundpilot.validation import load_json, ValidationError


class AccountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snapshot = ROOT / "data/real/2026-12-13-market"
        cls.dataset = load_dataset(snapshot / "manifest.json")
        cls.profiles = {f.stem:load_json(f) for f in (snapshot/"funds").glob("*.json")}
        cls.presentation = load_json(ROOT/"examples/outputs/step10/evidence.json")["presentation"]

    def setUp(self):
        self.intake = load_json(ROOT / "examples/requests/account-verification.json")
        self.a = self.intake["account"]

    def plan(self, presentation=None):
        req = normalize_request(self.intake)
        req["policy_trials"] = [{"tier":"moderate","drawdown":self.presentation["paths"]["strategy"]["metrics"]["max_drawdown"]}]
        return topups(req, presentation or self.presentation, self.dataset.series)

    def test_balance(self):
        a = balance_sheet(self.intake)
        self.assertEqual((a["net_assets"],a["held"],a["protected"],a["investable_cash"],a["capital"]),
                         (27000000,2000000,5500000,8000000,10000000))
        self.assertEqual(a["other_assets"],19500000)
        self.assertEqual(a["loss_budget"],1500000)

    def test_controls(self):
        for k,v in [("cash",350000),("cash",-.1),("cash",True),("debt_due",81000),
                    ("emergency",.001),("holdings",{"010":10}),("holdings",{"000051":-1}),
                    ("holdings",{"000051":True}),("holdings",None),("unsupported",3)]:
            with self.subTest(k=k, v=v), self.assertRaises(ValidationError):
                normalize_request(dict(self.intake,account={**self.a,k:v}))

    def test_no_missing_silently_assumed(self):
        for k in self.a:
            invalid = dict(self.a)
            del invalid[k]
            with self.subTest(k=k), self.assertRaises(ValidationError):
                normalize_request(dict(self.intake,account=invalid))
        for extra in (dict(holdings={}), dict(capital=350000), dict(liquidity_reserve_ratio=.05),
                      dict(unsupported_constraints=["sell"]), dict(max_single_fund_weight=0)):
            with self.assertRaises(ValidationError):
                normalize_request(dict(self.intake,**extra))

    def test_other_holdings_reduce_class_room(self):
        p = self.plan()
        self.assertFalse(p["pauses"])
        self.assertEqual(p["buy_total"],6800000)
        self.assertEqual(p["cash_left"],1200000)
        self.assertEqual(p["rows"]["110020"]["buy"],1700000)
        self.assertEqual(p["rows"]["000051"]["after"],500000)
        self.assertEqual(p["rows"]["050025"]["buy"],0)
        self.assertEqual(p["rows"]["050025"]["after"],300000)
        self.assertAlmostEqual(p["after_drawdown"],.1205237977)

    def test_lower_of_cash_limits_and_loss_budgets(self):
        self.a["cash_limit"] = 70000.75
        self.intake["historical_drawdown_review_threshold"] = .1
        a = balance_sheet(self.intake)
        self.assertEqual((a["investable_cash"],a["loss_budget"],a["outside_cash"]),(7000075,900007,999925))

    def test_tier_ceiling(self):
        self.intake["risk_preference"]="growth"
        for years,expected in [(2.9,"conservative"),(3,"moderate"),(4.9,"moderate"),(5,"growth")]:
            self.intake["investment_horizon_years"] = years
            self.assertEqual(normalize_request(self.intake)["effective_risk"],expected)

    def test_downgrade_uses_real_history(self):
        self.a["loss_budget"]=10000
        req, candidate = choose_template(self.dataset,self.profiles,normalize_request(self.intake),
                                         self.intake,normalize_request,candidate_for)
        self.assertEqual(req["effective_risk"],"conservative")
        self.assertGreater(req["policy_trials"][0]["drawdown"],.1)
        self.assertLess(req["policy_trials"][-1]["drawdown"],.1)
        self.assertAlmostEqual(sum(candidate["weights"].values()),1)

    def test_unfunded_reserves(self):
        self.a["cash"]=12000
        p = self.plan()
        self.assertTrue(p["pauses"])
        self.assertEqual(p["buy_total"],0)
        self.a["holdings"]={}
        with self.assertRaises(ValidationError):
            balance_sheet(self.intake)

    def test_short_term_and_zero_tolerance(self):
        self.intake["investment_horizon_years"]=.5
        self.assertTrue(self.plan()["pauses"])
        self.intake["investment_horizon_years"]=5
        self.a["loss_budget"]=0
        self.assertEqual(self.plan()["buy_total"],0)

    def test_existing_excess_unknown_and_mixed(self):
        for code, value in (("110020",40000),("999999",20000),("005827",10000)):
            self.a["holdings"]={code:value}
            p=self.plan()
            self.assertTrue(p["pauses"])
            self.assertEqual(p["buy_total"],0)
            self.assertEqual(p["rows"][code]["after"],value*100)

    def test_excluded_asset_and_net_debt(self):
        self.intake["excluded_asset_classes"]=["gold","domestic_equity"]
        self.assertTrue(self.plan()["pauses"])
        self.intake.pop("excluded_asset_classes")
        self.a["liabilities"]=500000
        self.assertTrue(self.plan()["pauses"])

    def test_stop_when_only_retained_portfolio_breaks_limit(self):
        self.a["loss_budget"]=11800
        p=self.plan()
        self.assertGreater(p["trial_drawdown"],.118)
        self.assertEqual(p["after_drawdown"],p["before_drawdown"])
        self.assertEqual(p["buy_total"],0)

    def test_empty_portfolio(self):
        self.a["cash"]+=20000
        self.a["holdings"]={}
        p=self.plan()
        self.assertEqual(p["before_drawdown"],0)
        self.assertEqual(p["cash_left"],1500000)

    def test_prevent_reassigning_suspended_or_unknown_budget(self):
        small = {k:v for k,v in self.presentation.items() if k in ("allocations","funds")}
        changed = dict(small, funds=[dict(r,subscription={"subscription_status":"unknown"})
                                      if r["fund_id"]=="006409" else r for r in small["funds"]])
        p=self.plan(changed)
        self.assertEqual(p["cash_left"],2800000)
        self.assertEqual(p["rows"]["006491"]["buy"],2000000)

    def test_integer_distribution(self):
        random=Random(17)
        for _ in range(500):
            needs={str(k):random.randrange(100000) for k in range(random.randrange(1,14))}
            available=random.randrange(500000)
            split=distribute(available,needs)
            self.assertEqual(sum(split.values()),min(available,sum(needs.values())))
            self.assertTrue(all(0<=v<=needs[k] for k,v in split.items()))
        self.assertEqual(distribute(1,{"2":1,"1":1}),{"1":1,"2":0})

    def test_ledger_is_escaped(self):
        req=normalize_request(self.intake)
        req["policy_trials"]=[dict(tier="moderate",drawdown=.115)]
        p=self.plan()
        p["rows"]["110020"]["name"]="<script>"
        rendered=ledger({"client.account":req["account_cents"],"client.request":req,"client.topups":p})
        self.assertNotIn("<script>",rendered)
        self.assertIn("17,000.00",rendered)
