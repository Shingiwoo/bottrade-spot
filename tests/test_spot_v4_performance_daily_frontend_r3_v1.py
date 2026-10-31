"""R3 presentation-only calendar WIB UI; no client-side financial inference."""
from pathlib import Path
import subprocess
import shutil

ROOT = Path(__file__).resolve().parents[1]


def test_r3_daily_panel_source_preserves_old_performance_contracts():
    html=(ROOT/"spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    js=(ROOT/"spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    daily=(ROOT/"spot_v4_web/static/performance.daily.js").read_text(encoding="utf-8")
    css=(ROOT/"spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert html.count('id="performanceDailyDate"')==1
    assert html.count('type="date"')==1
    assert html.count('id="performanceDailyHeading"')==1
    assert html.count('id="performanceDailyTableRows"')==1
    assert html.count('id="performanceDailyMobileRows"')==1
    assert html.index('id="performanceLaneChart"')<html.index('id="performanceDailyDate"')<html.index('id="history"')
    assert html.count('<details class="panel performance-evidence-panel performance-advanced-item">')==4
    assert html.count('<th>')==14+8+8+5+6
    for section_id in ("performanceMobileHistory","detail","perfPrev","perfNext","perfEvidenceStatus",
                       "horizonPerformanceRows","performanceEvidenceCards"):
        assert html.count('id="'+section_id+'"')==1,section_id
    for id in ("Issued","Filled","Tp1","Tp1Observed","Invalid","Unique",
               "CohortIssued","CohortFilled","CohortTp1","CohortTerminal"):
        assert html.count('id="performanceDaily'+id+'"')==1,id
    assert '/static/performance.js?v=performance-r3-events-20261031-r1' in html
    assert '/static/performance.daily.js?v=performance-r3-events-20261031-r1' in html
    assert '/static/app.css?v=performance-r3-calendar-20261031-r1' in html
    assert 'window.dispatchEvent(new Event("performance:refreshed"))' in js
    assert 'window.addEventListener("performance:refreshed"' in daily
    assert 'date: selected, page: String(page), page_size: "25"' in daily
    assert '"/api/v2/performance/daily?"' in daily
    assert 'new Intl.DateTimeFormat("en-GB"' in daily
    assert '"Asia/Jakarta"' in daily
    assert 'result?.model !== MODEL' in daily
    assert 'response.status === 503' in daily
    assert 'controller?.abort()' in daily and 'serial !== requestId' in daily
    assert "event.tp1_execution_qualified" not in daily  # never a client-side classifier
    assert 'performance.daily.js' in html
    assert 'performance_daily.js' not in html
    # Existing auth checks only static files with "performance." prefix.
    access=(ROOT/"spot_v4_web/web_access.py").read_text(encoding="utf-8")
    assert 'filename.startswith(page + ".")' in access
    assert 'innerHTML' not in daily
    assert 'setInterval' not in daily and 'setTimeout' not in daily
    assert 'realized_pnl' not in daily
    assert ".performance-page .performance-daily-metrics" in css
    assert ".performance-page .performance-daily-mobile-events" in css
    assert "max-width: 720px" in css
    assert "min-height: 44px" in css
    assert 'bukan' in html.lower()


def test_r3_daily_real_frontend_dom_fixtures_and_fail_closed():
    if not shutil.which("node"):
        return
    script=ROOT/"spot_v4_web/static/performance.daily.js"
    runner=r"""
const fs=require("node:fs"), vm=require("node:vm");
const source=fs.readFileSync(process.argv[1],"utf8");
class FakeNode {
 constructor(tag="div"){
  this.tagName=tag.toUpperCase();this.children=[];this.textContent="";this.value="";
  this.listeners={};this.disabled=false;this.className="";this.max="";
 }
 append(...values){this.children.push(...values);}
 replaceChildren(...values){this.children=[...values];}
 addEventListener(type,fn){this.listeners[type]=fn;}
}
const ids=new Map();
const el=id=>{if(!ids.has(id))ids.set(id,new FakeNode());return ids.get(id)};
const windowHandlers={};const documentHandlers={};const calls=[];
let failure=null,uiStatus="FRESH",eventCount=2;
const date=el("performanceDailyDate");date.value="";
const doc={
 hidden:false,
 createElement:tag=>new FakeNode(tag),
 getElementById:el,
 addEventListener:(key,cb)=>{documentHandlers[key]=cb}
};
const win={addEventListener:(key,cb)=>{windowHandlers[key]=cb}};
function data(url){
 const params=new URL(url,"https://example.invalid").searchParams;
 const chosen=params.get("date"),page=Number(params.get("page"));
 const events=eventCount===0?[]:[{
  event_type:"TP1_QUALIFIED",event_at_wib:chosen+"T09:00:00+07:00",
  symbol:"AAAUSDT",lane:"FAST",public_signal_id:"BS-A",
  lifecycle_state_current:"OPEN"
 },{
  event_type:"TP1_OBSERVED_UNQUALIFIED",event_at_wib:chosen+"T12:00:00+07:00",
  symbol:"<img src=x>",lane:"MEDIUM",public_signal_id:"BS-B",
  lifecycle_state_current:"INVALID"
 }];
 const from=eventCount? (page-1)*25+1 :0;
 return {
  model:"SPOT_V4_WEB_PERFORMANCE_DAILY_ACTIVITY_V1",date_wib:chosen,
  period:{timezone:"Asia/Jakarta",mode:"SINGLE_CALENDAR_DAY_WIB",
   end_utc_exclusive:chosen+"T17:00:00Z"},
  activation_watermark:"2026-10-01T00:00:00Z",
  ui:{status:uiStatus,source_evaluated_at:"2026-10-31T10:00:00Z"},
  data_quality:{tp1_qualified_without_timestamp_excluded_from_daily_events:0},
  summary:{signal_issued:2,paper_filled:1,tp1_qualified:1,
   tp1_observed_unqualified:1,invalidated:0,unique_signals_with_activity:2},
  issued_cohort_current:{issued_count:2,filled_as_of_snapshot:1,
   tp1_qualified_as_of_snapshot:1,currently_terminal:0,
   as_of_source_evaluated_at:"2026-10-31T10:00:00Z"},
  rows:page===1?events:[],
  pagination:{page,page_size:25,total:eventCount?26:0,pages:eventCount?2:1,from,
    to:page===1?eventCount:26}
 };
}
const sandbox={
 document:doc,window:win,Intl,Date,URLSearchParams,AbortController,
 fetch:async (url,options)=>{
  calls.push({url,options});
  if(failure) return {ok:false,status:failure,json:async()=>null};
  return {ok:true,status:200,json:async()=>data(url)};
 }
};
vm.runInNewContext(source,sandbox);
const settled=()=>new Promise(done=>setImmediate(done));
(async()=>{
 await settled();
 const initialDate=el("performanceDailyDate").value;
 if(!/^\d{4}-\d{2}-\d{2}$/.test(initialDate))throw Error("default WIB date malformed");
 if(el("performanceDailyIssued").textContent!=="2"||el("performanceDailyInvalid").textContent!=="0")
  throw Error("producer count/real zero not displayed");
 if(el("performanceDailyTp1").textContent!=="1"||
    el("performanceDailyTp1Observed").textContent!=="1")
  throw Error("TP1 verified/unqualified mixed");
 if(el("performanceDailyTableRows").children.length!==2 ||
    el("performanceDailyMobileRows").children.length!==2)
  throw Error("desktop/mobile differ");
 if(!el("performanceDailyMobileRows").children[1].children[0].children[0].textContent.includes("<img"))
  throw Error("unsafe fixture not shown as inert text");
 if(calls[0].url.indexOf("date="+initialDate)<0) throw Error("date missing from API");
 el("performanceDailyNext").listeners.click();await settled();
 if(calls[calls.length-1].url.indexOf("page=2")<0)throw Error("paging not using API");
 if(el("performanceDailyPage").textContent!=="Halaman 2 / 2")throw Error("page label");
 el("performanceDailyDate").value="2026-10-30";
 el("performanceDailyDate").listeners.change();await settled();
 if(calls[calls.length-1].url.indexOf("date=2026-10-30")<0 ||
    calls[calls.length-1].url.indexOf("page=1")<0)throw Error("date did not reset page");
 uiStatus="UPDATING";
 win.addEventListener===undefined && console.log("no window");
 windowHandlers["performance:refreshed"]();await settled();
 if(!el("performanceDailyCaveat").textContent.includes("UPDATING"))
  throw Error("nonfresh presented as fresh");
 failure=503;
 windowHandlers["performance:refreshed"]();await settled();
 if(el("performanceDailyTp1").textContent!=="—" ||
    el("performanceDailyStatus").textContent.indexOf("tidak tersedia")<0)
  throw Error("503 misrepresented as zero/valid statistics");
 failure=null;eventCount=0;uiStatus="FRESH";
 windowHandlers["performance:refreshed"]();await settled();
 if(el("performanceDailyIssued").textContent!=="2" ||
    el("performanceDailyTableRows").children.length!==1 ||
    el("performanceDailyMobileRows").children.length!==1)
  throw Error("empty events not distinguished from failed source");
 el("performanceDailyDate").value="2026-02-30";
 el("performanceDailyDate").listeners.change();await settled();
 if(el("performanceDailyIssued").textContent!=="—"||
    !el("performanceDailyStatus").textContent.includes("valid"))
  throw Error("invalid calendar date not fail closed");
 console.log("R3_DOM_FIXTURE_PASS_METRICS_DATE_PAGINATION_STALE_503_EMPTY_INVALID");
})().catch(e=>{console.error(e.stack||e);process.exitCode=1});
"""
    p=subprocess.run(["node","-e",runner,str(script)],capture_output=True,text=True,timeout=19)
    assert p.returncode==0,p.stdout+"\n"+p.stderr
    assert "R3_DOM_FIXTURE_PASS" in p.stdout
