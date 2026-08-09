from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.calibration import ForwardMoverDenominator, MovementBucketCalibrator
from screener_v33.spot_v4.contracts import (
    arbitrate_active_generation,
    continuation_acceptance_proxy,
    evaluate_post_terminal_rearm,
    ready_to_executable_attribution,
    stable_generation_id,
    stable_lineage_id,
    stable_plan_snapshot_id,
)
from screener_v33.spot_v4.lifecycle import (
    exact_lifecycle_bars,
    promotion_gate,
    replay_staged_profit_lock,
    score_spot_net_pnl,
    track_milestones,
)
from screener_v33.spot_v4.targets import (
    build_adaptive_target_ladder,
    post_fill_rr_revalidation,
    target_profile,
)


def ts(minutes: int = 0) -> str:
    return (datetime(2026, 8, 8, 0, 0, tzinfo=UTC) + timedelta(minutes=minutes)).isoformat()


def test_stable_lineage_generation_and_plan_identity_are_separate() -> None:
    lineage = stable_lineage_id(symbol="TUTUSDT", origin_id="TUT-MACRO-1", origin_at=ts())
    generation_a = stable_generation_id(
        lineage_id=lineage,
        trigger_at=ts(30),
        event="BOS_LONG",
        breakout_level=0.03,
        structural_pivot=0.029,
    )
    generation_b = stable_generation_id(
        lineage_id=lineage,
        trigger_at=ts(60),
        event="BOS_LONG",
        breakout_level=0.035,
        structural_pivot=0.033,
    )
    assert lineage.startswith("SL-")
    assert generation_a != generation_b
    plan_a = stable_plan_snapshot_id(generation_id=generation_a, entry=0.03002, invalid=0.02889, tp1=0.03227)
    plan_b = stable_plan_snapshot_id(generation_id=generation_a, entry=0.03010, invalid=0.02889, tp1=0.03227)
    assert plan_a != plan_b


def test_continuation_acceptance_proxy_requires_full_composite() -> None:
    accepted = continuation_acceptance_proxy(
        {
            "continuation_trigger_v2": True,
            "structural_pullback": True,
            "ema13_hold_5m": 4,
            "opposing_volume_contracting": True,
        }
    )
    assert accepted["proxy_qualified"] is True
    assert accepted["accepted_for_rearm_shadow"] is True
    rejected = continuation_acceptance_proxy(
        {
            "continuation_trigger_v2": True,
            "structural_pullback": True,
            "ema13_hold_5m": 3,
            "opposing_volume_contracting": True,
        }
    )
    assert rejected["accepted_for_rearm_shadow"] is False


def test_post_terminal_rearm_allows_fresh_generation_without_blacklisting_symbol() -> None:
    decision = evaluate_post_terminal_rearm(
        side="LONG",
        prior_terminal_at=ts(0),
        evaluated_at=ts(30),
        prior_generation_id="SG-OLD",
        new_generation_id="SG-NEW",
        acceptance_evidence={
            "continuation_trigger_v2": True,
            "structural_pullback": True,
            "ema13_hold_15m": 4,
            "opposing_volume_contracting": True,
        },
        fresh_structure=True,
        structural_reset=True,
        room_valid=True,
        geometry_valid=True,
        stop_safety_valid=True,
        late_chase=False,
        cooldown_seconds=900,
        current_execution_state="READY",
        executable_shadow=True,
    )
    assert decision.qualified is True
    assert decision.state == "SECOND_IMPULSE_READY_EXECUTABLE"
    blocked = evaluate_post_terminal_rearm(
        side="LONG",
        prior_terminal_at=ts(0),
        evaluated_at=ts(30),
        prior_generation_id="SG-OLD",
        new_generation_id="SG-NEW",
        acceptance_evidence={"acceptance_confirmed": True},
        fresh_structure=True,
        structural_reset=True,
        room_valid=False,
        geometry_valid=True,
        stop_safety_valid=True,
        late_chase=False,
    )
    assert blocked.qualified is False
    assert "ROOM_REVALIDATION_REQUIRED" in blocked.blockers


def test_ready_executability_attribution_preserves_blocker_groups() -> None:
    row = {
        "execution_state": "READY",
        "executable_shadow": False,
        "blockers": ["ROOM_GATE:TP1_R_BELOW_MIN", "STALE_MARKET_DATA"],
    }
    result = ready_to_executable_attribution(row)
    assert result["ready"] is True
    assert result["classification"] == "READY_BLOCKED_DATA"
    assert set(result["blocker_groups"]) == {"ROOM", "DATA"}
    assert result["fail_two_gate_groups"] is True


def test_generation_family_arbitration_exposes_one_effective_active() -> None:
    result = arbitrate_active_generation(
        [
            {"generation_id": "G1", "state": "SECOND_IMPULSE_ARMED", "trigger_at": ts(10)},
            {"generation_id": "G2", "state": "SECOND_IMPULSE_READY_SHADOW", "trigger_at": ts(20)},
            {"generation_id": "G3", "state": "WAIT_NEW_STRUCTURE", "trigger_at": ts(30)},
        ]
    )
    assert result["effective_active_generation_count"] == 1
    assert result["active_generation_id"] == "G2"
    assert sum(item["effective_active_generation"] for item in result["generations"]) == 1


def test_forward_mover_denominator_records_stage_before_four_percent() -> None:
    denominator = ForwardMoverDenominator()
    item = denominator.register(episode_key="TUT-1", symbol="TUTUSDT", reference_price=100.0, at=ts())
    item.stage("DISCOVERED", ts(1))
    item.stage("ARMED", ts(3))
    item.sample(103.0, ts(4))
    item.sample(105.0, ts(5))
    item.sample(109.0, ts(10))
    assert item.classification() == "ARMED_BEFORE_4PCT"
    summary = denominator.summary()
    assert summary["mature_high_movers_8pct"] == 1


def test_movement_calibration_requires_breadth_before_high_confidence() -> None:
    rows = []
    for index in range(24):
        rows.append(
            {
                "episode_id": f"E{index}",
                "created_at": ts(index),
                "setup_family": "CONTINUATION_RECLAIM",
                "lane": "FAST",
                "market_regime": "RISK_ON",
                "trigger_freshness": "FRESH",
                "htf_location": "CLEAR",
                "prior_move_consumed_pct": 5.0,
                "mfe_pct": 14.0 + index / 100.0,
                "mae_pct": -1.0,
                "outcome": "TP1_FIRST" if index < 20 else "STOP_FIRST",
            }
        )
    calibrator = MovementBucketCalibrator(min_cell_n=20).fit(rows)
    scored = calibrator.annotate(
        {
            "setup_family": "CONTINUATION_RECLAIM",
            "lane": "FAST",
            "market_regime": "RISK_ON",
            "trigger_freshness": "FRESH",
            "htf_location": "CLEAR",
            "prior_move_consumed_pct": 5.0,
        }
    )
    assert scored["calibration_sample_size"] >= 20
    assert scored["remaining_edge_pct"] > 4.0
    assert scored["calibration_tp1_rate"] > 0.60


def _target_record() -> dict:
    return {
        "canonical_signal": {
            "entry_reference": 100.0,
            "invalid_below": 98.0,
            "targets": [104.0, 105.0, 112.0],
        },
        "atr_15m_pct": 2.0,
        "best_mode": "CONTINUATION_RECLAIM",
        "discovery_sources": ["TOP_GAINER"],
        "support_resistance": {
            "by_timeframe": {
                "1h": {
                    "zones": [
                        {"direction": "RESISTANCE", "state": "ACTIVE", "strength_score": 7, "bottom": 104.4, "top": 104.8},
                        {"direction": "RESISTANCE", "state": "ACTIVE", "strength_score": 8, "bottom": 120.0, "top": 121.0},
                        {"direction": "RESISTANCE", "state": "ACTIVE", "strength_score": 9, "bottom": 150.0, "top": 152.0},
                    ]
                }
            }
        },
    }


def test_adaptive_target_ladder_clusters_nearby_levels_and_preserves_tp1() -> None:
    record = _target_record()
    profile = target_profile(record)
    assert profile["profile"] == "LEADER"
    ladder = build_adaptive_target_ladder(record)
    assert ladder["valid"] is True
    assert ladder["canonical_tp1_preserved"] is True
    assert ladder["cluster_threshold_pct"] == 1.0
    assert ladder["target_count"] <= 10
    assert all(a["price"] < b["price"] for a, b in zip(ladder["targets"], ladder["targets"][1:]))


def test_post_fill_rr_revalidation_detects_fill_degradation() -> None:
    result = post_fill_rr_revalidation(fill=100.0, stop=98.0, tp1=101.0, tp2=102.0)
    assert result["valid"] is False
    assert any("POST_FILL_TP1_R_BELOW_MIN" in item for item in result["blockers"])
    assert any("POST_FILL_TP2_R_BELOW_MIN" in item for item in result["blockers"])


def _bar(open_min: int, close_min: int, high: float, low: float) -> dict:
    return {"open_time": ts(open_min), "close_time": ts(close_min), "high": high, "low": low}


def test_exact_lifecycle_join_excludes_fill_and_close_boundary_bars() -> None:
    bars = [
        _bar(0, 1, 110, 90),
        _bar(1, 2, 103, 99),
        _bar(2, 3, 105, 101),
        _bar(3, 4, 120, 80),
    ]
    exact = exact_lifecycle_bars(bars, opened_at=ts(1), closed_at=ts(3))
    assert len(exact) == 2
    assert max(row["high"] for row in exact) == 105


def test_milestone_tracker_preserves_same_bar_ambiguity() -> None:
    bars = [_bar(1, 2, 105, 97)]
    result = track_milestones(
        entry=100,
        stop=98,
        targets=[{"price": 104.0, "level": 1}],
        bars=bars,
    )
    assert result["highest_tp_hit"] == 1
    assert result["same_bar_target_stop_ambiguity_count"] == 1


def test_staged_profit_lock_activates_only_on_next_bar() -> None:
    bars = [
        _bar(1, 2, 104.5, 99.5),
        _bar(2, 3, 104.2, 101.5),
    ]
    result = replay_staged_profit_lock(
        entry=100,
        stop=98,
        targets=[{"price": 104.0, "level": 1}],
        bars=bars,
        policy="HALF_REACHED_R_LOCK",
    )
    assert result["state"] == "LOCK_TRIGGERED"
    assert result["exit_bar_index"] == 1
    assert result["exit_price"] == 102.0


def test_spot_net_pnl_and_forward_only_promotion_gate() -> None:
    scored = score_spot_net_pnl(entry=100, exit_price=104, notional=1000, fee_rate=0.001, actual_net_pnl=10)
    assert scored["scored"] is True
    assert scored["net_pnl"] > 10
    historical = [{**scored, "cohort_provenance": "HISTORICAL_POST_CLOSE_FIXTURE"} for _ in range(100)]
    assert promotion_gate(historical)["decision"].startswith("HOLD_")
    forward = [{**scored, "cohort_provenance": "FORWARD_PRE_ENTRY_FROZEN"} for _ in range(50)]
    gate = promotion_gate(forward)
    assert gate["decision"] == "CANDIDATE_FOR_SEPARATE_PAPER_SHADOW_PROMOTION"
