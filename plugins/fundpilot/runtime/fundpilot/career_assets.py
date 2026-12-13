"""Offline interactive manager directory."""
CSS = """
.career-filters{display:grid;grid-template-columns:1.3fr 1fr 1fr;gap:12px;margin:18px 0}
.career-filters label{font-size:14px;font-weight:bold;min-width:0}
.career-filters select,.career-filters input{display:block;width:100%;max-width:100%;margin-top:5px;padding:10px;font:inherit;background:#fff;border:1px solid #acbecd;border-radius:7px;color:#18324b}
#peers details{padding:14px;margin:10px 0;background:#f6f9fc;border:1px solid #d9e3ec;border-radius:10px;min-width:0}
#peers summary,#career summary{cursor:pointer;font-weight:bold;color:#13576b}
.peer-wins{background:white;border-radius:10px;padding:14px;margin:12px 0}.peer-wins .timing-bar{margin:9px 0}
#career-content .table-wrap{max-height:510px}#career-content th{position:sticky;top:0;background:#eef4f9}
#career-content .career-cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:12px;margin:15px 0}
.career-card{background:#ecf6f8;border-top:3px solid #19798d;border-radius:8px;padding:16px}
.career-card p{font-size:14px;margin:6px 0}.career-card strong{color:#125772}
@media(max-width:720px){.career-filters{grid-template-columns:1fr 1fr}.career-filters label:first-child{grid-column:1/-1}
#peers details{padding:10px}#career-content td,#peers td{font-size:14px}}
"""

JS = r"""
function careerInit(){
 const pack=P.careers;if(!pack)return;
 const q=$('career-query'),sel=$('career-person'),mode=$('career-mode'),box=$('career-content');
 const people=Object.entries(pack.people).sort((a,b)=>a[1].name.localeCompare(b[1].name,'zh'));
 function match(r,key){return r.code===key||r.title.toLowerCase().includes(key)}
 function refresh(){
  const key=q.value.trim().toLowerCase(),last=sel.value;
  sel.replaceChildren();
  const exact=pack.by_fund[key]||[];
  for(const [id,p] of people){
   if(exact.length?!exact.includes(id):key&&!p.name.includes(key)&&!(p.records||[]).some(r=>match(r,key)))continue;
   const item=el('option',p.name+' · '+id);item.value=id;sel.append(item);
  }
  if([...sel.options].some(o=>o.value===last))sel.value=last;
  show();
 }
 function show(){
  const id=sel.value,p=pack.people[id],key=q.value.trim().toLowerCase();
  box.replaceChildren();
  if(!p){box.append(el('p','没有匹配到经理档案，请检查姓名或六位代码。'));return}
  const rows=p.records||[],focus=rows.filter(r=>r.code===key);
  const title=el('h3',p.name+'　'),link=el('a','核对天天基金任职记录 ↗');
  link.href=p.url;link.target='_blank';link.rel='noopener noreferrer';title.append(link);box.append(title);
  const others=rows.filter(r=>r.code!==key),past=others.filter(r=>r.end);
  box.append(el('p','研究池关联代码 '+p.products.join('、')+'。'+(focus.length?'除查询代码外，':'')+'有 '+past.length+' 条已结束、'+(others.length-past.length)+' 条仍在管的份额记录。多个份额可能属于同一基金。'));
  for(const r of focus)box.append(el('p',r.title+'（'+r.code+'）　'+r.start+' 至 '+(r.end||'今')+'，平台任职回报 '+pct(r.reported)+'。','callout'));
  if(p.products.includes(key)&&!p.verified.includes(key))box.append(el('p','现任身份与经理页未能相互印证，请先核实。'));
  const visible=others.filter(r=>mode.value==='all'||(mode.value==='past'&&r.end)||(mode.value==='now'&&!r.end)||(mode.value==='audit'&&r.audit));
  visible.sort((a,b)=>Number(!a.end)-Number(!b.end)||(b.end||b.start).localeCompare(a.end||a.start));
  const audited=visible.filter(r=>r.audit),cards=el('div',undefined,'career-cards');
  for(const r of audited){
   const m=r.audit,node=el('div',undefined,'career-card');
   node.append(el('strong',r.title+' · '+r.code),el('p',(r.end?'已卸任':'在管')+' · '+(m.joint?'任内含多人共管':'核对时段未见共管')+' · '+r.kind),
    el('p',m.start_date+' 至 '+m.end_date+'，共 '+m.observations+' 期'),
    el('p','区间收益 '+pct(m.cumulative_return)+'　年化 '+(m.annualized_return==null?'不足一年':pct(m.annualized_return))),
    el('p','最大回撤 '+pct(m.max_drawdown)+(m.sparse?'　披露较稀疏，回撤可能低估，不报年化波动':'　年化波动 '+pct(m.annualized_volatility))),
    el('p','平台任职回报 '+pct(r.reported)+'，与首个可用净值复算口径可能不同。'));
   const a=el('a','核对管理团队 ↗');a.href=m.history_url;a.target='_blank';a.rel='noopener noreferrer';node.append(a);cards.append(node);
  }
  if(audited.length)box.append(cards);
  else box.append(el('p','当前范围没有可独立复算的其他任职样本，不能推断其回撤或稳定性。','small'));
  if(audited.length){
   const signs=new Set(audited.map(r=>Math.sign(r.audit.cumulative_return)));
   const worst=audited.reduce((a,b)=>a.audit.max_drawdown>b.audit.max_drawdown?a:b);
   box.append(el('p',(signs.has(1)&&signs.has(-1)?'样本中既有盈利也有亏损。':'')+'已复算样本中，'+worst.code+' 的最大回撤为 '+pct(worst.audit.max_drawdown)+'。'+
    (audited.some(r=>r.kind.includes('指数'))?'其中包含指数类产品，收益受市场走势影响，不能据此认定选股能力。':'样本起止日、风格与团队可能不同，不能据此单独判定经理能力。')));
  }
  box.append(el('h4','任职明细 · '+visible.length+' 条'));
  if(visible.length)box.append(dataTable(['代码','基金名称','类型','任职起点','结束','任职回报','已结束任期年化','在管产品近一年','平台同类排名'],visible.map(r=>{
   const y=r.year&&Date.parse(pack.as_of)-Date.parse(r.start)>=365*86400000?r.year:null;
   return [r.code,r.title,r.kind,r.start,r.end||'至今',pct(r.reported),r.annual==null?'—':pct(r.annual),y?pct(y.gain):'—',y?y.rank+' / '+y.total:'—']
  })));
  box.append(el('p','收益为产品口径。任职不足一年、未结束或收益缺失的区间不按平台累计值推算年化。','small'));
 }
 window.showCareer=code=>{q.value=code;mode.value='all';refresh();$('career').scrollIntoView()};
 q.addEventListener('input',refresh);sel.addEventListener('change',show);mode.addEventListener('change',show);
 q.value=Object.keys(pack.cases)[0]||'';refresh();
}
"""
