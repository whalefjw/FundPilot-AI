import copy
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.research import AREAS, bind_schema, check_research, check_review, prepare, verify_evidence, canonical_hash
from fundpilot.rotation import sector_rotation
from fundpilot.validation import ValidationError


class ResearchTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.evidence = prepare(ROOT, ROOT / "data/synthetic/sectors.json")

    def research(self):
        return {"role": "research", "evidence_sha256": self.evidence["evidence_sha256"],
                "as_of_date": self.evidence["as_of_date"], "data_kind": "synthetic", "status": "DEMO_ONLY",
                "client_fit": "Fictional client only", "market_view": "No real macro data",
                "rotation_view": "A heuristic watchlist, not a prediction", "allocation_view": "Fixed demo targets",
                "fund_selection": [{"fund_id": fund, "assessment": "Synthetic comparison only",
                                    "evidence_ids": [f"fund.{fund}.cumulative_return"]}
                                   for fund in ("SYN_EQ_A", "SYN_EQ_B")],
                "claims": [{"text": "Simulated portfolio loses value over this window.",
                            "evidence_ids": ["portfolio.cumulative_return"]}],
                "missing_data": list(self.evidence["facts"]["scope.missing_data"]),
                "limits": ["No real investment delivery"]}

    def review(self):
        return {"role": "critic", "evidence_sha256": self.evidence["evidence_sha256"],
                "research_sha256": "file-digest", "verdict": "no_blocking_findings",
                "delivery_status": "DEMO_ONLY_NOT_FOR_REAL_INVESTMENT",
                "coverage": {area: "Demo scope inspected" for area in AREAS}, "findings": [],
                "summary": "No authorization for real use"}

    def test_deterministic_freeze(self):
        second = prepare(ROOT, ROOT / "data/synthetic/sectors.json")
        self.assertEqual(second, self.evidence)
        verify_evidence(second)

    def test_changed_numeric_evidence_is_rejected(self):
        evidence = copy.deepcopy(self.evidence)
        evidence["facts"]["portfolio.cumulative_return"] = 1.0
        with self.assertRaises(ValidationError):
            verify_evidence(evidence)

    def test_oversized_reference_schema_is_blocked_before_model_dispatch(self):
        evidence=copy.deepcopy(self.evidence)
        evidence['facts'].update({f'unit.reference.{index}':index for index in range(901)})
        evidence.pop('evidence_sha256')
        evidence['evidence_sha256']=canonical_hash(evidence)
        with self.assertRaisesRegex(ValidationError,'Too many evidence IDs'):
            bind_schema(ROOT/'plugins/fundpilot','research',evidence)

    def test_valid_research_handoff(self):
        self.assertEqual(check_research(self.evidence, self.research())["claims"], 1)

    def test_schema_restricts_refs_to_frozen_fact_ids(self):
        schema = bind_schema(ROOT / "plugins/fundpilot", "review", self.evidence)
        items = schema["properties"]["findings"]["items"]["properties"]["evidence_ids"]["items"]
        self.assertEqual(set(items["enum"]), set(self.evidence["facts"]))
        self.assertIn("portfolio.observations", items["enum"])

    def test_unknown_reference_missing_disclosure_or_real_status_rejected(self):
        mutations = [lambda r: r["claims"][0].update(evidence_ids=["made-up"]),
                     lambda r: r.update(missing_data=[]),
                     lambda r: r.update(status="READY_TO_INVEST"),
                     lambda r: r.update(as_of_date="2099-01-01"),
                     lambda r: r["fund_selection"][0].update(fund_id="REAL_FUND")]
        for mutation in mutations:
            research = self.research()
            mutation(research)
            with self.subTest(research=research), self.assertRaises(ValidationError):
                check_research(self.evidence, research)

    def test_stale_review_does_not_match_changed_file_digest(self):
        with self.assertRaises(ValidationError):
            check_review(self.evidence, self.research(), self.review(), "changed-file-digest")

    def test_blocking_finding_cannot_pass(self):
        review = self.review()
        review["findings"] = [{"id": "R1", "severity": "blocking", "area": "costs",
                               "message": "Unsupported net-return claim", "required_change": "Remove unsupported claim",
                               "evidence_ids": ["scope.missing_data"]}]
        with self.assertRaises(ValidationError):
            check_review(self.evidence, self.research(), review, "file-digest")
        review["verdict"] = "requires_changes"
        result = check_review(self.evidence, self.research(), review, "file-digest")
        self.assertFalse(result["human_accepted"])

    def test_missing_review_coverage_and_real_delivery_are_rejected(self):
        review = self.review()
        review["coverage"].pop("rotation")
        with self.assertRaises(ValidationError):
            check_review(self.evidence, self.research(), review, "file-digest")
        review = self.review()
        review["delivery_status"] = "ACCEPTED"
        with self.assertRaises(ValidationError):
            check_review(self.evidence, self.research(), review, "file-digest")

    def test_completed_review_still_has_no_human_approval(self):
        result = check_review(self.evidence, self.research(), self.review(), "file-digest")
        self.assertEqual(result["review_structure"], "passed")
        self.assertFalse(result["human_accepted"])


class RotationTests(unittest.TestCase):
    def fixture(self):
        data = json.loads((ROOT / "data/synthetic/sectors.json").read_text(encoding="utf-8"))
        n = len(data["dates"])
        data["benchmark"]["values"] = [100.0] * n
        data["sectors"] = [{"id": "UP", "name": "Up", "values": [100 * 1.01 ** i for i in range(n)]},
                           {"id": "DOWN", "name": "Down", "values": [100 * 0.99 ** i for i in range(n)]}]
        return data

    def run_fixture(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sectors.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return sector_rotation(path)

    def test_known_momentum_ranks_and_watchlist(self):
        result = self.run_fixture(self.fixture())
        up, down = result["sectors"]
        self.assertEqual(up["sector_id"], "UP")
        self.assertAlmostEqual(up["momentum_21"], 1.01 ** 21 - 1)
        self.assertEqual(up["relative_strength_score"], 100)
        self.assertTrue(up["watchlist_eligible"])
        self.assertEqual(down["relative_strength_score"], 0)
        self.assertFalse(down["watchlist_eligible"])

    def test_previous_rank_ignores_later_price_moves(self):
        data = self.fixture()
        # A sharp decline after the comparison date reverses the current rank only.
        prices = data["sectors"][0]["values"]
        prices[-21:] = [prices[-22] * .01] * 21
        result = self.run_fixture(data)
        self.assertEqual(result["prior_rank_date"], data["dates"][-22])
        up = next(row for row in result["sectors"] if row["sector_id"] == "UP")
        self.assertEqual((up["prior_rank"], up["rank"]), (1, 2))

    def test_ties_do_not_favor_an_alphabetic_sector(self):
        data = self.fixture()
        for sector in data["sectors"]:
            sector["values"] = [100] * len(data["dates"])
        results = self.run_fixture(data)["sectors"]
        self.assertEqual([row["relative_strength_score"] for row in results], [50, 50])
        self.assertTrue(all(not row["watchlist_eligible"] for row in results))

    def test_future_date_raw_nav_and_short_history_block_rotation(self):
        mutations = [lambda d: d.update(as_of_date="2099-01-01"),
                     lambda d: d.update(series_kind="unit_nav"),
                     lambda d: d.update(dates=d["dates"][-100:]),
                     lambda d: d["sectors"][0]["values"].__setitem__(0, float("nan"))]
        for mutation in mutations:
            data = self.fixture()
            mutation(data)
            with self.subTest(data_kind=data.get("series_kind")), self.assertRaises(ValidationError):
                self.run_fixture(data)


if __name__ == "__main__":
    unittest.main()
