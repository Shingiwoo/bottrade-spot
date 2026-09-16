from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "screener_v33" / "spot_v4" / "mtf_entry_requalification_bridge_v1.py"
spec = importlib.util.spec_from_file_location("bridge", PATH)
bridge = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(bridge)

NOW = datetime(2026, 9, 12, 21, 0, tzinfo=UTC)


def payload(*, phase="ENTRY_CANDIDATE", stage="W3_ENTRY_CANDIDATE", terminal=None, at=None):
    at = at or (NOW - timedelta(minutes=10)).isoformat()
    row = {
        "symbol": "TESTUSDT",
        "setup_id": "S1",
        "latest_phase": phase,
        "latest_stage": stage,
        "latest_stage_at": at,
        "sent_phases": {},
    }
    if terminal:
        row["terminal_status"] = terminal
    return {"lifecycle_version": "MTF_LIFECYCLE_V2", "alerts": {"k": row}}


def evaluated(*, room_pct=1.5, risk_pct=0.5, open_room=False, extra_failures=None, trigger_valid=False):
    entry = 100.0
    invalid = entry * (1.0 - risk_pct / 100.0)
    failures = ["ROOM_NOT_OPEN"]
    failures.extend(extra_failures or [])
    room_state = "OPEN_ROOM_NO_ACTIVE_RESISTANCE" if open_room else "BLOCK"
    return {
        "symbol": "TESTUSDT",
        "trigger_valid": trigger_valid,
        "strategy_ready_executable_shadow": False,
        "entry_reference": entry,
        "execution_support": {"selected": {"invalid_below": invalid, "within_mode_risk_cap": True}},
        "research_plan": {
            "state": "COUNTERFACTUAL_NOT_READY",
            "failures": failures,
            "entry_reference": entry,
            "invalid_below": invalid,
            "tp1": 104.0,
            "rr_tp1": 8.0 if risk_pct == 0.5 else 2.0,
            "room_state": room_state,
        },
        "support_resistance": {
            "room_state": room_state,
            "room_gate_pass": False,
            "nearest_resistance_room_pct": None if open_room else room_pct,
            "minimum_room_pct": 4.0,
        },
        "target_intelligence_v2_features": {
            "support_resistance": {
                "room_state": room_state,
                "room_gate_pass": False,
                "nearest_resistance_room_pct": None if open_room else room_pct,
                "inside_active_resistance": False,
            }
        },
    }


def test_active_candidate():
    got = bridge.active_entry_candidates(payload(), now=NOW, max_age_minutes=90)
    assert list(got) == ["TESTUSDT"]
    assert got["TESTUSDT"]["stage"] == "W3_ENTRY_CANDIDATE"


def test_invalid_and_monitoring_excluded():
    assert not bridge.active_entry_candidates(payload(terminal="INVALID"), now=NOW)
    assert not bridge.active_entry_candidates(payload(phase="MONITORING", stage="W2_30M_FIB_ZONE"), now=NOW)


def test_stale_excluded():
    old = (NOW - timedelta(minutes=91)).isoformat()
    assert not bridge.active_entry_candidates(payload(at=old), now=NOW, max_age_minutes=90)


def test_requalify_without_geometry_changes_only_trigger():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    source = {"symbol": "TESTUSDT", "trigger_valid": False, "room_valid": False, "risk_valid": False, "smc_valid": False}
    out, prov = bridge.requalify_trigger(source, candidate, decision_at=NOW)
    assert out["trigger_valid"] is True
    assert out["room_valid"] is False
    assert out["risk_valid"] is False
    assert out["smc_valid"] is False
    assert prov is not None
    assert prov["trigger_override_applied"] is True
    assert prov["room_policy_changed"] is False


def test_target_aware_geometry_uses_structural_2r_without_legacy_room_adapter():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    out, prov = bridge.requalify_trigger(evaluated(room_pct=1.5, risk_pct=0.5), candidate, decision_at=NOW)
    plan = out["research_plan"]
    geo = out["mtf_target_aware_entry_geometry"]
    assert geo["applied"] is True
    assert geo["pass"] is True
    assert geo["required_tp1_edge_pct"] == 1.0
    assert plan["tp1"] == 101.0
    assert plan["rr_tp1"] == 2.0
    assert plan["state"] == "COUNTERFACTUAL_READY"
    assert "ROOM_NOT_OPEN" not in plan["failures"]
    assert out["support_resistance"]["nearest_resistance_room_pct_actual"] == 1.5
    assert out["support_resistance"]["legacy_room_gate_adapter_used"] is False
    assert out["support_resistance"]["nearest_resistance_room_pct"] == 1.5
    assert out["support_resistance"]["room_distance_hard_gate"] is False
    assert out["strategy_ready_executable_shadow"] is True
    assert out["mtf_target_aware_strategy_ready_recomputed"] is True
    assert geo["strategy_ready_recomputed"] is True
    assert prov["strategy_ready_recomputed"] is True
    assert prov["room_policy_changed"] is True
    assert prov["legacy_fixed4_global_changed"] is False


def test_target_aware_recomputes_strategy_ready_when_canonical_trigger_already_valid():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    out, prov = bridge.requalify_trigger(evaluated(room_pct=1.5, risk_pct=0.5, trigger_valid=True), candidate, decision_at=NOW)
    assert prov["trigger_override_applied"] is False
    assert out["research_plan"]["state"] == "COUNTERFACTUAL_READY"
    assert out["strategy_ready_executable_shadow"] is True
    assert out["mtf_target_aware_entry_geometry"]["strategy_ready_recomputed"] is True


def test_target_aware_geometry_keeps_sub_2r_room_observational():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    out, prov = bridge.requalify_trigger(evaluated(room_pct=0.8, risk_pct=0.5), candidate, decision_at=NOW)
    geo = out["mtf_target_aware_entry_geometry"]
    assert geo["applied"] is True
    assert geo["pass"] is True
    assert geo["reason"] == "FINITE_ROOM_OBSERVATIONAL_BELOW_TP1_2R"
    assert geo["finite_room_observation"] == "FINITE_ROOM_BELOW_TP1_2R_OBSERVATIONAL"
    assert out["research_plan"]["tp1"] == 101.0
    assert out["research_plan"]["rr_tp1"] == 2.0
    assert out["research_plan"]["state"] == "COUNTERFACTUAL_READY"
    assert out["support_resistance"]["nearest_resistance_room_pct"] == 0.8
    assert out["support_resistance"]["legacy_room_gate_adapter_used"] is False
    assert out["strategy_ready_executable_shadow"] is True
    assert prov["room_policy_changed"] is True


def test_target_aware_geometry_preserves_non_room_failures_and_does_not_mark_ready():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    out, prov = bridge.requalify_trigger(
        evaluated(room_pct=1.5, risk_pct=0.5, extra_failures=["SMC_DIRECTION_NOT_CONFIRMED"]),
        candidate,
        decision_at=NOW,
    )
    assert out["research_plan"]["tp1"] == 101.0
    assert out["research_plan"]["state"] == "COUNTERFACTUAL_NOT_READY"
    assert out["research_plan"]["failures"] == ["SMC_DIRECTION_NOT_CONFIRMED"]
    assert out["strategy_ready_executable_shadow"] is False
    assert prov["strategy_ready_recomputed"] is False


def test_open_room_uses_structural_2r_without_inventing_resistance():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    out, _ = bridge.requalify_trigger(evaluated(open_room=True, risk_pct=1.0), candidate, decision_at=NOW)
    geo = out["mtf_target_aware_entry_geometry"]
    assert geo["applied"] is True
    assert geo["open_room"] is True
    assert out["research_plan"]["tp1"] == 102.0
    assert out["support_resistance"]["nearest_resistance_room_pct_actual"] is None
    assert out["strategy_ready_executable_shadow"] is True


def test_future_candidate_cannot_requalify():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    earlier = NOW - timedelta(minutes=20)
    out, prov = bridge.requalify_trigger({"symbol": "TESTUSDT", "trigger_valid": False}, candidate, decision_at=earlier)
    assert prov is None
    assert out["trigger_valid"] is False


def test_merge_universe_prioritizes_mtf():
    candidate = bridge.active_entry_candidates(payload(), now=NOW)["TESTUSDT"]
    base = [{"symbol": "OLDUSDT", "observation": {}, "scan_anchor_at": NOW - timedelta(hours=1), "priority": (1, 0, 0, 0)}]
    rows, added = bridge.merge_live_universe(base, {"TESTUSDT": candidate}, cutover=NOW - timedelta(days=1), max_symbols=2)
    assert added == 1
    assert rows[0]["symbol"] == "TESTUSDT"
    assert rows[0]["discovery_source"] == "MTF_ENTRY_CANDIDATE_V2"
