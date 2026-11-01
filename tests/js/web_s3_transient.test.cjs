"use strict";
const fs = require("node:fs");
const vm = require("node:vm");
const assert = require("node:assert/strict");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const js = fs.readFileSync(path.join(root, "spot_v4_web/static/app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "spot_v4_web/static/index.html"), "utf8");
function slice(start, end) {
  const a = js.indexOf(start), b = js.indexOf(end, a + 1);
  assert.ok(a !== -1 && b > a, "missing snippet boundary: " + start);
  return js.slice(a, b);
}
function response(status, data = {}) {
  return {status, ok:status >= 200 && status < 300,
    json:async()=>data, text:async()=>JSON.stringify(data)};
}
const good = () => ({
  ui:{status:"FRESH",decision_authority:"NONE",execution_effect:"NONE",
    source_evaluated_at:"2026-11-01T00:00:00Z"},
  rotation_candidates:[],market_movers:{}
});
const updating = () => ({
  ui:{status:"UPDATING",decision_authority:"NONE",execution_effect:"NONE",
    source_evaluated_at:"2026-11-01T00:00:00Z",
    presentation_snapshot_mode:"LAST_COMPLETED_CANONICAL",
    last_completed_snapshot_age_seconds:100}
});
function rootVm(fakeFetch) {
  const elements = new Map();
  function element(id) {
    if (!elements.has(id)) elements.set(id, {textContent:"",disabled:false});
    return elements.get(id);
  }
  const state={payload:null,liveMarketMoverPayload:null,selected:null};
  const ctx=vm.createContext({
    fetch:fakeFetch,AbortController,setTimeout,clearTimeout,
    state,console:{warn(){},error(){}},
    $:element,
    loadLiveSonarWatch(){},loadLiveRecentStrong(){},loadCustomSignalFeed(){},
    invalidateSelection(){},renderMeta(){},renderLiveFunnel(){},
    renderMarketMovers(){},renderHorizonDecisionModel(){},
    renderRotationReview(){},renderRows(){},renderDecisionBoard(){},
    renderActiveRows(){},renderObservationRows(){},
    refreshMacroPresentation:async()=>{},reconcileSelectedCurrentRow(){},
    showToast(){},renderRecentStrongSonar(){},
  });
  vm.runInContext(slice("const LIVE_ROOT_MAX_ATTEMPTS", "\n\nfunction horizonNum"),ctx);
  return {ctx,state,element,func:vm.runInContext("({fetchLiveRootWithRetry,loadData,verifyLiveRootPresentation})",ctx)};
}
async function main() {
  assert.ok(html.includes('id="sourceStatus" role="status" aria-live="polite"'));
  assert.ok(html.includes("app.js?v=web-s3-transient-recovery-20261101"));

  {
    const {func}=rootVm(async()=>response(200,good()));
    assert.equal(func.verifyLiveRootPresentation(good()).ui.status,"FRESH");
    assert.equal(func.verifyLiveRootPresentation(updating()).ui.status,"UPDATING");
    for (const bad of [
      {ui:{status:"READY",decision_authority:"NONE",execution_effect:"NONE"}},
      {ui:{status:"FRESH",decision_authority:"EXECUTION",execution_effect:"NONE"}},
      {...updating(),ui:{...updating().ui,last_completed_snapshot_age_seconds:601}},
      {...updating(),ui:{...updating().ui,presentation_snapshot_mode:"UNKNOWN"}},
    ]) {
      assert.throws(()=>func.verifyLiveRootPresentation(bad), /INVALID/);
    }
  }
  {
    let count=0;
    const {func}=rootVm(async()=>{
      count++;
      return count===1 ? response(503,{detail:"CANONICAL_CYCLE_IN_PROGRESS"}) : response(200,good());
    });
    const got=await func.fetchLiveRootWithRetry();
    assert.equal(got.ui.status,"FRESH");
    assert.equal(count,2,"503 retries with finite attempt count");
  }
  {
    let count=0;
    const {func}=rootVm(async()=>{count++;return response(401,{detail:"AUTH_REQUIRED"});});
    await assert.rejects(func.fetchLiveRootWithRetry(),/LIVE_ROOT_HTTP_401/);
    assert.equal(count,1,"permanent 401 cannot retry");
  }
  {
    let count=0;
    const {func}=rootVm(async()=>{count++;return response(200,{ui:{status:"FRESH"}});});
    await assert.rejects(func.fetchLiveRootWithRetry(),/CONTRACT_INVALID/);
    assert.equal(count,1,"invalid canonical authority must fail without retry");
  }
  {
    let count=0;
    const {func,state,element}=rootVm(async()=>{
      count++;
      return response(503,{detail:"CANONICAL_CYCLE_IN_PROGRESS"});
    });
    state.payload=good();
    state.liveMarketMoverPayload={market_movers:{model:"old"}};
    await func.loadData();
    assert.equal(state.payload,null);
    assert.equal(state.liveMarketMoverPayload,null,"no independently retained movers");
    assert.equal(element("copyTopBtn").disabled,true);
    assert.equal(element("copyActiveBtn").disabled,true);
    assert.match(element("sourceStatus").textContent,/UNAVAILABLE.*tidak memakai data lama/);
    assert.equal(count,3,"bounded retries 3, not an infinite poll");
  }
  {
    let count=0, complete;
    const {func,state}=rootVm(async()=>{
      count++;
      return new Promise(resolve=>{complete=resolve;});
    });
    const a=func.loadData();
    const b=func.loadData();
    assert.equal(count,1,"single-flight blocks overlapping manual/auto refresh");
    complete(response(200,good()));
    await Promise.all([a,b]);
    assert.equal(count,1);
    assert.equal(state.payload.ui.status,"FRESH");
  }
  {
    const state={payload:good(),liveMarketMoverPayload:{old:true},selected:null};
    let count=0,rendered=0;
    const context=vm.createContext({state,
      MARKET_MOVER_REFRESH_MS:3000,MARKET_MOVER_ERROR_REFRESH_MS:10000,
      fetch:async()=>{count++;return response(503,{detail:"updating"});},
      AbortController,clearTimeout,setTimeout,document:{hidden:false},
      renderMarketMovers(){rendered++;},renderSelectedDetail(){},
    });
    vm.runInContext(slice("let liveMarketMoverRefreshInFlight", "\n\nfunction renderMeta"),context);
    const load=vm.runInContext("loadLiveMarketMovers",context);
    await load();
    assert.equal(count,1);
    assert.equal(state.liveMarketMoverPayload,null);
    assert.equal(vm.runInContext("liveMarketMoverLastFailure",context),true);
    assert.equal(rendered,1);
    state.payload=null;
    await load();
    assert.equal(count,1,"no market mover fetch while canonical root unavailable");
    assert.equal(state.liveMarketMoverPayload,null);
  }
// Scheduling contract: 5s bounded recovery on unavailable canonical,
// 30s normal refresh, and a 10s mover backoff after transport failure.
{
  const observed=[];
  const state={payload:null};
  const ctx=vm.createContext({
    state,
    AUTO_REFRESH_MS:30000,LIVE_ROOT_RECOVERY_REFRESH_MS:5000,
    autoRefreshTimer:null,nextRefreshAt:0,
    $:()=>({textContent:""}),
    Date,Math,
    clearTimeout(){},
    setTimeout(callback, ms){observed.push(ms);return observed.length;},
    loadData:async()=>{},
  });
  vm.runInContext(slice("function updateAutoRefreshStatus()", "\n\nfunction detailText"),ctx);
  vm.runInContext("scheduleAutoRefresh()",ctx);
  assert.equal(observed.pop(),5000);
  state.payload=good();
  vm.runInContext("scheduleAutoRefresh()",ctx);
  assert.equal(observed.pop(),30000);
}
{
  const observed=[];
  const state={payload:good(),liveMarketMoverPayload:null,selected:null};
  const ctx=vm.createContext({state,
    MARKET_MOVER_REFRESH_MS:3000,MARKET_MOVER_ERROR_REFRESH_MS:10000,
    fetch:async()=>response(503,{}),AbortController,
    clearTimeout(){},setTimeout(cb,ms){observed.push(ms);return observed.length;},
    document:{hidden:false},renderMarketMovers(){},renderSelectedDetail(){}
  });
  vm.runInContext(slice("let liveMarketMoverRefreshInFlight", "\n\nfunction renderMeta"),ctx);
  await vm.runInContext("loadLiveMarketMovers()",ctx);
  vm.runInContext("scheduleLiveMarketMoverRefresh()",ctx);
  assert.equal(observed.pop(),10000);
  vm.runInContext("liveMarketMoverLastFailure=false;scheduleLiveMarketMoverRefresh()",ctx);
  assert.equal(observed.pop(),3000);
}

  console.log("WEB_S3_TRANSIENT_NODE_TESTS_PASS");
}
main().catch(err=>{console.error(err);process.exitCode=1;});

// Explicitly test UI status rendering without executing unrelated application handlers.
{
  const controls=new Map();
  const find=id=>{
    if (!controls.has(id)) controls.set(id,{textContent:"",disabled:false});
    return controls.get(id);
  };
  const ctx=vm.createContext({
    $:find,localTime:value=>value,capturedMarkup:value=>value || "—",
    renderMarketReference(){},state:{},
  });
  vm.runInContext(slice("function renderMeta(payload)", "\n\nfunction effectiveMarketMovers"),ctx);
  const render=vm.runInContext("renderMeta",ctx);
  render(updating());
  assert.match(find("sourceStatus").textContent,/UPDATING.*age 100s \/ 600s/);
  assert.equal(find("copyTopBtn").disabled,true);
  assert.equal(find("copyActiveBtn").disabled,true);
  render(good());
  assert.equal(find("copyTopBtn").disabled,false);
  assert.equal(find("copyActiveBtn").disabled,false);
}
