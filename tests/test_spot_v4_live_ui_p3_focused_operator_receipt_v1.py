"""P3 read-only UI acceptance of Focused Position mutation receipt authority.

No API calls or server mutation; run shared JS validator in deterministic Node VM.
"""
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "spot_v4_web/static/app.js"
API = ROOT / "spot_v4_web/app.py"


def test_focused_position_add_edit_stop_response_authority_failclosed():
    source = JS.read_text(encoding="utf-8")
    helper = "function focusedPositionMutationReceiptValid" + source.split(
        "function focusedPositionMutationReceiptValid", 1
    )[1].split("function focusedEditFormSnapshot", 1)[0]
    script = helper + """
const base={
 model:"SPOT_V4_FOCUSED_POSITION_INTAKE_V1",status:"ADDED",
 decision_authority:"NONE_CANONICAL",execution_effect:"NONE",
 canonical_ready_mutation:false,paper_mutation:false,be_mutation:false,live_order_change:false
};
const edit={...base,model:"SPOT_V4_FOCUSED_POSITION_EDIT_V1",status:"UPDATED",
 history_preserved:true,exchange_position_changed:false,canonical_telegram_signal_mutation:false};
const stop={...edit,model:"SPOT_V4_FOCUSED_POSITION_STOP_V1",status:"STOPPED"};
const check=(x,type,status,history=false)=>focusedPositionMutationReceiptValid(x,type,status,history);
const result={
 add:check(base,base.model,"ADDED"),
 edit:check(edit,edit.model,"UPDATED",true),
 stop:check(stop,stop.model,"STOPPED",true),
 negatives:[
  check({...base,status:"READY"},base.model,"ADDED"),
  check({...base,decision_authority:"CANONICAL_READY"},base.model,"ADDED"),
  check({...base,execution_effect:"ORDER_SENT"},base.model,"ADDED"),
  check({...base,be_mutation:true},base.model,"ADDED"),
  check({...base,paper_mutation:true},base.model,"ADDED"),
  check({...base,canonical_ready_mutation:true},base.model,"ADDED"),
  check({...base,live_order_change:true},base.model,"ADDED"),
  check({...base,live_order_change:undefined},base.model,"ADDED"),
  check({...base,model:"SPOT_V4_FOCUSED_POSITION_STOP_V1"},base.model,"ADDED"),
  check({...edit,history_preserved:false},edit.model,"UPDATED",true),
  check({...edit,exchange_position_changed:true},edit.model,"UPDATED",true),
  check({...edit,canonical_telegram_signal_mutation:true},edit.model,"UPDATED",true),
  check({...stop,execution_effect:null},stop.model,"STOPPED",true),
  check(null,base.model,"ADDED")
 ]
};
console.log(JSON.stringify(result));
"""
    r = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(r.stdout)
    assert data["add"] is True and data["edit"] is True and data["stop"] is True
    assert all(val is False for val in data["negatives"])

    assert 'focusedPositionMutationReceiptValid(result, "SPOT_V4_FOCUSED_POSITION_INTAKE_V1", "ADDED")' in source
    assert 'focusedPositionMutationReceiptValid(result, "SPOT_V4_FOCUSED_POSITION_EDIT_V1", "UPDATED", true)' in source
    assert 'focusedPositionMutationReceiptValid(result, "SPOT_V4_FOCUSED_POSITION_STOP_V1", "STOPPED", true)' in source
    assert "ADD_POSITION_AUTHORITY_INVARIANT" in source
    assert "EDIT_POSITION_AUTHORITY_INVARIANT" in source
    assert "STOP_MONITORING_AUTHORITY_INVARIANT" in source
    # No source may acknowledge an unrelated symbol or focused position ID.
    assert source.count('String(result?.row?.focused_position_id || "")') >= 3
    assert source.count('String(result?.row?.symbol || "").toUpperCase()') >= 3
    assert 'result?.row?.position_type !== payload.position_type' in source


def test_focused_position_web_api_exposes_exact_expected_contract():
    api = API.read_text(encoding="utf-8")
    for route_model in (
        "SPOT_V4_FOCUSED_POSITION_INTAKE_V1",
        "SPOT_V4_FOCUSED_POSITION_EDIT_V1",
        "SPOT_V4_FOCUSED_POSITION_STOP_V1",
    ):
        assert route_model in api
    assert api.count('"canonical_ready_mutation": False,') >= 3
    assert api.count('"paper_mutation": False,') >= 3
    assert api.count('"be_mutation": False,') >= 3
    assert api.count('"live_order_change": False,') >= 3
    assert '"history_preserved": True,' in api
    assert '"exchange_position_changed": False,' in api
    assert 'def _same_origin_manual_action(' in api
