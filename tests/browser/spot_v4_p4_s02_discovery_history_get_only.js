/** P4-S02 read-only test. No production runtime, no exchange/network orders. */
'use strict';
const fs=require('fs');const path=require('path');const assert=require('assert');
const {chromium}=require('playwright');
const repo=path.resolve(__dirname,'../..');
const qa=process.env.P4_QA_DIR;
const fixture=path.join(qa,'browser_fixtures');
if(!qa||!fs.existsSync(fixture))throw Error('P4_QA_DIR fixture required');
(async()=>{
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
const results=[];
let noGet=0, errors=[];
try{
for(const width of [1440,1200,768,390]){
 const context=await browser.newContext({viewport:{width,height:950},locale:'id-ID'});
 await context.route('**/*',async route=>{
  const req=route.request(),u=new URL(req.url());
  if(req.method()!=='GET'){noGet++;return route.fulfill({status:405,contentType:'application/json',body:'{"detail":"GET_ONLY"}'});}
  if(u.hostname!=='p4qa.test')return route.fulfill({status:204,body:''});
  if(u.pathname==='/candidate')return route.fulfill({status:200,contentType:'text/html',body:fs.readFileSync(path.join(repo,'spot_v4_web/static/candidate.html'))});
  if(u.pathname.startsWith('/static/')){
   const rel=u.pathname.slice('/static/'.length);const f=path.resolve(repo,'spot_v4_web/static',rel);
   if(!f.startsWith(path.join(repo,'spot_v4_web/static')+path.sep)||!fs.existsSync(f))return route.fulfill({status:404,body:''});
   const ext=path.extname(f),typ={'.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.png':'image/png','.woff2':'font/woff2'}[ext]||'application/octet-stream';
   return route.fulfill({status:200,contentType:typ,body:fs.readFileSync(f)});
  }
  const m=u.pathname.match(/^\/api\/v2\/candidate-workspace\/(RLCUSDT|MAGICUSDT)(\/history)?$/);
  if(m){const sym=m[1],kind=m[2]?'history':'workspace';let obj=JSON.parse(fs.readFileSync(path.join(fixture,kind+'_'+sym+'.json')));
   if(kind==='history' && u.searchParams.get('source') && u.searchParams.get('source')!=='ALL'){
     obj={...obj,selected_source:u.searchParams.get('source'),events:obj.events.filter(x=>x.source===u.searchParams.get('source'))};obj.total_retained_in_projection=obj.events.length;obj.has_more=false;
   }
   return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(obj)});
  }
  if(u.pathname.startsWith('/api/'))return route.fulfill({status:503,contentType:'application/json',body:'{"detail":"QA_NO_RUNTIME_WRITE"}'});
  return route.fulfill({status:404,body:''});
 });
 const page=await context.newPage();page.on('pageerror',e=>errors.push(width+': '+e.message));
 await page.goto('http://p4qa.test/candidate');
 await page.locator('#candidateSearchInput').fill('RLC');
 await page.locator('#candidateSearchInput').press('Enter');
 await page.waitForFunction(()=>document.querySelector('#candidateHistoryRows')?.textContent?.includes('FAST_STRENGTH'),null,{timeout:20000});
 const summary=await page.locator('#candidateHistorySummary').textContent();
 assert(summary.includes('RLCUSDT') && summary.includes('HISTORICAL / NOT CURRENT BS'),summary);
 const rows=await page.locator('.candidate-discovery-row').count();assert(rows>=5,width+': '+rows);
 const text=await page.locator('#candidateHistoryRows').innerText();assert(text.includes('HISTORICAL PRICE UNAVAILABLE') && text.includes('UNLINKED'),text.slice(0,300));
 assert(!text.includes('ENTRY NOW'));
 await page.locator('#reviewCandidateManualBtn').click();
 await page.waitForFunction(()=>!document.querySelector('#candidateDetailModal')?.hidden,null,{timeout:20000});
 assert.equal(await page.locator('#candidateDetailModal').getAttribute('aria-modal'),'true');
 await page.keyboard.press('Escape');
 await page.locator('#candidateSearchInput').fill('MAGICUSDT');
 await page.locator('#candidateSearchInput').press('Enter');
 await page.waitForFunction(()=>document.querySelector('#candidateHistorySummary')?.textContent?.includes('MAGICUSDT')&&document.querySelector('#candidateHistoryRows')?.textContent?.includes('FAST_STRENGTH'),null,{timeout:20000});
 assert((await page.locator('#candidateHistorySummary').textContent()).includes('CURRENT BS CANDIDATE'));
 const horizontal=await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth+3);
 assert(!horizontal,'horizontal page overflow at '+width);
 const shot=path.join(qa,'p4_s02_browser_'+width+'.png');await page.screenshot({path:shot,fullPage:true});
 results.push({width,rlc_rows:rows,magic:true,horizontal:false,screenshot:path.basename(shot)});
 await context.close();
}
assert.strictEqual(noGet,0,'no non-GET allowed');assert.deepStrictEqual(errors,[]);
console.log(JSON.stringify({model:'P4_S02_GET_ONLY_CHROMIUM',results,non_get_attempts:noGet,js_errors:errors},null,2));
}catch(e){console.error(e.stack||String(e));process.exitCode=1}finally{await browser.close()}
})();
