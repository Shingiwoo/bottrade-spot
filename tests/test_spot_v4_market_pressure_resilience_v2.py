from __future__ import annotations

from screener_v33.spot_v4.unified_market_context_v1 import (
    _market_pressure_resilience_v2,
    _relative_strength_from_features,
)


def _usdt(*, f5: str, f15: str, f1h: str) -> dict:
    return {
        "usdt_d_available": True,
        "usdt_d_frames": {
            "5m": {"ready": True, "trend": f5},
            "15m": {"ready": True, "trend": f15},
            "1h": {"ready": True, "trend": f1h},
        },
    }


def test_relative_strength_exposes_5m_without_changing_legacy_complete_contract():
    coin = {
        "ret_5m_pct": 0.4,
        "ret_15m_pct": 0.7,
        "ret_1h_pct": 1.0,
        "ret_4h_pct": 2.0,
        "closed_bar_cutoff_at": "2026-09-24T07:00:00Z",
    }
    btc = {
        "btc_ret_5m_pct": -0.3,
        "btc_ret_15m_pct": -0.5,
        "btc_ret_1h_pct": -0.8,
        "btc_ret_4h_pct": -1.0,
    }
    result = _relative_strength_from_features(coin, btc)
    assert result["coin_ret_5m_pct"] == 0.4
    assert result["coin_vs_btc_5m_pct_points"] == 0.7
    assert result["relative_strength_5m_state"] == "OUTPERFORMING"
    assert result["relative_strength_complete"] is True


def test_5m_primary_counter_market_leader_is_ranking_only():
    result = _market_pressure_resilience_v2(
        btc={
            "btc_ret_5m_pct": -0.4,
            "btc_ret_15m_pct": -0.8,
            "btc_ret_1h_pct": -1.2,
        },
        usdt=_usdt(f5="UP", f15="UP", f1h="UP"),
        strength={
            "coin_ret_5m_pct": 0.3,
            "coin_ret_15m_pct": 0.5,
            "coin_ret_1h_pct": 0.7,
            "coin_vs_btc_5m_pct_points": 0.7,
            "coin_vs_btc_15m_pct_points": 1.3,
            "coin_vs_btc_1h_pct_points": 1.9,
        },
    )
    assert result["primary_timeframe"] == "5m"
    assert result["resilience_class"] == "COUNTER_MARKET_LEADER"
    assert result["resilience_score"] == 100.0
    assert result["confirmation_state"] == "CONFIRMED_WITH_1H"
    assert result["timeframes"]["5m"]["response_state"] == "RISING_AGAINST_PRESSURE"
    assert result["hard_gate"] is False
    assert result["used_for_decision"] is False
    assert result["decision_authority"] == "NONE"


def test_coin_that_falls_less_than_btc_is_relative_outperformer():
    result = _market_pressure_resilience_v2(
        btc={
            "btc_ret_5m_pct": -1.0,
            "btc_ret_15m_pct": -1.5,
            "btc_ret_1h_pct": -2.0,
        },
        usdt=_usdt(f5="UP", f15="UP", f1h="UP"),
        strength={
            "coin_ret_5m_pct": -0.4,
            "coin_ret_15m_pct": -0.7,
            "coin_ret_1h_pct": -1.1,
            "coin_vs_btc_5m_pct_points": 0.6,
            "coin_vs_btc_15m_pct_points": 0.8,
            "coin_vs_btc_1h_pct_points": 0.9,
        },
    )
    assert result["resilience_class"] == "RELATIVE_OUTPERFORMER"
    assert result["resilience_score"] == 65.0
    assert all(
        result["timeframes"][tf]["response_state"] == "DECLINING_LESS_THAN_BTC"
        for tf in ("5m", "15m", "1h")
    )


def test_no_btc_down_usdtd_up_pressure_does_not_fabricate_resilience_score():
    result = _market_pressure_resilience_v2(
        btc={
            "btc_ret_5m_pct": 0.2,
            "btc_ret_15m_pct": 0.4,
            "btc_ret_1h_pct": 0.8,
        },
        usdt=_usdt(f5="DOWN", f15="DOWN", f1h="DOWN"),
        strength={
            "coin_ret_5m_pct": 0.3,
            "coin_ret_15m_pct": 0.6,
            "coin_ret_1h_pct": 1.0,
            "coin_vs_btc_5m_pct_points": 0.1,
            "coin_vs_btc_15m_pct_points": 0.2,
            "coin_vs_btc_1h_pct_points": 0.2,
        },
    )
    assert result["resilience_class"] == "NOT_TESTED_RISK_OFF"
    assert result["resilience_score"] is None
    assert result["confirmation_state"] == "NO_RISK_OFF_PRESSURE"
    assert result["hard_gate"] is False
