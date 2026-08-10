from __future__ import annotations

from screener_v33.spot_v4.ranking_v2 import (
    EDGE_OPEN_UNBOUNDED,
    EDGE_STRUCTURAL_ROOM,
    as_dict,
    edge_provenance,
    evaluate_opportunity,
)


def base_row(**updates):
    row = {
        "persistent_acceptance": {"accepted_at": "2026-08-08T01:10:00+00:00"},
        "trigger_at": "2026-08-08T01:10:00+00:00",
        "trigger_valid": False,
        "entry_reference": 100.0,
        "prior_move_consumed_pct": 45.0,
        "volume_accel": 1.3,
        "volume_accel_min": 1.0,
        "local_chase_pct": 0.3,
        "local_chase_limit_pct": 2.5,
        "support_resistance": {
            "room_gate_pass": True,
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "nearest_resistance_room_pct": None,
        },
        "execution_support": {
            "state": "EXECUTION_SUPPORT_SELECTED",
            "selected": {
                "confirmed_at": "2026-08-08T01:05:00+00:00",
                "maturity_pass": True,
                "within_mode_risk_cap": True,
                "risk_pct": 1.8,
            },
        },
        "smc": {"execution_readiness_score": 4, "ready_direction_gate": {"passed": True}},
        "research_plan": {
            "invalid_below": 98.2,
            "tp1": 104.0,
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "failures": [],
        },
    }
    row.update(updates)
    return row


def test_open_room_does_not_use_tp1_as_remaining_structural_edge() -> None:
    row = base_row()
    ranked = evaluate_opportunity(row)
    payload = as_dict(ranked, source_row=row)
    assert payload["remaining_edge_provenance"] == EDGE_OPEN_UNBOUNDED
    assert payload["open_room_unbounded"] is True
    assert payload["canonical_tp1_distance_pct"] == 4.0
    assert payload["remaining_edge_pct"] is None
    assert "REMAINING_EDGE_GE_4" not in payload["reasons"]


def test_finite_room_remains_structural_edge() -> None:
    row = base_row(
        support_resistance={
            "room_gate_pass": True,
            "room_state": "PASS",
            "nearest_resistance_room_pct": 7.5,
        }
    )
    ranked = evaluate_opportunity(row)
    payload = as_dict(ranked, source_row=row)
    assert edge_provenance(row) == EDGE_STRUCTURAL_ROOM
    assert payload["remaining_edge_pct"] == 7.5
    assert payload["open_room_unbounded"] is False


def test_explicit_pre_entry_edge_is_preserved_even_with_open_room() -> None:
    row = base_row(remaining_edge_pct=18.0)
    ranked = evaluate_opportunity(row)
    payload = as_dict(ranked, source_row=row)
    assert payload["remaining_edge_pct"] == 18.0
    assert payload["remaining_edge_provenance"] == "EXPLICIT_PRE_ENTRY_EDGE"


def test_outcome_fields_still_do_not_affect_v2_score() -> None:
    win = base_row(ordered_tp1_replay={"state": "TP1_FIRST"}, mfe_pct=30.0)
    loss = base_row(ordered_tp1_replay={"state": "STOP_FIRST"}, mfe_pct=0.2)
    a = evaluate_opportunity(win)
    b = evaluate_opportunity(loss)
    assert a.score == b.score
    assert a.tier == b.tier


def test_v2_never_creates_ready() -> None:
    ranked = evaluate_opportunity(base_row())
    assert ranked.ready_created is False
