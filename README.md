# FundPilot AI（基金领航）

面向个人投资者的 AI 公募基金研究与资产配置公司原型。客户提交投资目标和约束，系统组织基金研究、候选组合构建和独立审核，交付有数据依据、可复查的研究报告，由人作出最终决策。

本项目用于 AI Coding in Finance 期末作业。

## 当前进度

已完成公司设计、离线计算核心，以及第三阶段的 Codex 插件、研究角色、提示词和 Skills。插件已在本机安装；离线测试扩展到 39 项。第三阶段使用模拟基金与行业数据验证研究和独立审核，**尚未完成真实客户选基配置、自动审核修复 Controller 或状态恢复**。

运行宿主已确定为 **Codex，本地 plugin 模式**。通用 Python 核心保留独立性；课堂 Kimi 插件架构用于参考，本项目不依赖 Kimi Code。

最终产品是面向个人投资者的基金选择与配置研究：客户适配、市场与板块轮动、基金质量和费用、持仓暴露、配置方案、备选和持续复核。基础收益/回撤计算只是其中一环，完整范围见 [产品路线](docs/product-roadmap.md)。

## 作者与仓库

- 姓名：待学生填写。
- 学号：待学生填写；最终压缩包应命名为 `studentID-aic.zip`，替换其中的学号。
- GitHub：[whalefjw/FundPilot-AI](https://github.com/whalefjw/FundPilot-AI)。

## 客户与产品

- 客户：希望通过公募基金配置资产、缺少研究时间的个人投资者。
- 输入：资金规模、期限、流动性需求、风险偏好、配置约束，以及带来源和日期的基金数据。
- 计划输出：基金比较表、候选组合、风险及费用说明、独立审核意见、人工验收记录和数据版本清单。
- 持续服务：基于新数据重新运行，比较组合变化，保留历史记录并提示需要人工复核的事项。

## 从这里开始

| 文件 | 用途 |
| --- | --- |
| [作业要求对照](docs/assignment-map.md) | 区分老师硬性要求、课堂示范和项目设计选择 |
| [公司与工作流设计](docs/company-design.md) | 产品范围、角色职责、工作流、验收标准 |
| [逐步开发计划](docs/development-plan.md) | 每一步做什么、学什么、如何判断完成 |
| [虚构客户需求](examples/client_request.json) | 后续开发和演示的固定输入，不代表用户真实财务情况 |
| [计算方法与数据格式](docs/calculation-methods.md) | 指标公式、组合规则、约束和当前限制 |
| [免费公开数据来源](docs/data-sources.md) | 已调查的接口、官网来源及连通性验证状态 |
| [第二步验证记录](docs/step2-verification.md) | 测试覆盖及已执行命令 |
| [模拟计算报告](examples/outputs/step2/report.md) | 本轮实际生成的中文示例 |
| [Codex 插件逐步教程](docs/codex-plugin-guide.md) | 角色、提示词、六个 Skills 和研究/独立审核工具调用 |
| [第三步实际验证](docs/step3-verification.md) | 真正的模型研究、独立审核、失败拦截与接口测试记录 |
| [研究与审核演示报告](examples/outputs/step3/report.md) | 包含同类比较、轮动、配置解释和 Critic 的实际模拟输出 |
| [最终产品路线](docs/product-roadmap.md) | 板块轮动、选基、配置与监控的数据依赖和验收标准 |

## 环境与运行

核心代码仅使用 Python 标准库，按 Python 3.9+ 编写，已在当前电脑的 Python 3.9.18 验证。无需 pip 安装或 API Key。以下命令在项目根目录执行：

```powershell
python --version
python -m unittest discover -s tests -v
python scripts/run_demo.py
```

测试预期输出 `Ran 39 tests` 和 `OK`。第二步演示自动创建新的 `runs/step2-*` 目录，内含 `report.md`、`metrics.json` 和 `portfolio_index.csv`。这是一条确定性计算命令，不是完整的 Agent 公司运行命令。非法输入返回退出码 2；已有输出目录拒绝覆盖。

第三步的离线证据入口（选择新输出文件）：

```powershell
python scripts/run_research_tools.py prepare --project-root . --output runs/lesson3/evidence.json
```

完整的真实 Codex 调用和独立审核步骤见插件教程。模型运行需要本机 Codex 登录及网络；离线计算和测试不依赖模型账号。AKShare 不是核心依赖；已实测基金净值和申万行业历史接口可用，基金列表超时、东财板块端点 ProxyError，详见数据来源说明。

可选参数示例（指定一个尚不存在的目录）：

```powershell
python scripts/run_demo.py --request examples/client_request.json --candidate examples/portfolio.json --manifest data/synthetic/manifest.json --output runs/my-demo
```

模拟数据已保存在仓库，可用 `python scripts/generate_synthetic_data.py` 重新生成。生成器会重写 `data/synthetic/` 中的两个模拟数据文件，不能用于真实数据目录。

## 实现文件

| 路径 | 职责 |
| --- | --- |
| `src/fundpilot/data.py` | 数据说明、CSV、日历和序列校验 |
| `src/fundpilot/metrics.py` | 收益、样本波动及历史最大回撤 |
| `src/fundpilot/portfolio.py` | 需求、期初配置检查、预算舍入、持有组合计算 |
| `src/fundpilot/validation.py` | JSON、数值及日期的通用校验 |
| `src/fundpilot/cli.py` | 串联计算并生成本阶段输出 |
| `src/fundpilot/rotation.py` | 模拟行业相对强弱、趋势及观察名单 |
| `src/fundpilot/research.py` | 冻结证据、绑定引用 schema、研究与审核交接校验 |
| `plugins/fundpilot/` | 本地插件、角色、提示词、Skills、输出 schema 及打包的 runtime |
| `.agents/plugins/marketplace.json` | 仓库本地插件目录 |
| `scripts/` | 无需安装的演示入口与模拟数据生成器 |
| `data/synthetic/` | 7 只虚构基金的固定输入 |
| `tests/test_core.py` | 手算金融样例、错误输入和 CLI 验证 |
| `tests/test_research.py` | 冻结证据、防止旧审核复用、轮动手算及交接检查 |
| `examples/outputs/step2/` | 可提交的固定模拟输出；日常运行结果在忽略的 `runs/` 下 |

## 数据和边界

第一轮使用带有明确标签的模拟数据验证工程流程，随后增加真实公开基金数据及来源记录。模拟结果不能充当真实基金的投资证据；历史风险指标不能保证未来损失上限。系统不执行交易。

## 开发与提交

按阶段保留有意义的 Git 提交，记录设计、实现、修复和验证。提交前需补全作者信息、安装运行说明、实际输出和验证证据。最终 ZIP 必须包含完整 `.git/`，不能用 GitHub 的 Download ZIP 或 `git archive` 代替本地项目打包。密钥和私人客户数据不得进入文件或历史。
