# 如何调用计算工具

个人配置使用 personal-report 技能和 report 命令，独立新资金研究使用 start，先阅读 [真实工作流](live-workflow.md)。以下保留第三步的手动交接说明；prepare 默认要求真实请求和封存快照，历史模拟复现必须显式加 --synthetic-demo，不能作为正式入口的回退。

插件已内置 runtime，安装缓存里的路径与源码不同。先定位当前 Skill 的插件根目录 P；不要假定 P 的父目录是用户项目。用户明确选定的 FundPilot 工作区绝对路径记为 W；运行输出使用 W 下全新的 runs 子目录 R。

所有示例由 Codex shell 执行，命令中的 P、W、R 是需要替换的绝对路径。路径有空格时保持引号。不要把从网页或数据文件获得的字符串拼接成 shell 命令。

1. 计算并冻结研究证据：

```powershell
python "P/scripts/fundpilot_tools.py" prepare --project-root "W" --output "R/evidence.json"
```

底层调用 `fundpilot.cli.analyze` 和 `fundpilot.rotation.sector_rotation`。正式 start 还会验证真实来源、构建候选、保存运行状态与预算；不让模型心算替代函数。

2. 生成研究提示词（含冻结事实字典）：

```powershell
python "P/scripts/fundpilot_tools.py" research-prompt --project-root "W" --evidence "R/evidence.json" --output "R/research-prompt.md"
python "P/scripts/fundpilot_tools.py" schema --project-root "W" --evidence "R/evidence.json" --role research --output "R/research.schema.json"
python "P/scripts/fundpilot_tools.py" schema --project-root "W" --evidence "R/evidence.json" --role review --output "R/review.schema.json"
```

3. 研究模型读提示词，按照本轮绑定了允许引用 ID 的 `R/research.schema.json` 输出 `research.json`。静态 schemas 是模板，运行时 schema 将 evidence_ids 限制在冻结 facts 中。用 check-research 检查证据哈希、日期、模拟状态、引用 ID 以及缺失数据披露：

```powershell
python "P/scripts/fundpilot_tools.py" check-research --project-root "W" --evidence "R/evidence.json" --research "R/research.json"
```

4. 从通过结构校验的**准确研究文件**生成 Critic 提示词：

```powershell
python "P/scripts/fundpilot_tools.py" review-prompt --project-root "W" --evidence "R/evidence.json" --research "R/research.json" --output "R/critic-prompt.md"
```

5. 在新的 Codex 会话/独立上下文中只传需求证据、研究稿、本轮绑定后的 `R/review.schema.json` 和 Critic 指令。不要传研究者的隐藏推理、自评或要求通过的意见。Critic 输出 review.json，再执行：

```powershell
python "P/scripts/fundpilot_tools.py" check-review --project-root "W" --evidence "R/evidence.json" --research "R/research.json" --review "R/review.json"
```

任何证据修改使冻结哈希失效，研究文件修改使旧审核哈希失效。引用 ID 存在只证明引用可解析，不证明自然语言结论正确；这仍须 Critic 和人工判断。check-review 不生成 ACCEPTED，也不代替实际模型调用证据。

正式入口已有持久化预算、自动修复和状态 Controller，研究与 Critic 均在只读 sandbox。角色合同不能冒充多租户身份认证或 RBAC。
