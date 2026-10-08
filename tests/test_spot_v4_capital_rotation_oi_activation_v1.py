from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import (
    OI_SOURCE_MAX_AGE_SECONDS,
    build_live_context,
)


NOW = datetime(2026, 10, 8, 0, 0, tzinfo=UTC)


def _inputs() -> dict:
    return {
        "unified_sonar": {
            "model": "SONAR",
            "rows": [
                {
                    "symbol": "AAAUSDT",
                    "last_seen_at": "2026-10-07T23:59:55Z",
                    "features": {},
                    "decay_flags": [],
                },
                {
                    "symbol": "BBBUSDT",
                    "last_seen_at": "2026-10-07T23:59:55Z",
                    "features": {},
                    "decay_flags": [],
                },
            ],
        },
        "micro_sonar": {
            "model": "MICRO",
            "rows": [
                {"symbol": "AAAUSDT", "observed_at": "2026-10-07T23:59:55Z"},
                {"symbol": "BBBUSDT", "observed_at": "2026-10-07T23:59:55Z"},
            ],
        },
        "major_mover": {
            "model": "PRECURSOR",
            "rows": [
                {
                    "symbol": "AAAUSDT",
                    "reservoir_flow": {
                        "oi_delta_1h_pct": 999.0,
                        "oi_delta_8h_pct": 999.0,
                        "oi_delta_24h_pct": 999.0,
                        "oi_since_base_pct": 999.0,
                    },
                    "immediate_flow": {},
                },
                {
                    "symbol": "BBBUSDT",
                    "reservoir_flow": {
                        "oi_delta_1h_pct": -999.0,
                        "oi_delta_8h_pct": -999.0,
                        "oi_delta_24h_pct": -999.0,
                        "oi_since_base_pct": -999.0,
                    },
                    "immediate_flow": {},
                },
            ],
        },
    }


def _adapter(observed_at="2026-10-07T23:59:50Z"):
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_OI_ADAPTER_V1",
        "schema_version": "1.0.0",
        "source_model": "SPOT_V4_MAJOR_MOVER_CONTEXT_V1",
        "source_schema_version": "1.1.0",
        "source_observed_at": observed_at,
        "rows": {
            "AAAUSDT": {
                "symbol": "AAAUSDT",
                "source_status": "AVAILABLE",
                "source_observed_at": observed_at,
                "derivatives_availability": "AVAILABLE",
                "oi_delta_1h_pct": 1.0,
                "oi_delta_8h_pct": 10.0,
                "oi_delta_24h_pct": 10.0,
                "oi_since_base_pct": 10.0,
                "open_interest_value": 1000.0,
                "oi_reservoir_raw": 8.65,
                "oi_impulse_raw": 1.0,
            },
            "BBBUSDT": {
                "symbol": "BBBUSDT",
                "source_status": "AVAILABLE",
                "source_observed_at": observed_at,
                "derivatives_availability": "AVAILABLE",
                "oi_delta_1h_pct": 5.0,
                "oi_delta_8h_pct": 2.0,
                "oi_delta_24h_pct": 2.0,
                "oi_since_base_pct": 2.0,
                "open_interest_value": 500.0,
                "oi_reservoir_raw": 2.45,
                "oi_impulse_raw": 5.0,
            },
        },
    }


def test_c2_adapter_is_oi_owner_not_precursor():
    result = build_live_context(
        **_inputs(),
        oi_adapter=_adapter(),
        evaluated_at=NOW,
    )
    a = result["rows"]["AAAUSDT"]
    b = result["rows"]["BBBUSDT"]

    assert result["oi_adapter_used_for_scoring"] is True
    assert result["major_mover_precursor_oi_used_for_scoring"] is False
    assert a["oi_reservoir_score"] > b["oi_reservoir_score"]
    assert a["oi_impulse_score"] < b["oi_impulse_score"]
    assert a["oi_delta_1h_pct"] == 1.0
    assert a["oi_delta_8h_pct"] == 10.0
    assert a["open_interest_value"] == 1000.0


def test_c2_reservoir_and_impulse_remain_distinct():
    result = build_live_context(
        **_inputs(),
        oi_adapter=_adapter(),
        evaluated_at=NOW,
    )
    a = result["rows"]["AAAUSDT"]

    assert a["oi_reservoir_raw"] == 8.65
    assert a["oi_impulse_raw"] == 1.0
    assert (
        a["source_provenance"]["oi_reservoir_equals_oi_impulse"]
        is False
    )


def test_c2_unavailable_futures_stays_null_and_eligible():
    adapter = _adapter()
    adapter["rows"]["AAAUSDT"] = {
        "symbol": "AAAUSDT",
        "source_status": "UNAVAILABLE_FUTURES",
        "source_observed_at": "2026-10-07T23:59:50Z",
        "derivatives_availability": "UNAVAILABLE",
        "oi_reservoir_raw": None,
        "oi_impulse_raw": None,
    }
    result = build_live_context(
        **_inputs(),
        oi_adapter=adapter,
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert "AAAUSDT" in result["rows"]
    assert row["oi_source_status"] == "UNAVAILABLE_FUTURES"
    assert row["oi_reservoir_score"] is None
    assert row["oi_impulse_score"] is None


def test_c2_stale_source_fails_closed():
    result = build_live_context(
        **_inputs(),
        oi_adapter=_adapter("2026-10-07T23:40:00Z"),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert OI_SOURCE_MAX_AGE_SECONDS == 900.0
    assert row["oi_source_status"] == "STALE_REJECTED"
    assert row["oi_reservoir_score"] is None
    assert row["oi_impulse_score"] is None
    assert row["oi_reservoir_evidence"] == {}


def test_c2_missing_adapter_does_not_fallback_to_precursor_oi():
    result = build_live_context(
        **_inputs(),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["oi_reservoir_score"] is None
    assert row["oi_impulse_score"] is None
    assert row["oi_source_status"] == "MISSING"
    assert result["oi_adapter_used_for_scoring"] is False
    assert result["major_mover_precursor_oi_used_for_scoring"] is False
