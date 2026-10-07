from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import build_live_context
from screener_v33.spot_v4.unified_market_context_v1 import (
    _relative_strength_from_features,
)


NOW = datetime(2026, 10, 8, 0, 0, tzinfo=UTC)


def test_umc_multihorizon_rs_extends_existing_semantic_owner():
    coin = {
        "ret_5m_pct": 0.5,
        "ret_15m_pct": 1.0,
        "ret_15m_prev_pct": 0.7,
        "ret_1h_pct": 2.0,
        "ret_1h_prev_pct": 1.4,
        "ret_4h_pct": 4.0,
        "ret_4h_prev_pct": 3.0,
        "ret_24h_pct": 8.0,
        "closed_bar_cutoff_at": "2026-10-07T23:59:59Z",
    }
    btc = {
        "btc_ret_5m_pct": 0.2,
        "btc_ret_15m_pct": 0.4,
        "btc_ret_15m_prev_pct": 0.3,
        "btc_ret_1h_pct": 0.8,
        "btc_ret_1h_prev_pct": 0.6,
        "btc_ret_4h_pct": 1.5,
        "btc_ret_4h_prev_pct": 1.2,
        "btc_ret_24h_pct": 2.0,
    }

    rs = _relative_strength_from_features(coin, btc)

    assert rs["coin_vs_btc_15m_pct_points"] == 0.6
    assert rs["coin_vs_btc_1h_pct_points"] == 1.2
    assert rs["coin_vs_btc_4h_pct_points"] == 2.5
    assert rs["coin_vs_btc_24h_pct_points"] == 6.0
    assert rs["rs_slope_15m_pp"] == 0.2
    assert rs["rs_slope_1h_pp"] == 0.4
    assert rs["rs_slope_4h_pp"] == 0.7
    assert rs["relative_strength_complete"] is True
    assert rs["relative_strength_multi_horizon_complete"] is True


def test_capital_rotation_projects_multihorizon_rs_without_changing_1h_score_input():
    market_context = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.7.0",
        "contexts": [
            {
                "symbol": "AAAUSDT",
                "opportunity_id": "UO-AAA",
                "market_context_id": "MC-AAA",
                "observed_at": "2026-10-07T23:59:50Z",
                "market_data_as_of": "2026-10-07T23:59:50Z",
                "causal_boundary_verified": True,
                "relative_strength": {
                    "coin_vs_btc_15m_pct_points": 0.5,
                    "coin_vs_btc_1h_pct_points": 1.5,
                    "coin_vs_btc_4h_pct_points": 3.0,
                    "coin_vs_btc_24h_pct_points": 5.0,
                    "rs_slope_15m_pp": 0.1,
                    "rs_slope_1h_pp": 0.2,
                    "rs_slope_4h_pp": 0.3,
                },
                "source_cutoffs": {
                    "coin_closed_bar_cutoff_at": "2026-10-07T23:59:49Z",
                    "btc_closed_bar_cutoff_at": "2026-10-07T23:59:49Z",
                },
            },
            {
                "symbol": "BBBUSDT",
                "opportunity_id": "UO-BBB",
                "market_context_id": "MC-BBB",
                "observed_at": "2026-10-07T23:59:50Z",
                "market_data_as_of": "2026-10-07T23:59:50Z",
                "causal_boundary_verified": True,
                "relative_strength": {
                    "coin_vs_btc_15m_pct_points": -0.5,
                    "coin_vs_btc_1h_pct_points": -1.0,
                    "coin_vs_btc_4h_pct_points": -2.0,
                    "coin_vs_btc_24h_pct_points": -4.0,
                    "rs_slope_15m_pp": -0.1,
                    "rs_slope_1h_pp": -0.2,
                    "rs_slope_4h_pp": -0.3,
                },
                "source_cutoffs": {
                    "coin_closed_bar_cutoff_at": "2026-10-07T23:59:49Z",
                    "btc_closed_bar_cutoff_at": "2026-10-07T23:59:49Z",
                },
            },
        ],
    }
    result = build_live_context(
        unified_sonar={"model": "SONAR", "rows": []},
        micro_sonar={"model": "MICRO", "rows": []},
        major_mover={"model": "MAJOR", "rows": []},
        unified_market_context=market_context,
        evaluated_at=NOW,
    )

    a = result["rows"]["AAAUSDT"]
    b = result["rows"]["BBBUSDT"]
    assert a["live_rs_projection"] == {
        "rs_15m_vs_btc_pct": 0.5,
        "rs_1h_vs_btc_pct": 1.5,
        "rs_4h_vs_btc_pct": 3.0,
        "rs_24h_vs_btc_pct": 5.0,
        "rs_15m_slope": 0.1,
        "rs_1h_slope": 0.2,
        "rs_4h_slope": 0.3,
    }
    assert a["source_provenance"]["rs_projection_complete"] is True
    assert a["live_rs_1h_pct_points"] == 1.5
    assert a["live_rs_score"] > b["live_rs_score"]
    assert result["rs_projection_fields"] == list(a["live_rs_projection"])


def test_capital_rotation_partial_multihorizon_projection_keeps_missing_explicit_null():
    market_context = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.6.0",
        "contexts": [
            {
                "symbol": "OLDUSDT",
                "opportunity_id": "UO-OLD",
                "market_context_id": "MC-OLD",
                "observed_at": "2026-10-07T23:59:50Z",
                "market_data_as_of": "2026-10-07T23:59:50Z",
                "causal_boundary_verified": True,
                "relative_strength": {
                    "coin_vs_btc_15m_pct_points": 0.2,
                    "coin_vs_btc_1h_pct_points": 0.8,
                    "coin_vs_btc_4h_pct_points": 1.2,
                    "rs_slope_15m_pp": 0.1,
                    "rs_slope_1h_pp": 0.1,
                },
                "source_cutoffs": {
                    "coin_closed_bar_cutoff_at": "2026-10-07T23:59:49Z",
                    "btc_closed_bar_cutoff_at": "2026-10-07T23:59:49Z",
                },
            }
        ],
    }
    result = build_live_context(
        unified_sonar={"model": "SONAR", "rows": []},
        micro_sonar={"model": "MICRO", "rows": []},
        major_mover={"model": "MAJOR", "rows": []},
        unified_market_context=market_context,
        evaluated_at=NOW,
    )
    row = result["rows"]["OLDUSDT"]

    assert row["live_rs_1h_pct_points"] == 0.8
    assert row["live_rs_score"] == 50.0
    assert row["live_rs_projection"]["rs_24h_vs_btc_pct"] is None
    assert row["live_rs_projection"]["rs_4h_slope"] is None
    assert row["source_provenance"]["rs_projection_complete"] is False
