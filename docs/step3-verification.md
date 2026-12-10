# 第三步验证记录

日期：2026-12-10。宿主：Codex CLI 0.171.0；本地插件：fundpilot 0.2.1；计算环境：Python 3.9.18。

## 插件与离线工具

- 已注册仓库本地目录 `fundpilot-local`，已安装并启用 `fundpilot@fundpilot-local`。
- JSON 与 YAML 已实际解析；六个 Skills 的名称、引用路径及元数据有效，引用都位于插件内。
- 安装缓存中的 31 个源文件与插件源目录逐字节一致。runtime 的哈希与 `src/fundpilot/` 一致；未直接编辑安装缓存。
- 从已安装插件的入口实际调用 prepare，输出与工作区工具相同。后来补充的证据绑定 schema 和 runtime 也已随插件更新。
- 39 项离线测试通过，包括原有 27 项和新增研究/轮动检查。新增检查覆盖冻结证据篡改、引用不存在、缺失披露、旧审核哈希、必修问题与结论冲突、遗漏审核领域、真实交付状态、相对强弱手算和同分处理。

临时 YAML 解析器仅安装到被忽略的 `tmp/authoring-deps/`，不修改系统环境，也不是核心运行依赖。

## 实际模型调用与审核

研究与 Critic 均使用独立的新 Codex 进程，`--ephemeral --sandbox read-only`，没有复用研究者隐藏上下文。最终两次调用的 thread_id 不同，均有 turn.completed 事件。

模型选择沿用本机 Codex 默认配置；CLI JSON 事件没有给出可核实的后端模型 ID，不能据此编造精确模型版本。宿主版本、输出及事件摘要哈希、使用量和会话隔离记录保存在 [session-record.json](../examples/outputs/step3/session-record.json)。同模型新上下文不消除所有相关偏差，最终仍需人判断。

### 第一轮：保留失败证据

真实研究会话生成 15 条主张并比较 7 只虚构基金。独立 Critic 指出样本区间与年化口径披露不足，但其一条引用不符合 facts ID 约定。代码返回 `Critic cited unknown evidence`，该审核未通过交接检查。

原始输入、研究、审核、会话摘要和失败原因保存在 [rejected-attempt](../evidence/step3/rejected-attempt/validation.json)，没有手工改写审核稿来绕过检查。

### 修正与重新运行

将原本已经存在于计算结果中的样本起止日期、观测数、收益期数及年化因子补入可引用事实字典；提示词要求明确样本口径；运行时 schema 将引用枚举绑定到冻结 facts。之后重新冻结证据，用新的真实研究和 Critic 会话复核，保留原先产物。

最终研究含 15 条主张，比较 7 只虚构基金；独立 Critic 覆盖 8 个领域，未发现模拟范围内的必修错误。check-review 返回：

```json
{
  "review_structure": "passed",
  "verdict": "no_blocking_findings",
  "delivery_status": "DEMO_ONLY_NOT_FOR_REAL_INVESTMENT",
  "human_accepted": false
}
```

### 保存的实际成果

- [中文研究与独立审核报告](../examples/outputs/step3/report.md)
- [冻结证据](../examples/outputs/step3/evidence.json)
- [实际模型研究输出](../examples/outputs/step3/research.json)
- [实际 Critic 输出](../examples/outputs/step3/review.json)
- [代码交接检查](../examples/outputs/step3/validation.json)

中文报告从经过审核的结构化输出派生，第四步还需对最终交付内容本身实施版本锁定与验收；当前不能将派生排版视为已具备完整交付门禁。

## AKShare 单独实测

未使用付费 Key，未升级已安装的 AKShare 1.18.88；每个请求子进程有 45 秒上限：

| 项目 | 结果 |
| --- | --- |
| 000001 单位净值历史 | 成功，6062 条；样例最新日期 2026-12-09 |
| 801080 申万指数日历史 | 成功，6506 条；样例最新日期 2026-12-09 |
| 全基金基本信息列表 | 超时 |
| 东财半导体板块历史 | ProxyError |

实际返回摘要见 [akshare-live.json](../evidence/step3/akshare-live.json)。这证明部分端点可取数，不证明收益口径、全部基金覆盖或未来可用性。真实净值及指数尚未接入模拟研究主流程。

## GitHub

第一、二阶段的 `0328ea8` 和 `47a965f` 已推送到 [项目仓库](https://github.com/whalefjw/FundPilot-AI)，并通过 `ls-remote` 核对远程 main 已包含第二阶段完整提交。没有强推或重写历史。
