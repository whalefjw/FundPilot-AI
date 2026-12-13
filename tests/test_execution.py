"""Historical-snapshot and boundary checks for the staged plan."""
import copy
from datetime import date
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fundpilot.account import topups
from fundpilot.data import load_dataset
from fundpilot.execution import (build_execution, check_quote, entry_checks, exit_signal, indicators,
                                 next_weekday, quotes_for, rebalance_review, stress, tranches)
from fundpilot.html_execution import section
from fundpilot.real_research import normalize_request
from fundpilot.validation import load_json, ValidationError


class ExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot=ROOT/"data/real/2026-12-13-market"
        cls.intake=load_json(ROOT/"examples/requests/account-verification.json")
        cls.dataset=load_dataset(cls.snapshot/"manifest.json")
        e=load_json(ROOT/"examples/outputs/step11/evidence.json")
        cls.facts={k:e["facts"][k] for k in ("market.timing","client.account","client.topups","investor.market_entry")}
        cls.presentation=e["presentation"]
        cls.profiles={k:load_json(cls.snapshot/"funds"/(k+".json")) for k in cls.facts["client.topups"]["rows"]}
        cls.plan=build_execution(cls.snapshot,"2026-12-13",cls.facts,cls.profiles,cls.dataset.series)
        cls.rows=cls.plan["rows"]

    def test_course_cash(self):
        p=self.plan
        self.assertEqual(p["quote_source"]["count"],50)
        self.assertEqual(p["first_total"],1300000)
        self.assertEqual(p["first_total"]+p["deferred"]+p["unallocated"],8000000)
        self.assertEqual(p["remaining_cash"],6700000)
        self.assertEqual(p["sale_credit"],0)
        self.assertEqual(p["industry_first"],0)
        self.assertEqual([p["check_date"],p["next_review"]],["2026-12-14","2026-12-21"])
        self.assertFalse(any(r["sale_review"] for r in self.rows.values()))
        for r in self.rows.values():
            self.assertLessEqual(r["first"],r["available"])
            self.assertEqual(sum(r["steps"]),r["quota"])

    def test_risk_replay(self):
        risk=self.plan["first_risk"]
        self.assertAlmostEqual(risk["drawdown"],.03568669367)
        self.assertEqual(risk["adverse21_cents"],184839)
        self.assertLess(risk["drawdown"],self.plan["ceiling_risk"]["drawdown"])

    def test_low_position_does_not_mean_buy(self):
        row=self.rows["110020"]
        self.assertLess(row["metrics"]["rank"],.05)
        self.assertEqual(row["first"],0)
        self.assertIn("沪深300","".join(row["waits"]))
        self.assertEqual(row["steps"],[425000,425000,850000])
        self.assertEqual(self.rows["000051"]["steps"],[])
        self.assertEqual(self.rows["002610"]["first"],0)

    def test_heat_and_money(self):
        self.assertEqual(self.rows["006409"]["first"],800000)
        self.assertEqual(self.rows["006491"]["first"],0)
        self.assertIn("防追高","".join(self.rows["006491"]["waits"]))
        self.assertEqual(self.rows["000198"]["first"],500000)

    def test_overseas_lag_and_halt(self):
        r=self.rows["050025"]
        self.assertEqual(r["quote"]["FSRQ"],"2026-12-10")
        self.assertEqual(r["steps"],[300000,300000,600000])
        self.assertEqual(r["first"],0)
        self.assertIn("未对齐","".join(r["waits"]))
        self.assertIn("暂停申购",r["quote"]["SGZT"])

    def test_stale_quotes_halt(self):
        result=build_execution(self.snapshot,"2026-12-14",self.facts,self.profiles,self.dataset.series)
        self.assertEqual(result["first_total"],0)
        self.assertTrue(result["pauses"])
        self.assertEqual(quotes_for(self.snapshot,"2026-12-12"),({},None))

    def test_market_or_history_missing(self):
        self.assertIsNone(indicators(self.profiles["006409"]["series"][-251:]))
        self.assertTrue(entry_checks("bond",None,{},{}))
        self.assertTrue(entry_checks("domestic_equity",self.rows["006409"]["metrics"],{},{}))
        self.assertIsNone(stress(self.dataset.series,{"999999":50},100))

    def test_conflicting_nav(self):
        code="006409"
        q=dict(self.rows[code]["quote"],DWJZ="9.20")
        waits=check_quote(self.snapshot,code,self.profiles[code]["series"],q,"2026-12-11")
        self.assertIn("不一致","".join(waits))

    def test_hot_equity_and_exit_thresholds(self):
        m=dict(self.rows["110020"]["metrics"],rank=.91,gain20=.09,gap20=0,prev20=0)
        self.assertTrue(entry_checks("overseas_equity",m,{},{}))
        m.update(pullback=.12,gap20=-.03,prev20=-.01)
        self.assertEqual(exit_signal("domestic_equity",m),"trim")
        m.update(pullback=.2,gap60=-.03,prev60=-.01)
        self.assertEqual(exit_signal("domestic_equity",m),"exit")
        m.update(prev20=0)
        self.assertEqual(exit_signal("domestic_equity",m),"hold")

    def test_no_duplicate_class_sales(self):
        plan={"rows":{"a":{"current":50000,"asset":"bond"},"b":{"current":10000,"asset":"bond"}},
              "cap":30000,"buckets":{"bond":{"target":35000,"current":60000}}}
        self.assertEqual(rebalance_review(plan,100000),{"a":23750,"b":1250})

    def test_tiny_and_odd_amounts(self):
        self.assertEqual(tranches(1,"bond"),[])
        self.assertEqual(tranches(1,"cash"),[1])
        self.assertEqual(tranches(101,"gold"),[25,25,51])
        self.assertEqual(tranches(101,"bond"),[50,51])
        self.assertEqual(next_weekday(date(2026,12,11)),date(2026,12,14))

    def test_portfolio_guard_overrides_positive_signals(self):
        f=copy.deepcopy(self.facts)
        f["client.account"]["loss_budget"]=1000
        result=build_execution(self.snapshot,"2026-12-13",f,self.profiles,self.dataset.series)
        self.assertEqual(result["first_total"],0)
        self.assertTrue(result["pauses"])

    def test_provided_loss_and_holding_days(self):
        source=copy.deepcopy(self.intake)
        source["account"].update(observed_loss=15000,holding_days={"110020":5})
        req=normalize_request(source)
        req["policy_trials"]=[dict(drawdown=.11)]
        plan=topups(req,self.presentation,self.dataset.series)
        self.assertEqual(plan["buy_total"],0)
        self.assertIn("实际组合亏损","".join(plan["pauses"]))
        for invalid in ({"110020":True},{"000198":15},{"000051":-3}):
            source["account"]["holding_days"]=invalid
            with self.assertRaises(ValidationError):
                normalize_request(source)

    def test_offline_section_escapes_names(self):
        p=copy.deepcopy(self.plan)
        p["rows"]["006491"]["name"]="<script>"
        page=section({**self.facts,"client.execution":p})
        self.assertNotIn("<script>",page)
        self.assertIn("¥13,000.00",page)
        self.assertIn("到账前",page)
        self.assertEqual(section({}),"")
