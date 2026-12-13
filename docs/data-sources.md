# 免费公开数据来源与真实快照

## 动态基金发现（2026-12-13）

本轮使用12月10日封存的基金目录，先由90个行业的相对强弱和趋势确定五个研究方向，再通过公开产品档案核对跟踪标的。保存的139个份额档案覆盖72只去重产品。用 AKShare 读取天天基金公开股票持仓，独立核对同一季度末前十大持仓里的保险股。14只具备共同净值历史且有匹配指数适配的ETF进入风险和费用比较。逐文件校验范围包含464份文件。[数据与来源](../data/decision-inputs/2026-12-10-expanded/2026-12-13/) · [可复算步骤](step8-guide.md)

保险主题基金跟踪的指数允许纳入参股保险的其他上市公司。证券保险和非银行金融指数还会配置证券等其他行业。不能只根据名字判断购买后实际承担的风险。[中证方正富邦保险主题指数方案](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/399809_Index_Methodology_cn.pdf) · [中证800证券保险指数方案](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/399966hbook.pdf) · [沪深300非银行金融指数方案](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/H30035_Index_Methodology_cn.pdf)

## 行业ETF、估值和买入位置（2026-12-12）

本次在原有50只研究池基金之外，为8只场内ETF核对6个指数。上证综指使用上证指数代码 sh000001 的收盘序列。交易收盘价和成交额来自新浪，数据经 AKShare 采集。单位净值、拆分分红、基金合同标的资料与经理任期来自天天基金公开页面。收盘折溢价用同一天的成交收盘价和单位净值计算。趋势判断使用考虑拆分和分红的总回报序列。[行业快照与逐文件校验值](../data/decision-inputs/2026-12-10-expanded/2026-12-12/)

指数收盘点位使用中证指数历史行情。市盈率、市净率和股息率取自2026-11-30的中证指数官方月报，12月上旬的行业涨跌可能已改变估值。可用的日频市盈率只有18个观察值，报告不据此计算长期估值分位。官方资料分别提供市场价格指数、估值和收益口径，基金分红与价格指数现金股息处理的差异会影响跟踪代理指标。[中证银行指数月报](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/399986factsheet.pdf)

行业和场内行情截止12月9日，配置使用的共同基金日历截止12月8日。8只场内基金以外的产品可能有更优成本或不同的可买条件。资料不符和历史过短的产品记入快照的 unavailable 字段，流动性、跟踪质量或经理观察期未过研究门槛的产品在网页中说明原因。[报告阅读方法](step7-guide.md)

## 第五步扩展（0.5.0，2026-12-10）

最新快照为`data/real/2026-12-10-expanded`：30,751个来源平台目录条目、50只基金详细数据、90行业，共1434个封存文件。基金共同日期仍为2023-01-03至2026-12-08，954个观测。旧13基金及11基金快照均保留原样。

目录使用公开`fundcode_search.js`，只解析JSON字面量。基金身份、净值和分红取实际来源；新增宽基、行业、主动混合、债券、海外与黄金份额。050013的部分持仓/行业表返回空或列结构异常，已按字段标为未知，没有将其视作零。目录不证明每条均属已核对的公募、可购买或已完成研究。

多层穿透通过公开`https://api.fund.eastmoney.com/f10/JJGG`查询管理人编制的季度报告，并保存实际PDF下载URL及元数据；部分报告由东方财富等信息平台分发。代码从目标基金基本情况核对ETF代码，再取NAV占比，连接同季度的ETF披露证券。黄金ETF进一步从季报读取现货黄金合约。本轮核实26只联接基金、21只目标ETF，共47节点；一条旧的直接持仓因日期不同被明确排除，未混入新季度。

穿透不是全量实时风险数据。前列证券只按实际披露比例展示；未披露证券、衍生品名义敞口及负债等仍有缺口。记录见[第五步数据清单](../evidence/step5/data-inventory.json)，方法见[第五步教程](step5-guide.md)。

下文第四步是历史记录；最新入口使用上述扩展快照。

## 第四步当前结论（2026-12-10）

已读取用户提供的 `report.txt`，保留其 SHA256 于 [数据清单](../evidence/step4/data-inventory.json)。其中基金列表成功，说明第三步超时是当时环境和端点状态，不能解释为整个 AKShare 不可用。当前使用已安装的 AKShare 1.18.88；没有通过关闭 TLS、改系统代理或升级整个环境“修复”。

本轮实际封存 `data/real/2026-12-10-v2`：13只真实基金、90行业，622个有哈希的文件。基金共同日期为2023-01-03至2026-12-08，共954个观测；行业共同日期截至2026-12-09，共226个观测。原始响应和元数据均在 `raw/`。旧11基金快照保持不变。

| 所需数据 | 实际来源及处理 | 当前覆盖/边界 |
| --- | --- | --- |
| 基金身份、类型、经理、规模、费用、交易状态 | 天天基金 F10 公开页面；部分费用再取基金公司官网 | 13只基金；横线费率不按零；状态为来源平台采集时观察 |
| 非货币基金净值 | 天天基金 `pingzhongdata/{code}.js`，只解析 JSON 字面量 | 12只；不执行下载脚本 |
| 分红 | F10 `fhsp_{code}.html` 表格 | 每10份金额换算为每份；未知拆分和矛盾会阻止计算 |
| 货币基金 | F10 历史每日万份收益 API | 000198共1439条日历日记录；分页20条，明确日期范围 |
| 股票/债券持仓、行业配置 | AKShare 对应 F10 公开披露接口 | 季报直接披露部分；没有完整ETF穿透，不把空表填零 |
| 行业历史 | 同花顺完整90行业；通过 AKShare 保存原始响应 | 全程同一分类，不与申万/东财行业代码混用 |
| 行业宽度和资金方向 | 同花顺公开行业总览 | 有采集时间；盘中快照，净流入为平台定义，不是基金申购额 |
| 基准 | 新浪沪深300历史价格指数 | 与行业价格口径比较，不当作含分红基金收益 |
| 宏观 | CPI、PMI、LPR的 AKShare 上游公开响应 | 保留观察期，按日期取最近数据；LPR不作无风险利率 |
| 宽基估值 | 中证指数官网沪深300月报 PDF | 月末估值，不能充当当日行业估值或估值分位 |

替代路线：东财 push2/push2his 不稳定时，行业使用同花顺，基准使用新浪。第三方估值端点403后不重试绕过，改用 [中证官网资料](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/000300factsheet.pdf)。基金公司费用补充为 [易方达官网](https://api.efunds.com.cn/owch/oURL/app/fee_m.shtml?fundcode=110022)。AKShare 是开源取数库，天天基金/同花顺/新浪是第三方公开网页数据来源，不统称为官方开放API。

本报告实际使用的市场数字均来自真实源文件。仍缺少：实时全量ETF穿透、日频行业估值/拥挤度、历史逐时点成分、客户渠道实际交易费用。相应功能尚未启用；行业排名不能直接生成战术调仓。免费公开资料不能保证提供所有未来扩展字段。

## 后续更新方式

运行 `python scripts/collect_real_data.py --output data/real/新的目录`。入口先采集行业即时总览和中证官方PDF，再采集基金、宏观和行业历史；完整成功后封存并更新latest指针。原始响应按URL/参数缓存，重跑同一未封存目录是恢复，不是刷新；需要新时间点时必须换目录。

盘中按涨跌幅分页会发生排名变化。本轮更新检查实际发现90行只有89个行业，其中一个重复；采集程序因此拒绝，不覆盖已有完整快照。应在收盘后用新目录重新采集并检查分类覆盖，不能只去重后声称已覆盖90行业。历史快照中的总览已核实90个唯一行业。

HTTP错误、缺少净值、未核对分红、样本不足会明确报错，不回退模拟。403/412/429冷却至少15分钟并遵守更长的Retry-After；不关闭HTTPS验证。部分行业上游为明文HTTP，元数据如实记录 `tls_verified=false`，不能将其哈希描述为上游真实性的密码学保证。

真实快照可离线复算，重新下载需要联网和 `requirements-live.txt`。PDF取字段依赖原生 `pdftotext`，布局变更则停止解析。资料日期和客户渠道状态仍需人工复核。

以下保留第二、三步的历史调查，不能作为当前可用性结论。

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

## 第十二步交易状态和择时证据

以2026年12月11日为行情截止，12月13日重新查询天天基金历史净值接口。使用 FSRQ、DWJZ、SGZT、SHZT 核对日期、净值或万份收益、申购与赎回状态。[原始响应与摘要](../data/execution-inputs/2026-12-13-market/2026-12-13-pool/)中保留50个公开研究代码的最近10条记录和采集参数。对每项候选以该基金原始净值和交易披露交叉核对，最新净值晚于共同日历时仅更新单只择时指标。组合风险重放仍用共同序列。基金费率表沿用此前披露，实际赎回前核对最新公告、渠道和持有期。详见[分批与退出](step12-guide.md)。

## 第十步的经理与同类数据

2026年12月13日从天天基金公开网页采集[经理档案](https://fund.eastmoney.com/manager/30066753.html)、[产品经理变更表](https://fundf10.eastmoney.com/jjjl_110020.html)和历史净值。核心池原经理表与费用沿用前次封存，另按本次经理编号、产品代码及最新在任记录交叉核对。新增对照的费率来自各自的产品档案。交易渠道的实际折扣与申购限额仍需在交易前确认。

[原始记录与封存摘要](../data/manager-inputs/2026-12-13-market/2026-12-13/) · [复算与筛选规则](step10-guide.md) · [独立检查结果](../evidence/step10/manager-check.json)。平台任职回报与净值复算按各自起止日列示，净值或分红资料不全时保留缺口。经理页的在任收益可能有披露时差。

## 第九步的最新数据与可追溯性

2026年12月13日刷新，详见[第九步复算说明](step9-guide.md)。原始行情与来源摘要在[真实快照](../data/real/2026-12-13-market/)，三季报、估值与ETF在[配套快照](../data/decision-inputs/2026-12-13-market/2026-12-13/)。增量更新沿用的费用、经理表、持仓穿透、宏观与中证月报来自[上次封存](../data/real/2026-12-10-expanded/)，父级哈希见 snapshot-request.json。

| 来源 | 计算口径 | 限制 |
| --- | --- | --- |
| [同花顺行业](https://q.10jqka.com.cn/thshy/)与[上证综指](https://finance.sina.com.cn/realstock/company/sh000001/nc.shtml) | 日收盘、成交额、涨跌家数、平台净流入 | 行业汇总的采集日与收盘日分开。AKShare的汇总适配器使用HTTP，信号另核对日线涨幅和成交额。 |
| [东方财富财报](https://data.eastmoney.com/bbsj/) | RPT_LICO_FN_CPD 的公告日、归母净利润、同比与加权ROE | 按 PUBLISHNAME 匹配参考行业。财报修订与分类变更会影响跨期比较。 |
| [东方财富估值](https://data.eastmoney.com/gzfx/) | RPT_VALUEANALYSIS_DET 的 PE_TTM 与 PB_MRQ | 当前交易日和12个季末。保留缺失，不以零替代。 |
| [中证旅游](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/930633factsheet.pdf)、[中证畜牧](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/930707factsheet.pdf)、[中证影视](https://oss-ch.csindex.com.cn/static/html/csindex/public/uploads/indices/detail/files/zh_CN/20231208175419-930781_Index_Methodology_cn.pdf) | 按产品档案匹配指数代码，调用中证官方行情与月报 | 行业分类和产品主题有交集，不能互换。 |

## 一手资料

- [AKShare 维护者仓库](https://github.com/akfamily/akshare)
- [基金接口实现源代码](https://github.com/akfamily/akshare/blob/main/akshare/fund/fund_em.py)
- [AKShare 公募基金接口说明](https://akshare.akfamily.xyz/data/fund/fund_public.html)
- [华夏基金官网历史净值表](https://www.chinaamc.com.cn/product/fundLishijingzhi.do?fundcode=000001)
