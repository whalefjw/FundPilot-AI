"""Offline, responsive presentation of the historical experiment."""

PAGE = r"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>回撤与代价 · FundPilot 历史检验</title>
<style>
*{box-sizing:border-box}body{background:#f4f5ef;color:#173433;margin:0;font:15px/1.7 "Microsoft YaHei",system-ui,sans-serif;font-variant-numeric:tabular-nums}
main,header{width:min(1160px,92%);margin:auto}header,.row,nav,.controls{display:flex;align-items:center;gap:14px;flex-wrap:wrap}header,.row{justify-content:space-between}header{padding:22px 0}header strong{font:700 22px Georgia;color:#123e38}header i{color:#16836c}
a{color:#116857;text-underline-offset:4px}nav a{text-decoration:none;font-size:14px}
section,article{background:white;border-radius:16px;padding:clamp(16px,3vw,34px);margin-bottom:18px;border:1px solid #e0e5db}
.hero{background:#123f3c;color:#fff;border:none}.hero p{color:#dbe9de;max-width:880px}.eyebrow{font-weight:bold;font-size:12px;letter-spacing:1.4px;color:#157660}.hero .eyebrow{color:#abebca}h1,h2,h3,p{margin:0 0 12px}h1{font-size:clamp(25px,3.4vw,40px);line-height:1.36;margin-top:12px}h2{font-size:23px}h3{font-size:17px;margin-top:18px}
p{color:#45605c}.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px}.metric{padding-top:14px;border-top:1px solid #62938b;margin-top:12px;color:#ceebe1}.metric b{display:block;color:#fff;font:600 clamp(26px,3vw,38px)/1.35 system-ui}
small,.note,footer{font-size:13px;color:#536c67}.metric small{color:#d5e6df}.note{margin-top:12px}.callout{background:#ecf6ef;border-left:4px solid #29836e;color:#254b42;padding:14px 17px;margin-top:14px;border-radius:4px}.amber{border-color:#c78f36;background:#fff6e5;color:#6b4c1c}
button,select{background:white;color:#28554e;padding:8px 14px;border:1px solid #cddbd3;border-radius:8px;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#164d45;color:white;border-color:#164d45}button:hover,select:hover{border-color:#298a74}
.wrap{overflow:auto;margin:14px 0 0}table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:14px}th,td{text-align:right;padding:10px 13px;border-bottom:1px solid #edf0e9}th{font-weight:500;color:#526d68;background:#f4f6f3}td:first-child,th:first-child{position:sticky;left:0;text-align:left;background:white}th:first-child{background:#f4f6f3}tr.em td{background:#e7f3ed;font-weight:700;color:#0b564b}tbody tr:hover td{background:#f7f7ed}summary{cursor:pointer;color:#126e5b;font-weight:bold}details{margin-top:19px}details p{margin-top:12px}
svg{display:block;width:100%;touch-action:pan-y}svg text{font:12px system-ui;fill:#536c67}#readout span{white-space:nowrap;font-weight:600}#readout{font-size:14px;margin-top:12px}input{width:100%;accent-color:#157561}.pair{display:grid;grid-template-columns:1fr 1fr;gap:18px}.pair>article{min-width:0}
footer{padding:4px 0 30px;overflow-wrap:anywhere}.bar{display:inline-block;vertical-align:middle;background:#20866f;height:8px;border-radius:2px;margin-right:8px}
@media(max-width:740px){.grid,.pair{display:block}.metric b{font-size:25px}.metric{padding-top:8px}header{padding:14px 0}.controls{gap:7px}button,select{font-size:14px;padding:6px 10px}h2{font-size:20px}td,th{padding:9px}nav{gap:12px}table{font-size:13px}#readout{min-height:64px}}
</style></head><body>
<header><strong>Fund<i>Pilot</i> <small> / 历史检验 13</small></strong><nav><a href="#compare">收益与回撤</a><a href="#effect">规则拆解</a><a href="#period">不同起点</a><a href="#sector">科技与轮动</a><a href="#ledger">成交记录</a></nav></header>
<main>
<section class="hero"><div class="eyebrow">2023.01.03 — 2026.12.10　 /　954 个交易日　 /　课程账户</div>
<h1>少跌了多少？又少赚了多少？</h1>
<p id="headline"></p><div class="grid" id="metrics"></div></section>
<section id="compare"><div class="row"><h2>10 万元从同一天出发</h2><div class="controls"><button aria-pressed="true" data-chart="value">账户市值</button><button aria-pressed="false" data-chart="dd">从高点回撤</button><select id="extra" aria-label="添加对照策略"><option value="">添加一条对照线</option></select></div></div>
<p>全部本金起初都可用。一次买入在各基金首个可申购日投入，定投将同一笔钱分 12 个月投完。遇限购或暂停，未成交的预算暂留现金。</p>
<div id="readout" class="controls"></div><svg id="chart" role="img" aria-label="策略每日市值或回撤曲线"></svg>
<input id="cursor" type="range" min="0" aria-label="逐日查看各策略结果">
<div class="note">移动光标或拖动滑块查看某一天。回撤表示从此前最高市值跌了多少，最大回撤取全程最深的一次。</div>
<div id="ranking"></div><div class="note">年化按实际日数折算，最大回撤显示跌幅。费用含估算滑点。闲置比例含待到账资金，货币基金计入投资。窄屏表格可左右滑动。</div>
<div id="cashComment" class="callout"></div>
<details><summary>展开全部 14 组对照，含成交次数、波动率与换手</summary><div id="all"></div><p class="note">换手为双边交易金额合计除以期初本金，包含初次建仓。波动率按每日收益标准差乘 √252 估算。</p></details></section>
<section id="effect"><div class="eyebrow">01　逐条比较</div><h2>哪一条规则起了作用？</h2>
<p>每行只看一组差异。收益差为正表示多赚，回撤改善为正表示跌得更少。单位均为百分点，各行有交互影响，不能相加。</p><div id="effects"></div>
<div id="assessment" class="callout amber"></div>
<details><summary>分批、等待和卖出的具体规则</summary>
<p>核心目标为沪深 300 联接 30%、国开债 40%、标普 500 联接 15%、黄金 10%、货币 5%。轮动版本从沪深 300 拨出 5% 单独管理，现金对照保留这笔钱。主表从全现金开始，下方另跑原有 2 万元持仓。</p><div id="targets"></div>
<p>债券两笔各半，至少隔 5 期。权益与黄金按 25%、25%、50% 分批，先等 5 期，再等 10 期。趋势版要求连续两期不低于 20 期均线，权益与黄金追加还须站上 60 期均线。国内权益另看上证、沪深 300 和行业宽度。</p>
<p>防追高限制近 5 期涨幅和偏离 20 期均线的幅度。股票上限为 4% 和 5%，黄金为 3.5% 和 4.5%，债券均为 0.3%。权益与黄金处于近 252 期最高一成且近 20 期涨超 8% 时也暂停。距 60 期高点回落过大仍须等待。</p>
<p>连续两期低于 20 期线，且从近 60 期高点回落达股票 12%、黄金 15%、债券 1.5% 时，减剩余份额的四分之一。信号解除后可再次触发。连续两期低于 60 期线且回落达 20%、25%、3% 时全退。月初复核单只超 30% 或类别超目标 3 个百分点的部分。额外实验将浮盈达 20% 时首次卖四分之一，与原规则分列。</p></details></section>
<section id="period"><div class="eyebrow">02　市场环境</div><h2>上涨时跟不跟得上，下跌时能否少亏？</h2>
<p>按前一交易日沪深 300 近 63 期收益分组，超过 5% 算上涨，低于 −5% 算下跌。表格把同一环境的账户日收益连乘，包含反弹日，三个结果不能直接相加。</p><div id="regimes"></div>
<h3>把起点移到每个月初</h3><p>每次从头建仓。下面统计完整规则的期末市值更高的次数。窗口互相重叠，不能把胜出比例当成未来胜率。</p><div id="windows"></div>
<div id="warning" class="callout"></div>
<details><summary>查看逐月起点的回报与回撤</summary><select id="term" aria-label="持有期"><option value="rolling">242 个交易日</option><option value="two_year">484 个交易日</option></select><div id="startTable"></div></details></section>
<div class="pair"><article><h2>换个时间，或带着持仓开始</h2><div id="eras"></div><p class="note">前段为 2023—2024，后段为 2025 至期末，独立以 10 万元重启。原仓列覆盖全期，起始 8 万元现金和 2 万元基金，按前一日价格折算份额。均为区间收益。</p></article>
<article><h2>成本提高一倍之后</h2><div id="cost"></div><p class="note">分别按零、基础、双倍显性费用与滑点重跑。管理费等已反映在净值中。成本也可能改变可买手数和成交结果。</p></article></div>
<section id="sector"><div class="eyebrow">03　行业选择</div><h2>为什么这次没有科技 ETF？</h2><p>下表单独使用 2026 年 12 月 11 日的 90 行业快照，未参与截至 10 日的回测。先看近 63 期能否跑赢沪深 300，再看能否站上 126 期线。两项都通过才有观察资格。</p>
<div id="technology"></div><div class="callout" id="techEvents"></div>
<h3>过去实际模拟了哪些行业交易？</h3><p id="sectorComment"></p><div id="etfTrades"></div>
<details><summary>展开月度筛选与全部 24 只行业代理 ETF</summary><div id="months"></div><div id="etfs"></div></details></section>
<section id="ledger"><div class="row"><h2>逐笔查看模拟成交</h2><select id="strategy" aria-label="成交所属策略"></select></div><p>申购金额含费，卖出列示扣费前金额，ETF 的费用含滑点。信号日期指该产品使用的最近一期数据。以下均为模拟交易。</p><div id="log"></div></section>
<section><h2>这次回测能说明什么，不能说明什么？</h2>
<p>基金净值、申赎状态、指数和 ETF 行情来自公开历史记录。组合、规则及成交假设属于课程实验。保留原仓的对照也只使用课程示例。没有交易指令。</p>
<p>选品沿用今天已知的基金池，可能漏掉退市或更名产品。行业按 2026 年的分类回看，采用 24 只可取得历史的主题代理。2023 年缺 18 个行业整年记录，缺少连续 127 期的不排名。行业估值、当时完整候选池、经理履历、渠道限额、人工复核与组合压力约束无法逐日还原。后段数据已被研究过，仍待未来样本验证。</p>
<p>市场和国内基金使用前一交易日数据，海外基金信号多留两期。按可申赎日的净值或 ETF 当日收盘估算成交。未知大额限购一律不买。核心基金以复权收益计，ETF 按实际价格处理分拆和分红。未用现金收益按零，期末持仓按市值计，未扣模拟清仓费。费用为固定场景，非渠道历史账单。</p>
<p><a href="wealth.csv" download>每日账户市值 CSV</a>　<a href="transactions.csv" download>全部交易 CSV</a>　<a href="results.json" download>原始结果 JSON</a>　<a href="https://github.com/whalefjw/FundPilot-AI/blob/main/docs/step13-guide.md">方法与数据来源</a></p><small>网页可独立离线查看。下载表格时请保留同目录配套文件。</small></section>
<footer>FundPilot / 0.13.0　历史表现不能保证未来收益。<br>数据指纹　<span id="digest"></span></footer></main>
<script>
const D=__DATA__,R=D.runs,F=R.full,S=k=>R[k].stats,L=D.labels,$=id=>document.getElementById(id);
const pct=x=>(x*100).toFixed(2)+'%',pp=x=>(x>0?'+':'')+(100*x).toFixed(2),money=x=>x.toLocaleString('zh-CN',{maximumFractionDigits:2,minimumFractionDigits:2});
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
function table(id,heads,rows){
 $(id).className='wrap';
 $(id).innerHTML='<table><thead><tr>'+heads.map(x=>'<th>'+esc(x)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(row=>'<tr'+(row[0]===L.full?' class="em"':'')+'>'+row.map(x=>'<td>'+esc(x)+'</td>').join('')+'</tr>').join('')+'</tbody></table>';
}
const keys=['full','hold','dca','split','passive','base','cash5'],focus=['full','hold','dca','base','cash5'];
const full=S('full'),hold=S('hold');
$('headline').textContent='这段历史里，一次买入的期末市值最高。完整规则比它少赚 '+money(hold.end-full.end)+' 元，最大回撤从 '+pct(hold.dd)+' 降到 '+pct(full.dd)+'。降幅主要来自回撤减仓和超配减持，行业轮动的贡献很小。';
$('metrics').innerHTML=[['完整规则 · 期末市值',money(full.end)+' 元','从 100,000 元起步'],['区间收益',pct(full.gain),'折合年化 '+pct(full.annual)],['最大回撤',pct(full.dd),'相比一次买入少跌 '+pp(hold.dd-full.dd).slice(1)+' 个百分点']].map(a=>'<div class="metric">'+a[0]+'<b>'+a[1]+'</b><small>'+a[2]+'</small></div>').join('');
function ranking(id,ks,all){
 const h=['策略','期末市值 / 元','区间收益','年化收益','最大回撤','费用 / 元','平均闲置'];
 table(id,all?h.concat(['波动率','双边换手','成交数']):h,ks.map(k=>{let s=S(k),a=[L[k],money(s.end),pct(s.gain),pct(s.annual),pct(s.dd),money(s.fee),pct(s.idle)];return all?a.concat([pct(s.vol),pct(s.turnover),s.orders]):a}))
}
ranking('ranking',keys,false);ranking('all',Object.keys(L),true);
$('cashComment').textContent='完整规则平均闲置 '+pct(full.idle)+'。只把八成资金一次买入、两成留现金，区间收益为 '+pct(S('passive').gain)+'，最大回撤为 '+pct(S('passive').dd)+'。现金缓冲解释了部分差异，两组在不同时间承担的风险仍不同。';
let chartType='value',n=D.days.length,lines=[],left=0,width=0;
const colors=['#00735e','#b46212','#3f60ad','#8f4397'];
for(const [k,label] of Object.entries(L)){
 $('strategy').add(new Option(label,k));
 if(!['full','hold','dca'].includes(k))$('extra').add(new Option(label,k))
}
function draw(){
 let w=$('chart').clientWidth,h=w<600?245:320;
 left=w<600?45:63;width=w-left-12;
 const chosen=['full','hold','dca',$('extra').value].filter(Boolean);
 lines=chosen.map(k=>{let peak=D.initial;return R[k].nav.map(v=>{peak=Math.max(v,peak);return chartType==='dd'?100*(v/peak-1):v/10000})});
 let min=Math.floor(Math.min(...lines.flat())),max=Math.ceil(Math.max(...lines.flat())),y=v=>16+(max-v)/(max-min)*(h-46);
 let parts=[];
 for(let i=0;i<=4;i++){
 let v=min+(max-min)*i/4;
 parts.push('<line x1="'+left+'" x2="'+(w-10)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#dde6df"/><text x="0" y="'+(4+y(v))+'">'+v.toFixed(1)+(chartType==='dd'?'%':'万')+'</text>')
 }
 D.days.forEach((d,i)=>{if(!i||D.days[i-1].slice(0,4)!==d.slice(0,4))parts.push('<text x="'+(left+width*i/(n-1))+'" y="'+(h-6)+'">'+d.slice(0,4)+'</text>')});
 for(let j=lines.length-1;j>=0;j--)parts.push('<polyline stroke="'+colors[j]+'" stroke-width="'+(j?1.7:2.7)+'" fill="none" points="'+lines[j].map((v,i)=>(left+width*i/(n-1)).toFixed(1)+','+y(v).toFixed(2)).join(' ')+'"/>');
 $('chart').setAttribute('viewBox','0 0 '+w+' '+h);
 $('chart').innerHTML=parts.join('')+'<line id="hair" stroke="#54746e" stroke-dasharray="3,3" y1="12" y2="'+(h-30)+'"/>';
 $('cursor').oninput=()=>{let i=+$('cursor').value,x=left+width*i/(n-1);
 for(const attr of ['x1','x2'])$('hair').setAttribute(attr,x);
 $('readout').innerHTML='<b>'+D.days[i]+'</b>'+chosen.map((k,j)=>'<span style="color:'+colors[j]+'">● '+L[k]+'　'+(chartType==='dd'?lines[j][i].toFixed(2)+'%':money(lines[j][i]*10000))+'</span>').join('')};
 $('cursor').oninput();
}
$('cursor').max=n-1;$('cursor').value=n-1;$('extra').onchange=draw;
$('chart').onpointermove=e=>{$('cursor').value=Math.round((e.clientX-$('chart').getBoundingClientRect().left-left)/width*(n-1));$('cursor').oninput()};
document.querySelectorAll('[data-chart]').forEach(b=>b.onclick=()=>{chartType=b.dataset.chart;document.querySelectorAll('[data-chart]').forEach(u=>u.setAttribute('aria-pressed',String(u===b)));draw()});
window.addEventListener('resize',draw);draw();
table('effects',['检验内容','实验组','参照组','收益差','回撤改善'],[
 ['分批建仓','split','hold'],['趋势确认','trend','split'],['仅核心防追高','guard','trend'],['全组合防追高','full','noheat'],['回撤减仓与退出','full','nostop'],['超配减持','full','notrim'],['加固定止盈','profit','full'],['轮动对现金','full','cash5'],['轮动对宽基','full','base']
].map(([a,b,c])=>[a,L[b],L[c],pp(S(b).gain-S(c).gain),pp(S(c).dd-S(b).dd)]));
const count=t=>F.events.filter(e=>e.reason===t).length;
$('assessment').textContent='核心基金触发 '+count('回撤减仓')+' 次回撤减仓，其中黄金 '+F.events.filter(e=>e.reason==='回撤减仓'&&e.code==='002610').length+' 次。全退 '+count('回撤退出')+' 次，无法判断清仓后再入场的效果。超配减持 '+count('超配减持')+' 次。额外固定止盈实验也降低了回撤，同时牺牲收益。减仓回款大多留在现金里。';
table('targets',['核心产品','基金简称','一次买入预算 / 元','含行业仓预算 / 元'],Object.entries(D.target).map(([k,v])=>[k,D.funds[k],money(v),money(k==='110020'?v-5000:v)]));
table('regimes',['此前行情','天数',...focus.map(k=>L[k])],['上涨','震荡','下跌'].map(r=>[r,D.states.filter(s=>s===r).length,...focus.map(k=>pct(R[k].regimes[r]))]));
let wins=(k,t,m)=>F[t].filter((v,i)=>m==='dd'?v.dd<R[k][t][i].dd:v.gain>R[k][t][i].gain).length+' / '+F[t].length;
table('windows',['对照','242 日期末更高','242 日回撤更小','484 日期末更高','484 日回撤更小'],focus.slice(1).map(k=>[L[k],...['rolling','two_year'].flatMap(t=>[wins(k,t),wins(k,t,'dd')])]));
$('warning').textContent='长期持有与定投的比较很受起点影响。全期完整规则跑输定投，但在约一年窗口中，定投有近半段时间的资金尚未全部投入。2025 年起重启时，050025 无完全开放申购日，一次买入组也只能投出 85%。';
$('term').onchange=()=>{let t=$('term').value;table('startTable',['起点','规则收益','持有收益','定投收益','规则回撤','持有回撤','定投回撤'],(t==='rolling'?D.windows:D.long_windows).map((d,i)=>[d,...['gain','dd'].flatMap(m=>focus.slice(0,3).map(k=>pct(R[k][t][i][m]))) ]))};$('term').onchange();
table('eras',['策略','前段','后段','带原仓'],focus.map(k=>[L[k],...['early','late','legacy'].map(t=>pct(R[k][t].gain))]));
table('cost',['策略','零成本','基础','双倍'],focus.map(k=>[L[k],pct(R[k].sensitivity[0].gain),pct(S(k).gain),pct(R[k].sensitivity[1].gain)]));
let entries=Object.entries(D.etfs);
table('technology',['行业','排名','63 期超额 / 百分点','距 126 期线','观察资格','代理 ETF'],D.tech.map(r=>[r.name,r.rank,pp(r.relative_momentum_63),pct(r.gap),r.gap>0&&r.relative_momentum_63>0?'通过':r.relative_momentum_63>0?'低于均线':'两项未过',entries.find(([k,e])=>e.theme===r.name)[0]]));
function tech(k){return R[k].events.filter(e=>e.side==='买入'&&D.tech.some(r=>r.name===D.etfs[e.code].theme)).map(e=>e.date+' '+D.etfs[e.code].name+' '+e.code).join('、')||'无'}
$('techEvents').textContent='样本期内，完整规则曾买入的科技相关产品为 '+tech('full')+'。关闭防追高后的记录为 '+tech('noheat')+'。关闭限制也改变了其他产品的交易，不能把全部收益差算在通信行业上。';
$('sectorComment').textContent=D.months.length+' 次月初复核，'+D.months.filter(m=>m.market).length+' 次通过市场条件，实际买入 '+count('行业轮动')+' 次。与留现金相比多赚 '+money(full.end-S('cash5').end)+' 元，最大回撤反而增加 '+pp(full.dd-S('cash5').dd).slice(1)+' 个百分点。与保留宽基相比少赚 '+money(S('base').end-full.end)+' 元。交易太少，无法据此认定轮动有稳定优势。';
function ledger(id,events){table(id,['成交日','信号截至','方向','代码','产品','金额 / 元','费用 / 元','原因'],events.map(e=>[e.date,e.signal,e.side,e.code,D.funds[e.code]||D.etfs[e.code].name,money(e.gross),money(e.fee),e.reason]))}
ledger('etfTrades',F.events.filter(e=>D.etfs[e.code]));
table('months',['复核日','有效行业数','大盘通过','候选 ETF','行业名次','当日动作'],D.months.map(m=>[m.date,m.coverage,m.market?'是':'否',m.pick?.code||'—',m.pick?.rank||'—',F.events.find(e=>D.etfs[e.code]&&e.date===m.date)?.side||'未成交']));
table('etfs',['代理行业','代码','产品','实际跟踪指数'],entries.map(([k,e])=>[e.theme,k,e.name,e.tracks]));
$('strategy').value='full';$('strategy').onchange=()=>ledger('log',R[$('strategy').value].events);$('strategy').onchange();
$('digest').textContent=D.panel;
</script></body></html>"""
