"""Deterministic rendering of the exact reviewed structured research."""


def render(evidence, research, review):
    real = evidence["data_kind"] == "real"
    lines = ["# FundPilot 基金选择与资产配置研究", "",
             "数据：真实公开数据。" if real else "数据：历史模拟演示。",
             "状态：独立审核后的待人工验收草稿；不执行交易。", "",
             f"研究快照日期：{evidence['as_of_date']}。", ""]
    for title, key in (("客户需求与适配", "client_fit"), ("市场环境", "market_view"),
                       ("板块轮动", "rotation_view"), ("配置方案与备选", "allocation_view")):
        lines += ["## " + title, "", research[key], ""]
    lines += ["## 基金比较", ""]
    for item in research["fund_selection"]:
        lines += ["### " + item["fund_id"], "", item["assessment"], "",
                  "证据：" + ", ".join(f"`{ref}`" for ref in item["evidence_ids"]), ""]
    lines += ["## 主张与依据", ""]
    for claim in research["claims"]:
        lines += ["- " + claim["text"], "  证据：" + ", ".join(f"`{ref}`" for ref in claim["evidence_ids"])]
    lines += ["", "## 独立审核", "", review["summary"], "", "结论：" + review["verdict"], ""]
    for area, assessment in review["coverage"].items():
        lines += [f"- **{area}**：{assessment}"]
    for finding in review["findings"]:
        lines += [f"- {finding['severity']}：{finding['message']}；{finding['required_change']}"]
    lines += ["", "## 数据和方法局限", "", *["- " + item for item in research["limits"]],
              "", "## 仍需补充或另行核对", "", *["- " + item for item in research["missing_data"]],
              "", "冻结证据：`" + evidence["evidence_sha256"] + "`。", "",
              "公开持仓具有披露滞后，行业信号不是收益保证。最终取舍由客户和产品负责人决定。"]
    return "\n".join(lines) + "\n"
