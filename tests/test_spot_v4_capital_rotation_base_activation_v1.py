from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import (
    BASE_SOURCE_MAX_AGE_SECONDS,
    build_live_context,
)
from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
    build_scored_snapshot,
)


NOW = datetime(2026, 10, 8, 0, 0, tzinfo=UTC)


def _inputs() -> dict:
    return {
        "unified_sonar": {
            "model": "SONAR",
            "rows": [{
                "symbol": "AAAUSDT",
                "last_seen_at": "2026-10-07T23:59:55Z",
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
            "model": "MAJOR",
            "rows": [{
                "symbol": "AAAUSDT",
                "availability": {"base": "AVAILABLE"},
                "base": {"valid": True},
                "reservoir_flow": {},
                "immediate_flow": {},
            }],
        },
    }


def _base_adapter(
    *,
    base_valid: bool | None = True,
    reaccumulation_state: str | None = "REACCUMULATION_CONFIRMED",
    source_evaluated_at: str = "2026-10-07T23:59:50Z",
) -> dict:
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_BASE_ADAPTER_V1",
        "schema_version": "1.0.0",
        "source_evaluated_at": source_evaluated_at,
        "rows": {
            "AAAUSDT": {
                "symbol": "AAAUSDT",
                "source_status": "AVAILABLE",
                "source_evaluated_at": source_evaluated_at,
                "base_type": (
                    "ROLE_REVERSAL_RETEST"
                    if base_valid is not None
                    else None
                ),
                "base_timestamp": (
                    "2026-10-07T23:45:00Z"
                    if base_valid is not None
                    else None
                ),
                "base_valid": base_valid,
                "reaccumulation_state": reaccumulation_state,
                "base_evidence": {
                    "accepted_support_retest": (
                        base_valid if base_valid is not None else False
                    )
                },
            }
        },
    }


def test_b4_base_adapter_is_score_owner_not_major_mover_base():
    result = build_live_context(
        **_inputs(),
        base_adapter=_base_adapter(base_valid=True),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert result["base_adapter_used_for_scoring"] is True
    assert result["major_mover_base_used_for_scoring"] is False
    assert result["fast_qualification_used_for_scoring"] is True
    assert row["base_structure_score"] == 100.0
    assert row["base_type"] == "ROLE_REVERSAL_RETEST"
    assert row["base_valid"] is True
    assert row["reaccumulation_state"] == "REACCUMULATION_CONFIRMED"


def test_b4_explicit_invalid_base_scores_zero():
    result = build_live_context(
        **_inputs(),
        base_adapter=_base_adapter(
            base_valid=False,
            reaccumulation_state="RESET_INVALIDATED",
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["base_structure_score"] == 0.0
    assert row["base_valid"] is False
    assert row["reaccumulation_state"] == "RESET_INVALIDATED"


def test_b4_unknown_base_stays_null_not_midscore():
    result = build_live_context(
        **_inputs(),
        base_adapter=_base_adapter(
            base_valid=None,
            reaccumulation_state="REACCUMULATION_WATCH_NO_CONFIRMED_BASE",
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["base_structure_score"] is None
    assert row["base_valid"] is None


def test_b4_stale_base_fails_closed():
    result = build_live_context(
        **_inputs(),
        base_adapter=_base_adapter(
            source_evaluated_at="2026-10-07T23:40:00Z",
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert BASE_SOURCE_MAX_AGE_SECONDS == 900.0
    assert row["base_source_status"] == "STALE_REJECTED"
    assert row["base_structure_score"] is None
    assert row["base_evidence"] == {}


def test_b4_missing_adapter_does_not_fallback_to_major_mover_base():
    result = build_live_context(
        **_inputs(),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["base_structure_score"] is None
    assert row["base_source_status"] == "MISSING"
    assert result["base_adapter_used_for_scoring"] is False
    assert result["major_mover_base_used_for_scoring"] is False
