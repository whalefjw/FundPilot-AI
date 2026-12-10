"""Controller unit doubles are confined to tests; production has no mock option."""

import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot import controller as c
from fundpilot.research import AREAS, canonical_hash, verify_evidence
from fundpilot.sources import dump_json, js_json
from fundpilot.validation import ValidationError, load_json


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.snapshot = self.root/'snapshot';self.snapshot.mkdir()
        (self.snapshot/'source.txt').write_text('controller integrity unit test, not market data')
        dump_json(self.snapshot/'sealed.json',{'data_kind':'real','files':{'source.txt':c.sha256(self.snapshot/'source.txt')}})
        self.intake=load_json(ROOT/'examples/requests/verification_request.json')
        self.intake['is_fictional']=False
        self.folder=self.root/'run'
        self.evidence=load_json(ROOT/'examples/outputs/step3/evidence.json')
        self.evidence['data_kind']='real'
        self.evidence.pop('evidence_sha256')
        self.evidence['evidence_sha256']=canonical_hash(self.evidence)
        self.preparer=patch.object(c,'prepare_real',return_value=self.evidence)
        self.preparer.start();self.addCleanup(self.preparer.stop)
        self.calls=[]

    def new(self,**kwargs):
        return c.new_run(self.folder,self.snapshot,self.intake,ROOT/'plugins/fundpilot',**kwargs)

    def runner(self,folder,state,role,prompt,schema,output):
        self.calls.append(role)
        if role=='research':
            value=load_json(ROOT/'examples/outputs/step3/research.json')
            value.update(data_kind='real',status='RESEARCH_ONLY',evidence_sha256=self.evidence['evidence_sha256'])
        else:
            value=load_json(ROOT/'examples/outputs/step3/review.json')
            value.update(delivery_status='REAL_DATA_RESEARCH_DRAFT',evidence_sha256=self.evidence['evidence_sha256'],
                         research_sha256=c.sha256(output.parent/'research.json'))
        dump_json(output,value)

    def test_success_stops_before_human_acceptance(self):
        self.new()
        state=c.run(self.folder,runner=self.runner)
        self.assertEqual(state['status'],'AWAITING_HUMAN')
        self.assertEqual(self.calls,['research','critic'])
        self.assertEqual(state['calls'],2)
        with self.assertRaises(ValidationError): c.accept(self.folder)

    def test_real_child_isolates_parent_identity_but_keeps_policy_and_proxy(self):
        with patch.dict(os.environ, {'CODEX_THREAD_ID':'unit-parent-thread',
                                   'CODEX_SESSION_ID':'unit-parent-session',
                                   'CODEX_SANDBOX_NETWORK_DISABLED':'1',
                                   'HTTPS_PROXY':'http://127.0.0.1:1'}):
            code="import os,json;print(json.dumps({k:os.environ.get(k) for k in ['CODEX_THREAD_ID','CODEX_SESSION_ID','CODEX_SANDBOX_NETWORK_DISABLED','HTTPS_PROXY']}))"
            result=subprocess.run([sys.executable,'-c',code],capture_output=True,check=True,env=c.model_environment())
            child=json.loads(result.stdout.decode('utf-8'))
            self.assertIsNone(child['CODEX_THREAD_ID'])
            self.assertIsNone(child['CODEX_SESSION_ID'])
            self.assertEqual(child['CODEX_SANDBOX_NETWORK_DISABLED'],'1')
            self.assertEqual(child['HTTPS_PROXY'],'http://127.0.0.1:1')
            self.assertEqual(os.environ['CODEX_THREAD_ID'],'unit-parent-thread')

    def test_pause_resume_reuses_verified_research(self):
        self.new()
        def pausing(*args):
            self.runner(*args)
            if args[2]=='research':c.control(self.folder,'pause')
        self.assertEqual(c.run(self.folder,runner=pausing)['status'],'PAUSED')
        c.control(self.folder,'resume')
        self.assertEqual(c.run(self.folder,runner=self.runner)['status'],'AWAITING_HUMAN')
        self.assertEqual(self.calls,['research','critic'])

    def test_call_budget_and_terminal_state_survive_resume(self):
        self.new(max_calls=1)
        self.assertEqual(c.run(self.folder,runner=self.runner)['status'],'EXHAUSTED')
        self.assertEqual(c.run(self.folder,runner=self.runner)['calls'],1)
        self.assertEqual(self.calls,['research'])

    def test_cancel_after_critic_prevents_delivery(self):
        self.new()
        def cancelling(*args):
            self.runner(*args)
            if args[2]=='critic':c.control(self.folder,'cancel')
        self.assertEqual(c.run(self.folder,runner=cancelling)['status'],'CANCELLED')
        self.assertFalse((self.folder/'report.md').exists())

    def test_blocking_review_causes_bounded_repair(self):
        self.new(max_rounds=2,max_calls=4)
        def blocking(*args):
            self.runner(*args)
            if args[2]=='critic':
                path=args[-1];review=load_json(path)
                review.update(verdict='requires_changes',findings=[{'id':'B1','severity':'blocking','area':'data',
                    'message':'Unit test blocking finding','required_change':'Correct the unit test claim',
                    'evidence_ids':['scope.missing_data']}])
                dump_json(path,review)
        state=c.run(self.folder,runner=blocking)
        self.assertEqual(state['status'],'EXHAUSTED')
        self.assertEqual(state['calls'],4)
        self.assertFalse((self.folder/'report.md').exists())

    def test_changed_snapshot_blocks_recovery(self):
        self.new();c.control(self.folder,'pause')
        self.assertEqual(c.run(self.folder,runner=self.runner)['status'],'PAUSED')
        (self.snapshot/'source.txt').write_text('tampered')
        c.control(self.folder,'resume')
        self.assertEqual(c.run(self.folder,runner=self.runner)['status'],'NEEDS_RECONCILIATION')
        self.assertFalse(self.calls)

    def test_report_change_invalidates_acceptance(self):
        self.new();c.run(self.folder,runner=self.runner)
        (self.folder/'report.md').write_text('changed after review')
        with self.assertRaises(ValidationError):c.accept(self.folder,True)
        self.assertEqual(load_json(self.folder/'state.json')['status'],'AWAITING_HUMAN')

    def test_html_change_invalidates_acceptance(self):
        self.new();c.run(self.folder,runner=self.runner)
        (self.folder/'report.html').write_text('changed HTML after review')
        with self.assertRaises(ValidationError):c.accept(self.folder,True)

    def test_live_lock_and_cancel_do_not_dispatch(self):
        self.new()
        with c.run_lock(self.folder):
            with self.assertRaises(ValidationError):c.run(self.folder,runner=self.runner)
        c.control(self.folder,'cancel')
        self.assertEqual(c.run(self.folder,runner=self.runner)['status'],'CANCELLED')
        self.assertFalse(self.calls)

    def test_unhandled_source_actions_are_not_executed(self):
        self.assertEqual(js_json('var Prices = [1,2,3];','Prices'),[1,2,3])
        with self.assertRaises(ValidationError):js_json('var Prices = fetch("bad");','Prices')


if __name__=='__main__':unittest.main()
