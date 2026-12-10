---
name: selection
description: "Compare mutual funds within their peer groups using computed evidence, costs, exposure, manager/style information and explicit missing-data disclosures."
---

读取 [角色合同](../../references/roles.md) 与 [产品范围](../../references/product-scope.md)。引用 prepare 的 fund.* 证据，比较同类基金和备选，说明收益与风险的权衡。

指数产品进一步需要跟踪质量、成本、规模和申赎状态；主动产品需要风格、经理、持仓和同类稳定性。缺失的信息标记未知，不仅按近一年收益排序。A/C 等份额独立比较费用，避免同基金重复暴露。

行业轮动是输入之一；基金名称不足以证明行业暴露。禁止用模拟基金给真人形成购买清单。输出保持候选研究状态，交给 Allocation 与独立 Critic。
