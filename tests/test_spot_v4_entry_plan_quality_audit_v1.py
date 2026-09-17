from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "research/spot_v4_entry_plan_quality_audit_v1.py"
spec = importlib.util.spec_from_file_location("entry_quality", PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def frame5():
    times = pd.date_range("2026-09-17T00:00:00Z", periods=8, freq="5min") + pd.to_timedelta(299999, unit="ms")
    return pd.DataFrame({
        "open_time": times - pd.to_timedelta(300000, unit="ms"),
        "close_time": times,
        "open": [99.4,99.8,100.2,100.05,100.0,100.1,100.2,100.4],
        "high": [99.8,100.2,100.4,100.2,100.15,100.3,100.5,100.8],
        "low":  [99.2,99.7,100.0,99.95,99.9,100.0,100.1,100.3],
        "close":[99.7,100.1,100.3,100.0,100.1,100.2,100.4,100.7],
    })


def frame15():
    times = pd.date_range("2026-09-16T22:00:00Z", periods=12, freq="15min") + pd.to_timedelta(899999, unit="ms")
    return pd.DataFrame({
        "open_time": times - pd.to_timedelta(900000, unit="ms"),
        "close_time": times,
        "open": [98.0,98.2,98.4,98.8,99.0,99.2,99.4,99.6,99.8,100.0,100.1,100.2],
        "high": [98.4,98.6,98.9,99.1,99.4,99.6,99.8,100.0,100.2,100.5,100.4,100.6],
        "low":  [97.8,98.0,98.2,98.5,98.8,99.0,99.2,99.4,99.6,99.8,99.9,100.0],
        "close":[98.2,98.4,98.8,99.0,99.2,99.4,99.6,99.8,100.0,100.3,100.2,100.5],
    })


def source(blocked=True):
    route = {
        "symbol":"TESTUSDT","detection_id":"DET-1","signal_id":"SIG-1",
        "primary_cell":"FAST_MOMENTUM","primary_lane":"FAST","primary_strategy":"MOMENTUM",
        "p3_provenance_sha256":"p1","p4_intake_accepted":True,
    }
    signal = {
        "symbol":"TESTUSDT","detection_id":"DET-1","signal_id":"SIG-1","matrix_cell":"FAST_MOMENTUM",
        "decision_at":"2026-09-17T00:36:00Z",
        "structure_provenance":{
            "structure_provenance_complete":True,"provenance_sha256":"p1",
            "first_bos_tf":"15m","first_bos_at":"2026-09-17T00:04:59.999Z","first_bos_level":100.0,
            "entry_trigger_tf":"5m","entry_trigger_type":"NATIVE_5M_SMC_BOS_AFTER_15M_BOS","entry_trigger_at":"2026-09-17T00:34:59.999Z",
        },
    }
    planner = {
        "source_signal_id":"SIG-1","current_generation_id":"DET-1","entry_type":"CURRENT_PRICE",
        "entry_reference":100.7,"entry_plan_state":"EVIDENCE_MISSING" if blocked else "WAITING_FOR_FILL",
        "invalidation_price":99.5,"invalidation_source":"STRUCTURAL_LOW","targets":[{"price":104.8}],
        "risk_pct":1.19,"rr_to_tp1":3.4,"room_state":"BLOCKED" if blocked else "OPEN","remaining_room_pct":0.0 if blocked else 2.0,
        "evidence_missing":["TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE"] if blocked else [],
    }
    return route, signal, planner


def patch_smc(monkeypatch):
    prior = mod.smc.Pivot("LOW",0,2,99.0,"2026-09-16T23:49:59.999Z","2026-09-16T23:59:59.999Z")
    post = mod.smc.Pivot("LOW",4,6,99.9,"2026-09-17T00:19:59.999Z","2026-09-17T00:29:59.999Z")
    monkeypatch.setattr(mod.smc,"confirmed_pivots",lambda frame,left,right:([],[prior,post]))
    monkeypatch.setattr(mod.smc,"structure_events",lambda frame,left,right:{"events":[{
        "kind":"BOS","direction":"BULLISH","event_at":"2026-09-17T00:34:59.999Z","level":100.2,"close":100.4,
    }]})
    monkeypatch.setattr(mod.smc,"_atr",lambda frame,period=14:pd.Series([1.0]*len(frame),index=frame.index))


def test_breakout_retest_sequence_is_evidence_not_entry_override(monkeypatch):
    patch_smc(monkeypatch)
    route, signal, planner = source(blocked=True)
    got = mod.analyze_route(route=route,signal=signal,planner=planner,frame5=frame5(),frame15=frame15())
    assert got["integrity"] == "PASS"
    assert got["sequence_state"] == "BOS_RETEST_5M_CONFIRMATION"
    assert got["entry_archetype_evidence"] == "BREAKOUT_RETEST_CONFIRMATION"
    assert got["archetype_is_authoritative"] is False
    assert got["proposed_entry_price"] is None
    assert got["entry_backdating_allowed"] is False
    assert got["backdated_retest_entry_forbidden"] is True


def test_inside_resistance_keeps_current_generation_blocked(monkeypatch):
    patch_smc(monkeypatch)
    route, signal, planner = source(blocked=True)
    got = mod.analyze_route(route=route,signal=signal,planner=planner,frame5=frame5(),frame15=frame15())
    assert got["same_generation_action"] == "BLOCK_CURRENT_GENERATION"
    assert got["fresh_generation_policy_hint"] == "FRESH_GENERATION_BREAKOUT_RETEST_REEVALUATION"


def test_complete_baseline_is_not_overridden(monkeypatch):
    patch_smc(monkeypatch)
    route, signal, planner = source(blocked=False)
    got = mod.analyze_route(route=route,signal=signal,planner=planner,frame5=frame5(),frame15=frame15())
    assert got["same_generation_action"] == "BASELINE_PLAN_UNCHANGED"
    assert got["fresh_generation_policy_hint"] is None


def test_future_trigger_fails_causal_integrity(monkeypatch):
    patch_smc(monkeypatch)
    route, signal, planner = source(blocked=True)
    signal["structure_provenance"]["entry_trigger_at"] = "2026-09-17T00:40:00Z"
    got = mod.analyze_route(route=route,signal=signal,planner=planner,frame5=frame5(),frame15=frame15())
    assert got["integrity"] == "FAIL"
    assert "CAUSAL_TIME_ORDER_INVALID" in got["integrity_errors"]


def test_safety_contract_is_observational_only():
    assert mod.SAFETY["execution_effect"] == "NONE"
    assert mod.SAFETY["ready_allowed"] is False
    assert mod.SAFETY["live_order_change"] is False
    assert mod.SAFETY["be_authority"] == "NO_CHANGE"
    assert mod.SAFETY["selection_uses_outcome"] is False
    assert mod.SAFETY["proposed_entry_price"] is None


def test_forward_watermark_keeps_old_rows_reference_only(tmp_path, monkeypatch):
    patch_smc(monkeypatch)
    route, signal, planner = source(blocked=True)

    class Client:
        def get_klines(self, symbol, interval, limit, as_of=None):
            return frame5() if interval == "5m" else frame15()

    p4 = {
        "model": mod.P4_MODEL, "integrity": "PASS", "ready_allowed": False,
        "execution_effect": "NONE", "route_count": 1, "p4_intake_accepted_count": 1,
        "observed_at": "2026-09-17T00:37:00Z",
        "routes": [{**route, "planner_path": str(tmp_path / "plan.json")}],
    }
    (tmp_path / "p4.json").write_text(mod.json.dumps(p4))
    (tmp_path / "signals").mkdir()
    (tmp_path / "signals" / "SIG-1.json").write_text(mod.json.dumps(signal))
    (tmp_path / "plan.json").write_text(mod.json.dumps(planner))
    got = mod.run(
        p4_path=tmp_path / "p4.json", signal_dir=tmp_path / "signals",
        output_root=tmp_path / "out", observed_at="2026-09-17T00:50:00Z",
        forward_not_before="2026-09-17T00:40:00Z", client=Client(),
    )
    assert got["forward_route_count"] == 0
    assert got["cohort_state_counts"] == {"PRE_CUTOVER_REFERENCE": 1}
    assert got["rows"][0]["forward_eligible"] is False


def test_v16_wrapper_runs_quality_after_fresh_observer():
    wrapper = (ROOT / "research/spot_v4_p3_p4_shadow_intake_run_v1_6.sh").read_text()
    assert "spot_v4_fresh_generation_clearance_observer_v1/observer.py" in wrapper
    assert "spot_v4_entry_plan_quality_audit_v1/observer.py" in wrapper
    assert wrapper.index("spot_v4_fresh_generation_clearance_observer_v1/observer.py") < wrapper.index("spot_v4_entry_plan_quality_audit_v1/observer.py")
    assert "ENTRY_PLAN_QUALITY_WATERMARK_MISSING" in wrapper


def _legacy_tied_signal():
    route, signal, planner = source(blocked=True)
    prov = signal["structure_provenance"]
    prov["first_bos_tf"] = "5m"
    prov["first_bos_price"] = 100.3
    prov["channels"] = [
        {
            "channel": "internal_execution", "timeframe": "5m",
            "bullish_bos_after_choch": {
                "channel": "internal_execution", "timeframe": "5m", "kind": "BOS",
                "direction": "BULLISH", "event_at": prov["first_bos_at"],
                "level": prov["first_bos_level"], "price": 100.3,
            },
        },
        {
            "channel": "setup_structure", "timeframe": "15m",
            "bullish_bos_after_choch": {
                "channel": "setup_structure", "timeframe": "15m", "kind": "BOS",
                "direction": "BULLISH", "event_at": prov["first_bos_at"],
                "level": prov["first_bos_level"], "price": 100.3,
            },
        },
    ]
    return route, signal, planner


def test_legacy_equal_timestamp_setup_bos_tie_is_resolved_without_signal_mutation(monkeypatch):
    patch_smc(monkeypatch)
    route, signal, planner = _legacy_tied_signal()
    before = mod.json.dumps(signal, sort_keys=True)
    got = mod.analyze_route(route=route, signal=signal, planner=planner, frame5=frame5(), frame15=frame15())
    assert got["integrity"] == "PASS"
    assert got["stored_first_bos_tf"] == "5m"
    assert got["effective_first_bos_tf"] == "15m"
    assert got["provenance_owner_resolution"] == "LEGACY_EQUAL_TIMESTAMP_SETUP_15M_TIE"
    assert "FIRST_BOS_NOT_15M" not in got["integrity_errors"]
    assert mod.json.dumps(signal, sort_keys=True) == before


def test_nonmatching_legacy_bos_remains_fail_closed(monkeypatch):
    patch_smc(monkeypatch)
    route, signal, planner = _legacy_tied_signal()
    signal["structure_provenance"]["channels"][1]["bullish_bos_after_choch"]["level"] = 99.0
    got = mod.analyze_route(route=route, signal=signal, planner=planner, frame5=frame5(), frame15=frame15())
    assert got["integrity"] == "FAIL"
    assert "FIRST_BOS_NOT_15M" in got["integrity_errors"]
    assert got["provenance_owner_resolution"] == "NATIVE_TOP_LEVEL"
