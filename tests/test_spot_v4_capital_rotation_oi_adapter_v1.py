from __future__ import annotations

import pytest

from screener_v33.spot_v4.capital_rotation_oi_adapter_v1 import (
    build_oi_adapter_snapshot,
)


def _ctx(rows):
    return {
        "model": "SPOT_V4_MAJOR_MOVER_CONTEXT_V1",
        "schema_version": "1.1.0",
        "observed_at": "2026-10-08T00:00:00Z",
        "selected_symbol_sources": {
            "AAAUSDT": ["CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE"],
        },
        "rows": rows,
    }


def test_c2_maps_existing_oi_fields_and_preserves_provenance():
    out = build_oi_adapter_snapshot(
        major_mover_context=_ctx([{
            "symbol": "AAAUSDT",
            "derivatives": {
                "availability": "AVAILABLE",
                "oi_delta_1h_pct": 4.0,
                "oi_delta_8h_pct": 8.0,
                "oi_delta_24h_pct": 12.0,
                "oi_since_base_pct": 20.0,
                "open_interest_value": 123456.0,
            },
        }])
    )
    row = out["rows"]["AAAUSDT"]

    assert row["source_status"] == "AVAILABLE"
    assert row["oi_delta_1h_pct"] == 4.0
    assert row["oi_delta_8h_pct"] == 8.0
    assert row["oi_delta_24h_pct"] == 12.0
    assert row["oi_since_base_pct"] == 20.0
    assert row["open_interest_value"] == 123456.0
    assert row["oi_reservoir_raw"] == pytest.approx(12.8)
    assert row["oi_impulse_raw"] == 4.0
    assert row["source_provenance"]["admission_sources"] == [
        "CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE"
    ]


def test_c2_reservoir_is_not_impulse():
    out = build_oi_adapter_snapshot(
        major_mover_context=_ctx([{
            "symbol": "AAAUSDT",
            "derivatives": {
                "availability": "AVAILABLE",
                "oi_delta_1h_pct": None,
                "oi_delta_8h_pct": 8.0,
                "oi_delta_24h_pct": 12.0,
                "oi_since_base_pct": 20.0,
            },
        }])
    )
    row = out["rows"]["AAAUSDT"]

    assert row["oi_reservoir_raw"] is not None
    assert row["oi_impulse_raw"] is None
    assert row["source_provenance"]["oi_reservoir_equals_oi_impulse"] is False


def test_c2_futures_unavailable_is_explicit_not_zero():
    out = build_oi_adapter_snapshot(
        major_mover_context=_ctx([{
            "symbol": "SPOTONLYUSDT",
            "derivatives": {
                "availability": "UNAVAILABLE",
                "oi_delta_1h_pct": None,
                "oi_delta_8h_pct": None,
                "oi_delta_24h_pct": None,
                "oi_since_base_pct": None,
                "open_interest_value": None,
            },
        }])
    )
    row = out["rows"]["SPOTONLYUSDT"]

    assert row["source_status"] == "UNAVAILABLE_FUTURES"
    assert row["oi_reservoir_raw"] is None
    assert row["oi_impulse_raw"] is None
    assert row["open_interest_value"] is None


def test_c2_adapter_has_no_trading_authority():
    out = build_oi_adapter_snapshot(
        major_mover_context=_ctx([])
    )
    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"
    assert out["ready_mutation"] is False
    assert out["live_order_change"] is False
