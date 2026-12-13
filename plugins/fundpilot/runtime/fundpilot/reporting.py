"""Deterministic rendering of the exact reviewed structured research."""


def render(evidence, research, review):
    real = evidence["data_kind"] == "real"
    lines = ["# FundPilot 基金选择与资产配置研究", "",
             "数据：真实公开数据。" if real else "数据：历史模拟演示。",
             "状态：独立审核后的待人工验收草稿；不执行交易。", "",
             f"研究快照日期：{evidence['as_of_date']}。", ""]
    if "client.execution" in evidence.get("facts", {}):
        from .html_execution import markdown as execution_markdown
        lines += execution_markdown(evidence["facts"])
    if "client.topups" in evidence.get("facts", {}):
        from .html_account import markdown
        lines += markdown(evidence["facts"])
    for title, key in (("客户需求与适配", "client_fit"), ("市场环境", "market_view"),
                       ("板块轮动", "rotation_view"), ("配置方案与备选", "allocation_view")):
        lines += ["## " + title, "", research[key], ""]
    lines += ["## 基金比较", ""]
    for item in research["fund_selection"]:
        lines += ["### " + item["fund_id"], "", item["assessment"], "",
                  "证据：" + ", ".join(f"`{ref}`" for ref in item["evidence_ids"]), ""]
    execution = evidence.get("facts", {}).get("portfolio.execution_conditions")
    if execution:
        lines += ["## 申购可行性检查（程序生成）", "", "上述权重是研究目标，尚未形成可执行订单。以下信息来自采集时的平台披露，执行前仍需核对官方公告和购买渠道。", ""]
        if execution["barriers"]:
            lines += ["| 基金 | 采集时申购状态 | 披露日限额（元） |", "| --- | --- | --- |"]
            for code, item in execution["barriers"].items():
                lines.append(f"| {code} | {item['source_text']} | {item['published_daily_cap_cny'] if item['published_daily_cap_cny'] is not None else '未披露'} |")
            lines += ["", f"受影响目标权重：{execution['affected_target_weight']:.2%}。暂停申购的部分不得提交申购，限额不得视为允许一次买满。相应新增预算先保留为客户现金，不影响已持有份额，待恢复开放或另行研究、审核替代方案。这里的现金安排尚未纳入上文目标组合历史指标。", ""]
        else:
            lines += ["采集时未发现候选基金的申购限制；这不保证客户渠道当前可买。", ""]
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
