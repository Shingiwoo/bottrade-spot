"""Six-cell Live Monitor presentation: no authority or fabricated Macro/USDT.D state."""
from html.parser import HTMLParser
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1] / "spot_v4_web/static"

class Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.compact = False
        self.divdepth = 0
        self.items = 0
    def handle_starttag(self, tag, attrs):
        p = dict(attrs)
        if tag == "div" and "live-compact-summary" in p.get("class","").split():
            self.compact = True
            self.divdepth = 1
        elif self.compact and tag == "div":
            self.divdepth += 1
            if "compact-context-item" in p.get("class","").split():
                self.items += 1
        if "id" in p:
            self.ids.append(p["id"])
    def handle_endtag(self,tag):
        if tag == "div" and self.compact:
            self.divdepth -= 1
            if self.divdepth == 0:self.compact = False

def test_six_context_cells_and_no_duplicate_matrix():
    html = (ROOT/"index.html").read_text()
    index=Index();index.feed(html)
    assert index.items == 6
    for expected in ("btcRefPrice","usdtRef","marketFreshnessCompact",
                     "bsFreshnessCompact","activeCount","windowPriorLabel"):
        assert index.ids.count(expected) == 1
    assert html.count('id="windowPriorEvidence"') == 1
    assert 'id="windowContextDetail"' not in html
    assert 'id="windowContextToggle"' not in html
    assert 'id="primary4Grid"' in html
    assert 'funnel-macro-sync-20261022-r1' in html

def test_responsive_six_column_css():
    css=(ROOT/"app.css").read_text()
    segment=css[css.index(".live-compact-summary {"):]
    assert "grid-template-columns:repeat(6,minmax(0,1fr))" in segment[:170]
    assert "repeat(3,minmax(0,1fr))" in segment
    assert "@media (max-width:620px)" in css

def test_read_only_macro_fallback_not_m4_producer():
    js=(ROOT/"app.js").read_text()
    assert 'fetch("/api/v3/macro-roadmap", {cache:"no-store"})' in js
    assert 'macro.degraded_sources.includes("ACTIVE_BASELINE_MISSING")' in js
    assert 'label:"MACRO BTC · "+web.status+" (M1/M2)"' in js
    assert 'tone:"partial"' in js
    assert 'state.macroWebEvidence = macroWebReadOnlyEvidence(await response.json())' in js
    assert 'await refreshMacroPresentation();' in js
    assert 'renderSessionPrior(payload);' in js
    assert 'renderWindowContext(payload)' not in js
    assert 'windowContextToggle' not in js
    assert 'D1 CLOSE · ' in js and 'NOT a live BTC spot price' in js
    assert '"CAUSAL_SAMPLE_STALE" ? "STALE"' in js
    assert "renderPrimary4(payload)" in js
    assert 'primary4_slot' in js

def test_real_js_syntax():
    if not shutil.which("node"):
        return
    result=subprocess.run(["node","--check",str(ROOT/"app.js")],
                          capture_output=True,text=True,timeout=30)
    assert result.returncode == 0, result.stderr

def test_macro_guard_in_node():
    if not shutil.which("node"):return
    js=(ROOT/"app.js").read_text()
    a=js.index("function macroWebReadOnlyEvidence(data) {")
    b=js.index("function macroFreshnessText",a)
    snippet=js[a:b]
    runner=r'''
const vm=require("vm");
const src=process.argv[1];
const parts=new Intl.DateTimeFormat("en-GB",{timeZone:"Asia/Jakarta",year:"numeric",month:"2-digit",day:"2-digit"}).formatToParts(new Date());
const f=t=>parts.find(x=>x.type===t).value;
const date=f("year")+"-"+f("month")+"-"+f("day");
const state={macroWebEvidence:null};
const ctx={state,Intl,Date,Number,Array,String,console,
humanizeMacroToken:x=>x,compactMacroRegime:x=>x,durationMinutesText:()=>"",fetch:()=>{throw Error("no network")}};
vm.createContext(ctx);
vm.runInContext(src,ctx);
const good={status:"PARTIAL",daily_today:{status:"PUBLISHED",date_wib:date,snapshot:{last_closed_btc:82000}},
decision_authority:"NONE",ready_effect:"NONE",execution_effect:"NONE"};
const evidence=ctx.macroWebReadOnlyEvidence(good);
if(!evidence||evidence.d1Close!==82000)throw Error("evidence");
state.macroWebEvidence=evidence;
const live={current_macro_context:{status:"UNAVAILABLE",degraded_sources:["ACTIVE_BASELINE_MISSING"]}};
const label=ctx.macroPresentationContext(live);
if(label.label!=="MACRO BTC · PARTIAL (M1/M2)"||label.tone!=="partial"||!label.presentationFallback)
  throw Error("M4 not correctly distinguished: "+JSON.stringify(label));
if(ctx.macroWebReadOnlyEvidence({...good,daily_today:{...good.daily_today,date_wib:"2026-10-19"}})!==null)
  throw Error("old day accepted");
if(ctx.macroWebReadOnlyEvidence({...good,decision_authority:"LIVE"})!==null)
  throw Error("authority accepted");
if(ctx.macroWebReadOnlyEvidence({...good,daily_today:{...good.daily_today,status:"NOT_PUBLISHED"}})!==null)
  throw Error("unpublished accepted");
console.log("MACRO_GUARD_PASS");
'''
    result=subprocess.run(["node","-e",runner,snippet],capture_output=True,text=True,timeout=15)
    assert result.returncode==0,result.stderr
