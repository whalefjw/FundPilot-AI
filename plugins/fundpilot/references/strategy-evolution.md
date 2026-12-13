# 策略进化命令

工作区 W 需要第十三步封存基准和第十六步的复盘 JSON。插件根为 P。默认账户是 personal，课程复盘传 --account course。

```powershell
python -X utf8 "P/scripts/fundpilot_tools.py" strategy propose --project-root "W" --review "W/runs/账本/复盘/review.json"
python -X utf8 "P/scripts/fundpilot_tools.py" strategy evaluate --project-root "W" --id 提案编号
python -X utf8 "P/scripts/fundpilot_tools.py" strategy audit --project-root "W" --id 提案编号
python -X utf8 "P/scripts/fundpilot_tools.py" strategy status --project-root "W"
```

propose 冻结来源摘要、日期、基准数据、规则与回测引擎。evaluate 默认只做两段历史回顾。传 --panel 指向增量面板目录、--snapshot 指向相配套的公开行情目录，可以计算冻结后首 120 个真实共同交易日。当样本足够时，比较标准成本和双倍成本下的收益与最大回撤。audit 在新的只读 Codex 会话审阅测试和方案摘要。

用户明确选择通过前瞻检验及审核的提案后，执行 strategy activate --project-root W --id 提案编号 --confirm。用户明确要求回退时执行 strategy rollback --project-root W --confirm。同一账户用一致的 --account 名称。非默认账户生成个人报告时用 report --strategy-account 指明相同账户。在 runs/strategy-evolution 下查看提案、验证、审阅和管理记录。
