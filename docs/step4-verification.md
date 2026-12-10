# 第四步实际验证记录

验证日期2026-12-10，Windows / Python3.9.18 / FundPilot0.4.1。所有归档客户参数都是明确标记的课程验证需求；基金、行业及宏观资料是真实数据。没有把课程参数当作当前用户的情况，没有执行交易或人工接受。

## 真实资料及来源检查

已完整阅读用户的AKShare诊断report。原文件哈希和结论见 [数据清单](../evidence/step4/data-inventory.json)。基金列表在用户诊断中成功，推翻了将第三步超时解释为永久失败的假设；行业与基准改用同花顺/新浪，第三方估值403后改用中证官网PDF。

当前快照 `data/real/2026-12-10-v2` 有13基金、90行业、622个封存文件，基金共同日期954个；旧11基金快照保留。原始响应、参数、时间和SHA可检查。中证PDF已渲染人工查看，再核对提取字段；分红“每10份”已按单位换算。未知费用和持仓缺口没有填零。

## 完整流程实际运行

从**已安装缓存中的插件**调用工具，而非只在源码里验证：

```powershell
python C:/Users/35574/.codex/plugins/cache/fundpilot-local/fundpilot/0.4.1/scripts/fundpilot_tools.py start --project-root D:/kimi-projects/FundPilot-AI --run-dir D:/kimi-projects/FundPilot-AI/runs/real-verification-v041 --snapshot D:/kimi-projects/FundPilot-AI/data/real/2026-12-10-v2 --request D:/kimi-projects/FundPilot-AI/examples/requests/verification_request.json
```

结果：1轮、2次实际Codex调用，研究与Critic分别为全新的会话；最终 `AWAITING_HUMAN`。Critic结论 `no_blocking_findings`，0条必修问题、0条warning。程序随后冻结精确文件。模型审核的边界包括不能从本次提供的汇总证据独立重算底层波动与回撤，数学公式另由代码测试验证。

[报告](../examples/outputs/step4/report.md)、[研究](../examples/outputs/step4/research.json)、[审核](../examples/outputs/step4/review.json)、[证据](../examples/outputs/step4/evidence.json)、[实际调用及交付哈希](../examples/outputs/step4/execution-record.json)均已归档。完整模型事件日志留在忽略的runs中，不上传账户日志。

报告如实指出050025暂停申购，受影响15%目标资金保留客户现金；限额不等于购买许可，临时现金路径并未套用战略组合历史指标。相关性和公开重叠得到量化，但没有声称已获得完整ETF穿透。

## 需求入口实际检查

`scripts/verify_intake.py` 使用安装后start Skill指令进行一次实际Codex解析验证：完整自然语言案例正确输出10万元、5年、中等风险、5%流动性、15%历史复核阈值和30%单基金上限；不完整案例仅给出5年，其余必需值保持null并列出缺项。

[实际结果](../evidence/step4/intake-check.json)包含Skill哈希、请求、结果和实际会话记录。该检查验证指令下的语言提取，没有声称已自动操纵桌面技能选择器或测试所有可能表述。用户可以通过宿主选择器调用start。

## 恢复和改进证据

第一份真实基线完成研究后，在安全检查点暂停；通过新Python进程resume，保留原研究和证据，调用数从1增长到2，仅新增Critic。最终也是待人工验收。[恢复记录](../evidence/step4/recovery-record.json)保存前后哈希和计数。

基线Critic提出相关性与持仓重叠分析不足；随后加入相关矩阵、同披露期直接重叠、短债候选池扩展及申购条件。新版重新真实调用研究和审核。[改进记录](../evidence/step4/evolution-record.json)保留采纳决定；该实验不证明收益或择时能力提高。

## 自动检查

执行 `python -m unittest discover -s tests -q`：**58项通过**。覆盖手算收益、回撤、样本波动、权重和舍入；冻结引用与审核版本；轮动规则；持久调用预算；有限修复；锁、暂停恢复、取消、输入及报告篡改拦截；显式人工接受；相关性恒等/反向/零方差；不同披露期不能混算；缺数据不能按零；真实分红和申购状态；保守档单基金上限；缺失客户参数和未支持约束。

Controller单元测试中的模型替身仅存在于tests，生产工具没有mock响应选项。最初模拟数据保留作数学和历史流程测试，不作为真实投资结论依据。

另发现Git自动换行会改变原始网页响应字节；已将`.raw`和`.pdf`标记为binary并重新存入索引，保持源文件原样。逐个读取暂存Git对象验证1218个快照文件，全部符合原封存SHA256，见 [字节一致性记录](../evidence/step4/git-byte-integrity.json)。没有为了通过哈希而改写数据或封存清单。

## 更新取数边界

新取数入口已加入官方PDF与行业即时总览。一次实际盘中更新返回90行、89个唯一行业，代码拒绝重复与缺失，未覆盖完整快照。已有快照检查为90个唯一行业。复现新数据应在收盘后使用新目录；不能通过删除重复行后冒称完整。

仍待完成：真实客户的人工验收、新日期研究更新对比、扩展场景和战术验证、最终身份信息与打包检查。上述未完成项不能由本轮一次通过替代。
