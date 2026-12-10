# FundPilot 基金选择与资产配置研究

数据：真实公开数据。
状态：独立审核后的待人工验收草稿；不执行交易。

研究快照日期：2026-12-10。

## 客户需求与适配

这是命令验证示例，is_fictional=true，不是真实客户画像；市场数据仍为真实数据。示例本金10万元、期限5年、中等风险、期初流动性桶5%、单基金上限30%，仅限公募，不加杠杆或做空。Controller已通过输入与期初配置约束检查，但未完成真实适当性核验、独立Agent复核或人工验收。基金及组合共同样本为2023-01-03至2026-12-08，954个观测、953个收益期，年化因子252；区间累计收益不能作为未来5年收益预测。

## 市场环境

宽基配置与行业观察分开判断。沪深300已有官方月末估值，但缺少历史估值分位和每日行业估值，不能据此认定便宜或给出目标收益。宏观数据分别属于月度观察期和LPR报价日，不能视为同日信号；CPI、PMI的原始发布日期未提供。覆盖行业的中期趋势宽度较弱，而盘中上涨比例较高的行业不一定已形成持续趋势。现有信息不足以证明宽基或某行业未来占优。

## 板块轮动

截至2026-12-09，以沪深300价格指数为基准，项目按21、63、126期相对强弱的横截面百分位分别赋权20%、50%、30%，再用126期均线趋势和63期相对强弱筛选观察名单。银行、白酒、黑色家电、小家电、保险入围；港口航运虽得分较高，仍未通过趋势过滤。相对跑赢可以发生在绝对下跌期间。得分是未经样本外验证的项目规则，不是胜率；收盘观察也不意味着可按同一收盘价成交。行业分类、ETF完整穿透和战术边界不足，维持Controller战略候选权重，不据此追涨或增配消费基金。

## 配置方案与备选

保留Controller已校验的期初候选：110020为30%/30000元，006484为20%/20000元，003358为20%/20000元，050025为15%/15000元，002610为10%/10000元，000198为5%/5000元。对应境内股票30%、债券40%、海外股票15%、黄金10%、现金类5%，符合示例战略模板和单基金上限。费用优先、再按历史波动排序只是透明规则，并非最优组合证明。历史计算为期初权重买入并持有、不再平衡的份额路径，权重随后漂移；不是恒定权重组合或选基策略回测。预算按分取整，仅作示意，未计渠道交易成本，不能保证费用支付后仍完全满足目标。050025暂停申购使候选暂不能直接执行，须人工确认可交易性和处理方案。样本组合累计收益30.82%、年化波动6.81%、最大回撤11.04%，未超过15%历史复核阈值；该阈值不是未来损失上限，期初现金类比例也不保证未来储备或到账能力。

## 基金比较

### 110020

Controller的沪深300候选。与000051属于较可比的同指数A类，披露运营费相同，样本波动略低支持规则内选择，但优势很小，不能证明持续领先。现任组合为余海燕、庞亚平；披露直接持股含长鑫科技、贵州茅台等，只是联接基金局部暴露。若渠道条件或跟踪表现改变，可复核000051。

证据：`portfolio.selection_rule`, `fund.110020.profile`, `fund.110020.annualized_volatility`, `fund.000051.annualized_volatility`, `fund.110020.manager_history`, `fund.110020.published_holdings`, `fund.110020.holdings_scope`

### 000051

同指数备选，不能因未入选就认定较差。赵宗庭当前单独管理阶段未覆盖全部样本；其较早免赎回费的披露安排可能影响实际持有成本。直接持股和行业表均未完整穿透目标ETF，不宜与110020叠加后声称获得额外指数分散。

证据：`fund.000051.profile`, `fund.000051.fee_schedule`, `fund.000051.manager_history`, `fund.000051.published_holdings`, `fund.000051.published_industry_allocation`, `fund.000051.holdings_scope`, `fund.110020.profile`

### 006484

Controller短期限国开债候选，经理为郎振东、高翔，披露债券含18国开05、25国开清发02。与003358期限区间不同，样本风险较低不能证明管理能力更强；仍有利率、流动性和再投资风险。可作为债券期限调整时的复核对象，不能擅自替换长债权重。

证据：`portfolio.selection_rule`, `fund.006484.profile`, `fund.006484.manager_history`, `fund.006484.published_holdings`, `fund.006484.annualized_volatility`, `fund.003358.profile`

### 003358

Controller较长期限国开债候选，经理杨真，披露持仓集中于国开债。相对006484，样本收益较高也伴随更大波动与回撤，不能按收益直接选优；实际久期未给出。费率页面存在不同金额档表，交易前须确认申购口径。

证据：`portfolio.selection_rule`, `fund.003358.profile`, `fund.003358.manager_history`, `fund.003358.published_holdings`, `fund.003358.cumulative_return`, `fund.003358.annualized_volatility`, `fund.003358.max_drawdown`, `fund.003358.fee_schedule`, `fund.006484.profile`

### 050025

Controller海外股票候选，经理万琼，跟踪标普500；披露持仓及行业表为空，不能声称已核验完整海外暴露。披露费率和样本波动低于270042，但指数不同。页面显示暂停申购，候选预算目前缺乏可执行性，须先核实开放状态并由人工决定后续处理。

证据：`portfolio.selection_rule`, `fund.050025.profile`, `fund.050025.manager_history`, `fund.050025.published_holdings`, `fund.050025.published_industry_allocation`, `fund.050025.fee_schedule`, `fund.270042.profile`

### 270042

纳斯达克100备选，经理刘杰。与标普500并非同指数产品，较高历史收益不足以支持替换；集中度、汇率及跨境交易风险仍待穿透核验。页面限额也使其无法直接承接海外候选预算，不能作为自动替代方案。

证据：`fund.270042.profile`, `fund.270042.manager_history`, `fund.270042.cumulative_return`, `fund.270042.fee_schedule`, `fund.270042.published_holdings`, `fund.050025.profile`, `portfolio.initial_budget_cents`

### 002610

Controller黄金候选，经理赵云阳、王祥。与000216同属黄金联接A类，披露运营费相同，样本波动略低符合排序规则；收益较低及持有期赎回费用也是反证。没有目标ETF完整穿透，黄金分散作用不能视为保本。

证据：`portfolio.selection_rule`, `fund.002610.profile`, `fund.002610.manager_history`, `fund.002610.annualized_volatility`, `fund.002610.fee_schedule`, `fund.002610.published_holdings`, `fund.000216.profile`

### 000216

黄金同类备选，经理许之彦。样本收益较高但波动、回撤也略高，未构成单向优势；不同持有期的赎回费用可能改变实际选择。两只均无本次可用的完整持仓，不能通过同时持有就认定黄金风险被充分分散。

证据：`fund.000216.profile`, `fund.000216.manager_history`, `fund.000216.cumulative_return`, `fund.000216.annualized_volatility`, `fund.000216.max_drawdown`, `fund.000216.fee_schedule`, `fund.000216.published_holdings`, `fund.002610.profile`

### 000198

Controller期初流动性桶采用的货币基金，经理刘莹、王昌俊、田瑶。本样本无回撤不代表本金或即时赎回保证；未提供持仓，特殊强制赎回费条件及渠道到账安排须核验。输入没有其他货币基金，无法完成货币同类择优。

证据：`portfolio.weights`, `fund.000198.profile`, `fund.000198.manager_history`, `fund.000198.max_drawdown`, `fund.000198.fee_schedule`, `fund.000198.published_holdings`, `scope.missing_data`

### 001630

计算机主题C类，不作为本次宽基核心替代。经理洪明华当前单独管理阶段仅覆盖部分样本；披露海康威视、中科曙光等直接持股无法代表全部ETF暴露。行业、份额和收费结构均不同于沪深300A类；高历史风险及缺少战术授权支持继续观察。

证据：`client.request`, `fund.001630.profile`, `fund.001630.manager_history`, `fund.001630.published_holdings`, `fund.001630.holdings_scope`, `fund.001630.annualized_volatility`, `fund.001630.max_drawdown`

### 110022

主动消费基金，不是白酒行业指数或沪深300的同类替代。经理萧楠，披露持仓含贵州茅台、美的集团、比亚迪，存在消费及制造业集中暴露。销售服务费横线表示未列明，不能按零计。白酒观察信号不足以覆盖历史回撤、费用及主动管理风险，本次不加入战略候选。

证据：`client.request`, `fund.110022.profile`, `fund.110022.manager_history`, `fund.110022.published_holdings`, `fund.110022.published_industry_allocation`, `fund.110022.service_fee`, `fund.110022.max_drawdown`, `sector.THS_881273.watchlist_eligible`

## 主张与依据

- 需求为命令验证示例：本金100000元、5年、中等风险、期初流动性比例5%，历史回撤复核阈值15%；公募限定、无杠杆和做空、单基金上限30%。通过计算约束检查不等于真实适当性核验或人工验收。
  证据：`client.request`, `portfolio.weights`, `portfolio.asset_class_weights`, `scope.delivery`
- 基金与组合使用2023-01-03至2026-12-08的共同样本，954个观测、953个收益期、年化因子252；按日期交集对齐且未填充，QDII同日期不等于经济暴露同步。累计收益不是未来5年预测。
  证据：`portfolio.start_date`, `portfolio.end_date`, `portfolio.observations`, `portfolio.return_periods`, `portfolio.periods_per_year`, `scope.sampling`, `client.request`
- 沪深300官方2026-11-30月末估值为PE TTM 13.37倍、PB 1.31倍、股息率2.61%。这是宽基月末截面，缺少历史分位与行业每日估值，无法据此证明低估或推导收益。
  证据：`market.csi300_official_monthly_valuation`, `scope.missing_data`
- 2026年11月CPI同比0.6%、环比-0.2%；制造业PMI为49.4、非制造业PMI为49.7。输入提供观察月份而未提供原始发布日期，不能补造发布时间，也不能直接据此预测基金涨跌。
  证据：`macro.cpi.recent_source_rows`, `macro.pmi.recent_source_rows`
- LPR最近输入报价日为2026-11-20，1年期3.0%、5年期3.5%；它是贷款市场报价利率，不是无风险利率，也不能直接替代债券收益率或折现率。
  证据：`macro.lpr.recent_source_rows`
- 覆盖行业指数中，位于126期均线上方的比例为5.56%，仅描述该覆盖范围。2026-12-10T06:07:47.458439+00:00的实时快照覆盖90个行业，展示上涨比例最高和最低各十项，不能与前日收盘趋势混为一谈；供应商净流入也不是基金投资者申购。
  证据：`market.industry_breadth_above_ma126`, `market.live_industry_breadth_and_flow`, `market.sector_classification`
- 银行、白酒、黑色家电的相对强弱得分分别为98.99、98.09、97.19，63期相对动量分别为16.63、18.83、15.88个百分点，均进入观察名单；小家电、保险也入围。港口航运得分91.12、63期相对动量4.96个百分点，仍未入围，说明高分不能代替趋势过滤，更不代表上涨概率。
  证据：`sector.THS_881155.relative_strength_score`, `sector.THS_881155.relative_momentum_63`, `sector.THS_881155.watchlist_eligible`, `sector.THS_881273.relative_strength_score`, `sector.THS_881273.relative_momentum_63`, `sector.THS_881273.watchlist_eligible`, `sector.THS_881132.relative_strength_score`, `sector.THS_881132.relative_momentum_63`, `sector.THS_881132.watchlist_eligible`, `sector.THS_881173.watchlist_eligible`, `sector.THS_881156.watchlist_eligible`, `sector.THS_881148.relative_strength_score`, `sector.THS_881148.relative_momentum_63`, `sector.THS_881148.watchlist_eligible`
- 沪深300同类A份额比较：110020样本累计收益13.57%、年化波动16.34%、最大回撤21.42%；000051分别为13.22%、16.59%、21.64%。两只披露管理费均为0.15%/年、托管费0.05%/年、销售服务费0.00%/年。小额申购页面均列原费率1.20%、天天基金优惠0.12%，不代表客户实际成交费率。110020满730天赎回费为零，000051满1年为零；因此历史波动略低并不能保证110020全成本更优。
  证据：`fund.110020.cumulative_return`, `fund.110020.annualized_volatility`, `fund.110020.max_drawdown`, `fund.110020.profile`, `fund.110020.fee_schedule`, `fund.000051.cumulative_return`, `fund.000051.annualized_volatility`, `fund.000051.max_drawdown`, `fund.000051.profile`, `fund.000051.fee_schedule`, `scope.missing_data`
- 110020现任组合余海燕、庞亚平的当前任期自2022-12-15起；000051赵宗庭单独任期自2024-11-25起，更早为共同管理，不能把全样本表现归给当前单独任期。两只2026年三季度直接持股均含长鑫科技、宁德时代等；这些小比例直接持股及行业表没有完整穿透目标ETF，不能据其金融业比例推导全部银行暴露。三季度是报告期，不是已知的公告发布日期。
  证据：`fund.110020.manager_history`, `fund.000051.manager_history`, `fund.110020.published_holdings`, `fund.000051.published_holdings`, `fund.110020.published_industry_allocation`, `fund.000051.published_industry_allocation`, `fund.110020.holdings_scope`, `fund.000051.holdings_scope`
- 债券期限比较：006484跟踪1—3年国开债，累计收益12.40%、年化波动0.89%、最大回撤1.07%；003358跟踪7—10年国开债，分别为19.91%、2.02%、2.77%。两只披露管理费0.15%/年、托管费0.05%/年、销售服务费0.00%/年。期限不同，不构成同久期排名；较长债券期限通常意味着更大的利率敏感性，但实际组合久期和压力损失未知。
  证据：`fund.006484.profile`, `fund.006484.cumulative_return`, `fund.006484.annualized_volatility`, `fund.006484.max_drawdown`, `fund.003358.profile`, `fund.003358.cumulative_return`, `fund.003358.annualized_volatility`, `fund.003358.max_drawdown`
- 006484郎振东、高翔共同任期自2022-08-09起，003358杨真单独任期自2022-06-18起；三季度主要披露均为国开债，不代表发行人风险已充分分散。006484小额申购展示0.50%原费率、0.05%优惠，持满30天赎回费为零；003358存在0.60%/0.06%和0.50%/0.05%两组金额档表，需核实具体适用口径，满730天赎回费为零。
  证据：`fund.006484.manager_history`, `fund.003358.manager_history`, `fund.006484.published_holdings`, `fund.003358.published_holdings`, `fund.006484.fee_schedule`, `fund.003358.fee_schedule`
- 海外股票不同指数比较：050025标普500累计收益75.96%、年化波动14.71%、最大回撤17.64%；270042纳斯达克100分别为122.63%、21.16%、22.50%。管理费/托管费/销售服务费分别为0.60%/0.20%/0.00%和0.80%/0.20%/0.00%，均为年费率。050025经理万琼当前单独任期自2021-09-23起，270042刘杰自2019-04-12起。两只本次持仓和行业表均为空；不能按收益直接选优，也不能证明较低费用足以弥补指数暴露差异。
  证据：`fund.050025.profile`, `fund.050025.cumulative_return`, `fund.050025.annualized_volatility`, `fund.050025.max_drawdown`, `fund.050025.manager_history`, `fund.050025.published_holdings`, `fund.050025.published_industry_allocation`, `fund.270042.profile`, `fund.270042.cumulative_return`, `fund.270042.annualized_volatility`, `fund.270042.max_drawdown`, `fund.270042.manager_history`, `fund.270042.published_holdings`, `fund.270042.published_industry_allocation`
- 050025页面显示暂停申购，同时保留100元日限额字段，不能据限额认定可买；270042为限大额、日限额5元，无法直接替代15000元海外预算。小额申购展示原费率/优惠分别为1.20%/0.12%、1.30%/0.13%；050025满1095天、270042满2年赎回费为零。两者均列T+2确认，确认日不等于资金到账日。须复核渠道和公告后再由人工决定配置落实方式。
  证据：`fund.050025.fee_schedule`, `fund.270042.fee_schedule`, `portfolio.initial_budget_cents`, `scope.missing_data`, `scope.delivery`
- 黄金同类A份额比较：002610累计收益86.24%、年化波动19.20%、最大回撤38.83%；000216分别为89.51%、19.49%、39.12%。两只披露管理费0.50%/年、托管费0.10%/年、销售服务费0.00%/年，小额申购均展示0.60%原费率、0.06%优惠。002610满730天、000216满365天赎回费为零。002610波动略低支持Controller排序，但收益与持有期费用提供了反证。
  证据：`fund.002610.cumulative_return`, `fund.002610.annualized_volatility`, `fund.002610.max_drawdown`, `fund.002610.profile`, `fund.002610.fee_schedule`, `fund.000216.cumulative_return`, `fund.000216.annualized_volatility`, `fund.000216.max_drawdown`, `fund.000216.profile`, `fund.000216.fee_schedule`, `portfolio.selection_rule`
- 002610赵云阳、王祥共同任期自2016-11-02起；000216许之彦单独任期自2018-09-28起。两只黄金联接本次披露持仓表均为空，不能把空表理解为没有资产，也不能由贵金属股票行业信号推断黄金联接完整暴露或保值效果。
  证据：`fund.002610.manager_history`, `fund.000216.manager_history`, `fund.002610.published_holdings`, `fund.000216.published_holdings`, `fund.002610.holdings_scope`, `fund.000216.holdings_scope`, `sector.THS_881169.watchlist_eligible`
- 000198累计收益5.50%、年化波动约0.08%、样本最大回撤0.00%，由每日万份收益复利构建，不能与存款保证混同。披露管理费0.30%/年、托管费0.07%/年、销售服务费0.25%/年；普通申赎展示零费率，但特定流动性与大额赎回条件下存在1%强制赎回费。刘莹、王昌俊、田瑶当前组合任期自2023-09-09起；持仓表为空，缺少同类对照及渠道到账证据。
  证据：`fund.000198.cumulative_return`, `fund.000198.annualized_volatility`, `fund.000198.max_drawdown`, `fund.000198.return_method`, `fund.000198.profile`, `fund.000198.fee_schedule`, `fund.000198.manager_history`, `fund.000198.published_holdings`, `scope.missing_data`
- 001630计算机主题C类累计收益0.12%、年化波动33.03%、最大回撤50.41%；管理费0.50%/年、托管费0.10%/年、销售服务费0.20%/年，申购展示零费率，持有不足7天赎回费1.50%。洪明华单独任期自2026-03-07起，不能解释整个样本；三季度海康威视、中科曙光等直接持股没有完整穿透ETF。输入没有相同指数同份额对照，不能与沪深300A类直接排名，也不符合本次无战术行业倾斜的政策。
  证据：`fund.001630.cumulative_return`, `fund.001630.annualized_volatility`, `fund.001630.max_drawdown`, `fund.001630.profile`, `fund.001630.fee_schedule`, `fund.001630.manager_history`, `fund.001630.published_holdings`, `fund.001630.holdings_scope`, `client.request`
- 110022主动消费A类累计收益-23.14%、年化波动17.67%、最大回撤40.15%；管理费1.20%/年、托管费0.20%/年，销售服务费未列明，不能当零。小额申购展示1.50%原费率、0.15%优惠，满730天赎回费为零。萧楠当前单独任期自2025-04-12起，更早有共同管理阶段；三季度贵州茅台占净值9.96%、美的集团9.48%，行业表制造业88.40%，反映披露口径下的集中暴露。白酒入围不等于整个主动消费基金受益，缺少同风格同类对照。
  证据：`fund.110022.cumulative_return`, `fund.110022.annualized_volatility`, `fund.110022.max_drawdown`, `fund.110022.profile`, `fund.110022.service_fee`, `fund.110022.fee_schedule`, `fund.110022.manager_history`, `fund.110022.published_holdings`, `fund.110022.published_industry_allocation`, `sector.THS_881273.watchlist_eligible`
- Controller期初候选为110020占30%/30000元、006484占20%/20000元、003358占20%/20000元、050025占15%/15000元、002610占10%/10000元、000198占5%/5000元；对应境内股票30%、债券40%、海外股票15%、黄金10%、现金类5%。这是已披露战略模板下的预算，不是最优权重证明；现金桶采用货币基金，不等于银行现金。
  证据：`portfolio.weights`, `portfolio.initial_budget_cents`, `portfolio.asset_class_weights`, `portfolio.selection_rule`, `client.request`, `fund.000198.asset_class`
- 候选历史路径累计收益30.82%、年化波动6.81%、最大回撤11.04%，低于15%历史复核阈值，但不能证明适合真实客户或限制未来损失。该路径以当前候选期初买入并持有，不再平衡，持有权重会漂移；没有历史时点选基过程，不能当作选基策略回测。行业观察与持仓穿透不足，不授权改动战略权重。
  证据：`portfolio.cumulative_return`, `portfolio.annualized_volatility`, `portfolio.max_drawdown`, `portfolio.weights`, `portfolio.selection_rule`, `client.request`, `scope.sampling`, `scope.missing_data`, `scope.delivery`
- 披露运营费已体现在所用净值或收益中，不从历史收益重复扣除；列示年费率也不等于完整穿透后的全部成本。期初预算未扣渠道申购、赎回等交易成本，按分取整不保证实际成交份额与目标完全一致。发生申购暂停或限额变化、经理变动、持仓和风格变化、渠道费率变化、流动性需求变化，或回撤触及15%复核阈值时，应重新核验并提交人工决策；未给出任何压力情景损失估计。
  证据：`fund.110020.return_method`, `fund.003358.return_method`, `fund.000198.return_method`, `portfolio.initial_budget_cents`, `fund.050025.fee_schedule`, `fund.270042.fee_schedule`, `scope.missing_data`, `client.request`, `scope.delivery`

## 独立审核

未发现虚构数字、实质性错误引用、越权配置或将历史路径冒充策略回测等阻断问题。结论仅限冻结证据范围内的研究审核，不构成最终交付批准、真实客户适当性确认或交易授权。

结论：no_blocking_findings

- **data**：正确区分真实市场数据与虚构示例客户，并区分基金截止日、行业收盘日、实时快照和月度观察期。所用引用键均存在，未将空表解释为零持仓或完整穿透。
- **calculations**：所列收益、波动、回撤及百分比换算与冻结指标一致；期初权重加权累计收益约为30.8243%，预算合计100000元。冻结输入没有完整收益序列，无法独立重算波动和最大回撤，仅能核对已给指标及方法表述。
- **suitability**：准确披露示例客户、五年期限、中等风险、期初储备及单基金上限，未把约束检查等同于真实适当性核验，也未承诺未来损失上限或即时赎回。
- **selection**：沪深300和黄金产品按较可比份额比较；明确区分国开债期限、海外指数及主动消费和主题产品，披露收益较低、亏损、回撤、经理任期与可交易性缺点，未宣称最优或持续领先。
- **rotation**：观察名单、得分和相对动量与证据一致，正确区分分数和胜率、相对跑赢和绝对上涨。已说明样本外验证不足、收盘成交限制和行业映射缺口，未据此改变战略权重。
- **allocation**：六只基金期初权重与金额符合冻结战略模板，总权重100%，单基金不超过30%。正确界定为买入持有且权重漂移的历史路径，并披露050025暂停申购造成的执行缺口。
- **costs**：年费率、渠道优惠展示和持有期赎回费与证据一致，未把110022销售服务费横线当零。已说明运营费内含、交易成本未计及渠道费用未知，未重复扣费或声称全成本最优。
- **limitations**：已披露当前基金集合范围、披露滞后、完整穿透缺失、压力情景未知及人工验收待完成；相关性与组合持仓重叠尚可更明确列为未完成核验事项。
- warning：研究已说明完整ETF穿透缺失，但未明确说明未提供相关系数矩阵，也未完成组合层面的持仓重叠量化。同指数重复暴露提示不能替代这些核验。；在限制中明确补充：未提供基金收益相关性矩阵，且局部持仓不足以量化完整组合重叠，因此不能据资产类别数量或基金数量认定分散效果已获充分验证；无需补造数值。

## 数据和方法局限

- 真实公开数据研究草稿。客户需求为验证示例，不意味着市场数据虚构；截至本轮未完成独立Agent审核或人工验收。
- 基金计算截至2026-12-08，行业收盘信号截至2026-12-09，研究日期为2026-12-10；实时行业快照另有采集时刻，不能统一当作同日收盘信息。
- 基金收益依据公开净值与已披露现金分红再投资构建；货币基金依据每日万份收益复利构建。使用交集日期且不填充，保留现金收益累积；QDII日期对齐不消除海外市场与汇率暴露的时差。
- 基金资料、费率表和经理任期为输入公开页面快照，包含天天基金优惠展示；实际渠道费用与适用条件未知。横线和空表不代表零费用或零持仓，费率表存在多组口径时须核对管理人公告。
- 持仓和行业配置主要对应2026年三季度及2026-09-30，具有披露滞后；原始公告日期未提供。经理表中的“至今”为来源快照口径，任职回报未用于替代共同样本比较。
- ETF联接直接持股和保留的来源行业分类不是目标ETF全量穿透；海外、黄金和货币基金空表不能支持完整暴露判断。基金披露行业分类不能直接映射为同花顺行业信号。
- 行业使用同花顺分类和价格指数，以沪深300新浪价格指数作相对基准；价格信号与基金总收益口径不同。行业宽度只描述覆盖的行业指数，实时供应商净流入不是基金净申购。
- 沪深300估值来自输入所列指数公司官方月末事实表，仅为2026-11-30截面；不包含每日行业估值、历史分位或拥挤度。宏观来源行的观察期与LPR报价日已区分，CPI和PMI原始发布日期未知。
- 21、63、126期相对强弱加权及趋势过滤是未经样本外验证的项目启发式规则，得分不是胜率；缺少历史时点成分，不能证明行业信号可交易或具有稳定超额收益。
- 范围仅为当前输入基金集合。费用优先和样本波动排序不证明最优，历史当前候选持有路径也不是历史选基策略回测。候选存在申购可执行性缺口，需人工复核后才能形成实际方案。
- 历史回撤不是未来损失上限，期初货币基金桶不保证持续储备、即时到账或本金安全；未知压力情景结果不得补造。

## 仍需补充或另行核对

- customer_channel_specific_transaction_costs
- complete_ETF_lookthrough
- daily_industry_valuations_and_crowding
- historical_point_in_time_constituents
- CPI_PMI_original_release_dates_and_primary_publication_metadata
- holdings_original_announcement_dates_and_complete_portfolio
- manager_change_original_announcement_dates
- actual_bond_duration_and_stress_scenario_results
- customer_channel_subscription_availability_and_redemption_arrival_times
- comparable_peers_for_single_fund_peer_groups
- real_customer_suitability_and_human_acceptance

冻结证据：`34ad7a27e9631cdeeda2aee0645e2f74189663cf21bc9d18d7f48dd456058ea7`。

公开持仓具有披露滞后，行业信号不是收益保证。最终取舍由客户和产品负责人决定。
