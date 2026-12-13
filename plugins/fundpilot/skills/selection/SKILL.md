---
name: selection
description: "Compare mutual funds within their peer groups using computed evidence, costs, exposure, manager/style information and explicit missing-data disclosures."
---

读取 [角色合同](../../references/roles.md) 与 [产品范围](../../references/product-scope.md)。引用 prepare 的 fund.* 证据，比较同类基金和备选，说明收益与风险的权衡。

指数产品进一步需要跟踪质量、成本、规模和申赎状态；主动产品需要风格、经理、持仓和同类稳定性。缺失的信息标记未知，不仅按近一年收益排序。A/C 等份额独立比较费用，避免同基金重复暴露。

行业轮动是输入之一；基金名称不足以证明行业暴露。禁止用模拟基金给真人形成购买清单。输出保持候选研究状态，交给 Allocation 与独立 Critic。

使用 career.scope、career.代码、peers.代码。逐个列示现任经理任职的其他产品、已结束区间、共管、回撤和证据不足。产品任职业绩不能直接归因于经理个人。平台任职回报与首末可用净值复算分开，不在区间外截取更好看的成绩。费率或回撤差距小要如实说明。核对同一窗口中未入选者胜出的反例、赎回和申购限制。新增对照不改变战略名单，发现原候选双重落后时说明重新评估条件。
