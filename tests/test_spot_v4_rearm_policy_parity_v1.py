from __future__ import annotations

from screener_v33.spot_v4 import mtf_entry_requalification_bridge_v1 as bridge


def evaluated(*, room_pct=0.5, inside=False, failures=None):
    return {
        "symbol": "TESTUSDT",
        "entry_reference": 100.0,
        "trigger_valid": True,
        "execution_support": {"selected": {"invalid_below": 99.0}},
        "research_plan": {
            "entry_reference": 100.0,
            "invalid_below": 99.0,
            "state": "COUNTERFACTUAL_NOT_READY",
            "failures": list(failures or ["ROOM_NOT_OPEN"]),
        },
        "support_resistance": {
            "room_state": "BLOCKED_INSIDE_ACTIVE_RESISTANCE" if inside else "FINITE_ROOM",
            "nearest_resistance_room_pct": room_pct,
            "inside_active_resistance": inside,
            "room_gate_pass": False,
        },
    }


def candidate():
    return {
        "symbol": "TESTUSDT",
        "setup_id": "SETUP-1",
        "candidate_at": "2026-09-16T01:00:00+00:00",
        "stage": "ENTRY_REFINEMENT_15M",
    }


def test_mtf_finite_room_below_2r_is_observational_only():
    out, prov = bridge.requalify_trigger(
        evaluated(room_pct=0.5), candidate(), decision_at="2026-09-16T01:05:00+00:00"
    )
    geometry = out["mtf_target_aware_entry_geometry"]
    assert geometry["pass"] is True
    assert geometry["room_distance_hard_gate"] is False
    assert geometry["finite_room_observation"] == "FINITE_ROOM_BELOW_TP1_2R_OBSERVATIONAL"
    assert out["research_plan"]["tp1"] == 102.0
    assert out["research_plan"]["rr_tp1"] == 2.0
    assert out["research_plan"]["state"] == "COUNTERFACTUAL_READY"
    assert out["support_resistance"]["nearest_resistance_room_pct"] == 0.5
    assert out["support_resistance"]["legacy_room_gate_adapter_used"] is False
    assert prov["strategy_ready_recomputed"] is True


def test_mtf_missing_finite_room_is_observational_only():
    out, _ = bridge.requalify_trigger(
        evaluated(room_pct=None), candidate(), decision_at="2026-09-16T01:05:00+00:00"
    )
    geometry = out["mtf_target_aware_entry_geometry"]
    assert geometry["pass"] is True
    assert geometry["finite_room_observation"] == "FINITE_ROOM_MISSING_OBSERVATIONAL"
    assert out["research_plan"]["state"] == "COUNTERFACTUAL_READY"


def test_mtf_inside_active_resistance_stays_hard_blocked():
    out, prov = bridge.requalify_trigger(
        evaluated(room_pct=8.0, inside=True), candidate(), decision_at="2026-09-16T01:05:00+00:00"
    )
    geometry = out["mtf_target_aware_entry_geometry"]
    assert geometry["pass"] is False
    assert geometry["reason"] == "INSIDE_ACTIVE_RESISTANCE"
    assert out["research_plan"]["state"] == "COUNTERFACTUAL_NOT_READY"
    assert prov["strategy_ready_recomputed"] is False


def test_textual_inside_resistance_failure_is_never_stripped():
    out, _ = bridge.requalify_trigger(
        evaluated(room_pct=5.0, inside=False, failures=["TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE"]),
        candidate(), decision_at="2026-09-16T01:05:00+00:00"
    )
    assert out["research_plan"]["state"] == "COUNTERFACTUAL_NOT_READY"
    assert out["research_plan"]["failures"] == ["TARGET_RISK_OWNER_BLOCKED:INSIDE_ACTIVE_RESISTANCE"]


def test_bridge_never_changes_live_authority_contract():
    out, prov = bridge.requalify_trigger(
        evaluated(room_pct=0.5), candidate(), decision_at="2026-09-16T01:05:00+00:00"
    )
    assert prov["live_order_change"] is False
    assert prov["risk_policy_changed"] is False
    assert prov["support_policy_changed"] is False
    assert prov["persistent_acceptance_policy_changed"] is False
    assert out.get("canonical_ready") is not True
