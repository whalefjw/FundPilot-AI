"""Export the single known step 14 course fixture, excluding private runs and raw sessions."""
import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fundpilot import __version__
from fundpilot.cli import sha256
from fundpilot.html_report import render_html
from fundpilot.plan_assets import TABLE_STYLE
from fundpilot.personal_plan import build_plan, reference_study
from fundpilot.research import check_research, check_review, verify_evidence
from fundpilot.sources import dump_json


def read(path):
    return json.loads(path.read_bytes())


def require(ok):
    if not ok:
        raise ValueError("Only an unchanged, independently reviewed step 14 course fixture may be exported")


def export_example(folder):
    fixture = ROOT / "examples/requests/account-verification.json"
    state = read(folder / "state.json")
    require(state["intake"] == read(fixture) and state["intake"]["is_fictional"] is True)
    require(state["status"] == "AWAITING_HUMAN")
    sessions = state["verified_final_sessions"]
    require([s["role"] for s in sessions] == ["research","critic"])
    require(len(set(s["thread_id"] for s in sessions)) == 2)
    expected = {"html":"report.html","report":"report.md","plan":"plan.json","evidence":"evidence.json",
                "research":"research.json","review":"review.json"}
    files = {}
    for key, name in expected.items():
        src = Path(state["artifacts"][key]).resolve()
        require(folder in src.parents and src.name == name)
        require(sha256(src) == state["delivery_hashes"][key])
        files[name] = src
    require([s["output_sha256"] for s in sessions] ==
            [sha256(files[name]) for name in ("research.json","review.json")])
    e, research, review = (read(files[name]) for name in ("evidence.json","research.json","review.json"))
    verify_evidence(e)
    check_research(e, research)
    check_review(e, research, review, sha256(files["research.json"]))
    require(review["verdict"] == "no_blocking_findings")
    require(e["request"]["is_fictional"] is True)
    require(e["request"]["original_request_text"] == state["intake"]["original_request_text"])
    previous = read(ROOT / "examples/outputs/step12/evidence.json")
    verify_evidence(previous)
    previous["calculations"]["core_version"] = __version__
    require({k:v for k,v in previous.items() if k!="evidence_sha256"} ==
            {k:v for k,v in e.items() if k!="evidence_sha256"})
    study = reference_study(ROOT)
    require(study and read(files["plan.json"]) == build_plan(e,study))
    page = render_html(e,research,review,study=study)
    original = files["report.html"].read_bytes()
    # This fixture was reviewed before the phone table adjustment. Permit only
    # that precise layout addition and retain the original delivery digest.
    require(page.encode() == original or
            (page.count(TABLE_STYLE)==1 and page.replace(TABLE_STYLE,"",1).encode()==original))
    out = ROOT / "examples/outputs/step14"
    out.mkdir(exist_ok=True)
    for name, src in files.items():
        if name == "report.html":
            (out/name).write_bytes(page.replace("\n    \n","\n\n").encode())
        else:
            shutil.copyfile(src,out/name)
    dump_json(out/"execution-record.json",dict(
        source_version=__version__,status=state["status"],human_accepted=False,
        round=state["round"],calls=state["calls"],input_fingerprint=state["fingerprint"],
        plan_id=state["plan_id"],strategy_id=state["strategy_id"],
        verified_final_sessions=sessions,evidence_sha256=e["evidence_sha256"],
        reviewed_html_sha256=state["delivery_hashes"]["html"],
        table_style_added=page.encode()!=original, empty_lines_trimmed=True,
        delivery_hashes={**state["delivery_hashes"], "html":sha256(out/"report.html")}))
    print("Verified reviewed course output, HTML content except documented table CSS, strategy, plan, and delivery hashes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run",type=Path)
    export_example(parser.parse_args().run.resolve())
