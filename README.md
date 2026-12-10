# FundPilot AI（基金领航）

面向个人投资者的 AI 公募基金研究与资产配置公司原型。客户提交投资目标和约束，系统组织基金研究、候选组合构建和独立审核，交付有数据依据、可复查的研究报告，由人作出最终决策。

本项目用于 AI Coding in Finance 期末作业。

## 当前进度

已完成第一阶段设计，以及第二阶段的离线计算核心：模拟数据格式、收益与风险指标、期初组合约束检查和演示报告。27 项测试通过。**Agent 调用、独立审核、真实数据接入和状态恢复尚未实现。**

按用户选择，先构建与运行工具无关的 Python 核心，再决定接入 Kimi Code、Codex 或其他宿主。课堂的 Kimi 插件示范是参考实现，不是本项目已具备的功能。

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

## 环境与运行

核心代码仅使用 Python 标准库，按 Python 3.9+ 编写，已在当前电脑的 Python 3.9.18 验证。无需 pip 安装或 API Key。以下命令在项目根目录执行：

```powershell
python --version
python -m unittest discover -s tests -v
python scripts/run_demo.py
```

测试预期输出 `Ran 27 tests` 和 `OK`。演示自动创建新的 `runs/step2-*` 目录，内含 `report.md`、`metrics.json` 和 `portfolio_index.csv`。这是一条确定性计算命令，不是完整的 Agent 公司运行命令。非法输入返回退出码 2；已有输出目录拒绝覆盖。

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
| `scripts/` | 无需安装的演示入口与模拟数据生成器 |
| `data/synthetic/` | 7 只虚构基金的固定输入 |
| `tests/test_core.py` | 手算金融样例、错误输入和 CLI 验证 |
| `examples/outputs/step2/` | 可提交的固定模拟输出；日常运行结果在忽略的 `runs/` 下 |

## 数据和边界

第一轮使用带有明确标签的模拟数据验证工程流程，随后增加真实公开基金数据及来源记录。模拟结果不能充当真实基金的投资证据；历史风险指标不能保证未来损失上限。系统不执行交易。

## 开发与提交

按阶段保留有意义的 Git 提交，记录设计、实现、修复和验证。提交前需补全作者信息、安装运行说明、实际输出和验证证据。最终 ZIP 必须包含完整 `.git/`，不能用 GitHub 的 Download ZIP 或 `git archive` 代替本地项目打包。密钥和私人客户数据不得进入文件或历史。
