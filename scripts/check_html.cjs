// Browser verification only. Runtime reports have no npm dependency.
const fs=require('fs');
const path=require('path');
const {pathToFileURL}=require('url');
const {chromium}=require(path.resolve(process.argv[2]));
const report=path.resolve(process.argv[3]),output=path.resolve(process.argv[4]);
const timing=process.argv.includes('--timing');
const execution=process.argv.includes('--execution');
const account=execution||process.argv.includes('--account');
const career=process.argv.includes('--career');
const discovery=timing||process.argv.includes('--discovery');
const industry=discovery||process.argv.includes('--industry');
(async()=>{
 fs.mkdirSync(output,{recursive:true});
 const browser=await chromium.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
 const errors=[],requests=[];
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url())});
 await page.goto(pathToFileURL(report).href);
 await page.waitForFunction(()=>document.querySelector('#catalogue-count')?.textContent.includes('可检索'));
 if(await page.locator('#fund-body tr,#catalogue-body a').count())throw Error('Unrequested directory listing on load');
 const decisions=await page.locator('#decisions article').count();
 if(decisions!==await page.locator('#allocation-body tr').count())throw Error('Missing decision note');
 if(execution){
  const container=page.locator('#execution');
  if(await container.locator('.order').count()!==7)throw Error('Staged plan omitted a fund');
  const ledger=await container.innerText();
  for(const s of ['13,000.00','55,000.00','12,000.00','67,000.00','3.57%','1,848.39','2026-12-14','2026-12-21'])
   if(!ledger.includes(s))throw Error('Missing execution figure '+s);
  await container.evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'execution.png')});
  for(const [id,n] of Object.entries({'110020':'0','006409':'8,000','006491':'0','050025':'0','000051':'0','000198':'5,000','002610':'0'})){
   const row=page.locator('#order-'+id);
   if(!(await row.locator('em').innerText()).endsWith('¥'+n+'.00'))throw Error('Wrong first tranche '+id);
   if(!await row.evaluate(node=>node.open))await row.locator('summary').click();
   const t=await row.innerText();
   for(const s of ['怎么加仓','何时减持或退出','核对费用'])if(!t.includes(s))throw Error('Missing rule '+s);
   if(id==='050025'&&!t.includes('暂停申购'))throw Error('Suspended overseas fund');
   if(id==='006491'&&!t.includes('防追高'))throw Error('Missing bond heat gate');
   if(id==='110020'&&!t.includes('4,250.00'))throw Error('Missing conditional tranche');
   await row.locator('summary').click();
  }
 }
 if(account){
  if(await page.locator('#account .plan-row').count()!==7)throw Error('Personal plan omitted a holding');
  const ledger=await page.locator('#account').innerText();
  for(const s of ['68,000.00','12,000.00','12.05%','80,000.00','30,000.00','20,000.00'])
   if(!ledger.includes(s))throw Error('Missing account amount '+s);
  for(const [id,amount] of Object.entries({'110020':'17,000','006409':'16,000','006491':'20,000','050025':'0','000051':'0','000198':'5,000','002610':'10,000'}))
   if(!(await page.locator('#plan-'+id+' b').innerText()).includes('¥'+amount+'.00'))throw Error('Incorrect topup '+id);
  await page.locator('#account').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'account.png')});
  await page.locator('#plan-110020 a').click();
  await page.waitForFunction(()=>location.hash==='#decision-110020');
 }
 if(career){
  const content=page.locator('#career-content'),query=page.locator('#career-query');
  await page.locator('#peer-110020 summary').click();
  if(!(await page.locator('#peer-110020').innerText()).includes('20 / 34'))throw Error('Peer window mismatch');
  await page.locator('#peer-110020 a[href="#career-110020"]').click();
  await page.waitForFunction(()=>document.querySelector('#career-query').value==='110020');
  if(await page.locator('#career-person option').count()!==2)throw Error('Team missing');
  await page.locator('#career-person').selectOption('30066753');
  if(!(await content.innerText()).includes('502048'))throw Error('Other portfolio not available');
  await query.fill('张坤');
  await page.locator('#career-mode').selectOption('past');
  if(!(await content.innerText()).includes('009342')||(await content.innerText()).includes('110011'))throw Error('Former tenure filter mismatch');
  await page.locator('#career-mode').selectOption('all');
  await page.locator('#career').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'manager.png')});
  await query.fill('不存在经理000zz');
  if(!(await content.innerText()).includes('没有匹配'))throw Error('No empty state');
  await page.locator('#catalogue-search').fill('516310');
  await page.locator('#fund-file a[href="#career-516310"]').click();
  await page.waitForFunction(()=>document.querySelector('#career-query').value==='516310');
  if(!(await content.innerText()).includes('刘树荣'))throw Error('ETF manager jump failed');
  await page.locator('#catalogue-search').fill('');
 }
 if(process.argv.includes('--course-reviewed')){
  const gold=await page.locator('#decision-002610').innerText(),sectors=await page.locator('#rotation').innerText();
  if(!gold.includes('19.1956%')||!gold.includes('19.1968%'))throw Error('Fee versus volatility counterexample absent');
  if(!['-45.26%','-36.40%','-23.14%'].every(v=>sectors.includes(v)))throw Error('Full-window losses absent');
  if(!(await page.locator('.status').innerText()).includes('已独立审核'))throw Error('Review status absent');
  const text=await page.locator('#allocation').innerText();
  if(!text.includes('10.24%')||!text.includes('26.55%'))throw Error('Weight scenario or bond overlap absent');
 }
 if(!await page.locator('#history-chart .curve').count())throw Error('No historical chart');
 if(timing){
  const panel=page.locator('#timing');
  if(await panel.locator('.timing-case').count()!==11)throw Error('Timing coverage');
  for(const t of ['3,704.93','4,152.01','27 个','75 / 90','11 / 90','暂不新增'])
   if(!(await panel.innerText()).includes(t))throw Error('Missing market rule '+t);
  if(!(await page.locator('#verdict').innerText()).includes('行业新增金额为零'))throw Error('Timing veto ignored');
  if(await page.locator('#industry-etfs details[id^=etf-]').count()!==28)throw Error('ETF count');
  await panel.scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(output,'timing.png')});
  const bank=panel.locator('#timing-THS_881155');
  await bank.locator('summary').click();
  if(!(await bank.innerText()).includes('516310'))throw Error('Bank instrument missing');
  await bank.locator('a[href="#sector-THS_881155"]').click();
  await page.locator('#sector-THS_881155[open]').waitFor();
  await page.locator('#sector-THS_881155 a[href="#timing-THS_881155"]').click();
  await bank.locator('summary').click();
  if(process.argv.includes('--reviewed')&&!(await page.locator('.status').innerText()).includes('已独立审核'))throw Error('Review absent');
 }else if(industry){
  const summary=await page.locator('#verdict').innerText();
  const figures=discovery?['516310','30.32%','6.97%','18.93%','4.51%','11.27%']:['30.18%','6.94%','18.78%','4.48%','11.31%'];
  for(const value of ['年化收益率','区间收益率','28.86%','6.66%','2,500',...figures])
   if(!summary.includes(value))throw Error('Missing investor summary figure '+value);
  const entry=await page.locator('#entry').innerText();
  if(!entry.includes('3,635.07')||!entry.includes('6.35%'))throw Error('Shanghai entry context absent');
  if(await page.locator('#industry-etfs details[id^=etf-]').count()!==(discovery?14:8))throw Error('Missing listed ETF case');
  if((await page.locator('#metric-cagr').innerText()).trim()!=='6.66%')throw Error('Wrong initial CAGR');
 }
 await page.screenshot({path:path.join(output,'desktop.png')});
 if(discovery){
  if(await page.locator('#discovery .sector-case').count()!==(timing?11:5))throw Error('Incomplete shortlist');
  await page.locator('#discovery a[href="#sector-THS_881156"]').click();
  const insurance=page.locator('#sector-THS_881156[open]');
  await insurance.waitFor();
  if(await insurance.locator('[data-insurer]').count()!==6)throw Error('Missing comparable holdings');
  for(const text of ['75.85%','36.74%','24.17%','018099','031297'])
   if(!(await insurance.innerText()).includes(text))throw Error('Missing insurance evidence '+text);
  await insurance.locator('a[href="#fund-018099"]').click();
  await page.locator('#fund-file').getByText('中证方正富邦保险主题指数',{exact:true}).waitFor();
  await page.locator('#catalogue-search').fill('167301');
  if(!(await page.locator('#fund-file').innerText()).includes('75.85%'))throw Error('Insurance lookup failed');
  await page.locator('#fund-file a[href="#sector-THS_881156"]').click();
  await insurance.scrollIntoViewIfNeeded();
  await page.screenshot({path:path.join(output,'insurance.png')});
 }
 await page.getByRole('button',{name:account?'受限留现金情景':'当前资金安排',exact:true}).click();
 if(industry&&(await page.locator('#metric-cagr').innerText()).trim()==='6.66%')throw Error('CAGR failed to switch');
 if(!(await page.locator('#allocation-body').innerText()).includes('客户现金'))throw Error('Conditional cash allocation absent');
 await page.getByRole('button',{name:'距历史高点的跌幅',exact:true}).click();
 await page.locator('#fund-search').fill('110020');
 if(await page.locator('#fund-body tr').count()!==1)throw Error('Fund filter failed');
 await page.locator('#fund-body input').check();
 await page.locator('#fund-search').fill('000051');
 await page.locator('#fund-body input').check();
 if(await page.locator('#comparison th').count()!==3)throw Error('Two-fund comparison failed');
 await page.locator('#fund-search').fill('');
 await page.locator('#exposure-fund').selectOption('110020');
 await page.locator('#exposure details summary').click();
 const paths=await page.locator('#exposure-paths .path').count();
 await page.locator('#decision-110020 h3 a').click();
 const file=page.locator('#fund-file');
 await file.getByText('余海燕、庞亚平',{exact:true}).first().waitFor();
 if(!(await file.innerText()).includes('沪深300指数'))throw Error('Detailed fund profile missing');
 const download=page.waitForEvent('download');
 await file.getByRole('button',{name:'下载复算净值序列 CSV'}).click();
 const csv=fs.readFileSync(await (await download).path(),'utf8').trim().split(/\r?\n/);
 if(csv.length<128||!csv[1].startsWith('2023-01-03,'))throw Error('NAV download missing dates');
 if(industry){
  await page.locator('#catalogue-search').fill('512800');
  const link=file.locator('a[href="#etf-512800"]');
  await link.click();
  const selected=page.locator('#etf-512800[open]');
  await selected.waitFor();
  const note=await selected.innerText();
  if(!(timing?['市净率','管理','追高检查']:['93.25%','0.8970','0.8988','市净率','管理']).every(value=>note.includes(value)))throw Error('Incomplete offline ETF profile');
 }
 await page.locator('#catalogue-search').fill('000620');
 if(!await file.getByRole('link',{name:'费率与申赎'}).count()||!(await file.innerText()).includes('易方达现金增利'))throw Error('Catalogue-only lookup failed');
 if(await file.getByRole('link',{name:'费率与申赎'}).getAttribute('href')!=='https://fundf10.eastmoney.com/jjfl_000620.html')throw Error('Wrong share class in link');
 await page.locator('#catalogue-search').fill('999999xyz');
 if(!(await page.locator('#catalogue-count').innerText()).includes('没有匹配'))throw Error('Missing empty state');
 await page.locator('#catalogue-search').fill('沪深300');
 if(await page.locator('#catalogue-body a').count()>8)throw Error('Unbounded results');
 await page.locator('#catalogue-search').fill('');
 await page.locator('#rotation-mode').selectOption('relative');
 await page.locator('#rotation-mode').selectOption('score');
 const sectorScores=await page.locator('#sector-bars .numeric').allTextContents();
 if(sectorScores.some(s=>Number(s)>100||Number(s)<0))throw Error('Sector score displayed outside 0-100');
 await page.setViewportSize({width:390,height:844});
 if(execution){
  await page.locator('#order-110020 summary').click();
  await page.locator('#execution').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'execution-mobile.png')});
  await page.locator('#order-110020').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'order-mobile.png')});
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Execution mobile overflow');
 }
 if(account){
  await page.locator('#account').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'account-mobile.png')});
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Account mobile overflow');
  await page.locator('#plan-110020').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'topups-mobile.png')});
 }
 if(career){
  await page.locator('#career-query').fill('张坤');
  await page.locator('#career').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'manager-mobile.png')});
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Manager mobile overflow');
 }
 if(timing){
  await page.locator('#timing-THS_881156 summary').click();
  await page.locator('#timing-THS_881156').evaluate(n=>n.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'timing-mobile.png')});
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Timing overflow');
 }
 if(discovery){
  await page.locator('#catalogue-search').fill('167301');
  await page.locator('#fund-file a[href="#sector-THS_881156"]').click();
  await page.locator('#sector-THS_881156[open] [data-insurer="167301"]').waitFor();
  await page.locator('#sector-THS_881156 summary').evaluate(node=>node.scrollIntoView({behavior:'instant'}));
  await page.screenshot({path:path.join(output,'insurance-mobile.png')});
  if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth))throw Error('Insurance mobile overflow');
  await page.locator('#catalogue-search').fill('');
 }
 await page.getByRole('button',{name:'战略目标',exact:true}).click();
 await page.locator('h1').scrollIntoViewIfNeeded();
 await page.screenshot({path:path.join(output,'mobile.png')});
 const overflow=await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
 const result={report:path.basename(report),decisionNotes:decisions,linkedPathRows:paths,downloadedNAVRows:csv.length-1,
  timing,career,account,execution,quietInitialDirectory:true,deepLink:true,directoryOnlyCode:true,unknownCode:true,
  desktopViewport:[1440,1000],mobileViewport:[390,844],mobileOverflow:overflow,consoleErrors:errors,externalRequests:requests,
  allocationToggle:true,drawdownToggle:true,fundSearch:true,twoFundComparison:true,industryMetricToggle:true,
  sectorDiscovery:discovery,sectorETFProfiles:industry,sideBySideReturns:industry,reportSHA256:require('crypto').createHash('sha256').update(fs.readFileSync(report)).digest('hex')};
 fs.writeFileSync(path.join(output,'browser-check.json'),JSON.stringify(result,null,2)+'\n');
 await browser.close();console.log(JSON.stringify(result));
 if(errors.length||overflow||requests.length)process.exit(2);
})().catch(error=>{console.error(error);process.exit(2)});
