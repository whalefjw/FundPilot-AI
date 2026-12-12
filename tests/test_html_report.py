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
from fundpilot.decision_analysis import quarter_peers, quarter_tracking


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

    def test_each_selected_share_has_peers_and_recomputable_signals(self):
        facts = self.evidence["facts"]
        p = self.evidence["presentation"]
        rows = {f["fund_id"]: f for f in p["funds"]}
        for code, weight in facts["portfolio.weights"].items():
            case = facts[f"fund.{code}.selection_comparison"]
            self.assertEqual(case["eligible_by_rule"][case["rank_in_eligible_asset_bucket"]-1], code)
            self.assertTrue(all(rows[i]["peer_group"] == rows[code]["peer_group"] for i in case["same_peer"]))
            index = rows[code]["file"]["total_return_index"]
            self.assertAlmostEqual(case["technical"]["windows"]["63"]["return"], index[-1]/index[-64]-1)
            self.assertAlmostEqual(case["technical"]["ma126_gap"], index[-1]/(sum(index[-126:])/126)-1)
            self.assertAlmostEqual(case["return_contribution"], weight*(index[-1]/index[0]-1))
        scenario = facts["portfolio.equity_to_bonds_scenario"]
        self.assertAlmostEqual(sum(scenario["weights"].values()), 1)
        replay = sum(weight * rows[i]["metrics"]["cumulative_return"] for i, weight in scenario["weights"].items())
        self.assertAlmostEqual(scenario["metrics"]["cumulative_return"], replay)
        self.assertLessEqual(max(scenario["weights"].values()), self.evidence["request"]["constraints"]["max_single_fund_weight"]+1e-9)

    def test_disclosed_quarter_matches_exact_share_and_publication_date(self):
        snapshot = ROOT / "data/real/2026-12-10-expanded"
        pdf_text = snapshot / "lookthrough/reports/050025.txt"
        node = json.loads((snapshot/"lookthrough.json").read_text(encoding="utf-8"))["nodes"]["050025"]
        share_a = quarter_tracking(pdf_text, "博时标普500ETF联接A", node["source"])
        share_c = quarter_tracking(pdf_text, "博时标普500ETF联接C", node["source"])
        self.assertAlmostEqual(share_a["return"], .01)
        self.assertAlmostEqual(share_c["return"], .0091)
        self.assertIsNone(quarter_tracking(pdf_text, "无此份额", node["source"]))
        self.assertFalse(quarter_peers(snapshot, "2026-10-26"))
        self.assertEqual(quarter_peers(snapshot, "2026-10-27")["groups"]["sp500"][0]["return"], share_a["return"])


if __name__=='__main__':unittest.main()
