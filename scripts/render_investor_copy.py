"""Re-render a separately named reading copy, preserving the original reviewed files."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from fundpilot.cli import sha256
from fundpilot.html_report import render_html
from fundpilot.research import check_research,check_review,verify_evidence
from fundpilot.validation import load_json,ValidationError
from fundpilot.sources import dump_json


def render(folder):
    record=load_json(folder/"execution-record.json")
    if record["status"]!="AWAITING_HUMAN":
        raise ValidationError("Review incomplete")
    for key,name in (("html","report.html"),("report","report.md"),("research","research.json"),
                     ("review","review.json"),("evidence","evidence.json")):
        if sha256(folder/name)!=record["delivery_hashes"][key]:
            raise ValidationError("Archived input changed: "+name)
    evidence,research,review=(load_json(folder/(part+".json")) for part in ("evidence","research","review"))
    verify_evidence(evidence)
    check_research(evidence,research)
    check_review(evidence,research,review,sha256(folder/"research.json"))
    if review["verdict"]!="no_blocking_findings":
        raise ValidationError("Review has blocking findings")
    target=folder/"investor.html"
    html=render_html(evidence,research,review).replace("</header>",
        '</header><p class="small">阅读版沿用已审核研究稿，补充参考组和产品筛查说明。展示调整经程序核验，仍待人工确认。</p>',1)
    target.write_bytes(html.encode("utf-8"))
    dump_json(folder/"reading-copy.json",dict(sha256=sha256(target),source=record["delivery_hashes"],
        scope="Presentation update only. Original review covers research.json. Human acceptance pending."))
    print(target,sha256(target))


if __name__=="__main__":
    render(Path(sys.argv[1]))
