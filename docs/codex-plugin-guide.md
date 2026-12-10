# 第三步：Codex 插件、角色、提示词和 Skills

本项目已确定使用 Codex，本地插件名为 `fundpilot@fundpilot-local`。插件为 Skills 加 Python 工具的组合；不需要 Kimi Code、不引入另一个模型 API 服务，也没有尚不存在的 MCP 服务器。模型调用沿用本机 Codex 的已登录配置。

## 四个概念各管什么

| 概念 | 本项目中的文件 | 作用 |
| --- | --- | --- |
| 角色 | `plugins/fundpilot/references/roles.md` | 界定数据、市场与轮动、基金研究、配置、Critic 的职责和交接 |
| 提示词 | `plugins/fundpilot/prompts/` | 指导本次研究或审核，明确事实引用、未知项和输出要求 |
| Skill | `plugins/fundpilot/skills/*/SKILL.md` | 定义何时触发、先读什么、如何用工具、何时停止 |
| Python 工具 | `src/fundpilot/`，打包进插件的 `runtime/` | 计算、数据检查、冻结哈希、结构化交接校验 |

角色文档是行为合同，不能代替运行时权限。当前真实演示使用两个全新、只读 sandbox 的 Codex 会话：研究会话综合使用生成侧专业指令，另一个会话独立审核。没有声称五个专业角色已各自独立调用模型。

## 按顺序理解一次研究

1. **需求进入。** 明确客户、截至日期和约束。演示客户是虚构的；真实个人需求不能直接套用示例参数。
2. **Data 调工具检查。** prepare 读取需求、候选和数据，调用第二步 `analyze`。日期、数值、权重及类别检查失败就没有有效研究输入。
3. **Market & Rotation 取得代码证据。** 同一个 prepare 调用 `sector_rotation`，生成行业相对强弱和趋势观察。当前示例是模拟总回报指数；并未取得真实市场观点。
4. **Research 比较基金。** 模型拿到冻结 facts 字典，做同类比较，解释取舍、缺点及备选，不在脑中另算收益。每个判断引用准确 ID，例如 `fund.SYN_EQ_A.max_drawdown`。
5. **Allocation 解释配置。** 将候选与客户目标对照，解释类别作用、集中度、现金与调整条件。缺持仓映射、战术边界等数据时，不凭行业得分自动改权重。
6. **代码核对研究交接。** check-research 检查哈希、日期、模拟标记、引用和必要缺失项。它不能自动证明自然语言推断正确。
7. **独立 Critic 重新审。** review-prompt 把冻结证据和准确研究文件交给另一个新上下文，同时记录研究文件字节哈希。Critic 不接收研究者隐藏推理或自评。
8. **代码核对审核交接。** check-review 检查覆盖范围、引用、版本和 blocking/结论一致性。修改研究文件会使旧审核无效。当前模拟稿无论是否有必修错误都不具备真实交付或人工验收资格。

```mermaid
flowchart LR
    U[客户需求与范围] --> P[Python prepare：旧计算核心加轮动证据]
    P --> E[冻结证据和 facts ID]
    E --> R[Codex 研究：比较基金并解释配置]
    R --> G[check-research]
    G --> C[全新 Codex Critic 上下文]
    C --> V[check-review：版本和问题一致性]
    V --> H[演示成果；真实交付仍需数据、Controller 与人工决定]
```

## 在项目根目录复现

离线核心仍无需第三方依赖。以下使用尚不存在的 `runs/lesson3`；已存在就换一个新目录，不覆盖历史文件。

```powershell
python scripts/build_plugin.py
python scripts/run_research_tools.py prepare --project-root . --output runs/lesson3/evidence.json
python scripts/run_research_tools.py research-prompt --project-root . --evidence runs/lesson3/evidence.json --output runs/lesson3/research-prompt.md
python scripts/run_research_tools.py schema --project-root . --evidence runs/lesson3/evidence.json --role research --output runs/lesson3/research.schema.json
python scripts/run_research_tools.py schema --project-root . --evidence runs/lesson3/evidence.json --role review --output runs/lesson3/review.schema.json
```

然后通过 Codex 生成结构化研究，这一步会使用模型服务：

```powershell
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Get-Content runs/lesson3/research-prompt.md -Raw -Encoding utf8 | codex exec --ephemeral --sandbox read-only --output-schema runs/lesson3/research.schema.json --output-last-message runs/lesson3/research.json --json - > runs/lesson3/research-events.jsonl
python scripts/run_research_tools.py check-research --project-root . --evidence runs/lesson3/evidence.json --research runs/lesson3/research.json
```

结构检查通过后生成独立审核输入，在**另一个新的 Codex 进程**中审阅：

```powershell
python scripts/run_research_tools.py review-prompt --project-root . --evidence runs/lesson3/evidence.json --research runs/lesson3/research.json --output runs/lesson3/critic-prompt.md
Get-Content runs/lesson3/critic-prompt.md -Raw -Encoding utf8 | codex exec --ephemeral --sandbox read-only --output-schema runs/lesson3/review.schema.json --output-last-message runs/lesson3/review.json --json - > runs/lesson3/review-events.jsonl
python scripts/run_research_tools.py check-review --project-root . --evidence runs/lesson3/evidence.json --research runs/lesson3/research.json --review runs/lesson3/review.json
```

每条命令成功后再执行下一条。不要在检查失败后继续，不要把占位或手工编写的审核文件当实际 Critic 记录。Codex 调用依赖已登录状态和网络，39 项离线测试不依赖模型服务。

## 插件结构及安装

源代码位于 `plugins/fundpilot/`；根 portable manifest 和 `.codex-plugin/plugin.json` 保持名称与版本一致。六个 Skills 分别为 research、data、rotation、selection、allocation、review；并非六个不同模型。

`scripts/build_plugin.py` 将项目核心复制到插件 runtime 并保存源文件哈希。这样安装到缓存后，工具无需引用缓存外的 Python 源码；用户输入仍由明确指定的 project-root 提供。修改核心后应重新 build，再按宿主支持流程更新插件。

仓库目录文件为 `.agents/plugins/marketplace.json`。本机已执行：

```powershell
codex plugin marketplace add D:\kimi-projects\FundPilot-AI --json
codex plugin add fundpilot@fundpilot-local --json
codex plugin list --marketplace fundpilot-local --json
```

CLI 已安装插件 0.2.1，并检查其安装和启用状态。当前已打开的聊天不保证热加载新技能；新 Codex 会话可选择 FundPilot AI，或描述“使用 FundPilot 插件的 research Skill 研究这个工作区的模拟案例”。不需要为了加载插件自动新建用户聊天。

安装流程和结构依据 [OpenAI 官方插件文档](https://developers.openai.com/plugins/build/plugins)。本项目只在本机安装，没有上传为公开或账号云插件。

## 轮动规则及局限

当前规则：分别计算行业最近 21、63、126 个观测期的收益，减去同口径基准收益；在当前行业截面上转换为百分位，按 20%、50%、30% 加权。相等值取中位名次。观察名单还要求位于 126 期均线上方且 RS63 为正；不能因排名最高就忽略负信号。

这是本项目自定义、尚未验证的研究启发式。没有回测、样本外验证或择时有效性证据。信号在收盘后观察，不声称能在同一收盘价成交。真实价格指数可另作价格动量信号，但必须明确口径，不得伪装成基金含分红总回报或直接混用不同基准。

后续目标、验收标准及数据依赖见 [产品路线](product-roadmap.md)。自动预算、修复循环、权限控制、长期状态和恢复仍属于第四步。
