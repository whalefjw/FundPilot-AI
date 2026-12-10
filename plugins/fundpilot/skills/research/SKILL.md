---
name: research
description: "Use FundPilot in a selected local workspace to research fund choices and allocation with Python evidence, sector context and independent review."
---

使用本 Skill 时向用户说明正在使用 FundPilot。读取 [角色合同](../../references/roles.md)、[产品范围](../../references/product-scope.md) 和 [工具调用顺序](../../references/tool-guide.md)。

确认用户指定的 FundPilot 工作区和研究截至日期。不得默认将示例客户当作真实用户。当前工具仅支持模拟数据；真实选基请求若缺适配数据，明确不足并保留研究计划，不伪造推荐。

按 prepare → research-prompt → 生成研究 → check-research → 新上下文 Critic → check-review 顺序执行。现有计算必须通过 Python 工具；模型分析重点为同类选择、市场与板块证据、配置权衡及失效条件。研究结构见 [research schema](../../schemas/research.schema.json)。

独立审核必须是全新上下文中的实际模型调用。不要在同一段回答里“扮演审核者”并声称独立。宿主不能隔离上下文时，记录审核未完成。不要自行创建用户可见新聊天；在明确授权的运行方式内使用本机新 Codex 进程或宿主支持的隔离任务。

检查失败时停在草稿状态，指出需要修复的字段；不绕过检查或修改验收规则。运行预算、自动修复和恢复由后续 Controller 提供，本 Skill 不声称已经实现它们。
