'use strict';
const fs=require('node:fs');const path=require('node:path');const http=require('node:http');const crypto=require('node:crypto');
const {chromium}=require('playwright');
// Test-only browser runner. Requires local Playwright/Chromium (NODE_PATH may
// point to an already installed QA package); never sends non-GET requests.
const repo=path.resolve(__dirname,'../..');
const Q=process.env.QA_OUTPUT_DIR || path.join(require('node:os').tmpdir(),'spot-v4-p8-browser-qa');
fs.mkdirSync(Q,{recursive:true});
const root=path.join(repo,'spot_v4_web','static');const base='http://spotqa.test';
const expectSHA=require('node:child_process').execFileSync('git',['rev-parse','HEAD'],{cwd:repo,encoding:'utf8'}).trim();
if(process.env.EXPECTED_GIT_SHA && expectSHA!==process.env.EXPECTED_GIT_SHA)
  throw new Error(`GIT_SHA_MISMATCH expected ${process.env.EXPECTED_GIT_SHA} actual ${expectSHA}`);
const sha256=x=>crypto.createHash('sha256').update(x).digest('hex');
function getProd(resource){return new Promise((resolve,reject)=>{const req=http.get({host:'127.0.0.1',port:8877,path:resource,timeout:12000,headers:{Accept:'application/json'}},res=>{let chunks=[];res.on('data',x=>chunks.push(x));res.on('end',()=>resolve({status:res.statusCode,body:Buffer.concat(chunks),ctype:res.headers['content-type']||'application/json'}))});req.on('timeout',()=>req.destroy(new Error('GET_TIMEOUT')));req.on('error',reject)})}
const contentType=p=>p.endsWith('.js')?'application/javascript':p.endsWith('.css')?'text/css':p.endsWith('.html')?'text/html':p.endsWith('.svg')?'image/svg+xml':'text/plain';
const records={source_sha:expectSHA,qa_only:true,production_requests_read_only:true,non_get_blocked:0,api_gets:{},page_errors:[],broken_gets:[],checks:[],screenshots:{},snapshots:{},viewport_results:[]};
const check=(name,ok,details={})=>{records.checks.push({name,ok:Boolean(ok),...details});if(!ok) console.log('ASSERT_FAIL',name,JSON.stringify(details).slice(0,400));};
(async()=>{
 const live=await getProd('/api/v3/live-root');if(live.status!==200)throw Error('LIVE_ROOT_HTTP_'+live.status);fs.writeFileSync(path.join(Q,'live_root_browser_input.json'),live.body);
 const parsed=JSON.parse(live.body.toString());records.snapshots.live_root_bytes=live.body.length;records.snapshots.live_root_sha256=sha256(live.body);records.snapshots.market_movers_model=parsed.market_movers?.model;records.snapshots.canonical_ready_count=parsed.canonical_ready_count;records.snapshots.ready_pending_positions=parsed.ready_pending_positions?.length;
 const browser=await chromium.launch({headless:true,executablePath:chromium.executablePath(),args:['--no-sandbox','--disable-dev-shm-usage']});
 try {
  for(const width of [1440,1200,768,390]){
   const context=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});
   await context.addInitScript(()=>{window.__copyLog=[];Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{window.__copyLog.push(t)}}})});
   await context.route('**/*',async route=>{
    const req=route.request();const url=new URL(req.url());const method=req.method();
    if(method!=='GET'){records.non_get_blocked++;await route.fulfill({status:405,contentType:'text/plain',body:'QA_GET_ONLY'});return;}
    if(url.host!=='spotqa.test'){await route.abort();return;}
    const key=url.pathname;
    if(key.startsWith('/api/')){
      const group=key.replace(/\/[^/]*USDT$/, '/[symbol]');records.api_gets[group]=(records.api_gets[group]||0)+1;
      try{const out=key==='/api/v3/live-root'?live:await getProd(key+url.search);if(out.status>=400)records.broken_gets.push({path:key,status:out.status});await route.fulfill({status:out.status,body:out.body,contentType:out.ctype});}
      catch(e){records.broken_gets.push({path:key,error:String(e)});await route.fulfill({status:502,contentType:'application/json',body:'{}'})}return;
    }
    const maps={'/':'index.html','/candidate':'candidate.html','/sonar-v2':'sonar-v2.html','/observation':'observation.html','/performance':'performance.html','/sonar':'sonar.html','/capital-rotation':'capital-rotation.html','/research':'research.html'};
    const rel=maps[key]||(key.startsWith('/static/')?key.slice('/static/'.length):null);
    const target=rel?path.resolve(root,rel):null;
    if(!target||!target.startsWith(root+path.sep)){await route.fulfill({status:404,body:'QA_STATIC_NOT_FOUND'});return;}
    try{await route.fulfill({status:200,body:fs.readFileSync(target),contentType:contentType(target)})}catch(e){records.broken_gets.push({path:key,error:String(e)});await route.fulfill({status:404,body:'NOT_FOUND'})}
   });
   const page=await context.newPage();page.on('pageerror',e=>records.page_errors.push({width,error:e.message}));page.on('dialog',async d=>d.dismiss());
   const response=await page.goto(base+'/',{waitUntil:'domcontentloaded',timeout:18000});check(width+'_root_http',response?.status()===200,{status:response?.status()});
   try{await page.waitForFunction(()=>document.querySelector('#moverStatus')?.textContent?.includes('selected 1H'),{timeout:14000})}catch(e){records.broken_gets.push({width,issue:'mover_load_timeout',text:await page.locator('#moverStatus').textContent()})}
   const first=await page.evaluate(()=>{const rect=s=>{const r=document.querySelector(s)?.getBoundingClientRect();return r?{x:Math.round(r.x),y:Math.round(r.y),width:Math.round(r.width)}:null};return {layout:document.querySelector('.ops-trio')?.children.length,movers:document.querySelectorAll('.ops-trio .mover-panel').length,alerts:rect('.ops-trio .custom-signal-panel'),focused:rect('.ops-trio .focused-position-panel'),moversRect:rect('.ops-trio .mover-panel'),primary:rect('#primary4Grid'),board:rect('.decision-board-panel'),bodyWidth:document.documentElement.scrollWidth,windowWidth:window.innerWidth,duplicateIds:[...document.querySelectorAll('[id]')].map(e=>e.id).filter((x,i,a)=>a.indexOf(x)!==i),menuLinks:document.querySelectorAll('#navMenu .nav-menu-links a').length}});
   check(width+'_trio_single_movers',first.movers===1,{count:first.movers});check(width+'_menu_seven',first.menuLinks===7,{count:first.menuLinks});check(width+'_no_duplicate_ids',first.duplicateIds.length===0,{ids:first.duplicateIds});check(width+'_no_page_overflow',first.bodyWidth<=width+1,{scrollWidth:first.bodyWidth});
   if(width>=1200)check(width+'_top_trio_aligned',Math.abs(first.alerts?.y-first.focused?.y)<=2&&Math.abs(first.focused?.y-first.moversRect?.y)<=2,{alerts:first.alerts,focused:first.focused,movers:first.moversRect});
   if(width<=768)check(width+'_trio_stacks',first.alerts?.y<first.focused?.y&&first.focused?.y<first.moversRect?.y,{alerts:first.alerts,focused:first.focused,movers:first.moversRect});
   const wrec={width,layout:first,windows:{},menu:{},focused:{},lane:{}};
   for(const w of ['1h','4h','24h']){
    await page.locator(`[data-mover-window="${w}"]`).click();const v=await page.evaluate(()=>({g:[...document.querySelectorAll('#gainerRows tr')].filter(r=>r.querySelectorAll('td').length>1).map(r=>r.querySelector('td:nth-child(2)')?.textContent.trim()),l:[...document.querySelectorAll('#loserRows tr')].filter(r=>r.querySelectorAll('td').length>1).map(r=>r.querySelector('td:nth-child(2)')?.textContent.trim()),active:[...document.querySelectorAll('[data-mover-window].active')].map(r=>r.dataset.moverWindow),status:document.querySelector('#moverStatus')?.textContent}));wrec.windows[w]={gainers:v.g.length,losers:v.l.length,active:v.active,status:v.status};check(width+'_'+w+'_top10_each',v.g.length===10&&v.l.length===10,{gainers:v.g.length,losers:v.l.length,status:v.status});check(width+'_'+w+'_active',v.active.length===1&&v.active[0]===w,{active:v.active});
    // Copy-All must exactly match each visible horizon's ten symbols, never
    // concatenate a different window or carry trading instructions.
    for(const [side,selector,tbody] of [['g','gainerCopyAll','gainerRows'],['l','loserCopyAll','loserRows']]){
      const expected=await page.evaluate(id=>[...document.querySelectorAll('#'+id+' tr td.coin')].map(td=>td.firstChild?.nodeValue?.trim()).filter(Boolean),tbody);
      const n=await page.evaluate(()=>window.__copyLog.length);await page.locator('#'+selector).click();
      await page.waitForFunction(count=>window.__copyLog.length>count,n,{timeout:3000});
      const copied=await page.evaluate(()=>window.__copyLog.at(-1));
      const lines=copied.split('\n');
      check(width+'_'+w+'_'+side+'_copy_visible_order',lines.length===10&&lines.join('\n')===expected.join('\n'),{count:lines.length,match:lines.join('\n')===expected.join('\n')});
    }
   }
   await page.locator('#navMenuTrigger').click();wrec.menu.open=await page.locator('#navMenu').evaluate(el=>el.open);await page.keyboard.press('Escape');wrec.menu.closed=!(await page.locator('#navMenu').evaluate(el=>el.open));check(width+'_menu_keyboard',wrec.menu.open&&wrec.menu.closed,wrec.menu);
   for(const lane of ['FAST','MEDIUM','SWING']){await page.locator(`[data-decision-lane="${lane}"]`).click();const isActive=await page.locator(`[data-decision-lane="${lane}"]`).evaluate(el=>el.classList.contains('active'));wrec.lane[lane]=isActive;check(width+'_lane_'+lane,isActive)}
   if(await page.locator('#focusedPositionAddBtn').isVisible()){await page.locator('#focusedPositionAddBtn').click();wrec.focused.dialog_open=await page.locator('#focusedPositionAddDialog').evaluate(el=>el.open);await page.keyboard.press('Escape');wrec.focused.dialog_closed=!(await page.locator('#focusedPositionAddDialog').evaluate(el=>el.open));check(width+'_focused_add_cancel',wrec.focused.dialog_open&&wrec.focused.dialog_closed,wrec.focused)}
   const scroll=await page.locator('.ops-trio .focused-position-table-wrap').evaluate(el=>({overflowX:getComputedStyle(el).overflowX,visibleWidth:el.clientWidth,tableWidth:el.querySelector('table')?.scrollWidth}));
   wrec.focused.scroll=scroll;check(width+'_focused_local_scroll_policy',['auto','scroll'].includes(scroll.overflowX)&&scroll.tableWidth>=620,scroll);
   await page.screenshot({path:path.join(Q,`s26-ui-${width}.png`),fullPage:false,animations:'disabled'});const bytes=fs.readFileSync(path.join(Q,`s26-ui-${width}.png`));records.screenshots[width]={sha256:sha256(bytes),bytes:bytes.length};
   // Discovery-only Market Mover should navigate to Workspace by symbol,
   // and MUST NOT forward READY generation/signal/plan_hash or strict-plan flag.
   await page.locator('#gainerRows tr').first().click();
   await page.waitForURL(/\/candidate\?/, {timeout:9000});
   const u=new URL(page.url());wrec.workspace={symbol:u.searchParams.get('symbol'),source:u.searchParams.get('source'),query:[...u.searchParams.keys()]};
   check(width+'_mover_workspace_observational',wrec.workspace.source==='MARKET_GAINER'&&/^[A-Z0-9]+USDT$/.test(wrec.workspace.symbol)&&['opportunity_id','generation_id','signal_id','plan_hash','require_exact_identity'].every(k=>!u.searchParams.has(k)),wrec.workspace);
   records.viewport_results.push(wrec);await context.close();
  }
 }finally{await browser.close()}
 records.total=records.checks.length;records.passed=records.checks.filter(x=>x.ok).length;records.failed=records.total-records.passed;records.page_error_count=records.page_errors.length;
 fs.writeFileSync(path.join(Q,'s26-browser-qa.json'),JSON.stringify(records,null,2)+'\n');
 console.log('BROWSER_QA_SUMMARY',JSON.stringify({source:expectSHA,passed:records.passed,failed:records.failed,page_errors:records.page_error_count,blocked_nonget:records.non_get_blocked,broken_gets:records.broken_gets.slice(0,8),snapshots:records.snapshots,images:records.screenshots}));
 if(records.failed||records.page_error_count||records.non_get_blocked||records.broken_gets.length)process.exitCode=2;
})().catch(e=>{console.error('BROWSER_QA_FATAL',e.stack||String(e));process.exitCode=3});
