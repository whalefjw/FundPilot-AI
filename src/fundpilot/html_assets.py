"""Embedded offline report assets; included in source and delivery fingerprints."""
from . import career_assets

CSS = r"""
:root{--ink:#18324b;--blue:#163f6b;--teal:#167d9a;--gold:#ad781c;--red:#a4314b;--line:#d8e1eb;--muted:#53687d;--paper:#fff;--soft:#f2f6fa;--unknown:#e8edf3;--domestic_equity:#167d9a;--bond:#163f6b;--overseas_equity:#7364a5;--gold-asset:#ad781c;--cash:#5b8c82;--uninvested_cash:#aab8c7}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:25px}body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.75 "Microsoft YaHei UI","PingFang SC",sans-serif}a{color:var(--blue);text-underline-offset:4px}button,input,select{font:inherit}button,select{cursor:pointer}button{border:1px solid var(--line);background:#fff;color:var(--blue);padding:8px 15px;border-radius:5px}button[aria-pressed=true]{background:var(--blue);border-color:var(--blue);color:#fff}button:hover{border-color:var(--teal)}:focus-visible{outline:3px solid var(--teal);outline-offset:4px}input,select{padding:9px 12px;border:1px solid #a9bbcd;border-radius:5px;background:#fff;max-width:100%;color:var(--ink)}input[type=search]{width:min(100%,380px)}input[type=checkbox]{accent-color:var(--blue);width:18px;height:18px}h1,h2,h3,p{margin-top:0}h1{font-size:clamp(30px,3.4vw,46px);line-height:1.35;font-weight:650;letter-spacing:-.02em;max-width:18ch;margin-bottom:17px}h2{font-size:27px;line-height:1.45;font-weight:650;margin-bottom:22px}h3{font-size:19px;line-height:1.5;margin-bottom:12px}p{max-width:76ch;margin-bottom:15px}.frame{display:grid;grid-template-columns:205px minmax(0,1fr);max-width:1480px;margin:auto}.sidebar{position:sticky;top:0;height:100vh;padding:38px 25px;background:var(--soft);border-right:1px solid var(--line);display:flex;flex-direction:column;gap:24px}.brand{font-size:23px;font-weight:700;color:var(--blue);letter-spacing:-.03em}.brand small{display:block;font-size:13px;letter-spacing:0;font-weight:400;color:var(--muted)}.sidebar nav{display:grid;gap:6px}.sidebar a{padding:8px 0;text-decoration:none;font-size:14px}.sidebar a:hover{text-decoration:underline}.sidebar .small{margin-top:auto}main{padding:42px clamp(24px,4.5vw,76px);min-width:0}.topline{display:flex;justify-content:space-between;gap:12px;align-items:center;color:var(--muted);font-size:13px;margin-bottom:34px}.status{border:1px solid #aac4d8;padding:4px 10px;border-radius:4px;color:var(--blue);background:#f3f8fc}.intro{max-width:72ch;color:var(--muted)}.brief{display:flex;flex-wrap:wrap;gap:20px 35px;margin:25px 0 32px}.brief dt{font-size:13px;color:var(--muted)}.brief dd{margin:0;font-size:22px;font-weight:600;font-variant-numeric:tabular-nums}.section{padding:44px 0;border-top:1px solid var(--line)}.hero{padding-top:4px;border:0}.section-header{display:flex;align-items:baseline;justify-content:space-between;flex-wrap:wrap;gap:12px}.small,.note{font-size:13px;line-height:1.75;color:var(--muted)}.note{border-left:3px solid #aebfd0;padding-left:14px;margin:18px 0}.callout{background:#f6f0e1;border-left:4px solid var(--gold);padding:16px 20px;margin:22px 0}.callout strong{display:block;color:#735014;margin-bottom:5px}.switch{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 22px}.allocation-bar{display:flex;height:37px;overflow:hidden;border-radius:5px;width:100%;margin:18px 0}.allocation-segment{height:100%;min-width:0;border-right:2px solid #fff}.allocation-legend{display:flex;gap:10px 20px;flex-wrap:wrap;margin:12px 0 20px;font-size:13px}.swatch{width:11px;height:11px;border-radius:2px;display:inline-block;margin-right:7px}.table-wrap{overflow:auto;max-width:100%;border:1px solid var(--line);border-radius:5px}table{width:100%;border-collapse:collapse;text-align:left;font-size:14px}th{background:var(--soft);color:var(--muted);font-weight:500;white-space:nowrap}td,th{padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top}tbody tr:last-child td{border-bottom:0}td.numeric,th.numeric{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}td .small{display:block}tbody tr:hover{background:#f7fafc}th button{border:0;padding:0;background:none;font-size:14px;color:inherit}.pill{display:inline-block;padding:1px 7px;border-radius:3px;font-size:12px;border:1px solid #d4dfeb;white-space:nowrap}.pill.warn{color:#79550e;background:#fbf3dd;border-color:#e6d4a9}.positive{color:#176a65}.negative{color:var(--red)}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin:24px 0}.metric{padding-left:16px;border-left:2px solid #b8ccdd}.metric span{display:block;font-size:13px;color:var(--muted)}.metric strong{display:block;font-size:29px;font-weight:500;font-variant-numeric:tabular-nums;line-height:1.5}.chart{width:100%;display:block;overflow:visible}.chart text{font-size:12px;fill:var(--muted);font-family:inherit}.chart .grid{stroke:#e4eaf1;stroke-width:1}.chart .curve{fill:none;stroke:var(--teal);stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}.chart .area{fill:#edf6f9}.chart-tooltip{min-height:25px;color:var(--muted);font-size:13px}.toolbar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:18px 0}.toolbar label{font-size:14px}.coverage{display:flex;height:20px;background:var(--unknown);border-radius:4px;overflow:hidden;margin:14px 0}.coverage-known{background:var(--teal)}.asset-row{display:grid;grid-template-columns:minmax(100px,210px) 1fr 65px;gap:13px;align-items:center;margin:11px 0;font-size:14px}.asset-track{background:var(--soft);height:12px;border-radius:3px;overflow:hidden}.asset-fill{height:100%;background:var(--teal)}.asset-row .numeric{text-align:right;font-variant-numeric:tabular-nums}.asset-label{overflow-wrap:anywhere}.asset-label small{display:block;color:var(--muted);font-size:11px}.split{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(230px,1fr);gap:32px}.scope-line{display:flex;gap:35px;flex-wrap:wrap;margin-bottom:23px}.scope-line strong{font-size:24px;font-weight:500}.scope-line span{display:block;font-size:13px;color:var(--muted)}details{margin:17px 0;border-top:1px solid var(--line);padding-top:15px}summary{cursor:pointer;color:var(--blue);font-size:15px;font-weight:500}details>div{padding-top:16px}details p{font-size:14px}code,.hash{overflow-wrap:anywhere;font:12px/1.8 Consolas,monospace}ul{padding-left:22px}.research-text{max-width:78ch;font-size:15px;white-space:pre-line}.comparison{background:var(--soft);padding:18px;margin:18px 0}.comparison:empty{display:none}.fund-detail{padding:20px 0}.fund-detail h3{margin-bottom:8px}.source-list{font-size:13px;overflow-wrap:anywhere}.source-list li{margin:8px 0}.source-list a{word-break:break-word}footer{font-size:12px;color:var(--muted);padding:30px 0;border-top:1px solid var(--line)}.empty{padding:24px;background:var(--soft);font-size:14px}.path{font-size:13px;padding:8px 0;border-bottom:1px solid var(--line);overflow-wrap:anywhere}.path span{color:var(--muted)}.print-button{white-space:nowrap}.visually-hidden{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
@media(max-width:1000px){.frame{grid-template-columns:165px minmax(0,1fr)}.sidebar{padding:28px 18px}main{padding:30px 25px}.split{grid-template-columns:1fr}.asset-row{grid-template-columns:minmax(90px,180px) 1fr 60px}}
@media(max-width:720px){html{scroll-padding-top:12px}.frame{display:block}.sidebar{position:relative;height:auto;border-right:0;border-bottom:1px solid var(--line);padding:16px 20px;gap:9px}.brand{font-size:21px}.brand small,.sidebar>.small{display:none}.sidebar nav{display:flex;flex-wrap:wrap;gap:0 18px}.sidebar a{font-size:12px;padding:3px 0}main{padding:24px 20px}.topline{font-size:12px;align-items:flex-start;margin-bottom:25px}.print-button{padding:6px 9px;font-size:12px}.section{padding:31px 0}h1{font-size:31px}h2{font-size:23px}.brief{gap:14px 25px}.brief dd{font-size:20px}.metrics{gap:8px}.metric{padding-left:9px}.metric strong{font-size:22px}.metric span{font-size:11px}td,th{padding:10px 11px}.asset-row{grid-template-columns:minmax(90px,140px) 1fr 57px;gap:9px}.scope-line{gap:18px}.scope-line strong{font-size:22px}.toolbar input{width:100%}.callout{padding:14px 15px}.chart{min-height:160px}button{font-size:14px;padding:7px 11px}}
@media(max-width:720px){.topline{display:grid;grid-template-columns:1fr auto;gap:10px}.topline>span:first-child{grid-column:1/-1}.brief{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin:20px 0;gap:12px}.intro{font-size:14px}.chart text{font-size:28px}}
.chart .curve{vector-effect:non-scaling-stroke}
.insurer{display:grid;grid-template-columns:minmax(13rem,1fr) 1.5fr auto;align-items:center;gap:14px;margin-top:20px;font-size:.94rem}
.exposure-bar{display:block;background:#e1eaf1;height:11px;border-radius:3px;overflow:hidden}
.exposure-bar i{display:block;background:#167d9a;height:100%}
.sector-case[open]{border-left:3px solid var(--teal);padding-left:16px}
@media(max-width:720px){.insurer{grid-template-columns:1fr auto}.insurer a{grid-column:1/-1}.sector-case[open]{padding-left:8px}}
.investor-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,195px),1fr));gap:20px;margin:22px 0}.investor-grid article{padding:12px 16px;border-left:3px solid var(--teal);background:var(--soft)}.investor-grid h3{font-size:17px;margin:0}.investor-grid p{font-size:14px;margin:6px 0}.position-scale{height:14px;position:relative;background:linear-gradient(to right,#c2dfdd 20%,#dfe8ef 20% 80%,#f1d8b5 80%);border-radius:4px;margin:20px 5px}.position-scale i{position:absolute;top:-5px;height:24px;width:3px;background:var(--blue)}.metrics{grid-template-columns:repeat(4,minmax(0,1fr))}@media(max-width:720px){.metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.investor-grid{gap:9px}}
.lookup{margin:1.5rem 0;padding:1.35rem clamp(1rem,3vw,2rem);background:var(--soft);border-left:4px solid var(--teal);border-radius:4px}.lookup>label{display:block;font-weight:650;margin-bottom:8px}.lookup input{width:min(100%,34rem)}.lookup h3,.decision h3{color:var(--blue)}#catalogue-body,.source-menu{display:flex;flex-wrap:wrap;gap:8px 20px}#catalogue-body a,.source-menu a{font-size:.9rem}.file-fields{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,180px),1fr));gap:12px 20px}.file-fields dt{color:var(--muted);font-size:.8rem}.file-fields dd{margin:0;overflow-wrap:anywhere}.decision{border-top:1px solid var(--line);padding:1rem 0;scroll-margin-top:20px}.decision h3{display:flex;align-items:baseline;justify-content:space-between;gap:1rem}.decision h3>span{font-variant-numeric:tabular-nums}.decision h3 a{text-decoration:none}.decision h3 small{font-size:.8rem;color:var(--muted)}.decision h4{margin-bottom:0}.decision td,.decision th{white-space:nowrap}.fact-value{max-height:22rem;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere;font-size:.83rem}.decision p,#allocation p,#rotation p{max-width:80ch}.lookup:has(#fund-file:not(:empty)) #fund-file{margin-top:1rem;border-top:1px solid var(--line)}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
@media print{.frame{display:block}.sidebar,.switch,.toolbar,.print-button,.comparison{display:none}main{padding:0}.section{break-inside:avoid;padding:22px 0}details{display:block}details>div{display:block}table{font-size:10px}td,th{padding:6px}body{font-size:11px}.topline{margin-bottom:15px}.chart{max-height:220px}.table-wrap{overflow:visible}a{color:inherit;text-decoration:none}h1{font-size:28px}h2{font-size:20px}}
"""

CSS += r"""
.timing-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem;margin:1rem 0}
.timing-pair>div{background:#f2f6fa;border-radius:12px;padding:8px 20px}
.timing-pair h3,.timing-pair h4{margin:12px 0 6px}.timing-pair p{font-size:15px;margin:.65em 0}
.timing-bar{display:grid;grid-template-columns:102px 1fr 65px;gap:10px;align-items:center;margin:18px 0;font-size:14px}
.timing-bar i,.timing-bar em{display:block;border-radius:8px;background:#d6e2ec;height:11px}.timing-bar em{background:#167d9a}
.timing-next{background:#fff7e6;border-left:4px solid #b28228;padding:16px 20px;margin:15px 0;color:#654711}
.timing-next p{margin:.3em 0}.timing-next a{display:block;margin-top:.5em;font-weight:bold}
#timing .timing-case{margin:9px 0;padding:0;border:1px solid var(--line);border-radius:12px}
#timing summary{cursor:pointer}#timing .timing-case summary{display:grid;grid-template-columns:1fr 1fr 1fr 1fr;padding:16px;gap:10px;font-size:15px}
#timing .timing-case small{display:block;color:#50637a;font-weight:400;font-size:13px}
#timing .timing-case[open] summary,#timing .timing-case summary:hover{background:#eaf5f8;border-radius:12px}
#timing .timing-case summary b{color:#13576b}.timing-body{padding:0 16px 6px}
.timing-method{margin-top:20px;font-size:14px}
@media(max-width:1100px){#timing .timing-case summary{grid-template-columns:1fr 1fr}}
@media(max-width:760px){.timing-pair{grid-template-columns:1fr}.timing-bar{grid-template-columns:90px 1fr 58px;gap:5px;font-size:13px}
#timing .timing-case summary{font-size:14px;padding:11px}#timing .timing-case small{font-size:12px}.timing-body{padding:0 10px}.timing-next{padding:12px}}
"""

JS = r"""
(()=>{'use strict';
const D=JSON.parse(document.getElementById('report-data').textContent), P=D.presentation;
const $=id=>document.getElementById(id), pct=v=>v==null?'未取得':(v*100).toFixed(2)+'%', money=v=>new Intl.NumberFormat('zh-CN',{style:'currency',currency:'CNY',maximumFractionDigits:2}).format(v);
const labels={domestic_equity:'境内股票',bond:'债券',overseas_equity:'海外股票',gold:'黄金',cash:'货币基金',mixed:'混合基金',uninvested_cash:'未投资现金'};
const peers={csi300:'沪深300',policy_bank_1_3y:'1–3年国开债',policy_bank_7_10y:'7–10年国开债',sp500:'标普500',nasdaq100:'纳斯达克100',gold:'黄金联接',money_market:'货币市场',csi500:'中证500',sse50:'上证50',bank_sector:'银行行业',consumption_sector:'食品消费',computer_sector:'计算机行业',pharma_sector:'医药行业',china_internet:'海外中国互联网',chinext:'创业板',hang_seng:'恒生指数',active_consumption:'主动消费',active_growth:'主动成长',active_flexible:'灵活配置',active_bluechip:'主动蓝筹',active_healthcare:'主动医疗',sse50_enhanced:'上证50增强',csi500_enhanced:'中证500增强',csi300_enhanced:'沪深300增强',short_credit:'中短期信用债',liquor_sector:'白酒行业',resources_sector:'自然资源',mega_cap:'超大盘'};
const colors={domestic_equity:'#167d9a',bond:'#163f6b',overseas_equity:'#7364a5',gold:'#ad781c',cash:'#5b8c82',mixed:'#9c6b8d',uninvested_cash:'#aab8c7'};
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e};
let mode='strategy',metric='wealth',sortKey='fund_id',sortAsc=true;const selected=new Set();
function allocation(){
 const rows=P.allocations[mode];$('allocation-bar').replaceChildren();$('allocation-legend').replaceChildren();$('allocation-body').replaceChildren();
 const totals={};rows.forEach(r=>totals[r.asset_class]=(totals[r.asset_class]||0)+r.weight);
 Object.entries(totals).forEach(([kind,weight])=>{const segment=el('div',undefined,'allocation-segment');segment.style.width=(weight*100)+'%';segment.style.backgroundColor=colors[kind]||'#aab8c7';segment.title=(labels[kind]||kind)+' '+pct(weight);$('allocation-bar').append(segment);const legend=el('span');const swatch=el('i',undefined,'swatch');swatch.style.backgroundColor=colors[kind]||'#aab8c7';legend.append(swatch,document.createTextNode((labels[kind]||kind)+' '+pct(weight)));$('allocation-legend').append(legend)});
 rows.forEach(r=>{const tr=el('tr'),name=el('td',r.name);name.append(el('span',r.fund_id==='UNINVESTED_CASH'?'保留现金，未自动购买货币基金':r.fund_id,'small'));if(r.fund_id!=='UNINVESTED_CASH'){const reason=el('a','查看选基依据');reason.href='#decision-'+r.fund_id;name.append(reason)}if(r.blocked)name.append(el('span','存在申购限制','pill warn'));tr.append(name,el('td',pct(r.weight),'numeric'),el('td',money(r.budget_cents/100),'numeric'));$('allocation-body').append(tr)});
 $('mode-note').textContent=mode==='strategy'?'战略权重是研究目标，受限部分尚不能按此执行。':'暂停、限额或未知状态的目标资金先留作客户现金；实际渠道仍需确认。';
 document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.mode===mode)));
 const m=P.paths[mode].metrics;$('metric-return').textContent=pct(m.cumulative_return);$('metric-cagr').textContent=pct(m.annualized_return);$('metric-volatility').textContent=pct(m.annualized_volatility);$('metric-drawdown').textContent=pct(m.max_drawdown);chart();
}
function chart(){const values=P.paths[mode][metric],svg=$('history-chart');if(!values.length)return;
 const W=900,H=270,left=64,right=18,top=18,bottom=35,min=Math.min(...values),max=Math.max(...values),pad=(max-min)*.1||1,lo=min-pad,hi=max+pad;
 const x=i=>left+(W-left-right)*(Date.parse(P.dates[i])-Date.parse(P.dates[0]))/(Date.parse(P.dates.at(-1))-Date.parse(P.dates[0])||1),y=v=>top+(H-top-bottom)*(hi-v)/(hi-lo);
 svg.replaceChildren();svg.setAttribute('viewBox',`0 0 ${W} ${H}`);const ns='http://www.w3.org/2000/svg';const add=(tag,attrs,text)=>{const n=document.createElementNS(ns,tag);Object.entries(attrs).forEach(([k,v])=>n.setAttribute(k,v));if(text)n.textContent=text;svg.append(n);return n};
 for(let i=0;i<4;i++){let v=lo+(hi-lo)*i/3,yy=y(v);add('line',{x1:left,x2:W-right,y1:yy,y2:yy,class:'grid'});add('text',{x:left-10,y:yy+4,'text-anchor':'end'},metric==='wealth'?v.toFixed(0):pct(v))}
 add('text',{x:left,y:H-8},P.dates[0]);add('text',{x:W-right,y:H-8,'text-anchor':'end'},P.dates.at(-1));
 add('path',{d:values.map((v,i)=>(i?'L':'M')+x(i).toFixed(2)+','+y(v).toFixed(2)).join(' '),class:'curve'});
 $('history-note').textContent=(mode==='strategy'?'目标组合按当前期初权重持有，不再平衡。':'将当前申购限制应用到整段历史的情景重放；受限资金全程按零收益现金计算。')+' 净值日期存在QDII异步；不代表真实账户业绩或未来收益。';
 document.querySelectorAll('[data-metric]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.metric===metric)));
 svg.onpointermove=event=>{const box=svg.getBoundingClientRect(),fraction=Math.max(0,Math.min(1,((event.clientX-box.left)/box.width*W-left)/(W-left-right))),target=Date.parse(P.dates[0])+fraction*(Date.parse(P.dates.at(-1))-Date.parse(P.dates[0]));let best=0;P.dates.forEach((d,i)=>{if(Math.abs(Date.parse(d)-target)<Math.abs(Date.parse(P.dates[best])-target))best=i});$('chart-tooltip').textContent=P.dates[best]+'　'+(metric==='wealth'?'起点100的财富指数 '+values[best].toFixed(2):'距历史高点 '+pct(values[best]))};
}
function assets(){const code=$('exposure-fund').value,item=code==='portfolio'?P.portfolio_exposure:P.funds.find(f=>f.fund_id===code).lookthrough;
 const known=code==='portfolio'?item.resolved_portfolio_nav_weight:item.resolved_nav_weight,unknown=code==='portfolio'?item.unresolved_portfolio_nav_weight:item.unresolved_nav_weight;
 $('coverage-known').style.width=(known*100)+'%';$('coverage-text').textContent='已追溯到具体证券或合约 '+pct(known)+'；其余 '+pct(unknown)+' 未完全识别。';$('asset-bars').replaceChildren();
 const rows=item.securities.slice(0,12),scale=Math.max(...rows.map(r=>r.nav_weight),.01);
 rows.forEach(r=>{const row=el('div',undefined,'asset-row'),label=el('div',r.name,'asset-label');label.append(el('small',r.security_id+' / '+r.as_of_date));const track=el('div',undefined,'asset-track'),fill=el('div',undefined,'asset-fill');fill.style.width=(r.nav_weight/scale*100)+'%';track.append(fill);row.append(label,track,el('div',pct(r.nav_weight),'numeric'));$('asset-bars').append(row)});
 if(!rows.length)$('asset-bars').append(el('p','未取得可核对的直接证券持仓；未知比例保留。','empty'));
 $('exposure-paths').replaceChildren();const funds=code==='portfolio'?Object.values(item.funds):[item];
 funds.flatMap(f=>f.paths).filter(r=>r.path.length>2).slice(0,20).forEach(r=>{const names=r.path.map(id=>P.funds.find(f=>f.fund_id===id)?.name||D.nodeNames[id]||id);const p=el('div',names.join(' → '),'path');p.append(el('span','　折合原基金净值 '+pct(r.nav_weight)+' / '+r.as_of_date));$('exposure-paths').append(p)});
 if(!$('exposure-paths').children.length)$('exposure-paths').append(el('p','该范围尚无已核实的多层路径。','small'));
}
function fundTable(){const q=$('fund-search').value.trim().toLowerCase(),kind=$('fund-type').value;
 if(!q&&!kind){$('fund-count').textContent='输入或选择类别开始比较。';$('fund-body').replaceChildren();return}
 const rows=P.funds.filter(f=>(!kind||f.asset_class===kind)&&(!q||(f.fund_id+f.name+f.peer_group+(peers[f.peer_group]||'')).toLowerCase().includes(q))).sort((a,b)=>{const value=f=>sortKey==='fund_id'?f.fund_id:sortKey==='fee'?f.annual_recurring_fee:f.metrics[sortKey];let x=value(a),y=value(b);if(x==null)return 1;if(y==null)return -1;return(typeof x==='string'?x.localeCompare(y):x-y)*(sortAsc?1:-1)});
 $('fund-count').textContent='当前显示 '+rows.length+' / '+P.funds.length+' 只已取得详细数据的基金。';$('fund-body').replaceChildren();
 rows.forEach(f=>{const tr=el('tr'),check=el('input');check.type='checkbox';check.checked=selected.has(f.fund_id);check.setAttribute('aria-label','比较 '+f.name);check.addEventListener('change',()=>{if(check.checked&&selected.size>=3){check.checked=false;$('compare-message').textContent='最多同时比较3只基金；请先取消一只。';return}check.checked?selected.add(f.fund_id):selected.delete(f.fund_id);compare()});const td=el('td');td.append(check);const name=el('td',f.name);name.append(el('span',f.fund_id+' / '+(labels[f.asset_class]||f.asset_class),'small'));tr.append(td,name,el('td',pct(f.metrics.cumulative_return),'numeric'),el('td',pct(f.metrics.annualized_return),'numeric'),el('td',pct(f.metrics.max_drawdown),'numeric'),el('td',pct(f.annual_recurring_fee),'numeric'),el('td',f.subscription.subscription_status==='open'?'采集时开放':f.subscription.subscription_status==='limited'?'有限额':f.subscription.subscription_status==='suspended'?'暂停申购':'待确认'));$('fund-body').append(tr)});
}
function compare(){$('compare-message').textContent='';$('comparison').replaceChildren();if(!selected.size)return;const table=el('table'),thead=el('thead'),head=el('tr');head.append(el('th','比较项目'));const funds=[...selected].map(code=>P.funds.find(f=>f.fund_id===code));funds.forEach(f=>head.append(el('th',f.name)));thead.append(head);table.append(thead);const body=el('tbody');[['同类分组',f=>peers[f.peer_group]||f.peer_group],['区间收益率',f=>pct(f.metrics.cumulative_return)],['年化收益率',f=>pct(f.metrics.annualized_return)],['年化波动',f=>pct(f.metrics.annualized_volatility)],['历史最大回撤',f=>pct(f.metrics.max_drawdown)],['已披露经常性年费率',f=>pct(f.annual_recurring_fee)],['具体证券穿透覆盖',f=>pct(f.lookthrough.resolved_nav_weight)]].forEach(([label,fn])=>{const row=el('tr');row.append(el('td',label));funds.forEach(f=>row.append(el('td',fn(f))));body.append(row)});table.append(body);const wrap=el('div',undefined,'table-wrap');wrap.append(table);$('comparison').append(wrap,el('p','分组、指数、久期或份额不同时，不能直接按收益高低判断优劣。同一底层资产的多只基金不代表新增分散。','small'))}
const directory = new Map(P.catalogue.map(f=>[f.fund_id,f]));
const files = new Map(P.funds.map(f=>[f.fund_id,f]));
for(const f of P.funds)if(!directory.has(f.fund_id))directory.set(f.fund_id,f);
function external(url,label){
 const link=el('a',label);
 try{const parsed=new URL(url);if(!['https:','http:'].includes(parsed.protocol))return el('span',label);link.href=parsed.href}
 catch{return el('span',label)}
 link.target='_blank';link.rel='noopener noreferrer';return link;
}
function sourceMenu(code){
 const menu=el('div',undefined,'source-menu');
 for(const [key,label] of [['jbgk','概况与投资范围'],['jjjz','历史净值'],['jjjl','基金经理'],['jjfl','费率与申赎'],['ccmx','披露持仓'],['jjgg','管理人公告']])
  menu.append(external('https://fundf10.eastmoney.com/'+key+'_'+code+'.html',label));
 return menu;
}
function fieldList(items){
 const dl=el('dl',undefined,'file-fields');
 for(const [label,value] of items){const block=el('div');block.append(el('dt',label),el('dd',value??'未取得'));dl.append(block)}
 return dl;
}
function dataTable(headers,rows){
 const wrap=el('div',undefined,'table-wrap'),tab=el('table'),head=el('thead'),tr=el('tr'),body=el('tbody');
 for(const h of headers)tr.append(el('th',h));head.append(tr);
 for(const values of rows){const row=el('tr');for(const value of values)row.append(el('td',value??'—'));body.append(row)}
 tab.append(head,body);wrap.append(tab);return wrap;
}
function disclosure(title,child){const node=el('details');node.append(el('summary',title),child);return node}
function showFile(entry){
 const panel=$('fund-file'),code=entry.fund_id,f=files.get(code);
 panel.replaceChildren(el('h3',entry.name+'　'+code),sourceMenu(code));
 if(P.careers?.by_fund[code]){
  const a=el('a','查看现任经理的其他基金、回撤与任职记录 →');a.href='#career-'+code;panel.append(a);
 }
 for(const group of P.discovery||[]){
  const product=group.products.find(p=>p.classes.some(s=>s.code===code));
  if(!product)continue;
  const a=el('a',group.signal.name+' · 查看同方向产品与筛查依据');
  a.href='#sector-'+group.signal.sector_id;
  const line=el('p');
  line.append(a);panel.append(line);
  if(!f){
   panel.append(fieldList([['产品全称',product.title],['产品类型',product.vehicle],['跟踪标的',product.mandate],['行业匹配',product.relation],['同基金份额',product.classes.map(s=>s.code).join(' / ')]]));
   const exposure=product.exposure;
   if(exposure?.weight!=null)panel.append(el('p',exposure.period+' 前十大持仓中可识别保险股合计占净值 '+pct(exposure.weight)+'。'));
  }
 }
 const listed=(D.listedEtfs||[]).find(r=>r.code===code);
 if(listed){panel.append(fieldList([['跟踪标的',listed.mandate],['区间收益率 / 年化收益率',pct(listed.metrics.cumulative_return)+' / '+pct(listed.metrics.annualized_return)],['年化波动 / 最大回撤',pct(listed.metrics.annualized_volatility)+' / '+pct(listed.metrics.max_drawdown)],['管理团队',listed.manager?.team],['本轮研究',listed.reasons.join('。')||'通过产品筛查']]));const link=el('a','查看行业相对强弱、估值、经理与风险判断');link.href='#etf-'+code;link.onclick=()=>{const item=$('etf-'+code);if(item)item.open=true};panel.append(link);return}
 if(!f){panel.append(el('p','公开目录收录 · '+(entry.source_type||'类型待核对')+'。以上链接联网打开该份额的公开资料。完整历史、费用和可买条件尚未纳入本次统一测算。','note'));return}
 const detail=f.file||{},profile=detail.profile||{};
 panel.append(el('p','本次研究池 · '+(peers[f.peer_group]||f.peer_group)+' · 净值截至 '+f.metrics.end_date,'small'));
 const summary=fieldList([['管理人',profile['基金管理人']],['基金经理',profile['基金经理人']],['成立日期 / 规模',profile['成立日期/规模']],
  ['净资产规模与披露日',profile['净资产规模']],['跟踪标的',profile['跟踪标的']],['合同业绩比较基准',profile['业绩比较基准']],
  ['管理 / 托管 / 销售服务费率',['管理费率','托管费率','销售服务费率'].map(k=>profile[k]??'未取得').join(' / ')],
  ['披露申赎状态',f.subscription.source_text],['区间收益率 / 年化收益率',pct(f.metrics.cumulative_return)+' / '+pct(f.metrics.annualized_return)],['年化波动 / 最大回撤',pct(f.metrics.annualized_volatility)+' / '+pct(f.metrics.max_drawdown)]]);
 panel.append(summary);
 const win=detail.technical?.windows||{};
 if(Object.keys(win).length)panel.append(dataTable(['总回报窗口','起点','终点','区间涨跌'],Object.entries(win).map(([k,v])=>[k+'个共同观测期',v.start_date,f.metrics.end_date,pct(v.return)])));
 if(detail.total_return_index?.length===P.dates.length){
  const download=el('button','下载复算净值序列 CSV');
  download.addEventListener('click',()=>{
   const csv=['date,total_return_index',...P.dates.map((date,i)=>date+','+detail.total_return_index[i])].join('\r\n');
   const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'})),a=el('a');
   a.href=url;a.download=code+'-total-return.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  });
  panel.append(download,el('p','CSV 提供共同观测日与含分红再投资的总回报指数。货币基金按万份收益复利，可用同一序列重算区间收益、波动、回撤和均线。','small'));
 }
 if(detail.manager_assessment){const record=detail.manager_assessment,m=record.overlap_metrics;
  panel.append(el('h4','经理任职期如何表现'),fieldList([['当前团队',record.team],['当前团队起始日',record.since],
   ['平台披露任期回报',record.reported_return],['与本研究共同窗口的交集',m?m.start_date+' 至 '+m.end_date:'记录不足'],
   ['交集区间收益 / 最大回撤',m?pct(m.cumulative_return)+' / '+pct(m.max_drawdown):'记录不足'],
   ['相对其他同组基金同期回报中位数',record.vs_other_peer_median==null?'同组样本不足':(100*record.vs_other_peer_median).toFixed(2)+' 个百分点（'+record.other_peers+'只）']]));
  panel.append(el('p','任期回报受市场和投资范围影响，共管回报归于团队。指数经理重点看偏离和执行，主动经理需再看风格与同类。','small'))}
 if(detail.manager_history)panel.append(disclosure('历任基金经理',dataTable(detail.manager_history.columns,detail.manager_history.rows)));
 if(detail.fee_tables?.length){const fee=el('div');for(const t of detail.fee_tables)fee.append(dataTable(t.columns.map(k=>/^\d+$/.test(k)?'':k),t.rows));panel.append(disclosure('费用、确认时间与渠道费率原表',fee))}
 panel.append(el('p','已穿透至具体证券或合约的比例 '+pct(f.lookthrough.resolved_nav_weight)+'。','small'));
 if(f.lookthrough.securities.length)panel.append(disclosure('披露资产与占原基金净值比例',dataTable(['底层资产','披露日','占原基金净值'],f.lookthrough.securities.map(s=>[s.name,s.as_of_date,pct(s.nav_weight)]))));
 if(detail.industry?.length)panel.append(disclosure('直接披露行业配置',dataTable(['来源行业类别','披露日','占净值'],detail.industry.map(s=>[s['行业类别'],s['截止时间'],s['占净值比例']==null?'未取得':s['占净值比例']+'%']))));
 if(detail.report_source?.source_url)panel.append(external(detail.report_source.source_url,'打开管理人季报原文'));
 const note=document.getElementById('decision-'+code);if(note){const link=el('a','阅读本次入选理由与同类对照');link.href='#decision-'+code;const para=el('p');para.append(link);panel.append(para)}
}
function catalogue(){
 const q=$('catalogue-search').value.trim().toLowerCase(),list=$('catalogue-body'),panel=$('fund-file');
 list.replaceChildren();panel.replaceChildren();
 if(!q){$('catalogue-count').textContent='可检索 '+P.catalogue.length.toLocaleString()+' 条公开基金与份额记录。输入代码直接打开档案。';return}
 if(directory.has(q)){$('catalogue-count').textContent='已匹配基金代码';showFile(directory.get(q));return}
 const rows=Array.from(directory.values()).filter(f=>(f.fund_id+f.name+(f.source_type||'')).toLowerCase().includes(q));
 $('catalogue-count').textContent=rows.length?'匹配 '+rows.length+' 条，显示前 '+Math.min(8,rows.length)+' 条。选择一只查看资料。':'本次目录没有匹配项，可核对代码或到公开平台查询。';
 if(!rows.length){list.append(external('https://so.eastmoney.com/web/s?keyword='+encodeURIComponent(q),'搜索东方财富公开资料'));return}
 for(const entry of rows.slice(0,8)){
  const select=el('a',entry.name+'　'+entry.fund_id);
  select.href='#fund-'+entry.fund_id;list.append(select);
 }
}
function openFromHash(){
 const person=/^#career-(\d{6})$/.exec(location.hash);
 if(person&&window.showCareer){window.showCareer(person[1]);return}
 if(/^#(sector-|etf-|timing-)/.test(location.hash)){
  const target=$(location.hash.slice(1));
  if(target?.tagName==='DETAILS'){target.open=true;target.scrollIntoView()}
  return;
 }
 const code=/^#fund-([0-9]{6})$/.exec(location.hash)?.[1];
 if(!code||!directory.has(code))return;
 $('catalogue-search').value=code;catalogue();$('lookup').scrollIntoView();
}
window.addEventListener('hashchange',openFromHash);
document.addEventListener('click',event=>{const a=event.target.closest('a');if(a?.hash&&a.getAttribute('href')===location.hash&&/^#fund-/.test(location.hash))openFromHash()});
function rotation(){const score=$('rotation-mode').value==='score',rows=[...P.rotation.sectors].sort((a,b)=>score?b.relative_strength_score-a.relative_strength_score:b.relative_momentum_63-a.relative_momentum_63).slice(0,10);$('sector-bars').replaceChildren();const max=Math.max(...rows.map(r=>Math.abs(score?r.relative_strength_score:r.relative_momentum_63)),.01);rows.forEach(r=>{const value=score?r.relative_strength_score:r.relative_momentum_63,row=el('div',undefined,'asset-row'),label=el('div',r.name||r.sector_id,'asset-label');label.append(el('small',r.watchlist_eligible?'通过趋势观察条件':'未通过趋势观察条件'));const track=el('div',undefined,'asset-track'),fill=el('div',undefined,'asset-fill');fill.style.width=Math.abs(value)/max*100+'%';fill.style.backgroundColor=value<0?'#a4314b':'#167d9a';track.append(fill);row.append(label,track,el('div',score?value.toFixed(1):pct(value),'numeric'));$('sector-bars').append(row)})}
document.querySelectorAll('[data-mode]').forEach(b=>b.addEventListener('click',()=>{mode=b.dataset.mode;allocation()}));document.querySelectorAll('[data-metric]').forEach(b=>b.addEventListener('click',()=>{metric=b.dataset.metric;chart()}));
document.querySelectorAll('[data-sort]').forEach(b=>b.addEventListener('click',()=>{sortAsc=sortKey===b.dataset.sort?!sortAsc:true;sortKey=b.dataset.sort;fundTable()}));
$('fund-search').addEventListener('input',fundTable);$('fund-type').addEventListener('change',fundTable);$('exposure-fund').addEventListener('change',assets);$('catalogue-search').addEventListener('input',catalogue);$('rotation-mode').addEventListener('change',rotation);$('print-report').addEventListener('click',()=>window.print());
allocation();assets();fundTable();catalogue();rotation();careerInit();openFromHash();
})();
"""
CSS += career_assets.CSS
JS = JS.replace("function openFromHash(){",career_assets.JS+"\nfunction openFromHash(){")
