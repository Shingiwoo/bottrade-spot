from __future__ import annotations

import pytest

from screener_v33.spot_v4.unified_attention_sonar_v1 import extract_evidence
from screener_v33.spot_v4.unified_market_context_v1 import (
    _relative_strength_from_features,
)


def _fresh_row(payload: dict) -> dict:
    return {
        "source_count": 1,
        "source_class": "FRESH_ROTATION_ONLY",
        "source_provenance": [
            {
                "source": "FRESH_ROTATION",
                "payload": payload,
            }
        ],
    }


def test_current_sonar_rs_path_requires_nested_early_expansion_evidence():
    top_level_only = extract_evidence(
        _fresh_row(
            {
                "rs_1h_vs_btc_pct": 2.25,
                "reasons": [],
            }
        )
    )
    assert top_level_only["features"]["rs_1h_vs_btc_pct"] is None

    nested = extract_evidence(
        _fresh_row(
            {
                "early_spot_expansion_evidence": {
                    "rs_1h_vs_btc_pct": 2.25,
                },
                "reasons": [],
            }
        )
    )
    assert nested["features"]["rs_1h_vs_btc_pct"] == pytest.approx(2.25)


def test_unified_market_context_is_existing_spot_rs_semantic_owner():
    coin = {
        "ret_5m_pct": 1.0,
        "ret_15m_pct": 2.0,
        "ret_15m_prev_pct": 1.5,
        "ret_1h_pct": 3.0,
        "ret_1h_prev_pct": 2.0,
        "ret_4h_pct": 4.0,
    }
    btc = {
        "btc_ret_5m_pct": 0.5,
        "btc_ret_15m_pct": 0.5,
        "btc_ret_15m_prev_pct": 0.25,
        "btc_ret_1h_pct": 1.0,
        "btc_ret_1h_prev_pct": 0.5,
        "btc_ret_4h_pct": 1.5,
    }

    result = _relative_strength_from_features(coin, btc)

    assert result["coin_vs_btc_5m_pct_points"] == pytest.approx(0.5)
    assert result["coin_vs_btc_15m_pct_points"] == pytest.approx(1.5)
    assert result["coin_vs_btc_1h_pct_points"] == pytest.approx(2.0)
    assert result["coin_vs_btc_4h_pct_points"] == pytest.approx(2.5)
    assert result["rs_slope_15m_pp"] == pytest.approx(0.25)
    assert result["rs_slope_1h_pp"] == pytest.approx(0.5)
    assert result["relative_strength_complete"] is True
