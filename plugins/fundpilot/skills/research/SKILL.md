---
name: research
description: "Use FundPilot in a selected local workspace to research fund choices and allocation with Python evidence, sector context and independent review."
---

使用本 Skill 时向用户说明正在使用 FundPilot。读取 [角色合同](../../references/roles.md)、[产品范围](../../references/product-scope.md) 和 [工具调用顺序](../../references/tool-guide.md)。

确认工作区和研究截至日期，优先使用 start 入口收集本次需求，并读取 [真实工作流](../../references/live-workflow.md)。正式入口使用已封存真实数据；不足时补采或停止，禁止模拟回退。

Controller 按真实证据 → 研究 → 代码 Gate → 新上下文 Critic → 代码 Gate → 待人工验收执行。按预算修复并保留失败记录；计算使用 Python，模型负责解释同类选择、市场与板块、配置权衡。结构见 [research schema](../../schemas/research.schema.json)。

独立审核必须是全新上下文中的实际模型调用。不要在同一段回答里“扮演审核者”并声称独立。宿主不能隔离上下文时，记录审核未完成。不要自行创建用户可见新聊天；在明确授权的运行方式内使用本机新 Codex 进程或宿主支持的隔离任务。

检查失败时由 Controller 在预算内修复；耗尽即停止。不得绕过检查或修改验收规则，不能手工编辑状态来模拟恢复或验收。
