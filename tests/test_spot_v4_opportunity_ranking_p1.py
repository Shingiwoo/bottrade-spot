from __future__ import annotations

from screener_v33.spot_v4.ranking import (
    HIGH_PRIORITY,
    LOW_EDGE,
    MONITOR,
    as_dict,
    evaluate_opportunity,
)


def strong_row(**updates):
    row = {
        "persistent_acceptance": {"accepted_at": "2026-08-08T01:10:00+00:00"},
        "trigger_at": "2026-08-08T01:10:00+00:00",
        "trigger_valid": False,
        "entry_reference": 100.0,
        "prior_move_consumed_pct": 5.0,
        "volume_accel": 1.4,
        "volume_accel_min": 1.0,
        "local_chase_pct": 0.25,
        "local_chase_limit_pct": 2.5,
        "support_resistance": {
            "room_gate_pass": True,
            "nearest_resistance_room_pct": 10.0,
        },
        "execution_support": {
            "state": "EXECUTION_SUPPORT_SELECTED",
            "mode_risk_cap_pct": 4.0,
            "selected": {
                "source": "CONFIRMED_HIGHER_LOW_5M",
                "confirmed_at": "2026-08-08T01:05:00+00:00",
                "maturity_pass": True,
                "within_mode_risk_cap": True,
                "risk_pct": 1.9,
                "mode_risk_cap_pct": 4.0,
            },
        },
        "smc": {
            "execution_readiness_score": 4,
            "ready_direction_gate": {"passed": True},
        },
        "research_plan": {"invalid_below": 98.1, "tp1": 104.0, "failures": []},
    }
    row.update(updates)
    return row


def test_outcome_fields_cannot_change_score_or_tier() -> None:
    win = strong_row(
        ordered_tp1_replay={"state": "TP1_FIRST"},
        mfe_pct=25.0,
        mae_pct=-0.2,
        net_pnl=10.0,
    )
    loss = strong_row(
        ordered_tp1_replay={"state": "STOP_FIRST"},
        mfe_pct=0.2,
        mae_pct=-9.0,
        net_pnl=-10.0,
    )
    a = evaluate_opportunity(win)
    b = evaluate_opportunity(loss)
    assert a.score == b.score
    assert a.tier == b.tier
    assert as_dict(a)["outcome_fields_used"] == []


def test_strong_trigger_only_candidate_can_be_high_priority_but_not_ready() -> None:
    ranked = evaluate_opportunity(strong_row())
    assert ranked.lifecycle_state == "ARMED_WAIT_FINAL_TRIGGER"
    assert ranked.tier == HIGH_PRIORITY
    assert ranked.ready_created is False
    assert ranked.blockers == ("TRIGGER",)


def test_room_or_risk_safety_failure_caps_tier_at_monitor() -> None:
    room = strong_row(support_resistance={"room_gate_pass": False, "nearest_resistance_room_pct": 0.0, "inside_active_resistance": True})
    result = evaluate_opportunity(room)
    assert result.lifecycle_state == "WATCH_BLOCKED_SAFETY_GEOMETRY"
    assert result.tier in {MONITOR, LOW_EDGE}
    assert result.tier != HIGH_PRIORITY

    risk = strong_row(execution_support={
        "state": "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP",
        "mode_risk_cap_pct": 4.0,
        "selected": {},
        "candidates": [{"risk_pct": 5.5, "maturity_pass": True}],
    })
    result = evaluate_opportunity(risk)
    assert "RISK" in result.blockers
    assert result.tier in {MONITOR, LOW_EDGE}


def test_remaining_edge_below_four_percent_is_penalized() -> None:
    wide = evaluate_opportunity(strong_row(remaining_edge_pct=12.0))
    narrow = evaluate_opportunity(strong_row(remaining_edge_pct=2.0))
    assert wide.score > narrow.score
    assert "REMAINING_EDGE_BELOW_4" in narrow.reasons


def test_fresh_support_ranks_above_stale_support() -> None:
    fresh = evaluate_opportunity(strong_row())
    stale = strong_row()
    stale["execution_support"] = {
        **stale["execution_support"],
        "selected": {
            **stale["execution_support"]["selected"],
            "confirmed_at": "2026-08-07T23:00:00+00:00",
        },
    }
    stale_rank = evaluate_opportunity(stale)
    assert fresh.score > stale_rank.score
    assert fresh.support_age_minutes == 5.0
    assert stale_rank.support_age_minutes > 45.0


def test_insufficient_calibration_cannot_boost_score() -> None:
    base = evaluate_opportunity(strong_row())
    insufficient = evaluate_opportunity(strong_row(
        calibration_sample_size=5,
        calibration_status="INSUFFICIENT",
        calibration_tp1_rate=1.0,
        calibration_sl_first_rate=0.0,
    ))
    assert base.score == insufficient.score
    assert "CALIBRATION_NOT_BROAD_ENOUGH" in insufficient.reasons


def test_broad_prior_calibration_can_adjust_rank_without_ready_mutation() -> None:
    positive = evaluate_opportunity(strong_row(
        calibration_sample_size=40,
        calibration_status="SUFFICIENT",
        calibration_tp1_rate=0.70,
        calibration_sl_first_rate=0.25,
    ))
    negative = evaluate_opportunity(strong_row(
        calibration_sample_size=40,
        calibration_status="SUFFICIENT",
        calibration_tp1_rate=0.40,
        calibration_sl_first_rate=0.55,
    ))
    assert positive.score > negative.score
    assert positive.ready_created is False
    assert negative.ready_created is False
