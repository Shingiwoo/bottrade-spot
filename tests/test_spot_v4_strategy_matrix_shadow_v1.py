from __future__ import annotations

from screener_v33.spot_v4.strategy_matrix_shadow import (
    MATRIX_CELLS,
    UNDER_SPECIFIED_CELLS,
    evaluate_cell,
    evaluate_matrix,
    extract_facts,
    matrix_contract,
)


def facts(**overrides):
    base = {
        "above_ema13_5m": True,
        "ema5_hold": 6,
        "ema15_hold": 9,
        "higher_low_5m": True,
        "dist_ema13_5m_pct": -0.5,
        "vs_prev1h_high_pct": -0.5,
        "vs_prev4h_high_pct": -1.0,
        "rs_1h_vs_btc_pp": 3.5,
        "rs_4h_vs_btc_pp": 4.5,
        "coin_ret_1h_pct": 2.0,
        "coin_ret_4h_pct": 4.0,
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
    }
    base.update(overrides)
    return base


def test_matrix_has_exact_target_cells_and_no_fast_trend_following():
    assert len(MATRIX_CELLS) == 14
    assert "FAST_TREND_FOLLOWING" not in MATRIX_CELLS
    assert "SWING_REVERSAL_RECLAIM" in MATRIX_CELLS


def test_under_specified_reversal_cells_fail_closed_to_evidence_missing():
    for cell in UNDER_SPECIFIED_CELLS:
        result = evaluate_cell(cell, facts())
        assert result["state"] == "EVIDENCE_MISSING"
        assert result["matched"] is False
        assert all(reason.startswith("MISSING:") for reason in result["reasons"])


def test_fast_momentum_does_not_require_long_ema15_hold():
    row = facts(ema15_hold=1, rs_1h_vs_btc_pp=7.0, rs_4h_vs_btc_pp=8.0)
    result = evaluate_cell("FAST_MOMENTUM", row)
    assert result["state"] == "MATCH"


def test_medium_trend_following_requires_persistence_and_rs4h():
    assert evaluate_cell("MEDIUM_TREND_FOLLOWING", facts())["matched"] is True
    assert (
        evaluate_cell("MEDIUM_TREND_FOLLOWING", facts(ema15_hold=3))["matched"]
        is False
    )
    assert (
        evaluate_cell("MEDIUM_TREND_FOLLOWING", facts(rs_4h_vs_btc_pp=2.9))["matched"]
        is False
    )


def test_pullback_requires_price_near_ema_not_chased_far_above():
    assert evaluate_cell("FAST_PULLBACK", facts(dist_ema13_5m_pct=-0.2))["matched"]
    assert not evaluate_cell("FAST_PULLBACK", facts(dist_ema13_5m_pct=2.0))["matched"]


def test_breakout_uses_high_proximity_and_relative_strength():
    assert evaluate_cell("FAST_BREAKOUT", facts(vs_prev1h_high_pct=-0.4))["matched"]
    assert not evaluate_cell("FAST_BREAKOUT", facts(vs_prev1h_high_pct=-3.0))["matched"]
    assert not evaluate_cell("FAST_BREAKOUT", facts(rs_1h_vs_btc_pp=1.0))["matched"]


def test_macro_regime_is_overlay_not_universal_hard_gate():
    result = evaluate_cell(
        "FAST_MOMENTUM",
        facts(macro_regime="BTC_NEUTRAL_USDTD_RISING"),
    )
    assert result["matched"] is True
    assert "MACRO_FAVORABLE_USDTD_FALLING" not in result["overlays"]


def test_higher_low_is_supportive_overlay_not_hard_gate():
    result = evaluate_cell("FAST_MOMENTUM", facts(higher_low_5m=False))
    assert result["matched"] is True
    assert "HIGHER_LOW_SUPPORTIVE_ONLY" not in result["overlays"]


def test_missing_required_causal_feature_blocks_only_that_hypothesis():
    result = evaluate_cell("MEDIUM_MOMENTUM", facts(rs_4h_vs_btc_pp=None))
    assert result["matched"] is False
    assert "MISSING:rs_4h_vs_btc_pp" in result["reasons"]


def test_policy_api_has_no_outcome_dependency():
    row = facts()
    row["mfe_pct"] = -99.0
    row["mae_pct"] = 99.0
    row["up_hits"] = {"50": "future"}
    with_outcome = evaluate_matrix(row)

    clean = facts()
    without_outcome = evaluate_matrix(clean)
    assert with_outcome == without_outcome


def test_extract_facts_uses_point_in_time_early_and_macro_fields():
    early = {
        "detection_id": "DET-X",
        "symbol": "abcusdt",
        "detection_executable_fill_at": "2026-09-03T00:00:00Z",
        "detection_fill_move_from_checkpoint_pct": 4.2,
        "observer_detection_age_min": 2.0,
        "features_at_detection": {
            "ema13_hold_5m_closed": 4,
            "ema13_hold_15m_closed": 9,
            "higher_low_5m_proxy": True,
            "latest_closed_5m_above_ema13": True,
            "cp_dist_ema13_5m_pct": -0.3,
            "cp_vs_prev1h_high_pct": -0.5,
            "cp_vs_prev4h_high_pct": -1.0,
        },
    }
    macro = {
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        "relative_strength": {
            "coin_ret_15m_pct": 1.0,
            "coin_ret_1h_pct": 2.0,
            "coin_ret_4h_pct": 5.0,
            "coin_vs_btc_15m_pct_points": 1.5,
            "coin_vs_btc_1h_pct_points": 2.5,
            "coin_vs_btc_4h_pct_points": 4.0,
        },
        "btc": {"btc_stress_state": "NEUTRAL"},
        "usdt_d": {
            "usdt_d_delta_1h_pct_points": -0.01,
            "usdt_d_delta_4h_pct_points": -0.05,
        },
    }
    extracted = extract_facts(early, macro)
    assert extracted["symbol"] == "ABCUSDT"
    assert extracted["ema15_hold"] == 9
    assert extracted["rs_4h_vs_btc_pp"] == 4.0
    assert extracted["macro_regime"] == "BTC_NEUTRAL_USDTD_FALLING"


def test_contract_is_research_only_and_outcome_independent():
    contract = matrix_contract()
    assert contract["execution_effect"] == "NONE"
    assert contract["outcome_used_for_selection"] is False
    assert contract["ready_mutation"] is False
    assert contract["strategy_mutation"] is False
    assert contract["live_order_change"] is False
