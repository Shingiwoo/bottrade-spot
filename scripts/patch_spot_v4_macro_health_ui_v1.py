#!/usr/bin/env python3
"""Patch an existing immutable UI staging copy using macro code from an exact Git SHA.
Do not deploy to live from this script. Scope: macro-only JS/CSS + cache keys."""
from pathlib import Path
import argparse, re, hashlib

def segment(data, start, end):
    assert data.count(start) == 1, start
    assert data.count(end) == 1, end
    a=data.index(start); b=data.index(end)
    assert a < b
    return data[a:b]

def patch(stage, source):
    dst=Path(stage)/"spot_v4_web/static"
    js=(dst/"app.js").read_text()
    src=(Path(source)/"spot_v4_web/static/app.js").read_text()
    for a,b in [
        ("function macroPresentationContext(payload) {","function renderWindowContext(payload) {"),
        ('  set("windowMacroState", macroView.status);','  const macroCell = $("windowMacroState")?.closest(".macro-context-cell");'),
    ]:
        # Second start differs in the patched source. Locate from the renderWindowContext function.
        if a.startswith('  set('):
            newa='  set("windowMacroState", macroView.status === "PARTIAL"'
            assert src.count(newa)==1
            new=segment(src,newa,b)
        else:
            new=segment(src,a,b)
        old=segment(js,a,b)
        js=js.replace(old,new,1)
    (dst/"app.js").write_text(js)
    css=(dst/"app.css").read_text()
    upstream=(Path(source)/"spot_v4_web/static/app.css").read_text()
    rules=[
        ('.macro-context-cell[data-macro-status="partial"] {','.macro-context-cell[data-macro-status="stale"] {'),
        ('.primary-macro-line.partial {','.primary-macro-line {'),
    ]
    for a,b in rules:
        replacement=segment(upstream,a,b)
        assert a not in css and css.count(b)==1
        css=css.replace(b,replacement+b,1)
    (dst/"app.css").write_text(css)
    h=(dst/"index.html").read_text()
    h,n=re.subn(r'(/static/app\.(?:js|css)\?v=[a-zA-Z0-9_.-]+)', lambda m:m.group(1)+'-macrohealth1',h)
    assert n==2,n
    (dst/"index.html").write_text(h)
    return {str(x.name):hashlib.sha256(x.read_bytes()).hexdigest() for x in (dst/"app.js",dst/"app.css",dst/"index.html")}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--stage",required=True)
    p.add_argument("--source",required=True)
    args=p.parse_args()
    print(patch(args.stage,args.source))
