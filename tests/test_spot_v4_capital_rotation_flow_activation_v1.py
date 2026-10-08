from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import (
    FLOW_SOURCE_MAX_AGE_SECONDS,
    build_live_context,
)


NOW = datetime(2026, 10, 8, 0, 0, tzinfo=UTC)


def _inputs():
    return {
        "unified_sonar": {
            "model": "SONAR",
            "rows": [{
                "symbol": "AAAUSDT",
                "last_seen_at": "2026-10-07T23:59:55Z",
                "evidence_flags": ["TAKER_BUY_DOMINANT"],
                "features": {},
                "decay_flags": [],
            }],
        },
        "micro_sonar": {
            "model": "MICRO",
            "rows": [{
                "symbol": "AAAUSDT",
                "observed_at": "2026-10-07T23:59:55Z",
            }],
        },
        "major_mover": {
            "model": "PRECURSOR",
            "rows": [{
                "symbol": "AAAUSDT",
                "immediate_flow": {
                    "state": "ACTIVE",
                    "taker_buy_sell_ratio": 1.99,
                },
            }],
        },
    }


def _adapter(
    *,
    observed_at="2026-10-07T23:59:50Z",
    status="AVAILABLE",
    sequence_status="COMPLETE",
    state="PERSISTENT_BUY",
    latest=1.4,
    previous=1.2,
    persistence=1.0,
):
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_FLOW_ADAPTER_V1",
        "schema_version": "1.0.0",
        "source_model": "SPOT_V4_MAJOR_MOVER_CONTEXT_V1",
        "source_schema_version": "1.2.0",
        "source_observed_at": observed_at,
        "rows": {
            "AAAUSDT": {
                "symbol": "AAAUSDT",
                "source_status": status,
                "source_observed_at": observed_at,
                "taker_ratio_latest": latest,
                "taker_ratio_previous": previous,
                "taker_ratio_persistence": persistence,
                "taker_sequence_status": sequence_status,
                "buy_flow_state": state,
                "persistent_buy_confirmed": state == "PERSISTENT_BUY",
                "funding_rate_pct": -0.01,
                "funding_context": "NEGATIVE",
                "global_long_short_ratio": 0.9,
                "top_account_long_short_ratio": 1.1,
                "top_position_long_short_ratio": 1.2,
            }
        },
    }


def test_c3_persistent_buy_is_immediate_flow_score_owner():
    result = build_live_context(
        **_inputs(),
        flow_adapter=_adapter(),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert result["flow_adapter_used_for_scoring"] is True
    assert result["major_mover_precursor_taker_used_for_scoring"] is False
    assert result["unified_sonar_taker_fallback_used_for_scoring"] is False
    assert row["immediate_buy_flow_score"] == 70.0
    assert row["buy_flow_state"] == "PERSISTENT_BUY"
    assert row["persistent_buy_confirmed"] is True
    assert row["funding_context"] == "NEGATIVE"


def test_c3_latest_buy_without_persistence_scores_zero_confirmation():
    result = build_live_context(
        **_inputs(),
        flow_adapter=_adapter(
            state="LATEST_BUY_UNCONFIRMED",
            latest=1.4,
            previous=0.9,
            persistence=0.5,
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["taker_ratio_latest"] == 1.4
    assert row["taker_ratio_persistence"] == 0.5
    assert row["persistent_buy_confirmed"] is False
    assert row["immediate_buy_flow_score"] == 0.0


def test_c3_single_print_is_not_scored_as_confirmation():
    result = build_live_context(
        **_inputs(),
        flow_adapter=_adapter(
            status="PARTIAL",
            sequence_status="PARTIAL",
            state="LATEST_BUY_UNCONFIRMED",
            latest=1.5,
            previous=None,
            persistence=None,
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["taker_ratio_latest"] == 1.5
    assert row["immediate_buy_flow_score"] is None
    assert row["persistent_buy_confirmed"] is False


def test_c3_stale_flow_fails_closed():
    result = build_live_context(
        **_inputs(),
        flow_adapter=_adapter(observed_at="2026-10-07T23:40:00Z"),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert FLOW_SOURCE_MAX_AGE_SECONDS == 900.0
    assert row["flow_source_status"] == "STALE_REJECTED"
    assert row["immediate_buy_flow_score"] is None
    assert row["flow_evidence"] == {}


def test_c3_missing_adapter_does_not_fallback_to_single_taker_print():
    result = build_live_context(
        **_inputs(),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["immediate_buy_flow_score"] is None
    assert row["flow_source_status"] == "MISSING"
    assert result["flow_adapter_used_for_scoring"] is False
    assert result["major_mover_precursor_taker_used_for_scoring"] is False
    assert result["unified_sonar_taker_fallback_used_for_scoring"] is False
