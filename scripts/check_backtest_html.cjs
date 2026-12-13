// Offline smoke test. Pass the local playwright-core path and report path.
const path = require("path");
const assert = require("node:assert/strict");
const {pathToFileURL} = require("url");
const {chromium} = require(path.resolve(process.argv[2]));
(async () => {
 const browser = await chromium.launch({executablePath:process.env.EDGE_PATH || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',headless:true});
 try {
  const page = await browser.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => {if (/^https?:/.test(r.url())) errors.push(r.url())});
  for(const width of [1400,390]){
   await page.setViewportSize({width,height:950});
   await page.goto(pathToFileURL(path.resolve(process.argv[3])).href);
   assert.deepEqual(errors,[]);
   assert.equal(await page.locator('#chart polyline').count(),3);
   assert.equal(await page.locator('#technology tbody tr').count(),6);
   assert.equal(await page.locator('#all tbody tr').count(),14);
   assert.equal(await page.locator('#log tbody tr').count(),43);
   assert.equal(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth),true);
   await page.screenshot({path:'tmp/backtest-'+width+'.png'});
   await page.click('[data-chart=dd]');
   await page.selectOption('#extra','noheat');
   assert.equal(await page.locator('#chart polyline').count(),4);
   await page.locator('#cursor').press('Home');
   assert.match(await page.innerText('#readout'),/2023-01-03.*%/s);
   await page.selectOption('#strategy','hold');
   assert.equal(await page.locator('#log tbody tr').count(),6);
   await page.click('#period summary');
   await page.selectOption('#term','two_year');
   assert.equal(await page.locator('#startTable tbody tr').count(),24);
   assert.deepEqual(errors,[]);
   console.log(width,'OK');
  }
 } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
