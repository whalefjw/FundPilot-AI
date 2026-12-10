import copy
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fundpilot.real_research import prepare_real
from fundpilot.html_report import render_html,safe_json,source_link


class HTMLReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            intake=json.loads((ROOT/'examples/requests/verification_request.json').read_text(encoding='utf-8'))
            cls.evidence=prepare_real(ROOT/'data/real/2026-12-10-v2',Path(folder),intake)
        cls.research=json.loads((ROOT/'examples/outputs/step4/research.json').read_text(encoding='utf-8'))
        cls.review={'verdict':'requires_changes','summary':'UNIT TEMPLATE PREVIEW, not a model review','coverage':{},'findings':[]}

    def test_json_cannot_close_its_script_element(self):
        raw='</script><script>alert("unit-test")</script>&\u2028'
        encoded=safe_json({'unit':raw})
        self.assertNotIn('</script',encoded)
        self.assertEqual(json.loads(encoded)['unit'],raw)

    def test_model_text_and_fund_names_are_escaped(self):
        research=copy.deepcopy(self.research);research['client_fit']='<img src=x onerror=alert(1)>'
        evidence=copy.deepcopy(self.evidence);evidence['presentation']['funds'][0]['name']='</script><svg onload=alert(1)>'
        output=render_html(evidence,research,self.review)
        self.assertNotIn('<img src=x',output)
        self.assertNotIn('<svg onload',output)
        self.assertIn('&lt;img src=x',output)
        self.assertIn("default-src 'none'",output)
        self.assertIn('sha256-',output)

    def test_unsafe_source_protocol_is_not_a_link(self):
        self.assertNotIn('<a',source_link('javascript:alert(1)','test'))
        self.assertIn('rel="noopener noreferrer"',source_link('https://example.com','test'))

    def test_chart_payload_preserves_actual_review_metrics_and_cash_budget(self):
        output=render_html(self.evidence,self.research,self.review)
        match=re.search(r'<script type="application/json" id="report-data">(.*?)</script>',output,re.S)
        payload=json.loads(match.group(1))['presentation']
        self.assertEqual(payload['paths']['strategy']['metrics'],self.evidence['calculations']['portfolio_metrics'])
        for mode in ['strategy','temporary']:
            self.assertAlmostEqual(sum(row['weight'] for row in payload['allocations'][mode]),1)
            self.assertEqual(sum(row['budget_cents'] for row in payload['allocations'][mode]),10000000)
        self.assertIn('页面预览',output)
        self.assertNotIn('已独立审核 · 待人工验收',output)


if __name__=='__main__':unittest.main()
