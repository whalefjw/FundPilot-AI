# 免费公开数据来源调查

调查日期：2026-12-10，第三步已补充实际联网调用。按用户要求，后续优先采用无需付费的数据；没有合适公开接口时，使用基金公司官网披露。这里区分开源工具、第三方数据源和基金管理人披露，不把它们都称为官方 API。

## 第三步最新实测

当前环境已安装 AKShare 1.18.88，Python 3.9.18。通过有时限的、无需密钥的只读调用取得以下结果，详情见 [实测记录](../evidence/step3/akshare-live.json)：

| 接口 | 实际参数 | 本次结果 |
| --- | --- | --- |
| fund_open_fund_info_em | 000001，单位净值走势 | 成功，6062 条，样例最新净值日 2026-12-09 |
| index_hist_sw | 801080，day | 成功，6506 条，样例最新日期 2026-12-09 |
| fund_name_em | 无参数 | 45 秒超时 |
| stock_board_industry_hist_em | 半导体，20241101–20241219，日k | ProxyError |

结论是部分可用，不能将一个端点成功推广为整个库全部可用。后续可先用已知基金代码取净值，并采用申万行业指数作为行业数据候选；列表与东财板块入口单独排查。本轮未升级系统包，也未执行任何交易。

净值成功不等于分红复权已核对；申万收盘指数不等于含分红总回报。本轮仅验证连通性、非空返回和关键字段，没有将这些真实值接入模拟投研报告。

复现：`python scripts/check_akshare.py --timeout 45 --output runs/akshare-new.json`，请指定不存在的输出文件。该脚本需要已安装 AKShare 和联网，不能作为离线核心运行前提。

申万接口语义依据 [AKShare 申万指数文档](https://akshare.akfamily.xyz/data/index/index.html)。以下保留第二步调查状态作为历史记录，不代表最新实测结果。

## 第二步的来源调查（历史状态）

| 来源 | 当前可确认的访问方式 | 可用于什么 | 验证状态 |
| --- | --- | --- | --- |
| [AKShare 公募基金文档](https://akshare.akfamily.xyz/data/fund/fund_public.html) | 开源 Python 库，相关公开接口文档样例不需要 API Key | 基金基本信息、历史净值、分红及拆分信息 | 已读取维护者文档和源代码；未安装、未在本机验证调用 |
| [天天基金公开页面](https://fund.eastmoney.com/)及其数据端点 | AKShare 的相关接口从该第三方平台取数；不是基金管理人官方 API | 广泛覆盖的候选数据入口 | 已核对 AKShare 标注的上游；脚本直连受本环境限制 |
| [华夏基金历史净值](https://www.chinaamc.com.cn/product/fundLishijingzhi.do?fundcode=000001) | 基金管理人官网公开 HTML 表格，不是已承诺的稳定 API | 核对单位净值、累计净值和日期；必要时提取官网数据 | 网页工具可读取表格；Python 直连受本环境限制 |

AKShare 是开源取数工具，并不为上游免费访问提供持续可用性保证。相关接口没有文档要求的付费 Key；数据访问、分发范围仍需遵循具体来源的规定。当前离线核心无需安装 AKShare 或申请任何账号。

## 后续接入候选接口

接口名称与参数依据维护者文档；以下是后续接入示意，尚未作为本项目已验证命令：

```python
import akshare as ak

funds = ak.fund_name_em()
nav = ak.fund_open_fund_info_em(symbol="000001", indicator="单位净值走势")
dividends = ak.fund_open_fund_info_em(symbol="000001", indicator="分红送配详情")
splits = ak.fund_open_fund_info_em(symbol="000001", indicator="拆分详情")
```

文档支持的其他指标包括累计净值和累计收益率走势；这些返回不能不经口径核对就放进日频总回报计算。走势图可能不是完整日频样本，七日年化收益率也不是价格序列。

维护者源代码使用的单位净值数据端点是 `https://fund.eastmoney.com/pingzhongdata/{六位基金代码}.js`。这是公开网页数据端点，不是有稳定服务承诺的正式开放 API。未来直接读取时只解析所需数据，不执行返回的 JavaScript。

## 已执行的连通性检查

本机 Python 对天天基金的 `000001.js` 和华夏基金对应官网历史净值页各尝试了一次无凭据、只读 HTTPS 请求，均在连接阶段返回 `WinError 10013`。这是本执行环境的网络访问限制，不能据此判定上游接口失效。

原始检查摘要保存于 [source-probe.json](../evidence/step2/source-probe.json)。网页工具可读取官方净值表，但网页缓存不等于今天最新数据。尚未取得可供计算的真实数据快照，也没有声称已成功运行 AKShare。

## 接入时的具体工作

1. 用少量基金试取，保存原始响应、URL、获取时间、净值日期、份额类别和摘要哈希；禁止失败后偷偷改用模拟数据。
2. 对照基金公司官网检查样本。发生差异时保留双方证据，不静默覆盖。
3. 核对分红、拆分与复权口径后再构建总回报序列；无法核对时只展示已知净值，不输出伪装成总回报的指标。
4. 单独处理货币基金、QDII 披露滞后、节假日和不同份额；明确日历与对齐政策后才比较组合。
5. 固定研究截至日期并缓存可提交的输入，保证核心案例可离线复查；费用和交易状态另行核对。

## 一手资料

- [AKShare 维护者仓库](https://github.com/akfamily/akshare)
- [基金接口实现源代码](https://github.com/akfamily/akshare/blob/main/akshare/fund/fund_em.py)
- [AKShare 公募基金接口说明](https://akshare.akfamily.xyz/data/fund/fund_public.html)
- [华夏基金官网历史净值表](https://www.chinaamc.com.cn/product/fundLishijingzhi.do?fundcode=000001)
