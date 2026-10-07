from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import (
    RS_SEMANTICS,
    RS_SOURCE_MAX_AGE_SECONDS,
    build_live_context,
)


NOW = datetime(2026, 10, 6, 0, 0, tzinfo=UTC)


def _sonar(*symbols: str) -> dict:
    return {
        "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
        "evaluated_at": "2026-10-05T23:59:55Z",
        "rows": [
            {
                "symbol": symbol,
                "last_seen_at": "2026-10-05T23:59:55Z",
                "features": {
                    "rs_1h_vs_btc_pct": -99.0 if symbol == "AAAUSDT" else 99.0
                },
                "evidence_flags": [],
                "decay_flags": [],
            }
            for symbol in symbols
        ],
    }


def _umc_row(
    symbol: str,
    rs: float,
    observed_at: str = "2026-10-05T23:59:50Z",
    *,
    causal: bool = True,
) -> dict:
    cutoff = "2026-10-05T23:59:49Z"
    if observed_at == "2026-10-05T23:40:00Z":
        cutoff = "2026-10-05T23:39:59Z"
    if observed_at == "2026-10-06T00:01:00Z":
        cutoff = "2026-10-06T00:00:59Z"
    return {
        "symbol": symbol,
        "opportunity_id": f"UO-{symbol}",
        "market_context_id": f"MC-{symbol}",
        "observed_at": observed_at,
        "market_data_as_of": observed_at,
        "causal_boundary_verified": causal,
        "relative_strength": {"coin_vs_btc_1h_pct_points": rs},
        "source_cutoffs": {
            "coin_closed_bar_cutoff_at": cutoff,
            "btc_closed_bar_cutoff_at": cutoff,
        },
    }


def _build(*, sonar: dict, contexts: list[dict]) -> dict:
    return build_live_context(
        unified_sonar=sonar,
        micro_sonar={"model": "MICRO", "rows": []},
        major_mover={"model": "MAJOR", "rows": []},
        unified_market_context={
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "schema_version": "1.6.0",
            "contexts": contexts,
        },
        evaluated_at=NOW,
    )


def test_rs_adapter_prefers_causal_umc_and_does_not_recalculate_from_sonar():
    result = _build(
        sonar=_sonar("AAAUSDT", "BBBUSDT"),
        contexts=[
            _umc_row("AAAUSDT", 2.0),
            _umc_row("BBBUSDT", -1.0),
        ],
    )

    a = result["rows"]["AAAUSDT"]
    b = result["rows"]["BBBUSDT"]
    assert a["live_rs_1h_pct_points"] == 2.0
    assert b["live_rs_1h_pct_points"] == -1.0
    assert a["live_rs_score"] > b["live_rs_score"]

    provenance = a["source_provenance"]
    assert provenance["rs_source_model"] == "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
    assert provenance["rs_source_schema_version"] == "1.6.0"
    assert provenance["rs_source_status"] == "AVAILABLE"
    assert provenance["rs_source_opportunity_id"] == "UO-AAAUSDT"
    assert provenance["rs_source_market_context_id"] == "MC-AAAUSDT"
    assert provenance["rs_semantics"] == RS_SEMANTICS
    assert provenance["rs_value_1h_pct_points"] == 2.0
    assert provenance["rs_source_max_age_seconds"] == RS_SOURCE_MAX_AGE_SECONDS


def test_rs_adapter_missing_source_stays_explicit_null():
    result = _build(sonar=_sonar("MISSINGUSDT"), contexts=[])
    row = result["rows"]["MISSINGUSDT"]
    assert row["live_rs_1h_pct_points"] is None
    assert row["live_rs_score"] is None
    assert row["source_provenance"]["rs_source_status"] == "MISSING"


def test_rs_adapter_rejects_stale_source_at_existing_15m_live_boundary():
    result = _build(
        sonar=_sonar("STALEUSDT"),
        contexts=[
            _umc_row(
                "STALEUSDT",
                10.0,
                observed_at="2026-10-05T23:40:00Z",
            )
        ],
    )
    row = result["rows"]["STALEUSDT"]
    assert row["live_rs_1h_pct_points"] is None
    assert row["live_rs_score"] is None
    assert row["source_provenance"]["rs_source_status"] == "STALE_REJECTED"
    assert row["source_provenance"]["rs_source_age_seconds"] == 1200.0


def test_rs_adapter_rejects_future_source():
    result = _build(
        sonar=_sonar("FUTUREUSDT"),
        contexts=[
            _umc_row(
                "FUTUREUSDT",
                10.0,
                observed_at="2026-10-06T00:01:00Z",
            )
        ],
    )
    row = result["rows"]["FUTUREUSDT"]
    assert row["live_rs_1h_pct_points"] is None
    assert row["live_rs_score"] is None
    assert row["source_provenance"]["rs_source_status"] == "FUTURE_REJECTED"
