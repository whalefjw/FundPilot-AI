"""Styles and interactions scoped to the integrated personal report."""

CSS = """
.personal .sidebar{background:#103350;color:white;padding:32px 21px;overflow:auto;gap:22px}
.personal .brand,.personal .sidebar a{color:white}
.personal .brand small,.personal .sidebar p{color:#c0dbe5}
.personal .sidebar a{border-left:3px solid transparent;padding:5px 0 5px 12px}
.personal .sidebar a:hover,.personal .sidebar a.active{border-color:#84d8c5;background:#204967;text-decoration:none}
.personal main{padding-top:26px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.personal .topline{margin-bottom:20px}
.personal .section{padding:32px 0;scroll-margin-top:15px}
.personal #overview{margin-bottom:24px}
.version{display:inline-block}.plan-title{display:flex;gap:10px 28px;align-items:center;flex-wrap:wrap}
.plan-title h1{font-size:clamp(27px,3vw,38px);margin:0}
.plan-title span{color:#416581}
#overview>.small{margin:8px 0 18px;font-size:13px}
.lead-plan{padding:22px 26px;border-left:6px solid #00806c;background:#e9f6f3;color:#184740}
.lead-plan a{color:#005c4a}
.lead-plan h2{font-size:clamp(21px,2.4vw,31px);margin:0 0 8px;color:#005847}
.lead-plan p{margin:5px 0}
.lead-plan p:last-child{font-size:14px;color:#345b57}
.money-title{font-size:22px;margin:24px 0 5px}
.money-strip{display:flex;gap:0;height:22px;border-radius:5px;overflow:hidden}
.money-key{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:12px 0 18px}
.money-key dt{font-size:14px;color:#455f72}
.money-key i{width:10px;height:10px;border-radius:2px;display:inline-block;margin-right:7px}
.money-key dd{margin:0;font-size:clamp(16px,1.6vw,22px);font-weight:bold}
.boundary{background:#fff6e6;border-left:4px solid #b47b29;padding:12px 16px;color:#694418}
.action-list{padding:0;list-style:none}
.action-list li{display:grid;grid-template-columns:minmax(120px,1fr) minmax(90px,.54fr) minmax(90px,.54fr) 1.8fr;gap:16px;padding:18px 4px;border-top:1px solid var(--line);font-size:15px}
.action-list li[hidden],#screen-list tr[hidden]{display:none}
.action-list small{display:block;color:var(--muted);font-size:14px}
.action-list a{display:inline-block;font-size:14px;margin:6px 16px 0 0;color:#14588a}
.action-list strong{color:#81530d}
.action-list [data-action=first] strong,.action-list [data-action=first] .position b{color:#00705d}
.action-list [data-action=review] strong{color:#a4314b}
#screen-all .table-wrap{max-height:500px}
#lab-chart{width:100%;display:block}#lab-chart text{fill:#45627b;font-size:15px}
#lab-key{display:flex;gap:6px 16px;flex-wrap:wrap;font-weight:bold;font-size:14px}
#strategy-lab tbody tr:first-child{background:#e9f6f3;font-weight:bold}
.personal .sidebar nav{gap:4px}
.personal .sidebar a:focus-visible{outline:2px solid white}
.personal .anchor-menu{display:flex;flex-wrap:wrap;gap:7px 18px;margin:6px 0 20px;font-size:14px}
@media(max-width:1000px){.action-list li{grid-template-columns:1.3fr 1fr 1fr}.action-list .why{grid-column:1/-1}.money-key{grid-template-columns:1fr 1fr}}
@media(max-width:720px){.personal .sidebar{padding:12px 16px;gap:6px;overflow:visible}.personal .sidebar nav{display:flex;gap:3px 11px}.personal .sidebar nav a{font-size:13px;padding:2px 0;border:0}.personal main{padding:15px 16px}.lead-plan{padding:15px 12px}.action-list li{grid-template-columns:1fr 1fr;gap:10px}.product{grid-column:1/-1}.personal input,.personal select{max-width:100%}.personal .topline{margin-bottom:14px}#lab-chart text{font-size:23px}}
@media print{.personal .sidebar,.personal .anchor-menu,#action-filter,#screen-filter{display:none}.personal .action-list li[hidden]{display:grid}.personal .money-strip,.money-key i{print-color-adjust:exact}.personal .section{padding:12px 0}.personal #screen-all .table-wrap{max-height:none}}
"""

# Keep individual percentages on a single line even on a phone.
TABLE_STYLE = """
.personal #strategy-lab td:not(:first-child),.personal #strategy-lab th:not(:first-child),
.personal #screen-list td:nth-child(3){white-space:nowrap;overflow-wrap:normal}
.personal .lead-plan p,.personal #overview .boundary{max-width:none}
@media(max-width:720px){
.personal #strategy-lab td,.personal #strategy-lab th{font-size:13px;padding:9px 5px}
.personal #strategy-lab table{min-width:350px}
.personal #screen-all table{min-width:440px}

}
"""
CSS += TABLE_STYLE

JS = r"""
;(()=>{
 const get=id=>document.getElementById(id);
 if(!get('overview'))return;
 const filter=get('action-filter');
 filter.onchange=()=>{
   let count=0;
   for(const row of document.querySelectorAll('[data-action]')){
     row.hidden=filter.value!=='all'&&row.dataset.action!==filter.value;
     if(!row.hidden)count++;
   }
   get('empty-list').hidden=!!count;
 };
 get('screen-filter').oninput=e=>{
   const query=e.target.value.trim(),technology=['半导体','计算机设备','软件开发','通信设备','游戏','消费电子'];
   let n=0;
   for(const row of get('screen-list').rows){
     row.hidden=query==='科技'?!technology.includes(row.cells[1].textContent):!row.textContent.includes(query);
     if(!row.hidden)n++;
   }
   get('screen-count').textContent=n+' 个结果'+(query==='科技'?'（按六个科技相关行业筛选）':'');
   get('screen-all').open=true;
 };
 function reveal(hash){
   const target=get(hash.slice(1));
   if(!target)return;
   for(let p=target;p;p=p.parentElement)if(p.tagName==='DETAILS')p.open=true;
 }
 document.addEventListener('click',e=>{
   const link=e.target.closest('a[href^="#"]');
   if(link)reveal(link.hash);
 });
 window.addEventListener('hashchange',()=>reveal(location.hash));
 reveal(location.hash);
 const nav=[...document.querySelectorAll('.sidebar nav a')];
 const visible=nav.map(a=>[a,get(a.hash.slice(1))]).filter(pair=>pair[1]);
 const refresh=()=>{
   const active=visible.filter(pair=>pair[1].getBoundingClientRect().top<150).pop()||visible[0];
   for(const pair of visible)pair[0].classList.toggle('active',pair===active);
 };
 window.addEventListener('scroll',refresh,{passive:true});refresh();
 if(!get('lab-chart'))return;
 const data=JSON.parse(get('report-data').textContent).study;
 function plot(dd){
   get('lab-wealth').setAttribute('aria-pressed',String(!dd));
   get('lab-fall').setAttribute('aria-pressed',String(dd));
   const svg=get('lab-chart'),key=get('lab-key');
   svg.replaceChildren();key.replaceChildren();
   const el=(tag,attrs,txt)=>{
     const child=document.createElementNS('http://www.w3.org/2000/svg',tag);
     for(const [k,v] of Object.entries(attrs))child.setAttribute(k,v);
     if(txt)child.textContent=txt;
     svg.append(child);
   };
   const lines=data.map(r=>{let peak=100000;return r.values.map(v=>{peak=Math.max(peak,v);return 100*(v/(dd?peak:100000)-1)})});
   const hi=Math.ceil(Math.max(0,...lines.flat())/4)*4,lo=Math.floor(Math.min(0,...lines.flat())/4)*4;
   const y=v=>16+202*(hi-v)/(hi-lo||1);
   for(let i=0;i<=4;i++){
     const val=hi-(hi-lo)*i/4;
     el('line',{x1:64,x2:828,y1:y(val),y2:y(val),stroke:val?'#dfebee':'#a7bec5'});
     el('text',{x:2,y:y(val)+6},val+'%');
   }
   for(const [i,line] of lines.entries()){
     const color=['#ac5b10','#4658ac','#007461'][i];
     el('polyline',{points:line.map((v,j)=>(64+764*j/(line.length-1)).toFixed(2)+','+y(v).toFixed(2)).join(' '),stroke:color,'stroke-width':i===2?2.7:1.7,fill:'none'});
     const item=document.createElement('span');item.style.color=color;
     item.textContent='● '+data[i].name;key.append(item);
   }
   el('text',{x:64,y:249},'2023-01-03');el('text',{x:828,y:249,'text-anchor':'end'},'2026-12-10');
 }
 get('lab-wealth').onclick=()=>plot(false);get('lab-fall').onclick=()=>plot(true);plot(false);
})();
"""
