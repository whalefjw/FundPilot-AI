# FundPilot 基金选择与资产配置研究

数据：真实公开数据。
状态：独立审核后的待人工验收草稿；不执行交易。

研究快照日期：2026-12-10。

## 客户需求与适配

本次是命令验证示例，is_fictional=true，不代表实际客户画像；市场与基金数据标记为真实数据。示例资金10万元、期限5年、风险偏好中等，期初预留5%流动性，15%历史回撤仅作复核阈值。Controller的输入与期初配置约束检查已通过：仅公募基金、不加杠杆、不做空、单基金不超过30%。这些检查不等于真实适当性核验、独立审计或人工验收。样本为2023-01-03至2026-12-08，共954个观测、953个收益期，波动率年化因子252；样本累计收益不能当作未来5年收益预测。

## 市场环境

宽基层面，已有沪深300官方月末估值，但没有历史估值分位，不能据此判定便宜或预测上涨。宏观观察期、报价日期、行业收盘信号和盘中快照不同，不能拼成同一时点交易信号。11月CPI和PMI可用于描述当期价格与景气状况，缺少精确发布日期，无法确认历史决策时的可得性；LPR属于贷款报价，不能作为无风险利率。行业走势分化只支持观察与复核，不支持改变本次战略模板。

## 板块轮动

截至2026-12-09，轮动使用行业价格指数相对沪深300价格指数的21、63、126期表现，按20%、50%、30%加权各窗口的百分位得分，并结合126期均线趋势与63期相对强弱筛选观察名单。银行、白酒、黑色家电、小家电、保险符合观察条件；港口航运虽得分较高，仍未通过趋势筛选。相对较强可以同时伴随绝对下跌，得分不是胜率。该规则未通过样本外验证，收盘信号也不意味着可按同一收盘价成交。行业分类采用同花顺，不能直接映射到基金披露的宽行业分类；缺少完整穿透、拥挤度及战术授权，本次不调整权重。

## 配置方案与备选

保留Controller已校验的战略候选：110020为30%/30000元，006409为20%/20000元，006491为20%/20000元，050025为15%/15000元，002610为10%/10000元，000198为5%/5000元。对应境内股票30%、债券40%、海外股票15%、黄金10%、现金类5%。这是披露模板下按持续费用优先、再按历史波动排序产生的候选，并非最优组合证明。050025暂停申购，15000元应留客户未投资现金，等待渠道确认恢复或另行审核替代；其余开放状态也仅为来源平台观察，仍需核对客户渠道。5000元货币基金预算与受限部分客户现金分别管理，不能假定收益或到账条件相同。历史目标组合路径为按期初权重买入、份额持有且不再平衡，不能代表临时现金执行路径，更不是选基策略回测。

## 基金比较

### 110020

战略宽基候选。同跟踪沪深300的000051相比，披露持续费率相同，样本风险略低；优势不足以证明未来持续领先。现任经理余海燕、庞亚平；披露直接持股含贵州茅台、宁德时代等，但目标ETF未完整穿透。000051可作同指数备选，仍需比较渠道费用及跟踪质量。

证据：`fund.110020.profile`, `fund.110020.annualized_volatility`, `fund.110020.manager_history`, `fund.110020.published_holdings`, `fund.110020.holdings_scope`, `fund.000051.profile`, `fund.000051.annualized_volatility`, `portfolio.selection_rule`

### 000051

沪深300同类备选。现任经理赵宗庭；披露直接持股含长鑫科技、中际旭创等，不能据其少量直接持股判断全部行业暴露。与110020经济暴露高度相似，同时持有的新增分散作用有限；持有期限不同也会影响赎回费用比较。

证据：`fund.000051.profile`, `fund.000051.manager_history`, `fund.000051.published_holdings`, `fund.000051.holdings_scope`, `fund.000051.fee_schedule`, `fund.110020.fee_schedule`, `portfolio.observed_return_correlations`

### 006409

短期限国开债战略候选，在输入短债组中样本波动较低。李金柳近期转为单独管理，历史结果跨越不同经理组合，不能全归因于现任安排。披露持有25国开清发02、18国开10等，与006491存在实质债券重叠。006484可作备选，但跟踪指数收益口径需核对。

证据：`fund.006409.profile`, `fund.006409.annualized_volatility`, `fund.006409.manager_history`, `fund.006409.published_holdings`, `fund.006484.profile`, `portfolio.disclosed_holding_overlap`, `portfolio.selection_rule`

### 006491

短期限国开债战略候选，现任经理夏晨曦、朱佳。披露持仓含25国开清发02、23国开03等；与006409分属不同管理人，但没有消除共同发行人和期限风险。可复核006484作为替代，不能把增加基金数量等同于充分分散。

证据：`fund.006491.profile`, `fund.006491.manager_history`, `fund.006491.published_holdings`, `fund.006484.profile`, `portfolio.observed_return_correlations`, `portfolio.disclosed_holding_overlap`, `portfolio.selection_rule`

### 006484

短期限国开债备选，经理郎振东、高翔；披露持有18国开05、25国开清发02等。样本收益高于另外两只短债，同时波动和回撤也更高，不能只按收益替换。与006409披露的财富指数口径不同，应先核对基准及跟踪偏离。

证据：`fund.006484.profile`, `fund.006484.cumulative_return`, `fund.006484.annualized_volatility`, `fund.006484.max_drawdown`, `fund.006484.manager_history`, `fund.006484.published_holdings`, `fund.006409.profile`, `fund.006409.cumulative_return`, `fund.006491.cumulative_return`

### 003358

较长期限国开债观察对象，经理杨真，披露持有25国开05、25国开10等。其期限区间不同于短期限国开债组，样本收益更高不能证明产品更优。若另行考虑延长期限，需先核对实际久期和客户利率风险承受力，本次不替换。

证据：`fund.003358.profile`, `fund.003358.cumulative_return`, `fund.003358.annualized_volatility`, `fund.003358.max_drawdown`, `fund.003358.manager_history`, `fund.003358.published_holdings`, `client.request`

### 050025

标普500战略研究候选，经理万琼。相较270042持续费率及样本波动较低，但跟踪指数不同，不能视作完全同类优胜。输入未提供可用穿透持仓，行业集中和汇率暴露仍需复核。当前暂停申购，对应预算保留客户现金。

证据：`fund.050025.profile`, `fund.050025.manager_history`, `fund.050025.annualized_volatility`, `fund.050025.published_holdings`, `fund.270042.profile`, `fund.270042.annualized_volatility`, `fund.050025.subscription_disclosure`, `portfolio.execution_conditions`

### 270042

纳斯达克100观察对象，经理刘杰。样本收益更高，同时风险与持续费率也更高；不同指数不能按收益直接替代标普500。输入无可用穿透持仓，且存在严格日申购限额，不能自动承接050025受限预算。

证据：`fund.270042.profile`, `fund.270042.cumulative_return`, `fund.270042.annualized_volatility`, `fund.270042.max_drawdown`, `fund.270042.manager_history`, `fund.270042.published_holdings`, `fund.270042.subscription_disclosure`, `portfolio.execution_conditions`

### 002610

黄金战略候选，经理赵云阳、王祥。与000216同属黄金联接组，披露持续费率相同，样本波动略低，但累计收益也较低；不能据此声称更优。缺少目标ETF穿透，黄金本身存在明显回撤，不能承担保本职责。

证据：`fund.002610.profile`, `fund.002610.manager_history`, `fund.002610.cumulative_return`, `fund.002610.annualized_volatility`, `fund.002610.max_drawdown`, `fund.002610.published_holdings`, `fund.000216.profile`, `fund.000216.cumulative_return`, `fund.000216.annualized_volatility`, `portfolio.selection_rule`

### 000216

黄金同类备选，经理许之彦。样本收益略高但风险也略高；与002610收益高度相关，双持不能明显分散黄金风险。赎回费持有期规则不同，可按实际渠道和预计持有期复核，输入缺少完整目标ETF持仓。

证据：`fund.000216.profile`, `fund.000216.manager_history`, `fund.000216.cumulative_return`, `fund.000216.annualized_volatility`, `fund.000216.max_drawdown`, `fund.000216.fee_schedule`, `fund.002610.fee_schedule`, `fund.000216.published_holdings`, `portfolio.observed_return_correlations`

### 000198

期初流动性桶候选，经理刘莹、王昌俊、田瑶。收益按已公布万份收益复利构建，不能与股票基金按收益高低择优。样本无回撤不等于保本或即时可取；输入缺少持仓明细，需确认客户渠道到账规则及特定情形强制赎回费。

证据：`fund.000198.profile`, `fund.000198.manager_history`, `fund.000198.return_method`, `fund.000198.max_drawdown`, `fund.000198.published_holdings`, `fund.000198.fee_schedule`, `client.request`

### 001630

计算机主题C类观察对象，经理洪明华；披露直接持股含海康威视、中科曙光等，未完整穿透目标ETF。行业集中、样本回撤突出，C类持续销售服务费也应纳入比较。其主题和份额不同于沪深300A类，本次不以行业信号替换战略宽基。

证据：`fund.001630.profile`, `fund.001630.manager_history`, `fund.001630.published_holdings`, `fund.001630.holdings_scope`, `fund.001630.max_drawdown`, `fund.001630.service_fee`, `client.request`

### 110022

主动消费股票观察对象，经理萧楠；披露贵州茅台、美的集团、山西汾酒等，存在消费风格与个股集中风险。销售服务费未列示，不能按零处理。白酒观察信号不能证明主动基金将获益，缺少同策略同类对照，本次不纳入战略候选。

证据：`fund.110022.profile`, `fund.110022.manager_history`, `fund.110022.published_holdings`, `fund.110022.service_fee`, `fund.110022.peer_group`, `sector.THS_881273.watchlist_eligible`, `client.request`

## 申购可行性检查（程序生成）

上述权重是研究目标，尚未形成可执行订单。以下信息来自采集时的平台披露，执行前仍需核对官方公告和购买渠道。

| 基金 | 采集时申购状态 | 披露日限额（元） |
| --- | --- | --- |
| 050025 | 暂停申购 （ 单日累计购买上限100元 ） 开放赎回 | 100.0 |

受影响目标权重：15.00%。暂停申购的部分不得提交申购，限额不得视为允许一次买满。相应资金先保留为客户现金，待恢复开放或另行研究、审核替代方案。这里的现金安排尚未纳入上文目标组合历史指标。

## 主张与依据

- 示例资金100000元、期限5年、中等风险，期初流动性比例5%，历史回撤复核阈值15%，单基金上限30%，禁止杠杆与做空；这些是命令验证用约束，真实客户适当性和人工验收仍待完成。
  证据：`client.request`, `scope.delivery`
- 基金及组合共同样本为2023-01-03至2026-12-08，954个观测、953个收益期，波动年化因子252。序列显式取交集且不填充；普通基金按净值与披露现金分红再投资构建，货币基金按万份收益复利构建。累计收益属于该样本，不能外推未来5年。
  证据：`portfolio.start_date`, `portfolio.end_date`, `portfolio.observations`, `portfolio.return_periods`, `portfolio.periods_per_year`, `scope.sampling`, `fund.003358.return_method`, `fund.000198.return_method`, `client.request`
- 沪深300官方估值截至2026-11-30：市盈率TTM为13.37、市净率1.31、股息率2.61%。这是宽基月末数据，缺少历史分位和行业日频估值，不能直接判断低估或推导行业交易。
  证据：`market.csi300_official_monthly_valuation`, `scope.missing_data`
- 宏观观察期为2026年11月：CPI同比0.6%、环比-0.2%，制造业PMI为49.4、非制造业PMI为49.7，景气指数低于50仅支持当期偏弱的描述。输入未列CPI及PMI精确发布日期。LPR最近报价日期为2026-11-20，1年期3.0%、5年期3.5%，不是无风险利率，也不能保证债基收益。
  证据：`macro.cpi.recent_source_rows`, `macro.pmi.recent_source_rows`, `macro.lpr.recent_source_rows`
- 轮动按21/63/126期相对表现的百分位，以20%/50%/30%合成得分，再用趋势与63期相对强弱筛选。银行、白酒、黑色家电得分分别98.99、98.09、97.19，63期相对收益差分别16.63、18.83、15.88个百分点，均可观察；小家电、保险也入名单。这些是项目规则分数，不是上涨概率。
  证据：`sector.THS_881155.relative_strength_score`, `sector.THS_881155.relative_momentum_63`, `sector.THS_881155.watchlist_eligible`, `sector.THS_881273.relative_strength_score`, `sector.THS_881273.relative_momentum_63`, `sector.THS_881273.watchlist_eligible`, `sector.THS_881132.relative_strength_score`, `sector.THS_881132.relative_momentum_63`, `sector.THS_881132.watchlist_eligible`, `sector.THS_881173.watchlist_eligible`, `sector.THS_881156.watchlist_eligible`, `market.sector_classification`
- 港口航运得分91.12、63期相对收益差4.96个百分点，仍未进入观察名单，说明高排名不能替代趋势过滤。覆盖行业指数中仅5.56%高于126期均线，不能将局部相对强势解释为全市场趋势改善。
  证据：`sector.THS_881148.relative_strength_score`, `sector.THS_881148.relative_momentum_63`, `sector.THS_881148.watchlist_eligible`, `market.industry_breadth_above_ma126`
- 2026-12-10约06:07 UTC的盘中快照覆盖90个行业，展示上涨比例最高和最低各十项。白酒上涨比例100%、供应商净流向为正，只能描述该快照；供应商净流入不等于基金投资者申购，盘中表现不能替代前一日收盘轮动信号。
  证据：`market.live_industry_breadth_and_flow`
- 沪深300同类比较：110020区间收益13.57%、年化波动16.34%、最大回撤21.42%；000051分别13.22%、16.59%、21.64%。两者披露年管理/托管/销售服务费均为0.15%/0.05%/0.00%。小额申购表均列原费率1.20%、天天基金优惠0.12%，不代表客户渠道实际费率。000051持有满一年赎回费为零，110020需满730天；因此历史波动排序不是唯一成本判断。
  证据：`fund.110020.cumulative_return`, `fund.110020.annualized_volatility`, `fund.110020.max_drawdown`, `fund.110020.fee_schedule`, `fund.000051.cumulative_return`, `fund.000051.annualized_volatility`, `fund.000051.max_drawdown`, `fund.000051.fee_schedule`, `portfolio.selection_rule`
- 110020的余海燕、庞亚平现任组合自2022-12-15开始；000051的赵宗庭自2024-11-25单独管理，此前已有共同管理经历。所给股票和行业配置截至2026年三季度，直接股票样本仅覆盖110020净值0.18%、000051净值0.27%，不是目标ETF的全部经济暴露。经理任职回报的区间不同，不用于证明经理能力高低。
  证据：`fund.110020.manager_history`, `fund.000051.manager_history`, `fund.110020.published_holdings`, `fund.000051.published_holdings`, `fund.110020.published_industry_allocation`, `fund.000051.published_industry_allocation`, `portfolio.disclosed_holding_overlap`
- 短期限国开债组：006409收益11.13%、波动0.65%、回撤0.57%；006491为11.34%、0.76%、0.64%；006484为12.40%、0.89%、1.07%。三只披露年管理/托管/销售服务费均为0.15%/0.05%/0.00%，小额申购优惠分别0.05%、0.06%、0.05%，客户渠道尚未确认。006409跟踪财富指数，另外两只资料列全价指数，不能认为基准口径完全相同。
  证据：`fund.006409.cumulative_return`, `fund.006409.annualized_volatility`, `fund.006409.max_drawdown`, `fund.006409.fee_schedule`, `fund.006409.profile`, `fund.006491.cumulative_return`, `fund.006491.annualized_volatility`, `fund.006491.max_drawdown`, `fund.006491.fee_schedule`, `fund.006491.profile`, `fund.006484.cumulative_return`, `fund.006484.annualized_volatility`, `fund.006484.max_drawdown`, `fund.006484.fee_schedule`, `fund.006484.profile`
- 006409于2026-10-21转为李金柳单独管理；006491现任夏晨曦、朱佳组合自2025-03-28开始；006484的郎振东、高翔组合自2022-08-09开始。三季度披露均含国开债，共同发行人及期限风险仍集中；当前实际久期和全量持仓未提供，不能将经理或产品数量当作充分风险分散。
  证据：`fund.006409.manager_history`, `fund.006491.manager_history`, `fund.006484.manager_history`, `fund.006409.published_holdings`, `fund.006491.published_holdings`, `fund.006484.published_holdings`
- 003358跟踪7—10年国开债，样本收益19.91%、波动2.02%、最大回撤2.77%，披露年管理/托管/销售服务费0.15%/0.05%/0.00%，小额申购优惠0.05%。杨真自2022-06-18单独管理，三季度披露持有25国开05等。其期限区间不同于1—3年组，较高历史收益伴随较高样本风险，不能直接替换。
  证据：`fund.003358.profile`, `fund.003358.cumulative_return`, `fund.003358.annualized_volatility`, `fund.003358.max_drawdown`, `fund.003358.fee_schedule`, `fund.003358.manager_history`, `fund.003358.published_holdings`, `fund.006409.profile`
- 海外指数分别比较：050025标普500收益75.96%、波动14.71%、回撤17.64%，年管理/托管/销售服务费0.60%/0.20%/0.00%；270042纳斯达克100为122.63%、21.16%、22.50%，费率0.80%/0.20%/0.00%。小额申购优惠分别0.12%、0.13%。两者指数与风险结构不同，不能按收益选胜者；所给持仓和行业表均为空，无法确认当前全量集中度。
  证据：`fund.050025.profile`, `fund.050025.cumulative_return`, `fund.050025.annualized_volatility`, `fund.050025.max_drawdown`, `fund.050025.fee_schedule`, `fund.050025.published_holdings`, `fund.050025.published_industry_allocation`, `fund.270042.profile`, `fund.270042.cumulative_return`, `fund.270042.annualized_volatility`, `fund.270042.max_drawdown`, `fund.270042.fee_schedule`, `fund.270042.published_holdings`, `fund.270042.published_industry_allocation`
- 050025现任万琼自2021-09-23单独管理，270042现任刘杰自2019-04-12单独管理。经理任期数据不能隔离指数、汇率和市场环境的贡献，不能据此推断超额收益能力。
  证据：`fund.050025.manager_history`, `fund.270042.manager_history`, `fund.050025.profile`, `fund.270042.profile`
- 黄金同类比较：002610收益86.24%、波动19.20%、回撤38.83%；000216为89.51%、19.49%、39.12%。两者年管理/托管/销售服务费均为0.50%/0.10%/0.00%，小额申购优惠均0.06%。000216满365天赎回费为零，002610满730天为零。经理分别为自2016-11-02共同管理的赵云阳、王祥，以及自2018-09-28单独管理的许之彦；输入均无可用穿透持仓。黄金有明显损失风险，低波动排序不构成保本依据。
  证据：`fund.002610.cumulative_return`, `fund.002610.annualized_volatility`, `fund.002610.max_drawdown`, `fund.002610.fee_schedule`, `fund.002610.manager_history`, `fund.002610.published_holdings`, `fund.000216.cumulative_return`, `fund.000216.annualized_volatility`, `fund.000216.max_drawdown`, `fund.000216.fee_schedule`, `fund.000216.manager_history`, `fund.000216.published_holdings`
- 000198样本收益5.50%、年化波动0.0794%、最大回撤0；年管理/托管/销售服务费分别0.30%/0.07%/0.25%，普通申购及赎回列零费率，但特定流动性条件下存在1%强制赎回费条款。刘莹、王昌俊、田瑶现任组合自2023-09-09开始。样本零回撤不保证本金、未来收益或即时兑付，且输入无可用持仓明细。
  证据：`fund.000198.cumulative_return`, `fund.000198.annualized_volatility`, `fund.000198.max_drawdown`, `fund.000198.fee_schedule`, `fund.000198.manager_history`, `fund.000198.published_holdings`, `fund.000198.return_method`
- 001630计算机主题C类样本收益0.12%、波动33.03%、回撤50.41%，年管理/托管/销售服务费0.50%/0.10%/0.20%，申购费明确列0.00%，不能与A类仅按前端费用比较。洪明华自2026-03-07单独管理；三季度直接股票披露覆盖净值2.35%，不代表完整主题暴露。本次战略模板不授权新增该行业倾斜。
  证据：`fund.001630.profile`, `fund.001630.cumulative_return`, `fund.001630.annualized_volatility`, `fund.001630.max_drawdown`, `fund.001630.fee_schedule`, `fund.001630.manager_history`, `fund.001630.published_holdings`, `portfolio.disclosed_holding_overlap`, `client.request`
- 110022主动消费股票A样本收益-23.14%、波动17.67%、回撤40.15%；年管理费1.20%、托管费0.20%，销售服务费横线属于未列示，不能计为零，小额申购优惠0.15%。萧楠自2025-04-12再次单独管理；三季度披露贵州茅台9.96%、美的集团9.48%，股票样本覆盖净值77.88%。其主动风格不同于宽基或行业指数，白酒信号不能证明基金会受益。
  证据：`fund.110022.profile`, `fund.110022.cumulative_return`, `fund.110022.annualized_volatility`, `fund.110022.max_drawdown`, `fund.110022.fee_schedule`, `fund.110022.service_fee`, `fund.110022.manager_history`, `fund.110022.published_holdings`, `portfolio.disclosed_holding_overlap`, `sector.THS_881273.watchlist_eligible`
- Controller战略期初权重及预算为110020：30%/30000元；006409：20%/20000元；006491：20%/20000元；050025：15%/15000元；002610：10%/10000元；000198：5%/5000元。境内股票、债券、海外股票、黄金、现金类分别30%、40%、15%、10%、5%，符合示例期初单基金上限和资产模板；持有后的权重会漂移。
  证据：`portfolio.weights`, `portfolio.initial_budget_cents`, `portfolio.asset_class_weights`, `client.request`
- 候选按较低披露持续费用优先、再按较低样本波动选择，没有证明最优或超额收益。净值收益已包含运营费，不重复扣除；预算是示意金额，未扣申购赎回等交易成本，渠道优惠尚未确认，不能据此直接生成净申购份额。
  证据：`portfolio.selection_rule`, `portfolio.initial_budget_cents`, `fund.110020.fee_schedule`, `fund.006409.fee_schedule`, `fund.006491.fee_schedule`, `fund.050025.fee_schedule`, `fund.002610.fee_schedule`, `fund.000198.fee_schedule`, `scope.missing_data`
- 按候选期初权重买入并持有、不再平衡的历史目标路径，累计收益28.86%、年化波动6.91%、最大回撤11.53%。虽未超过15%历史复核阈值，不能据此认定未来损失受限或客户已适配。该路径不是历史时点选基策略回测，也不包含当前暂停申购后的临时现金执行路径。
  证据：`portfolio.weights`, `portfolio.cumulative_return`, `portfolio.annualized_volatility`, `portfolio.max_drawdown`, `portfolio.selection_rule`, `portfolio.execution_conditions`, `client.request`, `scope.delivery`
- 953期共同净值简单收益的Pearson相关性中，000051与110020为0.9995，000216与002610为0.9997，050025与270042为0.9419，006409与006491为0.8845；同组双持的分散作用有限。110020与006409为-0.1918、与050025为0.1662，仅反映样本。QDII净值日期及交易日间隔不同，低相关不证明同步经济暴露低相关，不能当预测或优化输入。
  证据：`portfolio.observed_return_correlations`, `scope.sampling`
- 三季度已披露直接证券按相同报告期匹配：006409与006491重叠26.55%，与006484重叠31.96%；候选组合已披露重复暴露为组合净值5.31%。006409、006491的披露覆盖分别65.48%、77.68%，仍非全量。000051与110020直接重叠仅0.13%，不能掩盖其共同沪深300暴露；001630与110020披露重叠为零也不能证明无穿透重叠。上述均为披露时点下限，null表示不可得，不能视为当前全量持仓。
  证据：`portfolio.disclosed_holding_overlap`, `fund.000051.profile`, `fund.110020.profile`, `fund.001630.holdings_scope`
- 逐项执行边界：110020的30000元、006409的20000元、006491的20000元、002610的10000元、000198的5000元，平台均观察为开放申购；客户渠道当前状态及适用额度仍未核验。050025的15000元受暂停申购影响，表列日限额100元不构成可买许可，应全额留客户现金，等待核实恢复或另行审核替代，不自动转投。
  证据：`portfolio.initial_budget_cents`, `portfolio.execution_conditions`, `fund.110020.subscription_disclosure`, `fund.006409.subscription_disclosure`, `fund.006491.subscription_disclosure`, `fund.002610.subscription_disclosure`, `fund.000198.subscription_disclosure`, `fund.050025.subscription_disclosure`
- 备选270042平台状态为限大额，日累计上限5元，当前战略预算未配置该基金。它既不是相同指数替代品，也不能假定可承接受限的15000元海外预算；须重新审核产品、渠道和可行额度。
  证据：`fund.270042.subscription_disclosure`, `fund.270042.profile`, `fund.050025.profile`, `portfolio.weights`, `portfolio.initial_budget_cents`, `portfolio.execution_conditions`
- 复核触发条件包括：申购恢复或限额变化、渠道实际费用确认、经理变更、更新持仓显示重复或集中暴露增加、客户期限和流动性需求变化，以及组合历史回撤复核指标越过15%阈值。行业观察名单或趋势变化先触发研究复核，完整穿透和战术边界未明确前不改战略权重；不编造压力情景损益。
  证据：`client.request`, `portfolio.execution_conditions`, `portfolio.disclosed_holding_overlap`, `portfolio.selection_rule`, `scope.missing_data`, `scope.delivery`

## 独立审核

冻结证据支持范围内未发现必修错误。结论仅限真实数据研究草稿，不代表最终交付验收、真实客户适当性确认或交易授权。

结论：no_blocking_findings

- **data**：正确区分真实市场数据与虚构示例客户。样本日期、954个观测及953个收益期与证据一致；交集对齐、QDII异步和不同数据时点均已说明。所用引用键存在，未发现结论与冻结证据矛盾。
- **calculations**：收益、风险指标的百分比换算及四舍五入正确；期初权重、金额和资产类别比例一致，组合累计收益可由期初权重加权各基金累计收益核对。未提供逐期序列，无法独立从底层重算波动率与最大回撤。研究正确区分静态历史路径、策略回测及未来预测。
- **suitability**：明确客户为验证示例，完整解释资金、期限、风险偏好、流动性和单基金约束；未将15%历史回撤阈值解释为未来损失上限，未声称已完成真实适当性或人工验收。
- **selection**：同指数产品进行同类比较，明确短长期债券、不同海外指数及主动消费与宽基的差异。经理、费用、风格与持仓评价有证据支持，并披露消费基金亏损、主题及黄金回撤和候选不足，未宣称历史排序证明未来优势。
- **rotation**：分数、相对收益差和观察名单与证据一致，未将分数解释为胜率。说明未通过样本外验证、收盘信号滞后、分类映射和集中度限制；没有实施轮动或越权改变战略权重，交易成本未计入亦已披露。
- **allocation**：战略权重与预算符合示例模板。准确说明050025暂停申购、100元表列限额不构成购买许可，15000元留客户现金；270042每日5元限额不能承接预算。明确区分货币基金桶、未投资现金及其未重算的临时路径。相关性和披露重叠数值正确，明确QDII异步与部分披露下限。
- **costs**：持续费率及所引申赎费率与冻结表格相符；110022横线未按零处理，000198特殊强制赎回费已说明。明确运营费用已体现在收益中、交易成本未计入、渠道优惠未确认，未把预算当作净申购份额。
- **limitations**：充分披露当前13只基金范围、历史时点成分缺失、完整ETF穿透缺失、实际久期及渠道条件未知等限制。未把空表或零直接重叠当作无经济暴露，未把真实数据称为模拟，未宣称获准交易。

## 数据和方法局限

- 本报告使用冻结输入标记为real的公开数据；客户需求虚构不使市场数据变成模拟数据。本轮未另行联网核实来源，也未完成独立审计或人工验收。
- 研究日期为2026-12-10，净值计算截至2026-12-08，轮动信号截至2026-12-09，估值为2026-11-30官方月末数据，盘中宽度快照另有时间戳；各类数据不代表同一经济时点。
- 净值、分红、万份收益、经理及费率来自输入保存的公开平台资料；沪深300估值附官方PDF来源和校验值。平台申购状态及优惠费率仍需以官方公告和客户渠道确认。
- 样本仅覆盖当前13只基金，按共同日期交集计算，不代表全市场选基。当前候选期初权重的历史持有结果，不证明历史时点能选出这些基金。
- 持仓以2026年三季度披露为主，缺少目标ETF完整穿透及当前全量证券；行业分类口径与同花顺行业价格信号不同，不能直接据此计算当前战术暴露。
- 相关性受QDII估值日期、交易日间隔和样本环境影响；披露重叠仅是报告时点的部分直接证券下限，不能保证未来分散效果。
- 轮动是未通过样本外验证的项目启发式规则，价格指数信号不同于基金总收益；缺少历史时点成分、行业日频估值和拥挤度，不能推导胜率、超额收益或同收盘成交能力。
- 持续运营费用已经体现在净值中；渠道交易费用未纳入历史路径。费率横线及空持仓表表示未知或未提供，不等于费用为零或没有经济暴露。
- 战略权重不等于立即可买方案。暂停申购部分保留客户现金后的收益、波动及回撤没有重新计算，历史目标组合指标不能用于描述这条临时执行路径。
- 期初流动性桶不保证未来储备比例或赎回到账，历史回撤不约束未来损失。最终适当性、执行替代和权重调整均待人工决策。

## 仍需补充或另行核对

- customer_channel_specific_transaction_costs
- complete_ETF_lookthrough
- daily_industry_valuations_and_crowding
- historical_point_in_time_constituents
- actual_customer_suitability_and_human_acceptance
- client_channel_current_subscription_quotas_and_settlement_terms
- exact_CPI_and_PMI_publication_dates
- current_full_holdings_and_actual_bond_duration
- historical_valuation_percentiles
- fund_110022_confirmed_service_fee
- out_of_sample_rotation_validation

冻结证据：`91a643db045ca81aff5909edc53bb39ab7d64093032168aeef0557518376ca34`。

公开持仓具有披露滞后，行业信号不是收益保证。最终取舍由客户和产品负责人决定。
