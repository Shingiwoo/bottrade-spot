#!/usr/bin/env python3
"""Patch active release in an isolated staging directory (no production writes).
The macro backend is an exact Git blob from the same commit as this tool.
"""
from pathlib import Path
import hashlib, shutil, re, json, sys

def span(s, a, b):
    assert s.count(a)==1,(a,s.count(a))
    assert s.count(b)==1,(b,s.count(b))
    start=s.index(a);end=s.index(b);assert start<end
    return s[start:end]

def prepare(live,source,stage):
    live=Path(live);source=Path(source);stage=Path(stage)
    if stage.exists():shutil.rmtree(stage)
    shutil.copytree(live/"presentation/current",stage/"spot_v4_presentation",symlinks=False)
    shutil.copy2(source/"screener_v33/spot_v4/current_macro_context_v1.py",stage/"current_macro_context_v1.py")
    prodjs=stage/"spot_v4_presentation/spot_v4_web/static/app.js"
    s=prodjs.read_text();new=(source/"spot_v4_web/static/app.js").read_text()
    a='  const pathNeedsReview = macro.macro_path_review_required === true'
    b='  const macroCell = $("windowMacroState")?.closest(".macro-context-cell");'
    replacement=span(new,a,b)
    start='  set("windowMacroBtcPath", humanizeMacroToken(macro.btc_path_state || macro.path_status || "UNAVAILABLE"));'
    assert s.count(start)==1
    old=span(s,start,b)
    s=s.replace(old,replacement,1)
    d='  set("windowMacroCountdown", validCountdown'
    end='  set("windowMacroEventRisk", eventName'
    old=span(s,d,end)
    repl=span(new,d,end)
    s=s.replace(old,repl,1)
    prodjs.write_text(s)
    prodapp=stage/"spot_v4_presentation/spot_v4_web/app.py"
    app=prodapp.read_text()
    anchor='        "source_complete", "degraded_sources",\n'
    assert app.count(anchor)==1
    extra='        "reaction_source_status", "reaction_source_complete",\n        "reaction_missing_sources", "reaction_expected_event_id",\n        "reaction_latest_historical_event_id",\n        "macro_path_review_status", "macro_path_review_required",\n        "last_event_name", "last_event_observed_at_wib",\n'
    assert '"reaction_source_status"' not in app[app.index('def _compact_current_macro_context('):app.index('def _live_root_payload(')]
    app=app.replace(anchor,anchor+extra,1)
    prodapp.write_text(app)
    html=stage/"spot_v4_presentation/spot_v4_web/static/index.html"
    h=html.read_text()
    h,n=re.subn(r'(/static/app\.(?:js|css)\?v=[a-zA-Z0-9_.-]+)',lambda x:x.group(1)+'-macrop1',h)
    assert n==2,n
    html.write_text(h)
    files={
        "backend":stage/"current_macro_context_v1.py",
        "web_app":prodapp,"web_js":prodjs,"web_html":html,
    }
    digests={key:hashlib.sha256(p.read_bytes()).hexdigest() for key,p in files.items()}
    (stage/"manifest.json").write_text(json.dumps(digests,indent=2)+"\n")
    return digests

if __name__=="__main__":
    print(json.dumps(prepare(*sys.argv[1:4]),sort_keys=True))
