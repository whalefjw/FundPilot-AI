"""Render the exact, validated research/review artifacts into a readable report."""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fundpilot.cli import sha256
from fundpilot.research import check_review, write_new
from fundpilot.validation import load_json


def render(folder):
    evidence = load_json(folder / "evidence.json")
    research = load_json(folder / "research.json")
    review = load_json(folder / "review.json")
    check_review(evidence, research, review, sha256(folder / "research.json"))
    lines = ["# FundPilot 第三步：Codex 研究与独立审核演示", "",
             "**仅为模拟数据研究；不是给真实个人投资者的配置建议，也没有人工验收。**", "",
             f"研究截至日期：{evidence['as_of_date']}。模型执行与上下文隔离证据请核对 session-record.json；仅有 JSON 文件不能证明实际模型调用。", "",
             "## 客户需求与适配", "", research["client_fit"], "",
             "## 市场与板块轮动", "", research["market_view"], "", research["rotation_view"], "",
             "## 基金同类比较与备选", ""]
    for item in research["fund_selection"]:
        lines += [f"### {item['fund_id']}", "", item["assessment"], "",
                  "证据：" + ", ".join(f"`{ref}`" for ref in item["evidence_ids"]), ""]
    lines += ["## 配置解释", "", research["allocation_view"], "", "## 主张与量化证据", ""]
    for claim in research["claims"]:
        lines += ["- " + claim["text"], "  证据：" + ", ".join(f"`{ref}`" for ref in claim["evidence_ids"])]
    lines += ["", "## 独立 Critic", "",
              f"结论：`{review['verdict']}`；交付状态：`{review['delivery_status']}`。", "", review["summary"], ""]
    for area, assessment in review["coverage"].items():
        lines += [f"- **{area}**：{assessment}"]
    lines += ["", "### 审核问题", ""]
    if not review["findings"]:
        lines += ["未列出问题。这不构成真实投资交付批准。", ""]
    for finding in review["findings"]:
        lines += [f"- **{finding['id']} / {finding['severity']} / {finding['area']}**：{finding['message']}",
                  f"  修复要求：{finding['required_change']}"]
    lines += ["", "## 缺失数据", "", *[f"- {item}" for item in research["missing_data"]],
              "", "## 方法与范围局限", "", *[f"- {item}" for item in research["limits"]],
              "", "## 版本对应", "",
              f"冻结证据：`{evidence['evidence_sha256']}`。", "",
              f"研究文件：`{review['research_sha256']}`。", "",
              "原始 evidence.json、research.json、review.json 与独立会话摘要同目录保存。",
              "代码检查验证结构、引用和版本；自然语言的判断仍需独立审核和人工复核。"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--folder", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    write_new(args.output, render(args.folder))
    print(f"Saved: {args.output}")
