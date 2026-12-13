---
name: backtest
description: "历史回测 FundPilot 第十三步固定课程组合。在真实历史数据上比较一次买入、等额定投、分批、行业轮动、防追高、止盈止损及费用敏感性，输出离线 HTML 与交易记录。"
---

请在用户的 FundPilot-AI 项目根目录执行，脚本路径相对于本技能目录解析。每次在 runs 下使用新的输出目录。

```powershell
python -X utf8 <技能目录>/../../scripts/fundpilot_tools.py backtest --project-root . --output runs/backtest-<本次标识>
```

只读取仓库中固定的课程历史数据。若快照缺失或校验失败，不得生成模拟行情补齐。返回 report.html 和 transactions.csv 的绝对路径。先说明行业筛选与科技样本，再比较总收益、年化、最大回撤、费用、现金比例、行情分段和滚动起点。区分未触发的规则与效果不佳的规则，交代固定标的、代理行业和非独立样本的偏差。不得代入用户持仓、直接调参、承诺收益或下单。个人配置另走 allocation。
