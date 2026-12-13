"""Contract checks for the personal report and its separately labelled course control."""
import base64
import contextlib
import io
import hashlib
import json
import re
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fundpilot.controller import main
from fundpilot.html_report import render_html
from fundpilot.html_plan import overview
from fundpilot.personal_plan import build_plan, reference_study
from fundpilot.validation import ValidationError


class PersonalReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Previous independently reviewed evidence keeps the rendering tests offline.
        base = ROOT / "examples/outputs/step12"
        cls.e, cls.research, cls.review = [
            json.loads((base / name).read_bytes())
            for name in ("evidence.json", "research.json", "review.json")
        ]
        cls.study = reference_study(ROOT)

    def test_budget_and_identifiers(self):
        plan = build_plan(self.e, self.study)
        self.assertEqual(plan["first"], 1300000)
        self.assertEqual(plan["remaining"], 6700000)
        self.assertEqual(plan["funds"]["050025"]["first"], 0)
        self.assertEqual(plan["funds"]["006409"]["first"], 800000)
        self.assertEqual(plan["funds"]["000198"]["first"], 500000)
        self.assertEqual(plan["status"], "proposal_only")
        self.assertNotIn("original_request_text", json.dumps(plan))
        self.assertEqual(plan, build_plan(self.e, self.study))
        other = deepcopy(self.e)
        other["evidence_sha256"] = "a" * 64
        new = build_plan(other, self.study)
        self.assertNotEqual(plan["plan_id"], new["plan_id"])
        self.assertEqual(plan["strategy_id"], new["strategy_id"])
        other["request"]["sector_budget_ratio"] = 0
        self.assertNotEqual(new["strategy_id"], build_plan(other, self.study)["strategy_id"])

    def test_conflicts_fail_closed(self):
        for key in ("first_total", "unallocated", "remaining_cash", "industry_first", "sale_credit"):
            other = deepcopy(self.e)
            other["facts"]["client.execution"][key] += 1
            with self.assertRaises(ValidationError):
                build_plan(other)
        other = deepcopy(self.e)
        other["facts"]["client.execution"]["pauses"] = ["暂停全部新增"]
        with self.assertRaises(ValidationError):
            build_plan(other)

    def test_pause_and_escaping(self):
        other = deepcopy(self.e)
        x = other["facts"]["client.execution"]
        x["pauses"] = ["账户亏损达到复核金额 <script>"]
        x["deferred"] += x["first_total"]
        x["remaining_cash"] += x["first_total"]
        x["first_total"] = 0
        for row in x["rows"].values():
            row["first"] = 0
        html = overview(other, None)
        self.assertIn("本轮先不追加资金", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", html)
        self.assertNotIn("首笔合计最多", html)

    def test_integrated_report(self):
        out = render_html(self.e, self.research, self.review, study=self.study)
        plan = build_plan(self.e, self.study)
        for k in ("strategy_id", "plan_id"):
            self.assertIn(plan[k], out)
        for k in ("execution", "account", "screen-list", "career", "lookup", "strategy-lab",
                  "lab-chart", "decisions", "allocation", "history", "actions", "evidence"):
            self.assertEqual(out.count('id="' + k + '"'), 1)
        script = re.findall(r"<script>(.*?)</script>", out, flags=re.S)
        self.assertEqual(len(script), 1)
        digest = base64.b64encode(hashlib.sha256(script[0].encode()).digest()).decode()
        self.assertIn("sha256-" + digest, out)
        self.assertIn("课程账户", out)
        self.assertIn("0 次全部退出", out)
        self.assertNotIn("original_request_text", out.split('id="report-data">', 1)[1])
        keys = set(re.findall(r' id="([a-z0-9-]+)"', out))
        for fragment in re.findall(r'href="#((?:peer|order|decision|plan)-[0-9]{6})"', out):
            self.assertIn(fragment, keys)

    def test_account_summary_is_inert_in_local_evidence(self):
        # The local evidence appendix preserves the de-identified client wording for audit.
        other = deepcopy(self.e)
        text = '</pre><script>alert("private")</script>'
        other["facts"]["client.request"]["original_request_text"] = text
        out = render_html(other, self.research, self.review)
        self.assertNotIn(text, out)
        self.assertIn("&lt;/pre&gt;&lt;script&gt;", out)
        self.assertNotIn("private", json.dumps(build_plan(other)))

    def test_missing_or_corrupt_course_experiment(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertIsNone(reference_study(folder))
            out = render_html(self.e, self.research, self.review)
            self.assertIn("当前工作区缺少", out)
            self.assertNotIn('id="lab-chart"', out)
            p = Path(folder) / "examples/outputs/step13/results.json"
            p.parent.mkdir(parents=True)
            p.write_bytes(b"{}")
            with self.assertRaises(ValidationError):
                reference_study(folder)

    def test_report_requires_account_instead_of_using_example(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()):
            code = main(["report", "--project-root", folder, "--request",
                         str(ROOT / "examples/requests/verification_request.json")])
            self.assertEqual(code, 2)
            self.assertFalse((Path(folder) / "runs").exists())
