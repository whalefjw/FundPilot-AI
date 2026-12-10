# FundPilot 第三步：Codex 研究与独立审核演示

**仅为模拟数据研究；不是给真实个人投资者的配置建议，也没有人工验收。**

研究截至日期：2024-12-19。模型执行与上下文隔离证据请核对 session-record.json；仅有 JSON 文件不能证明实际模型调用。

## 客户需求与适配

本次需求是解释虚构客户的基金比较与固定配置。客户金额、期限、风险偏好及期初约束见claims；输入已标记期初约束通过，并约定仅公募、无杠杆、无卖空。本次接受所给计算结果，未独立重跑或核验产品真实性。中等风险标签不足以确定可承受损失、实际现金需求及真实适当性，不能评价真实用户是否适合该组合。

## 市场与板块轮动

宽基与行业应分开研究：SYN_BROAD只是所给轮动分析的比较基准，未提供足够证据形成宽基市场趋势或估值判断。国内权益基金也没有经过宽基跟踪核验。行业相对表现只能说明相对该基准的历史强弱，不能编造宏观解释或推导整体市场上涨。

21/63/126期相对动量分别观察较短、中等及较长窗口相对宽基的表现，正值表示该窗口相对更强，不等于自身绝对上涨。项目将这些窗口的相对强弱百分位加权评分，并结合126期均线趋势和63期相对强弱筛选观察名单。医药虽得分最高且满足均线条件，中期相对动量仍为负；科技长期相对动量为正，但近期、中期与趋势条件不足；消费各窗口均偏弱。当前全部行业观察名单资格为否，具体数字与反证见claims。缺少估值、宏观、市场宽度及基金持仓映射，结论仅限规则下的历史信号解释，不支持配置变更。

## 基金同类比较与备选

### SYN_EQ_A

国内权益同类中，A区间亏损较少，但波动和最大回撤高于B。若研究重点是降低历史波动与回撤，可将B作为替代研究对象；费用和风格证据缺失，暂不形成替换结论。

证据：`fund.SYN_EQ_A.asset_class`, `fund.SYN_EQ_B.asset_class`, `fund.SYN_EQ_A.cumulative_return`, `fund.SYN_EQ_B.cumulative_return`, `fund.SYN_EQ_A.annualized_volatility`, `fund.SYN_EQ_B.annualized_volatility`, `fund.SYN_EQ_A.max_drawdown`, `fund.SYN_EQ_B.max_drawdown`, `scope.missing_data`

### SYN_EQ_B

B的历史波动和回撤低于A，但区间亏损更多，不能称为低风险或保本。若关注区间收益表现，可重新比较A；需先确认二者持仓重叠及风格差异，不能仅凭各占一份就认定分散有效。

证据：`fund.SYN_EQ_A.asset_class`, `fund.SYN_EQ_B.asset_class`, `fund.SYN_EQ_A.cumulative_return`, `fund.SYN_EQ_B.cumulative_return`, `fund.SYN_EQ_A.annualized_volatility`, `fund.SYN_EQ_B.annualized_volatility`, `fund.SYN_EQ_A.max_drawdown`, `fund.SYN_EQ_B.max_drawdown`, `scope.missing_data`

### SYN_BOND_A

债券同类中，A样本收益较高、波动和回撤较低，可优先补充尽调。已知仍有历史回撤，久期和信用风险未知；B可作为比较对象，当前证据不足以支持集中替换。

证据：`fund.SYN_BOND_A.asset_class`, `fund.SYN_BOND_B.asset_class`, `fund.SYN_BOND_A.cumulative_return`, `fund.SYN_BOND_B.cumulative_return`, `fund.SYN_BOND_A.annualized_volatility`, `fund.SYN_BOND_B.annualized_volatility`, `fund.SYN_BOND_A.max_drawdown`, `fund.SYN_BOND_B.max_drawdown`, `scope.missing_data`

### SYN_BOND_B

B样本收益低于A，波动和回撤高于A，是当前比较中的缺点。A是现有同类替代研究对象；若后续证实B具有不同久期或信用暴露，可能改变判断，目前不能认定其冗余。

证据：`fund.SYN_BOND_A.asset_class`, `fund.SYN_BOND_B.asset_class`, `fund.SYN_BOND_A.cumulative_return`, `fund.SYN_BOND_B.cumulative_return`, `fund.SYN_BOND_A.annualized_volatility`, `fund.SYN_BOND_B.annualized_volatility`, `fund.SYN_BOND_A.max_drawdown`, `fund.SYN_BOND_B.max_drawdown`, `scope.missing_data`

### SYN_OVERSEAS

海外权益样本亏损且回撤明显。仅有一个该类候选，无法完成同类比较；先补充地区、币种、对冲及持仓信息，再研究保留条件，不与国内权益或黄金直接按收益排序。

证据：`fund.SYN_OVERSEAS.asset_class`, `fund.SYN_OVERSEAS.cumulative_return`, `fund.SYN_OVERSEAS.annualized_volatility`, `fund.SYN_OVERSEAS.max_drawdown`, `scope.missing_data`

### SYN_GOLD

黄金样本存在明显亏损和回撤，不能仅凭资产名称认定具有避险效果。没有同类替代候选；应先检验与其他资产的共同下跌及压力情景，再评价其配置作用。

证据：`fund.SYN_GOLD.asset_class`, `fund.SYN_GOLD.cumulative_return`, `fund.SYN_GOLD.annualized_volatility`, `fund.SYN_GOLD.max_drawdown`, `scope.missing_data`

### SYN_CASH

现金类模拟路径平稳，承担期初储备角色。实际赎回和费用证据不足，历史零回撤不证明真实流动性或本金保障；该类没有其他候选，暂不能研究产品替换。

证据：`fund.SYN_CASH.asset_class`, `fund.SYN_CASH.cumulative_return`, `fund.SYN_CASH.annualized_volatility`, `fund.SYN_CASH.max_drawdown`, `fund.SYN_CASH.initial_weight`, `client.liquidity_reserve_ratio`, `scope.missing_data`

## 配置解释

固定组合的期初资产类别为债券40%、国内权益30%、海外权益15%、黄金10%、现金5%。单基金权重为SYN_BOND_A与SYN_BOND_B各20%，SYN_EQ_A、SYN_EQ_B与SYN_OVERSEAS各15%，SYN_GOLD为10%，SYN_CASH为5%。这提供了资产类别层面的分散，但缺少持仓重叠、相关性及压力情景证据，不能确认实际风险分散效果。组合按期初份额买入持有、不再平衡，权重会漂移；现金仅代表期初储备，不保证未来赎回能力或储备比例。行业信号缺少基金持仓映射及已批准的战术边界，维持固定组合研究口径，不据此调整权重。上述判断见配置与组合相关claims。

## 主张与量化证据

- 虚构客户资金为人民币100000元，计划期限5年，风险偏好为中等，期初现金储备要求5%，单基金期初权重上限30%。这些是演示约束，不能据此评价真实用户适当性，也不能把5年期限理解为收益承诺。
  证据：`client.capital`, `client.investment_horizon_years`, `client.risk_preference`, `client.liquidity_reserve_ratio`, `client.max_single_fund_weight`, `scope.delivery`
- 期初权重为债券A、B各20%，国内权益A、B各15%，海外权益15%，黄金10%，现金5%；合计100%，均为正值，各单基金未超过30%，现金恰好达到5%要求。输入已标记期初约束校验通过，本次未重新执行计算；这些校验不保证持有期间持续满足约束。
  证据：`fund.SYN_BOND_A.initial_weight`, `fund.SYN_BOND_B.initial_weight`, `fund.SYN_CASH.initial_weight`, `fund.SYN_EQ_A.initial_weight`, `fund.SYN_EQ_B.initial_weight`, `fund.SYN_GOLD.initial_weight`, `fund.SYN_OVERSEAS.initial_weight`, `client.max_single_fund_weight`, `client.liquidity_reserve_ratio`
- 组合及全部基金的样本均为2024-01-02至2024-12-19，253个观测、252个收益期，年化因子为每年252期。累计收益是该区间的结果，不是年化收益，也不是客户未来5年的收益预测。
  证据：`portfolio.start_date`, `portfolio.end_date`, `portfolio.observations`, `portfolio.return_periods`, `portfolio.periods_per_year`, `fund.SYN_BOND_A.start_date`, `fund.SYN_BOND_A.end_date`, `fund.SYN_BOND_A.observations`, `fund.SYN_BOND_A.return_periods`, `fund.SYN_BOND_A.periods_per_year`, `fund.SYN_BOND_B.start_date`, `fund.SYN_BOND_B.end_date`, `fund.SYN_BOND_B.observations`, `fund.SYN_BOND_B.return_periods`, `fund.SYN_BOND_B.periods_per_year`, `fund.SYN_CASH.start_date`, `fund.SYN_CASH.end_date`, `fund.SYN_CASH.observations`, `fund.SYN_CASH.return_periods`, `fund.SYN_CASH.periods_per_year`, `fund.SYN_EQ_A.start_date`, `fund.SYN_EQ_A.end_date`, `fund.SYN_EQ_A.observations`, `fund.SYN_EQ_A.return_periods`, `fund.SYN_EQ_A.periods_per_year`, `fund.SYN_EQ_B.start_date`, `fund.SYN_EQ_B.end_date`, `fund.SYN_EQ_B.observations`, `fund.SYN_EQ_B.return_periods`, `fund.SYN_EQ_B.periods_per_year`, `fund.SYN_GOLD.start_date`, `fund.SYN_GOLD.end_date`, `fund.SYN_GOLD.observations`, `fund.SYN_GOLD.return_periods`, `fund.SYN_GOLD.periods_per_year`, `fund.SYN_OVERSEAS.start_date`, `fund.SYN_OVERSEAS.end_date`, `fund.SYN_OVERSEAS.observations`, `fund.SYN_OVERSEAS.return_periods`, `fund.SYN_OVERSEAS.periods_per_year`, `client.investment_horizon_years`
- 国内权益类别标签不能证明基金跟踪宽基。行业轮动相对强弱也不能代替宽基市场判断；缺少宽基完整表现、估值、宏观及市场宽度证据，无法判断整体市场是否值得增加风险敞口。
  证据：`fund.SYN_EQ_A.asset_class`, `fund.SYN_EQ_B.asset_class`, `scope.missing_data`
- 医药相对宽基的21/63/126期动量依次为+2.86%、-0.78%、+10.13%，项目得分100，位于126期均线上方，但观察名单资格为否。中期相对动量为负，是对高分的反证；高分不能覆盖筛选条件，也不代表100%的胜率。
  证据：`sector.SYN_HEALTH.relative_momentum_21`, `sector.SYN_HEALTH.relative_momentum_63`, `sector.SYN_HEALTH.relative_momentum_126`, `sector.SYN_HEALTH.relative_strength_score`, `sector.SYN_HEALTH.above_ma_126`, `sector.SYN_HEALTH.watchlist_eligible`
- 科技21/63/126期相对动量依次为-5.39%、-1.47%、+1.59%，项目得分40，未位于126期均线上方，观察名单资格为否。长期相对动量为正，仍不足以抵消近期和中期走弱及趋势条件未满足。
  证据：`sector.SYN_TECH.relative_momentum_21`, `sector.SYN_TECH.relative_momentum_63`, `sector.SYN_TECH.relative_momentum_126`, `sector.SYN_TECH.relative_strength_score`, `sector.SYN_TECH.above_ma_126`, `sector.SYN_TECH.watchlist_eligible`
- 消费21/63/126期相对动量依次为-3.91%、-6.31%、-2.16%，项目得分10，未位于126期均线上方，观察名单资格为否。全部行业均未入选；这只支持当前规则下不形成观察名单，不能推出未来必跌、估值便宜或宏观恶化。
  证据：`sector.SYN_CONSUMER.relative_momentum_21`, `sector.SYN_CONSUMER.relative_momentum_63`, `sector.SYN_CONSUMER.relative_momentum_126`, `sector.SYN_CONSUMER.relative_strength_score`, `sector.SYN_CONSUMER.above_ma_126`, `sector.SYN_CONSUMER.watchlist_eligible`, `scope.missing_data`
- 国内权益同类比较：A累计收益-0.34%、年化波动13.19%、最大回撤19.20%；B分别为-1.67%、10.69%、17.24%。A区间亏损较少，但波动和回撤更大；B风险指标较低，但区间亏损更多，且回撤仍明显。替代研究思路是按回撤承受要求比较A与B，而非仅看收益；持仓、风格和费用可能改变选择结论。
  证据：`fund.SYN_EQ_A.asset_class`, `fund.SYN_EQ_B.asset_class`, `fund.SYN_EQ_A.cumulative_return`, `fund.SYN_EQ_B.cumulative_return`, `fund.SYN_EQ_A.annualized_volatility`, `fund.SYN_EQ_B.annualized_volatility`, `fund.SYN_EQ_A.max_drawdown`, `fund.SYN_EQ_B.max_drawdown`, `scope.missing_data`
- 债券同类比较：A累计收益2.89%、年化波动0.68%、最大回撤0.39%；B分别为2.18%、0.89%、0.59%。A在本样本的这些指标上较优，B体现了较低收益及较高历史风险这一缺点。但久期、信用质量和费用未知，不能据此认定A长期更优或B没有分散价值；补齐证据后再研究二者替代关系。
  证据：`fund.SYN_BOND_A.asset_class`, `fund.SYN_BOND_B.asset_class`, `fund.SYN_BOND_A.cumulative_return`, `fund.SYN_BOND_B.cumulative_return`, `fund.SYN_BOND_A.annualized_volatility`, `fund.SYN_BOND_B.annualized_volatility`, `fund.SYN_BOND_A.max_drawdown`, `fund.SYN_BOND_B.max_drawdown`, `scope.missing_data`
- 海外权益累计收益-8.37%、年化波动12.46%、最大回撤18.63%，样本内存在明显损失。该类别只有一个候选，不能完成同类优选，也不能因地域标签就认定与国内持仓低重叠；需补充地区、币种、汇率对冲和持仓证据。
  证据：`fund.SYN_OVERSEAS.asset_class`, `fund.SYN_OVERSEAS.cumulative_return`, `fund.SYN_OVERSEAS.annualized_volatility`, `fund.SYN_OVERSEAS.max_drawdown`, `scope.missing_data`
- 黄金累计收益-12.14%、年化波动10.42%、最大回撤17.22%。样本说明黄金本身可能发生明显损失，不能视为保本工具；缺少相关性和压力情景，无法证明其对该组合的保护效果，且没有同类候选可供优选。
  证据：`fund.SYN_GOLD.asset_class`, `fund.SYN_GOLD.cumulative_return`, `fund.SYN_GOLD.annualized_volatility`, `fund.SYN_GOLD.max_drawdown`, `scope.missing_data`
- 现金类累计收益1.27%，年化波动接近零、最大回撤为零；这是模拟路径结果，不能外推为真实产品无风险。期初5%权重满足储备比例，但赎回时效、限额及费用未知，不能证明实际应急流动性充足。
  证据：`fund.SYN_CASH.asset_class`, `fund.SYN_CASH.cumulative_return`, `fund.SYN_CASH.annualized_volatility`, `fund.SYN_CASH.max_drawdown`, `fund.SYN_CASH.initial_weight`, `client.liquidity_reserve_ratio`, `scope.missing_data`
- 期初债券40%、现金5%、国内权益30%、黄金10%、海外权益15%，实现资产类别层面的分布。基金数量和类别分布不能替代穿透分散检验；实际持仓重叠、共同风险暴露及情景损失仍未知。缺少行业持仓映射和批准的战术边界，行业信号不构成修改权重的依据。
  证据：`portfolio.asset_class.bond`, `portfolio.asset_class.cash`, `portfolio.asset_class.domestic_equity`, `portfolio.asset_class.gold`, `portfolio.asset_class.overseas_equity`, `scope.missing_data`
- 固定买入持有组合的区间累计收益为-1.70%、年化波动3.08%、最大回撤7.41%，最大回撤以从历史峰值下跌的正损失幅度表示。计算采用模拟无费用口径，不能称为真实扣费收益；这些历史指标不能限定未来损失，也不足以证明组合符合真实中等风险客户需求。
  证据：`portfolio.cumulative_return`, `portfolio.annualized_volatility`, `portfolio.max_drawdown`, `scope.missing_data`, `scope.delivery`
- 后续研究复核触发条件包括：现金权重低于5%、单基金权重高于30%、历史回撤继续扩大、行业观察名单资格变化，以及费用、持仓或经理风格出现新证据。发生触发事件应先更新计算和适当性研究，再交独立审核与人工决策；触发本身不等于自动交易指令。
  证据：`client.liquidity_reserve_ratio`, `client.max_single_fund_weight`, `portfolio.max_drawdown`, `sector.SYN_HEALTH.watchlist_eligible`, `sector.SYN_TECH.watchlist_eligible`, `sector.SYN_CONSUMER.watchlist_eligible`, `scope.missing_data`

## 独立 Critic

结论：`no_blocking_findings`；交付状态：`DEMO_ONLY_NOT_FOR_REAL_INVESTMENT`。

在冻结证据支持的模拟演示范围内，未发现必须修改的错误。数值、亏损披露、配置边界和主要限制一致；该结论不代表真实投资适当性认可、用户验收或交易授权。

- **allocation**：期初权重合计100%，单基金最高20%，低于30%上限，现金5%满足期初要求；资产类别汇总一致。研究明确配置固定、买入持有且权重会漂移，没有将其描述为优化结果，也未依据行业信号越权调整。
- **calculations**：所列收益、波动、回撤及行业动量的百分比换算和舍入正确，亏损未被遗漏。期初权重加权基金累计收益约为-1.69635%，与组合结果一致。未提供原始序列，无法独立重算波动、最大回撤及行业评分。
- **costs**：明确披露真实费用缺失、模拟计算不含费用，未冒充真实扣费表现。轮动换手、滑点及交易成本尚未量化；当前未提出实施轮动或声称存在扣费后优势。
- **data**：明确标注模拟数据及2024-12-19截止日期。组合和基金的日期、253个观测、252个收益期及年化因子引用均与冻结证据一致。所引用的事实键存在，核心结论有对应证据支持。
- **limitations**：已披露真实基金、适当性、持仓、经理风格、相关性、宏观估值、压力情景及样本外验证等缺口，没有捏造补充证据。明确保留独立审核和人工决策边界，不构成真实产品批准或交易授权。
- **rotation**：三行业动量、评分、均线状态与观察名单资格解释准确，特别指出医药高分仍未通过筛选。未将评分解释为胜率或预测；披露未经样本外验证及收盘信号执行限制，缺少持仓映射和战术边界时维持固定配置。
- **selection**：国内权益和债券分别进行同类比较，收益与风险取舍表述准确；海外、黄金和现金类明确缺少同类候选。披露全部负收益及历史回撤，未将模拟现金零回撤或低波动解释为未来安全保证。
- **suitability**：准确说明虚构客户10万元、5年、中等风险及期初约束，并区分期限与收益承诺、期初储备与实际流动性。未声称已完成真实客户适当性评估。

### 审核问题

未列出问题。这不构成真实投资交付批准。


## 缺失数据

- real_fund_data
- fund_fees
- fund_holdings_and_publication_dates
- manager_and_style_history
- valuation_macro_and_breadth
- real_client_suitability
- approved_tactical_allocation_bounds
- holdings_overlap_and_sector_mapping
- asset_correlations
- scenario_stress_evidence
- rotation_out_of_sample_validation
- bond_duration_and_credit_quality
- overseas_currency_and_hedging_exposure
- redemption_terms_and_liquidity_limits
- broad_benchmark_performance_and_fund_tracking_evidence
- independent_review_and_human_acceptance

## 方法与范围局限

- 全部数据为虚构模拟，仅用于演示，不能称为已完成的真实投资方案。
- 历史收益、波动和最大回撤不保证未来结果，区间累计收益不能外推到客户投资期限。
- 轮动得分是项目启发式相对排序，未经样本外验证，不是胜率、预测或买入指令。
- 行业信号在收盘后观察，不能声称可按同一收盘价执行。
- 真实费用、持仓重叠、经理与风格证据缺失；当前结果不是实际扣费表现。
- 缺少估值、宏观、市场宽度和情景压力证据，无法验证市场观点及组合抗压能力。
- 现金仅满足期初比例，买入持有期间可能漂移，不能保证未来储备和赎回能力。
- 证据引用只说明判断来源，不证明因果关系或未来有效性；仍需独立审核与人工决策。

## 版本对应

冻结证据：`a7c3c63050fc0a31df591165cc93f9383a4d664f6bb07527a3b0db476784156b`。

研究文件：`a075c40868ebb4295b26d25310ba381b02019e157400f58420f92a6a561835eb`。

原始 evidence.json、research.json、review.json 与独立会话摘要同目录保存。
代码检查验证结构、引用和版本；自然语言的判断仍需独立审核和人工复核。
