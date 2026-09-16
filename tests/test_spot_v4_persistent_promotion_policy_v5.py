from __future__ import annotations

from screener_v33.spot_v4.promotion import (
    ARMED_WAIT_FINAL_TRIGGER,
    CANONICAL_READY,
    TERMINAL_WAIT_REARM,
    WATCH_ACCEPTED_CONFIRMATION_PENDING,
    WATCH_BLOCKED_SAFETY_GEOMETRY,
    WATCH_STRUCTURE_FORMING,
    arbitrate_family,
    evaluate_promotion,
)


def safe_row(**updates):
    row = {
        "persistent_acceptance": {"accepted_at": "2026-08-08T01:00:00+00:00"},
        "trigger_valid": False,
        "support_resistance": {"room_gate_pass": True},
        "execution_support": {
            "state": "EXECUTION_SUPPORT_SELECTED",
            "mode_risk_cap_pct": 4.0,
            "selected": {
                "maturity_pass": True,
                "within_mode_risk_cap": True,
                "risk_pct": 2.0,
                "mode_risk_cap_pct": 4.0,
            },
        },
        "smc": {"ready_direction_gate": {"passed": True}},
        "local_chase_pct": 0.5,
        "local_chase_limit_pct": 2.5,
        "research_plan": {"invalid_below": 98.0, "failures": []},
        "trigger_at": "2026-08-08T01:00:00+00:00",
    }
    row.update(updates)
    return row


def test_acceptance_only_becomes_armed_not_ready() -> None:
    decision = evaluate_promotion(safe_row())
    assert decision.state == ARMED_WAIT_FINAL_TRIGGER
    assert decision.armed is True
    assert decision.canonical_ready is False
    assert decision.ready_created_by_acceptance is False
    assert decision.blockers == ("TRIGGER",)


def test_canonical_ready_is_immutable() -> None:
    decision = evaluate_promotion(safe_row(status="READY_SIGNAL"))
    assert decision.state == CANONICAL_READY
    assert decision.canonical_ready is True
    assert decision.blockers == ()


def test_finite_room_is_observational_but_inside_resistance_or_risk_stays_blocked() -> None:
    finite_room_only = safe_row(support_resistance={"room_gate_pass": False, "inside_active_resistance": False})
    finite_result = evaluate_promotion(finite_room_only)
    assert finite_result.state == ARMED_WAIT_FINAL_TRIGGER
    assert "ROOM" not in finite_result.safety_blockers

    inside = safe_row(support_resistance={"room_gate_pass": False, "inside_active_resistance": True})
    inside_result = evaluate_promotion(inside)
    assert inside_result.state == WATCH_BLOCKED_SAFETY_GEOMETRY
    assert "ROOM" in inside_result.safety_blockers

    risk = safe_row(execution_support={
        "state": "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP",
        "mode_risk_cap_pct": 4.0,
        "selected": {},
        "candidates": [{"risk_pct": 5.2, "maturity_pass": True}],
    })
    result = evaluate_promotion(risk)
    assert result.state == WATCH_BLOCKED_SAFETY_GEOMETRY
    assert "RISK" in result.safety_blockers


def test_smc_pending_is_not_armed_final_trigger() -> None:
    result = evaluate_promotion(safe_row(smc={"ready_direction_gate": {"passed": False}}))
    assert result.state == WATCH_ACCEPTED_CONFIRMATION_PENDING
    assert set(result.blockers) == {"SMC", "TRIGGER"}


def test_no_acceptance_remains_structure_watch() -> None:
    result = evaluate_promotion(safe_row(persistent_acceptance=None))
    assert result.state == WATCH_STRUCTURE_FORMING


def test_terminal_waits_for_new_rearm_generation() -> None:
    result = evaluate_promotion(safe_row(status="STOP_FIRST"))
    assert result.state == TERMINAL_WAIT_REARM
    assert result.canonical_ready is False


def test_family_arbitration_never_displaces_canonical_ready() -> None:
    rows = [
        {**safe_row(), "generation_number": 2, "trigger_at": "2026-08-08T02:00:00+00:00"},
        {**safe_row(status="READY_SIGNAL"), "generation_number": 1, "trigger_at": "2026-08-08T01:00:00+00:00"},
        {**safe_row(), "generation_number": 3, "trigger_at": "2026-08-08T03:00:00+00:00"},
    ]
    report = arbitrate_family(rows)
    assert report["active_generation_identity"] == 1
    assert report["canonical_ready_count"] == 1
    assert report["acceptance_created_ready_count"] == 0
