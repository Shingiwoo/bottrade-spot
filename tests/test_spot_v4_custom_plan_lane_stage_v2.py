"""Regression for lane- and movement-stage-aware Custom Plan V2 (no live writes)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "spot_v4_web/static/candidate-workspace.js"
TRACKER = ROOT / "scripts/spot_v4_custom_signal_tracker_v1.py"
V1 = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1"
V2 = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V2"
LANES = {"FAST":"5M", "MEDIUM":"15M", "SWING":"1H"}
MODES = {"FRESH":"FIRST_IGNITION", "CONTINUATION":"SHALLOW_ACCEPTANCE", "SECOND_LEG":"REACCELERATION"}


def plan(lane="FAST", stage="FRESH", side="LONG"):
    tf = LANES[lane]
    kind = "CANDLE_CLOSE_ABOVE" if side == "LONG" else "CANDLE_CLOSE_BELOW"
    pivot = "HL_CONFIRMED" if side == "LONG" else "LH_CONFIRMED"
    return {
        "schema":V2,
        "trading_lane":lane,
        "movement_stage":stage,
        "entry_mode":MODES[stage],
        "symbol":"FIXTUREUSDT",
        "side":side,
        "timeframe":tf,
        "entry":{"type":"ZONE","low":0.1010,"high":0.1020},
        "conditions":{"all":[
            {"type":"PRICE_IN_ZONE"},
            {"type":kind,"price":0.1014,"timeframe":tf},
            {"type":pivot,"timeframe":tf,"within_bars":6},
        ]},
        "invalidation":0.0980 if side == "LONG" else 0.1040,
        "targets":[0.1080,0.1150] if side == "LONG" else [0.0950,0.0900],
        "expires_in_hours":4,
        "repeat":False,
        "note":"Fictional levels. Not a trading signal.",
    }


def validate(value):
    js = JS.read_text(encoding="utf-8")
    marker = 'const CUSTOM_PLAN_SCHEMA = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1";'
    block = marker + js.split(marker,1)[1].split("function invalidateCustomPlanImport",1)[0]
    norm = r'''
function normalizeCandidateSymbol(value) {
 let raw = String(value || "").trim().toUpperCase().replace(/\s+/gu,"");
 if (!raw || !/^[\p{L}\p{N}]+$/u.test(raw) || raw.length>32) return null;
 if (!raw.endsWith("USDT")) raw += "USDT";
 return raw === "USDT" || raw.length<=4 ? null : raw;
}
'''
    code = norm + block + "\nconst r=parseAndValidateCustomPlan(" + json.dumps(json.dumps(value)) + ");console.log(JSON.stringify(r));"
    run = subprocess.run(["node","-e",code],capture_output=True,text=True,check=True,timeout=12,cwd=ROOT)
    return json.loads(run.stdout)


def server_reason(value):
    spec = importlib.util.spec_from_file_location("custom_tracker_v2_test",TRACKER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module._v2_plan_reject_reason(value)


@pytest.mark.parametrize("lane", LANES)
@pytest.mark.parametrize("stage", MODES)
def test_v2_9_lane_stage_combinations_accepted(lane,stage):
    value=plan(lane,stage)
    out=validate(value)
    assert out["ok"] is True, out
    assert out["plan"]["trading_lane"]==lane
    assert out["plan"]["movement_stage"]==stage
    assert out["plan"]["entry_mode"]==MODES[stage]
    assert out["plan"]["decision_authority"]=="NONE"
    assert out["plan"]["execution_effect"]=="NONE"
    assert out["plan"]["automatic_promotion"] is False
    assert server_reason(out["plan"]) is None


def test_v2_short_supported():
    value=plan("SWING","SECOND_LEG","SHORT")
    out=validate(value)
    assert out["ok"] is True, out
    assert server_reason(out["plan"]) is None


@pytest.mark.parametrize("key,mutation,error",[
    ("chase",{"movement_stage":"CHASE","entry_mode":"CHASE"},"CHASE_IS_SKIP_NOT_ENTRY"),
    ("lane",{"trading_lane":"MICRO"},"TRADING_LANE_INVALID"),
    ("phase",{"entry_mode":"FIRST_IGNITION"},"ENTRY_MODE_STAGE_MISMATCH"),
    ("tf",{"timeframe":"15M"},"TRADING_LANE_TRIGGER_TIMEFRAME_MISMATCH"),
    ("unknown",{"confidence":100},"PLAN_UNKNOWN_KEY_confidence"),
])
def test_v2_rejects_invalid_instructions(key,mutation,error):
    v=plan("FAST","CONTINUATION")
    v.update(mutation)
    assert validate(v)["error"]==error


def test_v2_close_must_overlap_zone():
    v=plan()
    v["conditions"]["all"][1]["price"]=0.104
    assert validate(v)["error"]=="V2_TRIGGER_OUTSIDE_ZONE"
    assert server_reason(v)=="V2_TRIGGER_OUTSIDE_ZONE"


def test_v2_closed_candle_and_structure_required_at_lane_tf():
    v=plan("MEDIUM","SECOND_LEG")
    v["conditions"]["all"][1]["timeframe"]="5M"
    assert validate(v)["error"]=="V2_LANE_CLOSE_TRIGGER_REQUIRED"
    assert server_reason(v)=="V2_LANE_CLOSE_TRIGGER_REQUIRED"
    v=plan("FAST","FRESH")
    v["conditions"]["all"][2]["timeframe"]="15M"
    assert validate(v)["error"]=="V2_LANE_STRUCTURE_REQUIRED"
    assert server_reason(v)=="V2_LANE_STRUCTURE_REQUIRED"


def test_v1_backward_compatible_and_not_forced_into_v2_lane():
    v=plan()
    v["schema"]=V1
    for key in ("trading_lane","movement_stage","entry_mode"):
        v.pop(key)
    out=validate(v)
    assert out["ok"] is True, out
    assert "trading_lane" not in out["plan"]
    assert server_reason(out["plan"]) is None


def test_v2_metadata_is_preserved_by_json_editor():
    js=JS.read_text(encoding="utf-8")
    assert "trading_lane:base.trading_lane" in js
    assert "movement_stage:base.movement_stage" in js
    assert "entry_mode:base.entry_mode" in js


def test_v2_is_advisory_and_no_fake_causal_sequence():
    js=JS.read_text(encoding="utf-8")
    tracker=TRACKER.read_text(encoding="utf-8")
    assert "CUSTOM_PLAN_SCHEMA_V2" in js
    assert "_v2_plan_reject_reason(plan)" in tracker
    assert "execution_effect:\"NONE\"" in js
    assert 'decision_authority:"NONE"' in js


@pytest.mark.parametrize("lane,max_hours",[
    ("FAST",12),
    ("MEDIUM",24),
    ("SWING",168),
])
def test_v2_expiry_respects_lane(lane,max_hours):
    v=plan(lane,"CONTINUATION")
    v["expires_in_hours"]=max_hours
    assert validate(v)["ok"] is True
    assert server_reason(v) is None
    v["expires_in_hours"]=max_hours+0.25
    assert validate(v)["error"]=="EXPIRES_IN_HOURS_OUT_OF_RANGE"
    assert server_reason(v)=="EXPIRES_IN_HOURS_OUT_OF_RANGE"


def test_v2_lifecycle_tracking_horizon_matches_lane():
    spec=importlib.util.spec_from_file_location("tracker_lane_expiry",TRACKER)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert module.CUSTOM_PLAN_V2_HOLD_HOURS=={"FAST":12.0,"MEDIUM":24.0,"SWING":168.0}
    assert module.CUSTOM_PLAN_V2_POST_TP_INACTIVITY=={"FAST":4.0,"MEDIUM":12.0,"SWING":48.0}


@pytest.mark.parametrize("lane,refinement_tf",[
    ("FAST","5M"),
    ("MEDIUM","5M"),
    ("MEDIUM","15M"),
    ("SWING","15M"),
    ("SWING","1H"),
])
def test_v2_microstructure_refinement_does_not_force_slow_pivots(lane,refinement_tf):
    v=plan(lane,"FRESH")
    v["conditions"]["all"][2]["timeframe"]=refinement_tf
    assert validate(v)["ok"] is True
    assert server_reason(v) is None


def test_v2_swing_does_not_accept_only_5m_structure():
    v=plan("SWING","SECOND_LEG")
    v["conditions"]["all"][2]["timeframe"]="5M"
    assert validate(v)["error"]=="V2_LANE_STRUCTURE_REQUIRED"
    assert server_reason(v)=="V2_LANE_STRUCTURE_REQUIRED"
