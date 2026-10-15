'use strict';
// GET-only exact Web preview with deliberately hanging history reads and
// repeated Primary-4 refresh, exercising wall-time fallback across DOM swaps.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http');
const {chromium}=require('playwright');
const root=path.resolve(__dirname,'../../spot_v4_web/static');
const urls={'/':'index.html','/candidate':'candidate.html'};
const fetchProd=path=>new Promise((resolve,reject)=>{
 const req=http.get({hostname:'127.0.0.1',port:8877,path,timeout:16000},res=>{
   const parts=[];res.on('data',b=>parts.push(b));res.on('end',()=>resolve({status:res.statusCode,body:Buffer.concat(parts),ctype:res.headers['content-type']||'application/json'}));
 });req.on('timeout',()=>req.destroy(Error('PROD_GET_TIMEOUT')));req.on('error',reject);
});
(async()=>{
const live=await fetchProd('/api/v3/live-root');if(live.status!==200)throw Error('API_NOT_200');
const original=JSON.parse(live.body.toString());const expect=(original.candidate_reconciliation?.rows||[])
 .filter(row=>row?.native_watch_status==='EXACT_CURRENT_OWNER_WATCH_ONLY'&&row?.native_pattern_lane_watch&&typeof row.symbol==='string')
 .map(row=>row.symbol).sort();
const browser=await chromium.launch({headless:true,executablePath:'/opt/sentinelx-cloud-core/.cache/ms-playwright/chromium-1243/chrome-linux64/chrome',args:['--no-sandbox','--disable-dev-shm-usage']});
const reports=[];
try{
 await Promise.all([1440,390].map(async width=>{
  const context=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});
  await context.addInitScript(()=>{const native=window.fetch.bind(window);window.fetch=(input,options)=>{
    if(String(input).includes('/history?'))return new Promise(()=>{});return native(input,options);
  }});
  await context.route('**/*',async route=>{
   const req=route.request();if(req.method()!=='GET')return route.fulfill({status:405,body:'GET_ONLY'});
   const url=new URL(req.url());if(url.hostname!=='spotqa.test')return route.abort();
   const p=url.pathname;
   if(p.startsWith('/api/')){
    try {const data=(p==='/api/v3/live-root'?live:await fetchProd(p+url.search));return route.fulfill({status:data.status,body:data.body,contentType:data.ctype});}
    catch(e){return route.fulfill({status:502,contentType:'application/json',body:'{}'});}
   }
   const rel=urls[p]||(p.startsWith('/static/')?p.slice(8):null);const target=rel?path.resolve(root,rel):null;
   if(!target||!target.startsWith(root+path.sep))return route.fulfill({status:404,body:'NOT_FOUND'});
   try {const body=fs.readFileSync(target);const ct=target.endsWith('.js')?'application/javascript':target.endsWith('.css')?'text/css':target.endsWith('.html')?'text/html':'application/octet-stream';return route.fulfill({status:200,body,contentType:ct});}
   catch(_){return route.fulfill({status:404,body:'NOT_FOUND'});}
  });
  const page=await context.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://spotqa.test/',{waitUntil:'domcontentloaded',timeout:22000});
  await page.waitForFunction(()=>document.querySelectorAll('.primary-candidate-card:not(.empty)').length>=1,{timeout:16000});
  const payload=await page.evaluate(()=>fetch('/api/v3/live-root').then(r=>r.json()));
  await page.evaluate(payload=>{window.__repeatSonarPaint=setInterval(()=>renderPrimary4(payload),450);},payload);
  await page.waitForTimeout(19200);
  const result=await page.evaluate(()=>({
    badges:[...document.querySelectorAll('.primary-candidate-card:not(.empty) .primary-sonar-step')].map(e=>({symbol:e.dataset.sonarStepSymbol,label:e.textContent,step:e.dataset.step})),
    nativeLabel:document.querySelector('#reconciliationNativeWatchStatus')?.textContent,
    secondary:[...document.querySelectorAll('.reconciliation-mini-row')].every(e=>['WHY','BLOCKER','NEXT'].every(k=>e.textContent.includes(k))),
    overflow:document.documentElement.scrollWidth>innerWidth}));
  await page.evaluate(()=>clearInterval(window.__repeatSonarPaint));
  if(result.badges.length===0||result.badges.some(b=>b.label.includes('Memeriksa')||b.step!=='unknown'))throw Error('SONAR_PENDING_TIMEOUT_FAILED '+JSON.stringify(result.badges));
  if(!result.nativeLabel?.includes('Native Pattern/Lane WATCH current'))throw Error('NATIVE_CURRENT_UI_MISSING');
  if(!result.nativeLabel.includes('NOT READY'))throw Error('NATIVE_AUTHORITY_UNSAFE');
  if(expect.length && !expect.every(symbol=>result.nativeLabel.includes(symbol)))throw Error('NATIVE_EXACT_CURRENT_SYMBOL_MISSING '+expect);
  if(!result.secondary||result.overflow||errors.length)throw Error('OTHER_UI_REGRESSION '+JSON.stringify({result,errors}));
  // Synthetic browser-only fixture: prove an exact-current non-Primary WATCH
  // appears in the availability line without changing protected Primary-4.
  const fixture=await page.evaluate(payload=>{
    const cloned=JSON.parse(JSON.stringify(payload));
    const row=(cloned.candidate_reconciliation?.rows||[]).find(r=>r&&!r.included_in_primary_4);
    if(!row)return {skipped:true};
    const primaryBefore=[...document.querySelectorAll('.primary-candidate-card:not(.empty) .primary-symbol')].map(e=>e.textContent);
    row.native_watch_status='EXACT_CURRENT_OWNER_WATCH_ONLY';
    row.native_pattern_lane_watch={lane_watch_statuses:{FAST:'PASS_OBSERVATIONAL'},patterns_by_timeframe:{'15m':{CONFIRMED:0}}};
    renderPrimary4(cloned);
    const native=document.querySelector('#reconciliationNativeWatchStatus')?.textContent||'';
    const primaryAfter=[...document.querySelectorAll('.primary-candidate-card:not(.empty) .primary-symbol')].map(e=>e.textContent);
    renderPrimary4(payload);
    return {symbol:row.symbol,visible:native.includes(row.symbol)&&native.includes('NOT READY'),primarySame:JSON.stringify(primaryBefore)===JSON.stringify(primaryAfter)};
  },payload);
  if(!fixture.skipped&&(!fixture.visible||!fixture.primarySame))throw Error('NATIVE_FIXTURE_PROJECTION_FAILED '+JSON.stringify(fixture));
  reports.push({width,primary_count:result.badges.length,sonar_unknown_count:result.badges.length,native_source_symbols:expect,native_ui:result.nativeLabel,synthetic_native_watch_projection:fixture,secondary_why_blocker_next:true,no_overflow:true,js_errors:errors});
  await context.close();
 }));
 console.log(JSON.stringify({status:'PASS_R2_SONAR_DEADLINE_AND_NATIVE_WATCH_GET_ONLY_BROWSER',reports},null,2));
}finally{await browser.close();}
})().catch(e=>{console.error(e.stack);process.exitCode=1});
