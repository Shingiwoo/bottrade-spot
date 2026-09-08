from __future__ import annotations

from screener_v33.spot_v4.profile_exit_policy_forensic_v1 import (
    causal_profile_key,
    movement_profile,
    replay_policy,
    select_causal_policy,
    train_causal_policy_selector,
)


def _bar(hour: int, *, high: float, low: float, close: float | None = None, op: float | None = None):
    return {
        "open_time": f"2026-09-01T{hour:02d}:00:00+00:00",
        "close_time": f"2026-09-01T{hour:02d}:05:00+00:00",
        "open": op if op is not None else close if close is not None else (high + low) / 2,
        "high": high,
        "low": low,
        "close": close if close is not None else (high + low) / 2,
    }


def _targets():
    return [
        {"level": 1, "price": 104.0},
        {"level": 2, "price": 108.0},
        {"level": 3, "price": 112.0},
    ]


def test_full_tp1_closes_100_percent_at_tp1():
    result = replay_policy(
        policy="A_FULL_TP1",
        entry=100,
        stop=95,
        targets=_targets(),
        bars=[_bar(1, high=104.5, low=99.0, close=104.0)],
        fee_rate=0.001,
    )
    assert result["valid"] is True
    assert result["highest_tp_reached"] == 1
    assert result["gross_return_pct"] == 4.0
    assert abs(result["net_return_pct"] - 3.796) < 1e-9


def test_60_20_20_keeps_original_stop_until_tp2_then_be_next_bar():
    result = replay_policy(
        policy="B_60_20_20",
        entry=100,
        stop=95,
        targets=_targets(),
        bars=[
            _bar(1, high=104.5, low=99.0, close=104.0),
            _bar(2, high=107.0, low=96.0, close=106.0),
            _bar(3, high=108.5, low=96.0, close=108.0),
            _bar(4, high=110.0, low=99.5, close=100.0),
        ],
        fee_rate=0.001,
    )
    assert result["highest_tp_reached"] == 2
    assert result["gross_return_pct"] == 4.0
    lock_events = [event for event in result["events"] if event["event"] == "LOCK_ACTIVATED"]
    assert lock_events and lock_events[0]["source_level"] == 2
    assert lock_events[0]["price"] == 100


def test_60_20_20_tp1_then_structural_stop_before_tp2():
    result = replay_policy(
        policy="B_60_20_20",
        entry=100,
        stop=95,
        targets=_targets(),
        bars=[
            _bar(1, high=104.5, low=99.0, close=104.0),
            _bar(2, high=106.0, low=94.5, close=95.0),
        ],
        fee_rate=0.001,
    )
    assert result["highest_tp_reached"] == 1
    assert abs(result["gross_return_pct"] - 0.4) < 1e-9
    assert result["net_return_pct"] > 0


def test_existing_lock_wins_over_same_bar_new_target():
    result = replay_policy(
        policy="B_60_20_20",
        entry=100,
        stop=95,
        targets=_targets(),
        bars=[
            _bar(1, high=104.5, low=99.0, close=104.0),
            _bar(2, high=108.5, low=96.0, close=108.0),
            _bar(3, high=113.0, low=99.0, close=111.0),
        ],
        fee_rate=0.001,
    )
    assert result["highest_tp_reached"] == 2
    assert result["same_bar_ambiguity_count"] == 1
    assert any(event["event"] == "STOP_TARGET_SAME_BAR_AMBIGUOUS" for event in result["events"])


def test_adaptive_equal_weight_ladder_uses_all_frozen_targets():
    result = replay_policy(
        policy="G_ADAPTIVE_TP_LADDER",
        entry=100,
        stop=95,
        targets=_targets(),
        bars=[
            _bar(1, high=104.5, low=99.0, close=104.0),
            _bar(2, high=108.5, low=100.0, close=108.0),
            _bar(3, high=112.5, low=104.0, close=112.0),
        ],
        fee_rate=0.0,
    )
    assert result["highest_tp_reached"] == 3
    assert abs(result["gross_return_pct"] - 8.0) < 1e-9


def test_management_independent_movement_profiles():
    assert movement_profile(canonical_outcome="STOP_FIRST", highest_tp_hit=0, mfe_pct=3, tp2_delay_hours=None) == "DIRECT_FAILURE"
    assert movement_profile(canonical_outcome="TP1_FIRST", highest_tp_hit=1, mfe_pct=5, tp2_delay_hours=None) == "TP1_ONLY_NO_FOLLOW_THROUGH"
    assert movement_profile(canonical_outcome="TP1_FIRST", highest_tp_hit=2, mfe_pct=9, tp2_delay_hours=3) == "SHORT_CONTINUATION"
    assert movement_profile(canonical_outcome="TP1_FIRST", highest_tp_hit=4, mfe_pct=18, tp2_delay_hours=3) == "MULTI_STAGE_RUNNER"
    assert movement_profile(canonical_outcome="TP1_FIRST", highest_tp_hit=3, mfe_pct=18, tp2_delay_hours=30) == "SWING_DELAYED_RUNNER"
    assert movement_profile(canonical_outcome="TP1_FIRST", highest_tp_hit=6, mfe_pct=35, tp2_delay_hours=30) == "MAJOR_EXPANSION"


def test_causal_profile_key_uses_only_tp1_known_features():
    assert causal_profile_key(
        target_profile="CONTINUATION",
        target_count=6,
        time_to_tp1_hours=0.5,
        pre_tp1_mae_r=0.4,
    ) == ("CONTINUATION", "DEPTH_6_10", "TP1_LE_1H", "MAE_LE_0_5R")


def test_hierarchical_causal_selector_falls_back_safely():
    key = ["CONTINUATION", "DEPTH_6_10", "TP1_LE_1H", "MAE_LE_0_5R"]
    rows = []
    for idx in range(6):
        rows.append({
            "canonical_outcome": "TP1_FIRST",
            "causal_profile_key": key,
            "policy_results": {
                "A_FULL_TP1": {"net_return_pct": 3.0},
                "B_60_20_20": {"net_return_pct": 5.0},
                "C_50_20_30": {"net_return_pct": 4.0},
                "D_40_30_30": {"net_return_pct": 3.5},
                "E_30_30_40": {"net_return_pct": 3.0},
                "F_20_20_60": {"net_return_pct": 2.0},
                "G_ADAPTIVE_TP_LADDER": {"net_return_pct": 4.5},
            },
        })
    model = train_causal_policy_selector(rows, prior_weight=2.0, min_specific_n=3)
    policy, level = select_causal_policy(model, key)
    assert policy == "B_60_20_20"
    assert level == "LEVEL_4"
    fallback, fallback_level = select_causal_policy(model, ["OTHER", "DEPTH_1_3", "TP1_GT_24H", "MAE_GT_1R"])
    assert fallback == "B_60_20_20"
    assert fallback_level == "GLOBAL"
