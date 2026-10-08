from __future__ import annotations

from screener_v33.spot_v4.capital_rotation_flow_adapter_v1 import (
    build_flow_adapter_snapshot,
)


def _context(rows):
    return {
        "model": "SPOT_V4_MAJOR_MOVER_CONTEXT_V1",
        "schema_version": "1.2.0",
        "observed_at": "2026-10-08T00:00:00Z",
        "selected_symbol_sources": {
            "AAAUSDT": ["CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE"],
        },
        "rows": rows,
    }


def test_c3_maps_taker_funding_and_positioning_with_provenance():
    out = build_flow_adapter_snapshot(
        major_mover_context=_context([{
            "symbol": "AAAUSDT",
            "derivatives": {
                "taker_buy_sell_ratio": 1.3,
                "taker_buy_sell_ratio_previous": 1.2,
                "taker_ratio_persistence": 1.0,
                "taker_sequence_status": "COMPLETE",
                "taker_sequence_state": "PERSISTENT_BUY",
                "funding_rate_pct": -0.01,
                "global_long_short_ratio": 0.9,
                "global_long_short_ratio_previous": 0.8,
                "global_long_short_ratio_delta": 0.1,
                "top_account_long_short_ratio": 1.1,
                "top_position_long_short_ratio": 1.2,
            },
        }])
    )
    row = out["rows"]["AAAUSDT"]

    assert row["source_status"] == "AVAILABLE"
    assert row["taker_ratio_latest"] == 1.3
    assert row["taker_ratio_previous"] == 1.2
    assert row["taker_ratio_persistence"] == 1.0
    assert row["buy_flow_state"] == "PERSISTENT_BUY"
    assert row["persistent_buy_confirmed"] is True
    assert row["funding_context"] == "NEGATIVE"
    assert row["global_long_short_ratio"] == 0.9
    assert row["source_provenance"]["admission_sources"] == [
        "CAPITAL_ROTATION_PROMOTED_PRIOR_CYCLE"
    ]
    assert (
        row["source_provenance"]["single_taker_print_is_confirmation"]
        is False
    )


def test_c3_one_taker_print_is_partial_not_persistent():
    out = build_flow_adapter_snapshot(
        major_mover_context=_context([{
            "symbol": "AAAUSDT",
            "derivatives": {
                "taker_buy_sell_ratio": 1.4,
                "taker_buy_sell_ratio_previous": None,
                "taker_ratio_persistence": None,
                "taker_sequence_status": "PARTIAL",
                "taker_sequence_state": "LATEST_BUY_UNCONFIRMED",
                "funding_rate_pct": 0.005,
            },
        }])
    )
    row = out["rows"]["AAAUSDT"]

    assert row["source_status"] == "PARTIAL"
    assert row["persistent_buy_confirmed"] is False
    assert row["buy_flow_state"] == "LATEST_BUY_UNCONFIRMED"


def test_c3_missing_futures_context_remains_explicit():
    out = build_flow_adapter_snapshot(
        major_mover_context=_context([{
            "symbol": "SPOTONLYUSDT",
            "derivatives": {
                "taker_sequence_status": "UNAVAILABLE",
            },
        }])
    )
    row = out["rows"]["SPOTONLYUSDT"]

    assert row["source_status"] == "UNAVAILABLE_FUTURES"
    assert row["taker_ratio_latest"] is None
    assert row["funding_context"] == "UNAVAILABLE"
