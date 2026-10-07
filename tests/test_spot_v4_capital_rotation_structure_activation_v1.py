from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import (
    STRUCTURE_SOURCE_MAX_AGE_SECONDS,
    build_live_context,
)
from screener_v33.spot_v4.capital_rotation_scoring_v1 import (
    classify_rotation_state,
)


NOW = datetime(2026, 10, 8, 0, 0, tzinfo=UTC)


def _base_inputs() -> dict:
    return {
        "unified_sonar": {
            "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
            "schema_version": "1.4.0",
            "evaluated_at": "2026-10-07T23:59:55Z",
            "rows": [
                {
                    "symbol": "AAAUSDT",
                    "last_seen_at": "2026-10-07T23:59:55Z",
                    "decay_flags": ["FAILED_BREAKOUT"],
                    "features": {},
                }
            ],
        },
        "micro_sonar": {
            "model": "MICRO",
            "rows": [
                {
                    "symbol": "AAAUSDT",
                    "observed_at": "2026-10-07T23:59:55Z",
                }
            ],
        },
        "major_mover": {
            "model": "MAJOR",
            "rows": [
                {
                    "symbol": "AAAUSDT",
                    "state": "IGNITION_READY",
                    "trigger": {"very_near": True},
                    "room": {},
                    "immediate_flow": {},
                    "reservoir_flow": {},
                    "availability": {},
                }
            ],
        },
    }


def _adapter(
    *,
    accepted: bool | None,
    failed_breakout: bool | None = False,
    failed_reclaim: bool | None = False,
    source_evaluated_at: str = "2026-10-07T23:59:50Z",
) -> dict:
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1",
        "schema_version": "1.0.0",
        "source_evaluated_at": source_evaluated_at,
        "rows": {
            "AAAUSDT": {
                "symbol": "AAAUSDT",
                "source_evaluated_at": source_evaluated_at,
                "trigger_type": "BREAKOUT_15M",
                "breakout_detected": True,
                "breakout_close_accepted": True,
                "reclaim_detected": False,
                "retest_detected": True,
                "retest_held": True,
                "failed_breakout": failed_breakout,
                "failed_reclaim": failed_reclaim,
                "trigger_accepted": accepted,
            }
        },
    }


def test_b2_uses_structure_adapter_as_score_owner_not_legacy_heuristic():
    result = build_live_context(
        **_base_inputs(),
        structure_adapter=_adapter(accepted=True),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert result["fast_qualification_used_for_scoring"] is True
    assert result["structure_adapter_used_for_scoring"] is True
    assert row["structure_trigger_score"] == 100.0
    assert row["trigger_accepted"] is True
    assert row["structure_source_status"] == "AVAILABLE"
    assert row["source_provenance"]["structure_adapter_model"] == (
        "SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1"
    )
    # Legacy Sonar FAILED_BREAKOUT is not independently re-read here.
    assert all(x["type"] != "FAILED_BREAKOUT" for x in row["penalties"])


def test_b2_adapter_failed_breakout_scores_zero_and_adds_penalty():
    result = build_live_context(
        **_base_inputs(),
        structure_adapter=_adapter(
            accepted=False,
            failed_breakout=True,
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["structure_trigger_score"] == 0.0
    assert row["trigger_accepted"] is False
    assert any(
        x["type"] == "FAILED_BREAKOUT"
        and x["source"] == "STRUCTURE_ADAPTER"
        for x in row["penalties"]
    )


def test_b2_adapter_failed_reclaim_scores_zero_and_adds_penalty():
    result = build_live_context(
        **_base_inputs(),
        structure_adapter=_adapter(
            accepted=False,
            failed_reclaim=True,
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["structure_trigger_score"] == 0.0
    assert row["trigger_accepted"] is False
    assert any(
        x["type"] == "FAILED_RECLAIM"
        and x["source"] == "STRUCTURE_ADAPTER"
        for x in row["penalties"]
    )


def test_b2_nonaccepted_structure_is_not_given_partial_legacy_score():
    result = build_live_context(
        **_base_inputs(),
        structure_adapter=_adapter(accepted=False),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["structure_trigger_score"] is None
    assert row["trigger_accepted"] is False


def test_b2_stale_structure_fails_closed_to_null():
    result = build_live_context(
        **_base_inputs(),
        structure_adapter=_adapter(
            accepted=True,
            source_evaluated_at="2026-10-07T23:40:00Z",
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert STRUCTURE_SOURCE_MAX_AGE_SECONDS == 900.0
    assert row["structure_source_status"] == "STALE_REJECTED"
    assert row["structure_trigger_score"] is None
    assert row["trigger_accepted"] is None
    assert row["structure_trigger_evidence"] == {}


def test_scoring_preserves_unknown_trigger_as_unknown_and_never_ready():
    state = classify_rotation_state(
        rotation_score=80.0,
        ignition_score=90.0,
        trigger_accepted=None,
        penalties=[],
    )

    assert state["state"] == "HYPER_ARMED"
