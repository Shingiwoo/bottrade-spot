from copy import deepcopy
from datetime import UTC, datetime

from screener_v33.spot_v4.rise_profile_shadow_v3 import (
    classify_decision_profile_v3,
    profile_contract_v3,
)
from scripts.spot_v4_rise_profile_shadow_v3 import _macro_event_time_causal


def base(**overrides):
    row = {
        "detection_id": "DET-V3",
        "symbol": "TESTUSDT",
        "detection_at": "2026-09-06T00:00:00+00:00",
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
        "coin_ret_15m_pct": -0.2,
        "coin_ret_1h_pct": -0.5,
        "coin_ret_4h_pct": 0.2,
        "rs_15m_vs_btc_pp": 0.0,
        "rs_1h_vs_btc_pp": 0.0,
        "rs_4h_vs_btc_pp": 0.4,
        "usdt_d_delta_1h_pp": -0.01,
        "usdt_d_delta_4h_pp": -0.02,
    }
    row.update(overrides)
    return row


def test_tko_like_row_is_early_base_ignition():
    result = classify_decision_profile_v3(base(
        fill_move_pct=0.5964,
        ema5_hold=0,
        ema15_hold=0,
        above_ema13_5m=False,
        vs_prev1h_high_pct=-1.5656,
        coin_ret_1h_pct=-0.3929,
        rs_4h_vs_btc_pp=0.2760,
    ))
    assert result["primary_profile"] == "EARLY_BASE_IGNITION"
    assert result["profile_confidence"] == "LOW"
    assert result["entry_model"] == "PERSISTENT_BASE_WATCH_MICRO_RECLAIM_BOS_RETEST"
    assert result["v3_reclassified_from_v2_no_edge"] is True


def test_rsr_like_row_is_early_base_ignition():
    result = classify_decision_profile_v3(base(
        fill_move_pct=1.6517,
        vs_prev1h_high_pct=-3.8267,
        coin_ret_1h_pct=-0.8753,
        rs_4h_vs_btc_pp=0.9009,
    ))
    assert result["primary_profile"] == "EARLY_BASE_IGNITION"


def test_hot_like_row_is_early_base_ignition_even_under_stress_context():
    result = classify_decision_profile_v3(base(
        fill_move_pct=-0.2710,
        vs_prev1h_high_pct=-1.8617,
        coin_ret_1h_pct=-2.6596,
        rs_4h_vs_btc_pp=0.2099,
        btc_stress_state="STRESS",
        macro_regime="BTC_STRESS_USDTD_RISING",
    ))
    assert result["primary_profile"] == "EARLY_BASE_IGNITION"


def test_shell_like_later_mover_is_not_forced_into_new_profile():
    result = classify_decision_profile_v3(base(
        fill_move_pct=3.653,
        vs_prev1h_high_pct=-3.9474,
        coin_ret_1h_pct=-0.4405,
        rs_4h_vs_btc_pp=-0.4184,
    ))
    assert result["primary_profile"] == "NO_EDGE_UNCLASSIFIED"
    assert result["profile_subtype"] == "V3_STILL_NO_EDGE"


def test_lazi_like_negative_control_remains_no_edge():
    result = classify_decision_profile_v3(base(
        fill_move_pct=2.91,
        vs_prev1h_high_pct=-3.57,
        coin_ret_1h_pct=-0.51,
        rs_4h_vs_btc_pp=-0.38,
    ))
    assert result["primary_profile"] == "NO_EDGE_UNCLASSIFIED"


def test_existing_v2_profile_is_preserved():
    result = classify_decision_profile_v3(base(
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
    assert result["profile_subtype"] == "V2_PRESERVED"
    assert result["v3_reclassified_from_v2_no_edge"] is False


def test_v2_data_incomplete_is_preserved_by_classifier():
    result = classify_decision_profile_v3(base(
        rs_1h_vs_btc_pp=None,
        rs_4h_vs_btc_pp=None,
    ))
    assert result["primary_profile"] == "DATA_INCOMPLETE"
    assert result["profile_subtype"] == "V2_PRESERVED"


def test_outcome_fields_cannot_change_v3_decision():
    facts = base(fill_move_pct=0.5, coin_ret_1h_pct=-0.5, rs_4h_vs_btc_pp=0.4)
    contaminated = deepcopy(facts)
    contaminated.update({
        "mfe_pct": 100.0,
        "mae_pct": -0.01,
        "terminal": True,
        "up_hits": {"50": "future"},
    })
    assert classify_decision_profile_v3(facts) == classify_decision_profile_v3(contaminated)


def causal_macro(**overrides):
    row = {
        "context_complete": True,
        "relative_strength": {
            "relative_strength_complete": True,
            "coin_closed_bar_cutoff_at": "2026-09-06T00:04:59.999000+00:00",
        },
        "btc": {
            "btc_context_complete": True,
            "btc_closed_bar_cutoff_at": "2026-09-06T00:04:59.999000+00:00",
        },
        "usdt_d": {
            "usdt_d_sample_at": "2026-09-06T00:04:30+00:00",
        },
        "macro_observer_registered_at": "2026-09-06T00:11:00+00:00",
    }
    row.update(overrides)
    return row


def test_late_registered_macro_is_causal_when_source_timestamps_precede_detection():
    detection = datetime(2026, 9, 6, 0, 5, 10, tzinfo=UTC)
    assert _macro_event_time_causal(causal_macro(), detection) is True


def test_macro_with_post_detection_bar_is_rejected_as_lookahead():
    detection = datetime(2026, 9, 6, 0, 5, 10, tzinfo=UTC)
    row = causal_macro()
    row["relative_strength"] = dict(row["relative_strength"])
    row["relative_strength"]["coin_closed_bar_cutoff_at"] = "2026-09-06T00:09:59.999000+00:00"
    assert _macro_event_time_causal(row, detection) is False


def test_contract_is_research_only_and_wait_sample():
    contract = profile_contract_v3()
    assert contract["execution_effect"] == "NONE"
    assert contract["v2_non_no_edge_profiles_preserved"] is True
    assert contract["v2_no_edge_only_reclassification"] is True
    assert contract["early_base_ignition_status"] == "FORWARD_RESEARCH_ONLY_WAIT_SAMPLE"
    assert contract["profile_assignment_uses_outcome"] is False
    assert contract["ready_mutation"] is False
    assert contract["strategy_mutation"] is False
    assert contract["paper_mutation"] is False
    assert contract["telegram_mutation"] is False
    assert contract["live_order_change"] is False
