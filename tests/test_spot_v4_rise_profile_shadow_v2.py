from copy import deepcopy

from screener_v33.spot_v4.rise_profile_shadow_v2 import (
    classify_decision_profile_v2,
    profile_contract_v2,
)


def base(**overrides):
    row = {
        "detection_id": "DET-V2",
        "symbol": "TESTUSDT",
        "detection_at": "2026-09-05T07:00:00+00:00",
        "fill_move_pct": 0.0,
        "ema5_hold": 0,
        "ema15_hold": 0,
        "higher_low_5m": False,
        "above_ema13_5m": False,
        "dist_ema13_5m_pct": -1.0,
        "vs_prev1h_high_pct": -2.0,
        "vs_prev4h_high_pct": -2.0,
        "macro_available": True,
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        "btc_stress_state": "NEUTRAL",
        "coin_ret_15m_pct": 0.0,
        "coin_ret_1h_pct": 0.0,
        "coin_ret_4h_pct": 0.0,
        "rs_15m_vs_btc_pp": 0.0,
        "rs_1h_vs_btc_pp": 0.0,
        "rs_4h_vs_btc_pp": 0.0,
        "usdt_d_delta_1h_pp": -0.01,
        "usdt_d_delta_4h_pp": -0.02,
    }
    row.update(overrides)
    return row


def test_atm_like_deep_reset_is_reversal_ignition():
    result = classify_decision_profile_v2(base(
        fill_move_pct=-20.04,
        coin_ret_1h_pct=-18.06,
        coin_ret_4h_pct=-18.81,
        rs_1h_vs_btc_pp=-17.93,
        rs_4h_vs_btc_pp=-17.84,
        ema5_hold=0,
        ema15_hold=0,
        above_ema13_5m=False,
    ))
    assert result["primary_profile"] == "REVERSAL_IGNITION"
    assert result["entry_model"] == "MICRO_RECLAIM_BOS_SHALLOW_RETEST"
    assert result["v2_reclassified_from_v1_no_edge"] is True


def test_ankr_like_early_discovery_is_delayed_ignition():
    result = classify_decision_profile_v2(base(
        fill_move_pct=-0.76,
        ema5_hold=0,
        ema15_hold=1,
        higher_low_5m=True,
        above_ema13_5m=False,
        dist_ema13_5m_pct=0.19,
        vs_prev1h_high_pct=-9.20,
        vs_prev4h_high_pct=-9.20,
        coin_ret_1h_pct=-0.51,
        coin_ret_4h_pct=0.77,
        rs_1h_vs_btc_pp=-0.11,
        rs_4h_vs_btc_pp=0.97,
    ))
    assert result["primary_profile"] == "DELAYED_IGNITION"
    assert result["entry_model"] == "PERSISTENT_WATCH_ACCELERATION_RECLAIM_BOS_NEW_GEOMETRY"


def test_dcr_like_subthreshold_far_from_high_is_delayed_ignition():
    result = classify_decision_profile_v2(base(
        fill_move_pct=5.41,
        ema5_hold=3,
        ema15_hold=3,
        above_ema13_5m=True,
        higher_low_5m=False,
        dist_ema13_5m_pct=-4.84,
        vs_prev1h_high_pct=-5.07,
        vs_prev4h_high_pct=-5.85,
        coin_ret_1h_pct=0.70,
        coin_ret_4h_pct=1.27,
        rs_1h_vs_btc_pp=1.06,
        rs_4h_vs_btc_pp=1.35,
    ))
    assert result["primary_profile"] == "DELAYED_IGNITION"


def test_hive_medium_momentum_mapping_hole_closes_into_fast_explosive():
    result = classify_decision_profile_v2(base(
        fill_move_pct=3.96,
        ema5_hold=4,
        ema15_hold=1,
        above_ema13_5m=True,
        higher_low_5m=True,
        dist_ema13_5m_pct=-2.33,
        vs_prev1h_high_pct=-4.03,
        vs_prev4h_high_pct=-4.03,
        coin_ret_15m_pct=1.82,
        coin_ret_1h_pct=2.76,
        coin_ret_4h_pct=1.82,
        rs_15m_vs_btc_pp=1.69,
        rs_1h_vs_btc_pp=2.82,
        rs_4h_vs_btc_pp=3.23,
    ))
    assert "MEDIUM_MOMENTUM" in result["matched_strategy_cells"]
    assert result["primary_profile"] == "FAST_EXPLOSIVE"
    assert result["profile_subtype"] == "MEDIUM_MOMENTUM_DIRECT_MAP"


def test_not_like_persistent_structure_weak_rs_bridges_to_continuation():
    result = classify_decision_profile_v2(base(
        fill_move_pct=3.96,
        ema5_hold=7,
        ema15_hold=19,
        above_ema13_5m=True,
        higher_low_5m=True,
        dist_ema13_5m_pct=-3.32,
        vs_prev1h_high_pct=-5.39,
        coin_ret_1h_pct=2.42,
        coin_ret_4h_pct=3.16,
        rs_1h_vs_btc_pp=2.10,
        rs_4h_vs_btc_pp=2.63,
    ))
    assert result["primary_profile"] == "CONTINUATION_TREND"
    assert result["profile_subtype"] == "PERSISTENT_STRUCTURE_SUBTHRESHOLD_RS"


def test_anime_like_deeper_pullback_bridges_to_pullback_profile():
    result = classify_decision_profile_v2(base(
        fill_move_pct=3.03,
        ema5_hold=9,
        ema15_hold=3,
        above_ema13_5m=True,
        higher_low_5m=True,
        dist_ema13_5m_pct=-2.168,
        vs_prev1h_high_pct=-2.94,
        coin_ret_1h_pct=1.12,
        coin_ret_4h_pct=1.87,
        rs_1h_vs_btc_pp=1.34,
        rs_4h_vs_btc_pp=1.83,
    ))
    assert result["primary_profile"] == "PULLBACK_EXPANSION"
    assert result["profile_subtype"] == "DEEP_OR_DELAYED_PULLBACK"


def test_missing_rs_is_data_incomplete_not_no_edge():
    result = classify_decision_profile_v2(base(
        ema5_hold=27,
        ema15_hold=9,
        above_ema13_5m=True,
        higher_low_5m=True,
        rs_1h_vs_btc_pp=None,
        rs_4h_vs_btc_pp=None,
    ))
    assert result["primary_profile"] == "DATA_INCOMPLETE"
    assert result["entry_model"] == "NO_SIGNAL_DATA_INCOMPLETE"
    assert result["profile_confidence"] == "NONE"


def test_valid_v1_profile_is_preserved_exactly_as_control():
    result = classify_decision_profile_v2(base(
        ema5_hold=8,
        ema15_hold=2,
        above_ema13_5m=True,
        higher_low_5m=True,
        coin_ret_1h_pct=2.5,
        coin_ret_4h_pct=3.0,
        rs_1h_vs_btc_pp=4.0,
        rs_4h_vs_btc_pp=3.5,
    ))
    assert result["primary_profile"] == "FAST_EXPLOSIVE"
    assert result["profile_subtype"] == "V1_PRESERVED"
    assert result["v2_reclassified_from_v1_no_edge"] is False


def test_outcome_fields_cannot_change_v2_decision():
    facts = base(
        fill_move_pct=-20.0,
        coin_ret_1h_pct=-18.0,
        coin_ret_4h_pct=-19.0,
        ema5_hold=0,
        ema15_hold=0,
    )
    contaminated = deepcopy(facts)
    contaminated.update({"mfe_pct": 100.0, "mae_pct": -0.01, "terminal": True, "up_hits": {"50": "future"}})
    assert classify_decision_profile_v2(facts) == classify_decision_profile_v2(contaminated)


def test_contract_is_research_only_and_keeps_v1_control():
    contract = profile_contract_v2()
    assert contract["execution_effect"] == "NONE"
    assert contract["v1_valid_profiles_preserved"] is True
    assert contract["v1_no_edge_only_reclassification"] is True
    assert contract["data_incomplete_is_rise_profile"] is False
    assert contract["profile_assignment_uses_outcome"] is False
    assert contract["ready_mutation"] is False
    assert contract["paper_mutation"] is False
    assert contract["telegram_mutation"] is False
    assert contract["live_order_change"] is False
