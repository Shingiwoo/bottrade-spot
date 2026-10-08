from __future__ import annotations

from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
    ROTATION_WEIGHTS,
    IGNITION_WEIGHTS,
    classify_rotation_state,
    confidence,
    final_priority,
    ignition_now,
    normalize_penalties,
    rotation_potential,
)


def test_rotation_potential_matches_canonical_full_formula():
    result = rotation_potential({
        "sector_strength_score": 80,
        "trajectory_score": 70,
        "rs_acceleration_score": 60,
        "laggard_gap_score": 50,
        "oi_reservoir_score": 40,
        "room_score": 90,
        "base_structure_score": 80,
    })
    expected = (
        0.25 * 80
        + 0.20 * 70
        + 0.15 * 60
        + 0.10 * 50
        + 0.10 * 40
        + 0.10 * 90
        + 0.10 * 80
    )
    assert result["rotation_potential"] == expected
    assert result["calculation_mode"] == "CANONICAL_FULL"
    assert result["component_coverage"] == 1.0


def test_missing_component_is_explicit_and_not_silently_zero():
    result = rotation_potential({
        "sector_strength_score": 80,
        "trajectory_score": 70,
        "rs_acceleration_score": 60,
    })
    assert result["rotation_potential"] is not None
    assert result["calculation_mode"] == "RENORMALIZED_AVAILABLE_COMPONENTS"
    assert result["component_coverage"] == 0.60
    assert "oi_reservoir_score" in result["missing_components"]


def test_ignition_formula_and_trigger_gate():
    ignition = ignition_now({
        "live_rs_score": 80,
        "rank_velocity_score": 90,
        "volume_acceleration_score": 80,
        "oi_impulse_score": 70,
        "immediate_buy_flow_score": 85,
        "structure_trigger_score": 90,
        "price_persistence_score": 80,
    })
    assert ignition["ignition_now"] >= 80
    state_without_trigger = classify_rotation_state(
        rotation_score=80,
        ignition_score=ignition["ignition_now"],
        trigger_accepted=False,
    )
    assert state_without_trigger["state"] == "HYPER_ARMED"

    state_with_trigger = classify_rotation_state(
        rotation_score=80,
        ignition_score=ignition["ignition_now"],
        trigger_accepted=True,
    )
    assert state_with_trigger["state"] == "IGNITION_READY"
    assert state_with_trigger["downstream_hint"] == "CONTINUE_TO_FAST_QUALIFICATION"


def test_penalty_cap_and_final_priority():
    penalties = normalize_penalties([
        {"type": "OI_COLLAPSE", "points": 15},
        {"type": "FAILED_BREAKOUT", "points": 10},
        {"type": "CHASE", "points": 25},
    ])
    assert penalties["penalty_total"] == 40
    assert final_priority(78, 62, penalties["penalty_total"]) == 31.6


def test_failed_breakout_never_becomes_ignition_ready():
    state = classify_rotation_state(
        rotation_score=90,
        ignition_score=95,
        trigger_accepted=True,
        penalties=[{"type": "FAILED_BREAKOUT", "points": 10}],
    )
    assert state["state"] == "ROTATION_WATCH"
    assert state["downstream_hint"] == "WAIT_RECLAIM"


def test_chase_penalty_is_explicit_state_override():
    state = classify_rotation_state(
        rotation_score=95,
        ignition_score=95,
        trigger_accepted=True,
        penalties=[{"type": "CHASE", "points": 20}],
    )
    assert state["state"] == "CHASE"
    assert state["downstream_hint"] == "CHASE"


def test_oi_collapse_downgrades_hyper_state():
    state = classify_rotation_state(
        rotation_score=80,
        ignition_score=70,
        trigger_accepted=False,
        penalties=[{"type": "OI_COLLAPSE", "points": 10}],
    )
    assert state["state_before_penalty"] == "HYPER_ARMED"
    assert state["state"] == "ROTATION_WATCH"


def test_confidence_matches_sop_v11_reference():
    result = confidence(
        history_periods_available=4,
        sector_member_count=8,
        live_age_seconds=60,
    )
    assert result["confidence_score"] == 100.0
    assert result["confidence"] == "HIGH"

    stale = confidence(
        history_periods_available=4,
        sector_member_count=8,
        live_age_seconds=3600,
    )
    assert stale["live_conf"] == 0.10
    assert stale["confidence_score"] == 73.0
    assert stale["confidence"] == "MEDIUM"


def test_second_leg_state_is_separate_from_follower_lane():
    state = classify_rotation_state(
        rotation_score=90,
        ignition_score=80,
        trigger_accepted=True,
        leader_history=True,
    )
    assert state["state"] == "SECOND_LEG_WATCH"
    assert state["downstream_hint"] == "REACCELERATION_REQUALIFICATION"


def test_d1_evidence_contract_reuses_weighted_component_coverage_without_state_gate():
    from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
        evidence_coverage_contract,
    )

    rotation = rotation_potential({
        "sector_strength_score": 80,
        "trajectory_score": 80,
        "rs_acceleration_score": 80,
        "laggard_gap_score": 80,
        "oi_reservoir_score": None,
        "room_score": None,
        "base_structure_score": None,
    })
    ignition = ignition_now({
        "live_rs_score": None,
        "rank_velocity_score": 90,
        "volume_acceleration_score": 90,
        "oi_impulse_score": None,
        "immediate_buy_flow_score": None,
        "structure_trigger_score": None,
        "price_persistence_score": 90,
    })
    evidence = evidence_coverage_contract(
        rotation=rotation,
        ignition=ignition,
        trigger_accepted=None,
    )

    assert evidence["rotation_evidence_coverage"] == rotation["component_coverage"]
    assert evidence["ignition_evidence_coverage"] == ignition["component_coverage"]
    assert evidence["state_gate_applied"] is False
    assert "LIVE_RS_MISSING" in evidence["critical_evidence_flags"]
    assert "STRUCTURE_TRIGGER_MISSING" in evidence["critical_evidence_flags"]
    assert "ROOM_MISSING" in evidence["critical_evidence_flags"]
    assert "BASE_STRUCTURE_MISSING" in evidence["critical_evidence_flags"]
    assert "OI_RESERVOIR_MISSING" in evidence["critical_evidence_flags"]
    assert "OI_IMPULSE_MISSING" in evidence["critical_evidence_flags"]
    assert "IMMEDIATE_BUY_FLOW_MISSING" in evidence["critical_evidence_flags"]
    assert "TRIGGER_ACCEPTANCE_UNKNOWN" in evidence["critical_evidence_flags"]


def test_d1_known_rejected_trigger_is_flagged_but_not_a_new_state_gate():
    from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
        evidence_coverage_contract,
    )

    rotation = rotation_potential({k: 80 for k in ROTATION_WEIGHTS})
    ignition = ignition_now({k: 80 for k in IGNITION_WEIGHTS})
    evidence = evidence_coverage_contract(
        rotation=rotation,
        ignition=ignition,
        trigger_accepted=False,
    )

    assert evidence["rotation_evidence_coverage"] == 1.0
    assert evidence["ignition_evidence_coverage"] == 1.0
    assert evidence["critical_evidence_flags"] == [
        "STRUCTURE_TRIGGER_NOT_ACCEPTED"
    ]
    assert evidence["state_gate_applied"] is False


def test_d2_ignition_ready_gate_requires_exact_true_boolean():
    from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
        ignition_ready_gate,
    )

    accepted = ignition_ready_gate(trigger_accepted=True, penalties=[])
    rejected = ignition_ready_gate(trigger_accepted=False, penalties=[])
    unknown = ignition_ready_gate(trigger_accepted=None, penalties=[])
    truthy_string = ignition_ready_gate(trigger_accepted="true", penalties=[])

    assert accepted == {
        "passed": True,
        "reason": "STRUCTURE_ACCEPTED",
        "required_trigger_accepted": True,
    }
    assert rejected["passed"] is False
    assert rejected["reason"] == "STRUCTURE_TRIGGER_NOT_ACCEPTED"
    assert unknown["passed"] is False
    assert unknown["reason"] == "STRUCTURE_TRIGGER_UNKNOWN"
    assert truthy_string["passed"] is False
    assert truthy_string["reason"] == "STRUCTURE_TRIGGER_UNKNOWN"


def test_d2_high_scores_cannot_be_ignition_ready_without_exact_structure_acceptance():
    for trigger in (False, None, "true", 1):
        state = classify_rotation_state(
            rotation_score=95.0,
            ignition_score=95.0,
            trigger_accepted=trigger,
            penalties=[],
        )
        assert state["state"] != "IGNITION_READY"
        assert state["ignition_ready_gate"]["passed"] is False

    accepted = classify_rotation_state(
        rotation_score=95.0,
        ignition_score=95.0,
        trigger_accepted=True,
        penalties=[],
    )
    assert accepted["state"] == "IGNITION_READY"
    assert accepted["ignition_ready_gate"]["passed"] is True
    assert accepted["ignition_ready_gate"]["reason"] == "STRUCTURE_ACCEPTED"


def test_d2_failed_breakout_and_reclaim_force_wait_reclaim_even_with_accepted_trigger():
    for penalty_type in ("FAILED_BREAKOUT", "FAILED_RECLAIM"):
        state = classify_rotation_state(
            rotation_score=95.0,
            ignition_score=95.0,
            trigger_accepted=True,
            penalties=[{"type": penalty_type, "points": 10}],
        )
        assert state["state"] == "ROTATION_WATCH"
        assert state["downstream_hint"] == "WAIT_RECLAIM"
        assert state["ignition_ready_gate"]["passed"] is False
        assert state["ignition_ready_gate"]["reason"] == penalty_type


def test_d3_hyper_armed_gate_requires_60pct_ignition_coverage_and_live_rs():
    from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
        HYPER_ARMED_MIN_IGNITION_EVIDENCE_COVERAGE,
        hyper_armed_evidence_gate,
    )

    assert HYPER_ARMED_MIN_IGNITION_EVIDENCE_COVERAGE == 0.60

    passed = hyper_armed_evidence_gate(
        state="HYPER_ARMED",
        ignition_evidence_coverage=0.60,
        critical_evidence_flags=["ROOM_MISSING"],
    )
    assert passed["applied"] is True
    assert passed["passed"] is True
    assert passed["state_after_gate"] == "HYPER_ARMED"

    low_coverage = hyper_armed_evidence_gate(
        state="HYPER_ARMED",
        ignition_evidence_coverage=0.59,
        critical_evidence_flags=[],
    )
    assert low_coverage["passed"] is False
    assert low_coverage["state_after_gate"] == "PRE_HYPER_WATCH"
    assert (
        "IGNITION_EVIDENCE_COVERAGE_BELOW_MINIMUM"
        in low_coverage["reasons"]
    )

    no_live_rs = hyper_armed_evidence_gate(
        state="HYPER_ARMED",
        ignition_evidence_coverage=0.80,
        critical_evidence_flags=["LIVE_RS_MISSING"],
    )
    assert no_live_rs["passed"] is False
    assert no_live_rs["state_after_gate"] == "PRE_HYPER_WATCH"
    assert "LIVE_RS_MISSING" in no_live_rs["reasons"]


def test_d3_hyper_gate_is_not_applied_to_ignition_ready():
    from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
        hyper_armed_evidence_gate,
    )

    gate = hyper_armed_evidence_gate(
        state="IGNITION_READY",
        ignition_evidence_coverage=0.45,
        critical_evidence_flags=["LIVE_RS_MISSING"],
    )

    assert gate["applied"] is False
    assert gate["passed"] is None
    assert gate["state_after_gate"] == "IGNITION_READY"
