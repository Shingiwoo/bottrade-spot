/** P4-S03 independent 9-symbol GET-only recorded-source Chromium acceptance.
 * No production runtime, Binance exchange order, network write, or test fixture commit.
 */
'use strict';
const fs=require('fs'),path=require('path'),assert=require('assert'),crypto=require('crypto');
const {chromium}=require('playwright');
const repo=path.resolve(__dirname,'../..');
const qa=process.env.P4_QA_DIR;
if(!qa)throw Error('P4_QA_DIR required');
const fixture=path.join(qa,'browser_fixtures');
const manifest=JSON.parse(fs.readFileSync(path.join(fixture,'snapshot_manifest.json')));
const symbols=['MAGICUSDT','KAIAUSDT','BATUSDT','ZKUSDT','RLCUSDT','PIXELUSDT','C98USDT','ALTUSDT','LUMIAUSDT'];
const sha=s=>crypto.createHash('sha256').update(s).digest('hex');
const snapshots={};
for(const symbol of symbols){
 const spec=manifest.symbols[symbol];assert(spec && typeof spec.member==='boolean');
 snapshots[symbol]={};
 for(const kind of ['workspace','history']){
  const bytes=fs.readFileSync(path.join(fixture,kind+'_'+symbol+'.json'));
  assert.equal(sha(bytes),spec[kind+'_sha256']);
  snapshots[symbol][kind]=JSON.parse(bytes.toString('utf8'));
 }
 assert.equal(snapshots[symbol].workspace.bs.current_reconciliation_member,spec.member);
 assert.equal(snapshots[symbol].history.current_ready_authority,'NONE');
}
(async()=>{
const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
let noGet=0,failedGet=0;const errors=[],results=[];
try{
for(const width of [1440,1200,768,390]){
 const context=await browser.newContext({viewport:{width,height:940},locale:'id-ID'});
 await context.route('**/*',async route=>{
  const req=route.request(),u=new URL(req.url());
  if(req.method()!=='GET'){noGet++;return route.fulfill({status:405,contentType:'application/json',body:'{"detail":"GET_ONLY"}'});}
  if(u.hostname!=='p4qa.test')return route.fulfill({status:204,body:''});
  if(u.pathname==='/candidate')return route.fulfill({status:200,contentType:'text/html',body:fs.readFileSync(path.join(repo,'spot_v4_web/static/candidate.html'))});
  if(u.pathname.startsWith('/static/')){
    const loc=path.resolve(repo,'spot_v4_web/static',u.pathname.slice('/static/'.length));
    if(!loc.startsWith(path.join(repo,'spot_v4_web/static')+path.sep)||!fs.existsSync(loc)){failedGet++;return route.fulfill({status:404,body:''});}
    const typ={'.js':'text/javascript','.css':'text/css','.svg':'image/svg+xml','.png':'image/png','.woff2':'font/woff2'}[path.extname(loc)]||'application/octet-stream';
    return route.fulfill({status:200,contentType:typ,body:fs.readFileSync(loc)});
  }
  const m=u.pathname.match(/^\/api\/v2\/candidate-workspace\/([A-Z0-9]+USDT)(\/history)?$/);
  if(m&&snapshots[m[1]]){
    const sym=m[1],kind=m[2]?'history':'workspace';let body=snapshots[sym][kind];
    if(kind==='history'){
      const source=u.searchParams.get('source')||'ALL', offset=Number(u.searchParams.get('offset')||0),limit=Number(u.searchParams.get('limit')||40);
      if(!Number.isInteger(offset)||!Number.isInteger(limit)||offset<0||offset>18000||limit<1||limit>60){failedGet++;return route.fulfill({status:400,body:'{"detail":"INVALID_BOUNDED_PAGE"}'});}
      const events=source==='ALL'?body.events:body.events.filter(x=>x.source===source);
      const coverage=source==='ALL'?body.coverage:body.coverage.filter(x=>x.source===source);
      const n=coverage.reduce((total,x)=>total+x.events_for_symbol_in_inspected_bytes,0);
      body={...body,selected_source:source,coverage,events:events.slice(offset,offset+limit),returned:Math.max(0,Math.min(limit,events.length-offset)),total_retained_in_projection:events.length,offset,limit,has_more:offset+limit<events.length,history_status:!n?'EVIDENCE_UNAVAILABLE':coverage.some(x=>x.scan_truncated_or_limited)?'PARTIAL':'AVAILABLE_WITHIN_RETAINED_JOURNALS'};
    }
    return route.fulfill({status:200,contentType:'application/json',body:JSON.stringify(body)});
  }
  if(u.pathname.startsWith('/api/'))return route.fulfill({status:503,contentType:'application/json',body:'{"detail":"QA_ONLY_READ_MODEL_UNAVAILABLE"}'});
  failedGet++;return route.fulfill({status:404,body:''});
 });
 const page=await context.newPage();page.on('pageerror',e=>errors.push(width+': '+e.message));
 await page.goto('http://p4qa.test/candidate');
 for(const sym of symbols){
  await page.locator('#candidateSearchInput').fill(sym);
  await page.locator('#candidateSearchInput').press('Enter');
  await page.waitForFunction(s=>document.querySelector('#candidateHistorySummary')?.textContent?.includes(s)
    && document.querySelector('#candidateHistoryRows')?.textContent?.includes('HISTORICAL PRICE UNAVAILABLE'),sym,{timeout:18000});
  const label=await page.locator('#candidateHistorySummary').textContent();
  const current=manifest.symbols[sym].member;
  assert(label.includes(current?'CURRENT RECONCILIATION (SNAPSHOT)':'HISTORICAL / NOT CURRENT BS'),`${width} ${sym}: ${label}`);
  const rows=await page.locator('.candidate-discovery-row').count();assert.equal(rows,40,`${width} ${sym} rows=${rows}`);
  const history=await page.locator('#candidateHistoryRows').innerText();
  assert(history.includes('HISTORICAL PRICE UNAVAILABLE')&&!history.includes('ENTRY NOW'),sym);
  assert((await page.locator('#candidateHistoryCoverage').textContent()).includes('retained'));
  if(sym==='LUMIAUSDT'||sym==='RLCUSDT'){
    await page.locator('#candidateHistoryMoreBtn').click();
    await page.waitForFunction(()=>document.querySelectorAll('.candidate-discovery-row').length===80,null,{timeout:15000});
    await page.locator('#candidateHistorySource').selectOption('SONAR_DECISION');
    await page.waitForFunction(()=>document.querySelectorAll('.candidate-discovery-row').length===40
      &&document.querySelector('#candidateHistoryRows')?.textContent?.includes('SONAR_DECISION'),null,{timeout:15000});
    assert((await page.locator('#candidateHistoryRows').innerText()).includes('UNLINKED'));
    if(width===1440){
      await page.locator('#reviewCandidateManualBtn').click();
      await page.waitForFunction(()=>!document.querySelector('#candidateDetailModal')?.hidden,null,{timeout:18000});
      await page.keyboard.press('Escape');
    }
  }
  results.push({width,symbol:sym,current,events_projected:manifest.symbols[sym].history_total,first_page_rows:rows});
 }
 const horizontal=await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth+3);
 assert(!horizontal,'document overflow at '+width);
 const shot=path.join(qa,'p4_s03_lumia_'+width+'.png');await page.screenshot({path:shot,fullPage:true});
 await context.close();
}
assert.equal(results.length,36);assert.equal(noGet,0);assert.equal(failedGet,0);assert.deepStrictEqual(errors,[]);
const out={model:'P4_S03_NINE_SYMBOL_GET_ONLY_CHROMIUM',results,non_get_attempts:noGet,broken_gets:failedGet,page_errors:errors,viewports:4,symbols:9};
fs.writeFileSync(path.join(qa,'p4_s03_chromium_receipt.json'),JSON.stringify(out,null,2)+'\n');
console.log(JSON.stringify({status:'PASS',checked:results.length,viewports:4,symbols:9,lumia:results.filter(x=>x.symbol==='LUMIAUSDT'),non_get_attempts:noGet,broken_gets:failedGet,page_errors:errors.length}));
}catch(e){console.error(e.stack||String(e));process.exitCode=1}finally{await browser.close()}
})();
