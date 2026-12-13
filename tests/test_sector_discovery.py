import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fundpilot.discovery import discovery_groups, research_discovery, search_catalogue
from fundpilot.investor_decision import load_inputs
from fundpilot.rotation import sector_rotation
from fundpilot.validation import ValidationError, load_json


class SectorDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        snapshot = ROOT/"data/real/2026-12-10-expanded"
        cls.rotation = sector_rotation(snapshot/"market.json")
        cls.catalogue = load_json(snapshot/"fund-catalogue.json")["rows"]
        cls.data, _ = load_inputs(snapshot, "2026-12-13")
        folder = ROOT/"data/decision-inputs"/snapshot.name/"2026-12-13"
        cls.profiles = load_json(folder/"profiles.json")
        cls.groups = {g["signal"]["name"]:g for g in cls.data["discovery"]}

    def test_watchlist_controls_retrieval(self):
        self.assertEqual(len(self.rotation["sectors"]),90)
        self.assertEqual(list(self.groups),["银行","白酒","黑色家电","小家电","保险"])
        leads = search_catalogue(self.rotation,self.catalogue)
        self.assertEqual(set(leads),set(self.profiles))
        self.assertNotIn("512480",leads)
        alternative = copy.deepcopy(self.rotation)
        for row in alternative["sectors"]:
            row["watchlist_eligible"] = row["name"]=="半导体"
        rerun = search_catalogue(alternative,self.catalogue)
        self.assertIn("512480",rerun)
        self.assertNotIn("512800",rerun)
        self.assertNotIn("167301",rerun)

    def test_share_grouping_and_coverage(self):
        view = {"rotation":self.rotation,"catalogue":self.catalogue}
        summary = research_discovery(view,self.data,[])
        self.assertEqual((summary["lead_count"],summary["verified_codes"],summary["products"]),(140,139,72))
        self.assertEqual(self.groups["银行"]["missing"],["515293"])
        products = self.groups["保险"]["products"]
        fof = next(p for p in products if p["relation"]=="保险主题")
        self.assertEqual({s["code"] for s in fof["classes"]},{"167301","018099","031297"})
        self.assertEqual(fof["vehicle"],"LOF")
        self.assertEqual(self.groups["小家电"]["products"],self.groups["黑色家电"]["products"])

    def test_insurance_weights_are_nav_fractions(self):
        exposures = {p["exposure"]["code"]:p["exposure"] for p in self.groups["保险"]["products"] if "exposure" in p}
        self.assertEqual(len(exposures),6)
        for code, weight in (("167301",.7585),("512070",.3674),("515630",.2417)):
            item = exposures[code]
            self.assertEqual(item["period"],"2026-09-30")
            self.assertAlmostEqual(item["weight"],weight)
            self.assertAlmostEqual(sum(r["nav_weight"] for r in item["holdings"]),weight)

    def test_absent_products_and_absent_verification_are_visible(self):
        groups = discovery_groups(self.rotation,{})
        self.assertEqual(len(groups),5)
        self.assertTrue(all(not g["products"] for g in groups))
        view = {"rotation":self.rotation,"catalogue":self.catalogue}
        summary = research_discovery(view,None,[])
        self.assertFalse(summary["verified_run"])
        self.assertEqual(summary["products"],0)
        self.assertIn("167301",summary["watchlist"][-1]["unverified"])

    def test_mismatched_signals_or_dropped_share_fail_closed(self):
        view = {"rotation":self.rotation,"catalogue":self.catalogue}
        bad = copy.deepcopy(self.data["discovery"])
        bad[-1]["products"].pop()
        with self.assertRaises(ValidationError):
            research_discovery(view,{"discovery":bad},[])
        with self.assertRaises(ValidationError):
            research_discovery(view,{"discovery":bad[:-1]},[])
