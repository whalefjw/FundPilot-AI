from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fundpilot.career import prepare_profiles,compare_paths,sample_term,period_metrics,fee_sum,load_careers
from fundpilot.validation import load_json, ValidationError
sys.path.insert(0,str(ROOT/"scripts"))
from parse_manager_inputs import pct


class ManagerHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=ROOT/"data/manager-inputs/2026-12-13-market/2026-12-13"
        cls.roster=load_json(cls.root/"careers.json")
        cls.products={p.stem:load_json(p) for p in (cls.root/"paths").glob("*.json")}
        cls.index=prepare_profiles(cls.roster,cls.products,"2026-12-13")

    def test_roster_checks_each_manager_independently(self):
        self.assertEqual(len(self.index),78)
        self.assertEqual(len(self.roster),80)
        self.assertEqual(set(self.index["110020"]),{"30066753","30589069"})
        for m in self.roster.values():
            self.assertEqual(set(m["products"]),set(m["verified"]))

    def test_closed_term_clips_to_last_managed_date(self):
        m=self.roster["30189744"]
        row=next(r for r in m["records"] if r["code"]=="009342")
        self.assertEqual(row["end"],"2026-09-30")
        self.assertAlmostEqual(row["reported"],-.2638)
        self.assertEqual(row["audit"]["end_date"],"2026-09-29")
        self.assertTrue(row["audit"]["sparse"])
        self.assertIsNone(row["audit"]["annualized_volatility"])
        self.assertAlmostEqual(row["audit"]["cumulative_return"],-.2693)
        self.assertIsNone(sample_term(row,"非任职者",self.products["009342"],"2026-12-13"))

    def test_unknown_stays_unknown_and_open_terms_have_no_annualization(self):
        rows=[r for m in self.roster.values() for r in m["records"]]
        self.assertEqual(len(rows),3025)
        self.assertEqual(sum(r["reported"] is None for r in rows),160)
        self.assertTrue(all(r["annual"] is None for r in rows if r["reported"] is None or not r["end"]))
        self.assertEqual(sum(bool(r.get("audit")) for r in rows),45)

    def test_long_tenures_with_thousands(self):
        self.assertAlmostEqual(pct("1,468.24%"),14.6824)
        self.assertIsNone(pct("-"))
        with self.assertRaises(ValidationError):
            pct("1,46.8%")

    def test_orphan_and_future_tenures(self):
        bad={"7":{"url":"https://fund.eastmoney.com/manager/7.html","name":"test","products":["000001"],
                  "records":[dict(code="000001",start="2026-12-14",end=None,reported=0)]}}
        with self.assertRaises(ValidationError):
            prepare_profiles(bad,{},"2026-12-13")
        self.assertIsNone(load_careers(ROOT/"data/real/2026-12-13-market","unmatched","2026-12-13"))

    def test_rolling_window_is_from_selected_perspective_and_intersection(self):
        paths={c:dict(self.products[c]["series"]) for c in ("017028","017641","018064")}
        other=compare_paths("017641",paths)
        reverse=compare_paths("017028",paths)
        self.assertEqual(len(set(r["start_date"] for r in other.values())),1)
        self.assertEqual(other["017028"]["wins"]+reverse["017641"]["wins"]+other["017028"]["ties"],other["017028"]["windows"])
        self.assertFalse(compare_paths("017641",paths,"2026-12-11"))

    def test_short_and_missing_are_not_extrapolated(self):
        self.assertIsNone(fee_sum({"托管费率":"0.1%","销售服务费率":"---","管理费率":"0.5%"}))
        m=period_metrics("test",[("2026-01-01",1),("2026-01-02",2),("2026-01-05",1)],"2026-01-01","2026-01-06")
        self.assertIsNone(m["annualized_return"])
        self.assertEqual(m["max_drawdown"],.5)

    def test_money_status_conflict_disclosed(self):
        r=self.products["000009"]
        self.assertIn("暂停申购",r["income_status"])
        self.assertIn("开放申购",r["subscription"]["source_text"])
        self.assertEqual(len(r["series"]),1441)
