"""Test the installed natural-language skill with non-client, out-of-example cases."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(plugin, destination):
    sys.path.insert(0, str(plugin / "runtime"))
    from fundpilot.cli import sha256
    from fundpilot.controller import model_environment
    from fundpilot.real_research import normalize_request
    from fundpilot.sources import dump_json

    skill = plugin / "skills/personal-report/SKILL.md"
    if not skill.is_file():
        skill = plugin / "skills/start/SKILL.md"
    instructions = plugin / "references/personal-plan.md"
    cases = {
        "complete": "课程测试。总资产46万，负债6万，手上现金18万，另持有000051市值2万和006409市值一万元。应急留4万，这次预留还本2万，其他支出3万。剩余现金最多再投7万，投4年，进取型，亏1.2万时复核。",
        "partial": "我总资产30万元，中等风险，想配置5年，其他情况还没说。"
    }
    example = json.loads((ROOT / "examples/requests/account-verification.json").read_bytes())
    cases["course"] = example["original_request_text"]
    def obj(fields):
        return dict(type="object", properties=fields, required=list(fields), additionalProperties=False)
    fields = {k: {"type": ["number", "null"]} for k in (
        "total_assets", "liabilities", "cash", "emergency", "debt_due", "planned_spending",
        "cash_limit", "loss_budget", "investment_horizon_years")}
    fields.update(risk_preference={"type": ["string", "null"]},
                  holdings={"type": ["array", "null"], "items": obj({"code": {"type":"string"}, "value":{"type":"number"}})})
    prompt = ("Verify only the installed intake instructions below. No tools or files. Do not run the workflow. "
              "Extract each case into the flat schema in yuan. Unknown fields must be null. Keep stated risk before applying caps.\n"
              + skill.read_text(encoding="utf8") + "\n" + instructions.read_text(encoding="utf8")
              + "\nTEST CASES\n" + json.dumps(cases, ensure_ascii=False))
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary)
        schema, out = folder/"schema.json", folder/"result.json"
        dump_json(schema, obj({k:obj(fields) for k in cases}))
        exe = shutil.which("codex.cmd" if sys.platform == "win32" else "codex")
        result = subprocess.run([exe,"exec","--ephemeral","--sandbox","read-only","-C",str(ROOT),
                                "--output-schema",str(schema),"--output-last-message",str(out),"--json","-"],
                                input=prompt.encode(), capture_output=True, env=model_environment(), check=True,
                                timeout=180, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        events = [json.loads(s) for s in result.stdout.splitlines() if s.startswith(b"{")]
        assert any(e.get("type")=="turn.completed" for e in events)
        actual = json.loads(out.read_bytes())
        raw = dict(actual["complete"])
        positions = raw.pop("holdings")
        assert len(positions)==2
        years, risk = raw.pop("investment_horizon_years"), raw.pop("risk_preference")
        raw["holdings"] = {item["code"]:item["value"] for item in positions}
        assert raw == dict(total_assets=460000, liabilities=60000, cash=180000, emergency=40000,
                           debt_due=20000, planned_spending=30000, cash_limit=70000, loss_budget=12000,
                           holdings={"000051":20000,"006409":10000}), actual
        assert (years, risk)==(4,"growth")
        assert {k:v for k,v in actual["partial"].items() if v is not None} == dict(
            total_assets=300000, risk_preference="moderate", investment_horizon_years=5), actual
        course = dict(actual["course"])
        assert course.pop("investment_horizon_years") == example["investment_horizon_years"]
        assert course.pop("risk_preference") == example["risk_preference"]
        assert course.pop("cash_limit") is None
        course["holdings"] = {row["code"]:row["value"] for row in course["holdings"]}
        assert course == example["account"], course
        request = normalize_request(dict(is_fictional=True, account=raw, risk_preference=risk,
                                         investment_horizon_years=years, original_request_text=cases["complete"]))
        assert request["capital"]==100000 and request["effective_risk"]=="moderate"
        dump_json(destination, dict(verification_only=True, passed=True, ui_trigger_tested=False,
                  skill_sha256=sha256(skill), guide_sha256=sha256(instructions), cases=cases, actual=actual,
                  result_sha256=sha256(out), capital=request["capital"], horizon_tier=request["effective_risk"]))
        print("Installed account intake passed. Incomplete fields remained unknown.")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]))
