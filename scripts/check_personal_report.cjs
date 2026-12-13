// Exercise the integrated account UI and the standalone study saved from it.
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const {pathToFileURL} = require("node:url");
const {chromium} = require(path.resolve(process.argv[2]));
const dir = path.resolve(process.argv[3]);
const out = path.resolve(process.argv[4]);
const plan = JSON.parse(fs.readFileSync(path.join(dir,"plan.json")));
const url = pathToFileURL(path.join(dir,"report.html")).href;

(async()=>{
 const browser = await chromium.launch({executablePath:process.env.EDGE_PATH || "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",headless:true});
 try{
  const page=await browser.newPage({acceptDownloads:true});
  const issues=[];
  page.on("pageerror",e=>issues.push(e.message));
  page.on("console",m=>{if(m.type()==="error")issues.push(m.text())});
  page.on("request",r=>{if(/^https?:/.test(r.url()))issues.push(r.url())});
  fs.mkdirSync(out,{recursive:true});
  for(const width of [1440,390]){
   await page.setViewportSize({width,height:width===390?844:980});
   await page.goto(url);
   await page.addStyleTag({content:"html{scroll-behavior:auto!important}"});
   const overflow=()=>page.evaluate(()=>document.documentElement.scrollWidth>innerWidth);
   assert.equal(await overflow(),false);
   assert.deepEqual(issues,[]);
   await page.screenshot({path:path.join(out,"overview-"+width+".png")});
   const title=await page.innerText("#overview");
   assert.ok(title.includes(plan.plan_id)&&title.includes(plan.strategy_id));
   assert.ok(title.includes("13,000.00")&&title.includes("67,000.00"));
   const broken=await page.evaluate(()=>[...document.querySelectorAll(".sidebar a,#overview a,#actions a,#market-map a")].filter(a=>!document.getElementById(a.hash.slice(1))).map(a=>a.hash));
   assert.deepEqual(broken,[]);
   await page.selectOption("#action-filter","first");
   assert.equal(await page.locator("#actions li:visible").count(),2);
   await page.selectOption("#action-filter","review");
   assert.equal(await page.locator("#empty-list").isVisible(),true);
   await page.selectOption("#action-filter","all");
   await page.click('#actions a[href="#order-110020"]');
   await page.locator("#order-110020[open] .rulebook").waitFor();
   await page.click('#actions a[href="#peer-006409"]');
   await page.locator("#peer-006409[open]").waitFor();
   await page.fill("#screen-filter","科技");
   assert.equal(await page.locator("#screen-list tr:visible").count(),6);
   await page.fill("#screen-filter","半导体");
   assert.match(await page.innerText("#screen-list"),/未跑赢/);
   await page.fill("#screen-filter","");
   assert.equal(await page.locator("#screen-list tr:visible").count(),90);
   assert.equal(await overflow(),false);
   await page.click("#lab-fall");
   assert.equal(await page.getAttribute("#lab-fall","aria-pressed"),"true");
   assert.equal(await page.locator("#lab-chart polyline").count(),3);
   assert.equal(await page.locator("#strategy-lab tbody tr").count(),10);
   assert.equal(await page.locator("#strategy-lab td:nth-child(3)").first().evaluate(
    el=>getComputedStyle(el).whiteSpace),"nowrap");
   await page.locator("#strategy-lab").evaluate(el=>el.scrollIntoView());
   await page.screenshot({path:path.join(out,"lab-"+width+".png")});
   if(width===1440){
    const download=page.waitForEvent("download");
    await page.click("#strategy-lab [download]");
    await (await download).saveAs(path.join(out,"saved.html"));
    await page.goto(pathToFileURL(path.join(out,"saved.html")).href);
    assert.equal(await page.locator("#all tbody tr").count(),14);
    await page.click("[data-chart=dd]");
    assert.equal(await page.locator("#chart polyline").count(),3);
    assert.equal(await page.locator("#log tbody tr").count(),43);
    assert.equal(await page.locator("a[download]").count(),0);
   }
   assert.deepEqual(issues,[]);
   console.log(width,"OK");
  }
  fs.writeFileSync(path.join(out,"personal-check.json"),JSON.stringify({
   plan:plan.plan_id,strategy:plan.strategy_id,viewports:[1440,390],first:2,searchableIndustries:90,
   actionsAndPeers:true,studyDownload:true,studyStrategies:14,issues},null,2)+"\n");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
