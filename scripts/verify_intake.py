"""Actual Codex check of the installed intake instructions, without starting research."""

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fundpilot.sources import dump_json
from fundpilot.cli import sha256


def main():
    plugin = Path(sys.argv[1]).resolve()
    skill = plugin / "skills/start/SKILL.md"
    folder = ROOT / "runs/intake-verification-041"
    folder.mkdir(parents=True, exist_ok=False)
    fields = {key: {"type": ["number", "null"]} for key in (
        "capital", "investment_horizon_years", "liquidity_reserve_ratio",
        "historical_drawdown_review_threshold", "max_single_fund_weight")}
    fields.update(risk_preference={"type": ["string", "null"]},
                  missing_fields={"type": "array", "items": {"type": "string"}})
    item = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
    schema = {"type": "object", "properties": {"complete": item, "incomplete": item},
              "required": ["complete", "incomplete"], "additionalProperties": False}
    dump_json(folder / "schema.json", schema)
    cases = {"complete": "课程验证案例：10万元，投资5年，中等风险，5%应急资金，历史回撤15%时复核，单只基金最多30%。",
             "incomplete": "课程验证案例：帮我选基金，投资5年。"}
    prompt = ("This is a narrowly scoped verification of the installed FundPilot intake Skill. "
              "Apply its extraction/missing-field rules to both cases below. Return only the schema JSON. "
              "Do not run tools, write files, start research, or invent missing customer values. "
              "The missing_fields list uses the exact intake field names. "
              "The optional single-fund cap may use the disclosed company rule.\nSKILL:\n"
              + skill.read_text(encoding="utf-8") + "\nCASES:\n" + json.dumps(cases, ensure_ascii=False))
    output = folder / "result.json"
    executable = shutil.which("codex.cmd") if sys.platform == "win32" else shutil.which("codex")
    with (folder / "events.jsonl").open("w", encoding="utf-8") as events, (folder / "stderr.log").open("w", encoding="utf-8") as errors:
        result = subprocess.run([executable, "exec", "--ephemeral", "--sandbox", "read-only", "-C", str(ROOT),
                                 "--output-schema", str(folder / "schema.json"), "--output-last-message", str(output), "--json", "-"],
                                input=prompt.encode("utf-8"), stdout=events, stderr=errors, timeout=180,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode:
        raise RuntimeError("Actual Codex intake check failed; inspect saved logs")
    actual = json.loads(output.read_text(encoding="utf-8"))
    expected = {"capital": 100000, "investment_horizon_years": 5, "risk_preference": "moderate",
                "liquidity_reserve_ratio": .05, "historical_drawdown_review_threshold": .15,
                "max_single_fund_weight": .30, "missing_fields": []}
    assert actual["complete"] == expected, actual
    missing = {"capital", "risk_preference", "liquidity_reserve_ratio", "historical_drawdown_review_threshold"}
    assert set(actual["incomplete"]["missing_fields"]) == missing, actual
    assert all(actual["incomplete"][key] is None for key in missing), actual
    trace = [json.loads(line) for line in (folder / "events.jsonl").read_text(encoding="utf-8").splitlines() if line.startswith("{")]
    sessions = [row["thread_id"] for row in trace if row.get("type") == "thread.started"]
    assert len(sessions) == 1 and any(row.get("type") == "turn.completed" for row in trace)
    dump_json(ROOT / "evidence/step4/intake-check.json", {"verification_only": True, "ui_trigger_tested": False,
        "method": "actual Codex extraction using installed Skill instructions; no research or client defaults",
        "skill_sha256": sha256(skill), "cases": cases, "actual": actual, "thread_id": sessions[0],
        "result_sha256": sha256(output), "passed": True})
    print("Actual intake extraction passed: complete request and missing-field request")


if __name__ == "__main__":
    main()
