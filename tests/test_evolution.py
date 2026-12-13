"""Lock the boundary between a historical experiment and an active policy."""
import copy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))

from fundpilot.evolution import RULE, diagnose, engine_hash, evaluate, validate_prefix
from fundpilot.evolution_store import apply_policy, database, status, write
from fundpilot.validation import ValidationError, load_json
from fundpilot.real_research import normalize_request


class EvolutionTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = database(self.root,"personal")
        self.item = "test-strategy"
        self.proposal = dict(id=self.item, demo=False, engine=engine_hash(),rule=RULE)
        write(self.path,"register",self.item,self.proposal)

    def test_causal_caution_from_actual_review(self):
        rev = load_json(ROOT/"examples/outputs/step16/review.json")
        info = diagnose(rev)
        self.assertEqual(info["first_mismatch"],["006409"])
        self.assertEqual(info["unlinked_count"],2)
        self.assertIn("无法归因",info["finding"])

    def test_activation_waits_for_forward_and_matching_audit(self):
        write(self.path,"evaluate",self.item,dict(verdict="awaiting_forward",fingerprint="history"))
        with self.assertRaises(ValidationError):
            write(self.path,"activate",self.item)
        with self.assertRaises(ValidationError):
            write(self.path,"audit",self.item,dict(evaluation_sha256="wrong"))
        write(self.path,"evaluate",self.item,dict(verdict="pass",fingerprint="forward"))
        with self.assertRaises(ValidationError):
            write(self.path,"activate",self.item)
        write(self.path,"audit",self.item,dict(
            evaluation_sha256="forward",decision="clear",thread_id="test-session"))
        write(self.path,"activate",self.item)
        original = dict(account={},sector_budget_ratio=.05)
        effective = apply_policy(self.root,original)
        self.assertEqual(effective["sector_budget_ratio"],0)
        self.assertEqual(effective["strategy_adoption"]["requested_sector_budget"],.05)
        self.assertEqual(original["sector_budget_ratio"],.05)
        example = dict(load_json(ROOT/"examples/requests/account-verification.json"),is_fictional=False)
        normalized = normalize_request(apply_policy(self.root,example))
        self.assertEqual(normalized["strategy_adoption"]["id"],self.item)
        self.assertEqual(normalized["sector_budget_ratio"],0)
        with self.assertRaises(ValidationError):
            write(self.path,"evaluate",self.item,dict(verdict="failed",fingerprint="modified"))
        self.assertIsNone(write(self.path,"rollback",self.item)["active"])
        self.assertEqual(apply_policy(self.root,original),original)
        self.assertEqual(status(self.path)["history"][-1]["event"],"rollback")

    def test_demo_cannot_become_active(self):
        item = "demo-case"
        write(self.path,"register",item,dict(self.proposal,id=item,demo=True))
        write(self.path,"evaluate",item,dict(verdict="pass",fingerprint="trial"))
        write(self.path,"audit",item,dict(
            evaluation_sha256="trial",decision="clear",thread_id="test-session"))
        with self.assertRaises(ValidationError):
            write(self.path,"activate",item)

    def test_buffer_dates_cannot_become_oos(self):
        base = dict(days=["2024-01-01","2025-01-01","2026-12-10"],start=0)
        sample = [f"2027-{1+i//28:02d}-{1+i%28:02d}" for i in range(121)]
        extension = dict(days=[*base["days"],"2026-12-11",*sample],start=0)
        record = dict(self.proposal,base_panel="base",history_end="2026-12-10",frozen_on="2026-12-13")
        with patch("fundpilot.evolution.load_panel",return_value=(base,None,"base")), \
             patch("fundpilot.evolution.sealed_extension",return_value=(extension,"extended")), \
             patch("fundpilot.evolution.validate_prefix"), patch("fundpilot.evolution.validate_tail"), \
             patch("fundpilot.evolution.replays",return_value=[{"cases":[{"passes":True},{"passes":True}]}]) as run:
            self.assertEqual(evaluate(self.root,record)["verdict"],"awaiting_forward")
            report = evaluate(self.root,record,self.root,self.root)
            self.assertEqual(report["observed"],121)
            self.assertEqual(report["verdict"],"pass")
            _, windows = run.call_args.args
            self.assertEqual(windows[0][1:], (4,124))

    def test_historical_prefix_must_match(self):
        original = dict(days=["2026-12-10"],csi=[10],sh=[9],start=0,
                        funds={},etfs={},sectors={"sector":[4]},sources={})
        extended = copy.deepcopy(original)
        extended["days"].append("2026-12-11")
        extended["sectors"]["sector"].append(5)
        validate_prefix(original,extended)
        extended["sectors"]["sector"][0]=8
        with self.assertRaises(ValidationError):
            validate_prefix(original,extended)
