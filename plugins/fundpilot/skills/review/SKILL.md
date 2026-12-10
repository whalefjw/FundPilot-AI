---
name: review
description: "Independently audit a frozen FundPilot research artifact in a fresh context against calculations, selection, rotation, allocation and client suitability evidence."
---

本 Skill 必须在未参与生成的新上下文中执行。读取 [Critic 提示词](../../prompts/critic.md)、[review schema](../../schemas/review.schema.json) 及 [工具指南](../../references/tool-guide.md)。输入是冻结证据、准确研究文件与其哈希；不给生成者隐藏推理或自评投票权。

对八个领域逐项评估，核查引用是否支持文本、遗漏的负面事实、费用和持仓未知项、轮动过度推断和客户约束。每项问题附证据与可执行修复要求。检查 blocking 与 verdict 一致性。

输出通过 check-review 只说明结构、引用及版本对齐；不能代替金融判断、实际模型隔离或用户验收。模拟结果始终为 DEMO_ONLY_NOT_FOR_REAL_INVESTMENT。不要修改研究或批准真实交付。
