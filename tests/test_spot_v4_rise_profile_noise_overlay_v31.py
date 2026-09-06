from copy import deepcopy

from screener_v33.spot_v4.rise_profile_noise_overlay_v31 import (
    classify_decision_profile_v31,
    noise_overlay_contract_v31,
)


def base(**overrides):
    row = {
        "detection_id": "GEN-V31",
        "symbol": "TESTUSDT",
        "detection_at": "2026-09-06T00:00:00+00:00",
        "fill_move_pct": 0.0,
        "ema5_hold": 3,
        "ema15_hold": 2,
        "higher_low_5m": False,
        "above_ema13_5m": True,
        "dist_ema13_5m_pct": 1.2,
        "vs_prev1h_high_pct": -0.2,
        "vs_prev4h_high_pct": -0.2,
        "macro_available": True,
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        "btc_stress_state": "NEUTRAL",
        "coin_ret_15m_pct": 0.1,
        "coin_ret_1h_pct": 0.4,
        "coin_ret_4h_pct": 0.8,
        "rs_15m_vs_btc_pp": 0.1,
        "rs_1h_vs_btc_pp": 0.5,
        "rs_4h_vs_btc_pp": 0.5,
        "usdt_d_delta_1h_pp": -0.01,
        "usdt_d_delta_4h_pp": -0.02,
    }
    row.update(overrides)
    return row


def test_weak_no_edge_pair_is_shadow_noise_candidate_not_hard_reject():
    result = classify_decision_profile_v31(base(coin_ret_1h_pct=0.4, ema5_hold=3))
    assert result["primary_profile"] == "NO_EDGE_UNCLASSIFIED"
    assert result["noise_overlay_state"] == "NOISE_HIGH_CANDIDATE"
    assert result["noise_candidate"] is True
    assert result["hard_reject"] is False
    assert result["execution_effect"] == "NONE"
    assert result["prod_ready_authority"] is True
    assert result["promotion_status"] == "QUARANTINE_FROM_HARD_GATE"


def test_weak_return_without_weak_ema_persistence_is_watch_only():
    result = classify_decision_profile_v31(base(coin_ret_1h_pct=0.4, ema5_hold=5))
    assert result["primary_profile"] == "NO_EDGE_UNCLASSIFIED"
    assert result["noise_overlay_state"] == "NOISE_WATCH"
    assert result["noise_candidate"] is False
    assert result["hard_reject"] is False


def test_weak_ema_without_weak_absolute_return_is_watch_only():
    result = classify_decision_profile_v31(base(coin_ret_1h_pct=1.0, ema5_hold=2))
    assert result["primary_profile"] == "NO_EDGE_UNCLASSIFIED"
    assert result["noise_overlay_state"] == "NOISE_WATCH"
    assert result["noise_candidate"] is False


def test_relative_strength_alone_cannot_create_noise_candidate():
    result = classify_decision_profile_v31(base(
        coin_ret_1h_pct=2.0,
        ema5_hold=8,
        ema15_hold=5,
        rs_1h_vs_btc_pp=-10.0,
        rs_4h_vs_btc_pp=-10.0,
    ))
    assert result["noise_candidate"] is False
    assert result["hard_reject"] is False
    assert result["rs_role"] == "CONTEXT_ONLY"


def test_ena_like_absolute_strength_is_not_rejected_for_subthreshold_rs():
    result = classify_decision_profile_v31(base(
        symbol="ENAUSDT",
        ema5_hold=21,
        ema15_hold=7,
        higher_low_5m=True,
        above_ema13_5m=True,
        dist_ema13_5m_pct=2.8036,
        vs_prev1h_high_pct=0.1031,
        vs_prev4h_high_pct=0.1031,
        coin_ret_1h_pct=3.7513,
        coin_ret_4h_pct=4.4229,
        rs_1h_vs_btc_pp=1.6082,
        rs_4h_vs_btc_pp=1.6401,
    ))
    assert result["primary_profile"] == "NO_EDGE_UNCLASSIFIED"
    assert result["noise_overlay_state"] == "NOISE_WATCH"
    assert result["noise_candidate"] is False
    assert result["hard_reject"] is False
    assert "ABS_RET1H_NOT_WEAK" in result["noise_reasons"]


def test_existing_actionable_v3_profile_is_kept():
    result = classify_decision_profile_v31(base(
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
    assert result["noise_overlay_state"] == "KEEP"
    assert result["noise_candidate"] is False
    assert result["hard_reject"] is False


def test_data_incomplete_fails_open():
    result = classify_decision_profile_v31(base(
        rs_1h_vs_btc_pp=None,
        rs_4h_vs_btc_pp=None,
    ))
    assert result["primary_profile"] == "DATA_INCOMPLETE"
    assert result["noise_overlay_state"] == "INSUFFICIENT_EVIDENCE"
    assert result["noise_candidate"] is False
    assert result["hard_reject"] is False
    assert result["noise_evidence_complete"] is False


def test_outcome_fields_cannot_change_overlay_decision():
    facts = base(coin_ret_1h_pct=0.4, ema5_hold=3)
    contaminated = deepcopy(facts)
    contaminated.update({
        "mfe_pct": 100.0,
        "mae_pct": -0.01,
        "terminal": True,
        "highest_tp_hit": 10,
        "settlement": "future",
    })
    assert classify_decision_profile_v31(facts) == classify_decision_profile_v31(contaminated)


def test_classifier_does_not_mutate_input():
    facts = base(coin_ret_1h_pct=0.4, ema5_hold=3)
    before = deepcopy(facts)
    classify_decision_profile_v31(facts)
    assert facts == before


def test_contract_keeps_prod_authority_and_quarantines_hard_gate():
    contract = noise_overlay_contract_v31()
    assert contract["execution_effect"] == "NONE"
    assert contract["prod_ready_authority"] is True
    assert contract["base_v3_mutation"] is False
    assert contract["relative_strength_can_hard_veto"] is False
    assert contract["rs_role"] == "CONTEXT_ONLY"
    assert contract["candidate_scope"] == "BASE_V3_NO_EDGE_ONLY"
    assert contract["noise_candidate_is_hard_reject"] is False
    assert contract["promotion_status"] == "QUARANTINE_FROM_HARD_GATE"
    assert contract["forward_validation_required"] is True
    assert contract["profile_assignment_uses_outcome"] is False
    assert contract["ready_mutation"] is False
    assert contract["strategy_mutation"] is False
    assert contract["paper_mutation"] is False
    assert contract["executor_mutation"] is False
    assert contract["live_order_change"] is False
