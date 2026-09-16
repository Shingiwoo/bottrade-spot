from __future__ import annotations

from screener_v33.spot_v4.generation_rearm_v2 import (
    V4_ARMED_SHADOW,
    V4_BLOCKED_CURRENT_GENERATION,
    V4_READY_CANDIDATE_SHADOW,
    V4_WAIT_FRESH_GENERATION,
    append_blocker_snapshot,
    evaluate_fresh_generation_rearm,
    make_blocker_snapshot,
)


def prior(**updates):
    row = {
        "generation_id": "SG-old",
        "state": "WATCH_BLOCKED_SAFETY_GEOMETRY",
        "blocked_at": "2026-08-08T06:00:00+00:00",
        "blockers": ["NEAREST_RESISTANCE_ROOM_BELOW_MIN", "CVD_BEARISH_DIVERGENCE"],
    }
    row.update(updates)
    return row


def fresh(**updates):
    row = {
        "generation_id": "SG-new",
        "evaluated_at": "2026-08-08T07:00:00+00:00",
        "trigger_at": "2026-08-08T06:55:00+00:00",
        "fresh_structure": True,
        "fresh_base": True,
        "higher_low": True,
        "ema13_hold_15m": 4,
        "continuation_trigger_v2": True,
        "opposing_volume_contracting": True,
        "trigger_valid": True,
        "room_recomputed": True,
        "room_recomputed_at": "2026-08-08T06:56:00+00:00",
        "room_generation_id": "SG-new",
        "room_valid": True,
        "room_pct": 5.25,
        "support_valid": True,
        "support_mature": True,
        "risk_valid": True,
        "stop_safety_valid": True,
        "smc_valid": True,
        "chase_valid": True,
        "data_fresh": True,
        "market_guard_valid": True,
        "cvd_bearish_divergence": False,
    }
    row.update(updates)
    return row


def test_old_room_and_cvd_blockers_do_not_poison_fresh_generation() -> None:
    decision = evaluate_fresh_generation_rearm(prior(), fresh())
    assert decision.applicable is True
    assert decision.qualified is True
    assert decision.state == V4_READY_CANDIDATE_SHADOW
    assert decision.canonical_ready_created is False
    assert decision.execution_effect == "NONE"
    assert set(decision.cleared_prior_blockers) == {
        "NEAREST_RESISTANCE_ROOM_BELOW_MIN",
        "CVD_BEARISH_DIVERGENCE",
    }
    assert "PRIOR_ROOM_BLOCK_RECOMPUTED_ON_NEW_GENERATION" in decision.warnings


def test_finite_room_below_legacy_minimum_is_observational_on_fresh_generation() -> None:
    decision = evaluate_fresh_generation_rearm(prior(), fresh(room_pct=3.99))
    assert decision.qualified is True
    assert decision.state == V4_READY_CANDIDATE_SHADOW
    assert decision.room_recompute["room_distance_hard_gate"] is False
    assert decision.room_recompute["room_gate_policy"] == "INSIDE_ACTIVE_RESISTANCE_ONLY"
    assert decision.room_recompute["finite_room_observation"] == "FINITE_ROOM_BELOW_LEGACY_MINIMUM_OBSERVATIONAL"
    assert not any(item.startswith("ROOM_BELOW_MIN") for item in decision.blockers)


def test_missing_finite_room_is_observational_when_current_sr_is_explicitly_clear() -> None:
    decision = evaluate_fresh_generation_rearm(
        prior(),
        fresh(room_pct=None, inside_active_resistance=False),
    )
    assert decision.qualified is True
    assert decision.room_recompute["finite_room_observation"] == "FINITE_ROOM_MISSING_OBSERVATIONAL"


def test_inside_active_resistance_remains_hard_block_on_fresh_generation() -> None:
    decision = evaluate_fresh_generation_rearm(
        prior(),
        fresh(room_pct=8.0, inside_active_resistance=True, room_state="BLOCKED_INSIDE_ACTIVE_RESISTANCE"),
    )
    assert decision.qualified is False
    assert decision.state == V4_BLOCKED_CURRENT_GENERATION
    assert "ROOM_INSIDE_ACTIVE_RESISTANCE" in decision.blockers
    assert decision.room_recompute["room_distance_hard_gate"] is False


def test_stale_room_geometry_cannot_clear_prior_room_block() -> None:
    decision = evaluate_fresh_generation_rearm(
        prior(),
        fresh(
            room_recomputed=False,
            room_recomputed_at="2026-08-08T06:40:00+00:00",
        ),
    )
    assert decision.qualified is False
    assert "ROOM_RECOMPUTE_REQUIRED" in decision.blockers
    assert "ROOM_EVIDENCE_PREDATES_TRIGGER" in decision.blockers


def test_current_cvd_divergence_needs_fresh_recovery_confirmation() -> None:
    blocked = evaluate_fresh_generation_rearm(
        prior(blockers=["CVD_BEARISH_DIVERGENCE"]),
        fresh(cvd_bearish_divergence=True),
    )
    assert blocked.qualified is False
    assert "CVD_RECOVERY_CONFIRMATION_REQUIRED" in blocked.blockers

    recovered = evaluate_fresh_generation_rearm(
        prior(blockers=["CVD_BEARISH_DIVERGENCE"]),
        fresh(
            cvd_bearish_divergence=True,
            buy_volume_acceleration=True,
            price_acceptance=True,
        ),
    )
    assert recovered.qualified is True
    assert recovered.state == V4_READY_CANDIDATE_SHADOW
    assert "PRIOR_CVD_BLOCK_NOT_INHERITED_WITH_FRESH_CONFIRMATION" in recovered.warnings


def test_safe_generation_waiting_only_for_final_trigger_is_shadow_armed() -> None:
    decision = evaluate_fresh_generation_rearm(prior(), fresh(trigger_valid=False))
    assert decision.qualified is False
    assert decision.state == V4_ARMED_SHADOW
    assert decision.blockers == ("TRIGGER_CONFIRMATION_REQUIRED",)
    assert decision.canonical_ready_created is False


def test_same_generation_cannot_reset_its_own_blockers() -> None:
    decision = evaluate_fresh_generation_rearm(prior(), fresh(generation_id="SG-old", room_generation_id="SG-old"))
    assert decision.qualified is False
    assert decision.state == V4_WAIT_FRESH_GENERATION
    assert "NEW_GENERATION_REQUIRED" in decision.blockers
    assert decision.cleared_prior_blockers == ()


def test_evidence_must_be_newer_than_prior_block() -> None:
    decision = evaluate_fresh_generation_rearm(
        prior(blocked_at="2026-08-08T08:00:00+00:00"),
        fresh(evaluated_at="2026-08-08T07:00:00+00:00"),
    )
    assert decision.qualified is False
    assert decision.state == V4_WAIT_FRESH_GENERATION
    assert "CURRENT_EVIDENCE_NOT_NEWER_THAN_PRIOR_BLOCK" in decision.blockers


def test_blocker_snapshots_are_append_only_and_stage_scoped() -> None:
    first = make_blocker_snapshot(
        generation_id="SG-1",
        stage="DISCOVERY",
        observed_at="2026-08-08T06:00:00+00:00",
        blockers=["EMA13_HOLD_FAILED"],
    )
    second = make_blocker_snapshot(
        generation_id="SG-1",
        stage="ARMED",
        observed_at="2026-08-08T06:30:00+00:00",
        blockers=["NEAREST_RESISTANCE_ROOM_BELOW_MIN"],
    )
    history = append_blocker_snapshot((), first)
    history = append_blocker_snapshot(history, second)
    history = append_blocker_snapshot(history, first)
    assert len(history) == 2
    assert history[0]["primary_blocker"] == "EMA13_HOLD_FAILED"
    assert history[1]["primary_blocker"] == "NEAREST_RESISTANCE_ROOM_BELOW_MIN"
    assert history[0]["snapshot_id"] != history[1]["snapshot_id"]


def test_legacy_finite_positive_room_is_observational_without_explicit_inside_marker() -> None:
    current = fresh(room_pct=0.7)
    current.pop("inside_active_resistance", None)
    current["room_valid"] = False
    decision = evaluate_fresh_generation_rearm(prior(), current)
    assert decision.qualified is True
    assert decision.room_recompute["finite_room_observation"] == "FINITE_ROOM_BELOW_LEGACY_MINIMUM_OBSERVATIONAL"


def test_legacy_zero_room_without_explicit_inside_marker_fails_closed() -> None:
    current = fresh(room_pct=0.0)
    current.pop("inside_active_resistance", None)
    current["room_valid"] = False
    decision = evaluate_fresh_generation_rearm(prior(), current)
    assert decision.qualified is False
    assert "ROOM_STATE_UNVERIFIED_CURRENT_GENERATION" in decision.blockers
