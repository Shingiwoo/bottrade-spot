"""Regression: Focused detail identity race + clipboard result must fail closed.

No live endpoints; the JavaScript copy function is exercised inside Node.
"""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "spot_v4_web/static/app.js"
HTML = ROOT / "spot_v4_web/static/index.html"


def test_copy_text_reports_real_success_only_and_offers_manual_fallback():
    src = APP.read_text(encoding="utf-8")
    function = "async function copyText" + src.split("async function copyText", 1)[1].split(
        "function showToast", 1
    )[0]
    script = """
const notifications=[],prompts=[];
const showToast=(text)=>notifications.push(text);
const window={prompt:(label,text)=>prompts.push({label,text})};
const textArea={value:"",select(){},remove(){},style:{}};
const document={
 body:{appendChild(){}},
 createElement(){return textArea},
 execCommand(){return false}
};
const navigator={clipboard:{writeText:async text=>{if(text!=="GOOD")throw Error("Denied")}}};
""" + function + """
(async()=>{
 const ok=await copyText("GOOD");
 const denied=await copyText("BAD");
 document.execCommand=()=>true;
 const legacy=await copyText("FALLBACK_OK");
 document.execCommand=()=>{throw Error("Disabled")};
 const throws=await copyText("FAIL");
 const empty=await copyText("");
 console.log(JSON.stringify({ok,denied,legacy,throws,empty,notifications,prompts}));
})().catch(err=>{console.error(err);process.exitCode=1});
"""
    data = json.loads(subprocess.run(
        ["node", "-e", script], cwd=ROOT, check=True,
        capture_output=True, text=True
    ).stdout)
    assert data["ok"] is True
    assert data["legacy"] is True
    assert data["denied"] is False and data["throws"] is False and data["empty"] is False
    assert data["notifications"].count("Copied") == 2
    assert data["notifications"].count("Clipboard unavailable · salin manual") == 2
    assert [item["text"] for item in data["prompts"]] == ["BAD", "FAIL"]


def test_focused_detail_request_version_and_identity_prevent_stale_copy():
    src = APP.read_text(encoding="utf-8")
    assert src.count("focusedDetailRequestVersion += 1;") == 1
    assert "const requestVersion = ++focusedDetailRequestVersion;" in src
    assert "requestVersion === focusedDetailRequestVersion" in src
    assert 'String(state.focusedDetailTarget?.focused_position_id || "") === id' in src
    assert "if (!isCurrentRequest()) return;" in src
    assert 'String(payload?.focused_position_id || "") !== id' in src
    assert 'String(payload?.symbol || "").toUpperCase() !== symbol' in src
    assert "if (copy) copy.disabled = true;" in src
    assert "if (copy) copy.disabled = false;" in src
    assert 'if (!$("focusedPositionDetailDialog")?.open' in src
    assert "void copyText(focusedDetailAnalysisText(payload));" in src
    assert HTML.read_text(encoding="utf-8").count('id="focusedPositionDetailCopyBtn"') == 1
