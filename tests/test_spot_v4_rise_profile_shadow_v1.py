from __future__ import annotations

from copy import deepcopy

from screener_v33.spot_v4.rise_profile_shadow import (
    PROFILE_ENTRY_MODEL,
    classify_decision_profile,
    profile_contract,
    realized_move_bucket,
    realized_outcome_profile,
)


def facts(**overrides):
    row = {
        "detection_id": "DET-TEST",
        "symbol": "TESTUSDT",
        "detection_at": "2026-09-05T06:30:00+00:00",
        "fill_move_pct": 1.0,
        "ema5_hold": 4,
        "ema15_hold": 2,
        "higher_low_5m": True,
        "above_ema13_5m": True,
        "dist_ema13_5m_pct": 0.2,
        "vs_prev1h_high_pct": -0.5,
        "vs_prev4h_high_pct": -1.0,
        "macro_available": True,
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        "btc_stress_state": "NORMAL",
        "coin_ret_15m_pct": 1.0,
        "coin_ret_1h_pct": 2.0,
        "coin_ret_4h_pct": 2.0,
        "rs_15m_vs_btc_pp": 2.0,
        "rs_1h_vs_btc_pp": 4.0,
        "rs_4h_vs_btc_pp": 3.5,
        "usdt_d_delta_1h_pp": -0.1,
        "usdt_d_delta_4h_pp": -0.2,
    }
    row.update(overrides)
    return row


def test_fast_explosive_without_swing_persistence():
    result = classify_decision_profile(facts(ema15_hold=2, rs_4h_vs_btc_pp=3.5))
    assert result["primary_profile"] == "FAST_EXPLOSIVE"
    assert result["entry_model"] == "CURRENT_OR_SHALLOW_RETEST"
    assert "FAST_MOMENTUM" in result["matched_strategy_cells"]
    assert result["selection_uses_outcome"] is False


def test_pullback_profile_maps_to_pullback_entry_model():
    result = classify_decision_profile(
        facts(
            ema15_hold=4,
            rs_1h_vs_btc_pp=1.5,
            rs_4h_vs_btc_pp=2.5,
            coin_ret_1h_pct=-0.2,
            coin_ret_4h_pct=-0.2,
            vs_prev1h_high_pct=-5.0,
            vs_prev4h_high_pct=-8.0,
        )
    )
    assert result["primary_profile"] == "PULLBACK_EXPANSION"
    assert result["entry_model"] == "PENDING_PULLBACK_OR_RECLAIM"


def test_continuation_trend_can_be_primary_without_swing_match():
    result = classify_decision_profile(
        facts(
            ema15_hold=10,
            rs_1h_vs_btc_pp=1.0,
            rs_4h_vs_btc_pp=3.5,
            coin_ret_1h_pct=-0.2,
            coin_ret_4h_pct=-1.0,
            dist_ema13_5m_pct=5.0,
            vs_prev1h_high_pct=-5.0,
            vs_prev4h_high_pct=-10.0,
        )
    )
    assert result["primary_profile"] == "CONTINUATION_TREND"
    assert result["entry_model"] == "RETEST_OR_EMA_ACCEPTANCE"


def test_major_mover_requires_persistent_swing_strength():
    result = classify_decision_profile(
        facts(
            ema15_hold=12,
            ema5_hold=12,
            rs_1h_vs_btc_pp=4.5,
            rs_4h_vs_btc_pp=5.5,
            coin_ret_4h_pct=6.0,
        )
    )
    assert result["primary_profile"] == "MAJOR_MOVER_CANDIDATE"
    assert result["profile_confidence"] == "HIGH"
    assert result["entry_model"] == "BASE_BREAK_RETEST_WITH_RUNNER"
    assert "SWING_MOMENTUM" in result["matched_strategy_cells"]
    assert "SWING_TREND_FOLLOWING" in result["matched_strategy_cells"]


def test_no_edge_is_explicit_and_never_forces_signal():
    result = classify_decision_profile(
        facts(
            above_ema13_5m=False,
            ema5_hold=0,
            ema15_hold=0,
            rs_1h_vs_btc_pp=-1.0,
            rs_4h_vs_btc_pp=-1.0,
            coin_ret_1h_pct=-2.0,
            coin_ret_4h_pct=-4.0,
            dist_ema13_5m_pct=-8.0,
            vs_prev1h_high_pct=-10.0,
            vs_prev4h_high_pct=-15.0,
        )
    )
    assert result["primary_profile"] == "NO_EDGE_UNCLASSIFIED"
    assert result["entry_model"] == "NO_SIGNAL"
    assert result["profile_confidence"] == "NONE"


def test_outcome_fields_cannot_change_decision_profile():
    base = facts(ema15_hold=2, rs_4h_vs_btc_pp=3.5)
    contaminated = deepcopy(base)
    contaminated.update({"mfe_pct": 100.0, "mae_pct": -0.1, "terminal": True})
    assert classify_decision_profile(base) == classify_decision_profile(contaminated)


def test_realized_buckets_are_exclusive():
    assert realized_move_bucket(1.99) == "LT_2"
    assert realized_move_bucket(2.0) == "MOVE_2_4"
    assert realized_move_bucket(4.0) == "MOVE_4_8"
    assert realized_move_bucket(8.0) == "MOVE_8_20"
    assert realized_move_bucket(20.0) == "MOVE_20_50"
    assert realized_move_bucket(50.0) == "MOVE_50_PLUS"


def test_realized_outcome_labels_dominance_but_is_evaluation_only():
    winner = realized_outcome_profile({"mfe_pct": 6.0, "mae_pct": -1.5, "terminal": True})
    loser = realized_outcome_profile({"mfe_pct": 1.0, "mae_pct": -4.0, "terminal": True})
    assert winner["excursion_dominance"] == "UPSIDE_DOMINANT"
    assert winner["hit_4"] is True
    assert winner["evaluation_only"] is True
    assert loser["excursion_dominance"] == "DOWNSIDE_DOMINANT"
    assert loser["hit_4"] is False


def test_contract_has_no_execution_or_delivery_mutation():
    contract = profile_contract()
    assert contract["execution_effect"] == "NONE"
    assert contract["profile_assignment_uses_outcome"] is False
    assert contract["realized_profile_role"] == "EVALUATION_ONLY"
    assert contract["market_fetch"] == "NO"
    assert contract["ready_mutation"] is False
    assert contract["strategy_mutation"] is False
    assert contract["telegram_mutation"] is False
    assert contract["paper_mutation"] is False
    assert contract["live_order_change"] is False
    assert PROFILE_ENTRY_MODEL["NO_EDGE_UNCLASSIFIED"] == "NO_SIGNAL"
