from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import (
    ROOM_SOURCE_MAX_AGE_SECONDS,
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
                    "decay_flags": [],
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
                    "room": {
                        "room_pct": 25.0,
                        "blocked": True,
                    },
                    "reservoir_flow": {},
                    "immediate_flow": {},
                    "availability": {},
                }
            ],
        },
    }


def _room_adapter(
    *,
    room_pct: float | None = 8.0,
    hard_block: bool = False,
    open_room: bool = False,
    source_evaluated_at: str = "2026-10-07T23:59:50Z",
    timeframe: str = "4h",
) -> dict:
    nearest = None if open_room else {
        "direction": "RESISTANCE",
        "timeframe": timeframe,
        "bottom": 10.5,
        "top": 10.8,
        "zone_id": f"{timeframe}:RESISTANCE:1",
    }
    return {
        "model": "SPOT_V4_CAPITAL_ROTATION_ROOM_ADAPTER_V1",
        "schema_version": "1.0.0",
        "source_evaluated_at": source_evaluated_at,
        "rows": {
            "AAAUSDT": {
                "symbol": "AAAUSDT",
                "source_status": "AVAILABLE",
                "source_evaluated_at": source_evaluated_at,
                "nearest_supply": nearest,
                "major_htf_supply": (
                    nearest if timeframe == "4h" and nearest else None
                ),
                "room_pct": None if open_room else room_pct,
                "hard_block": hard_block,
                "inside_active_resistance": hard_block,
                "open_room_no_active_resistance": open_room,
                "resistance_authority_state": (
                    "HARD_BLOCK_MATURE_RESISTANCE"
                    if hard_block
                    else "NO_ACTIVE_RESISTANCE"
                ),
                "target_feasibility_status": (
                    "BLOCKED_MATURE_ACTIVE_RESISTANCE"
                    if hard_block
                    else "STRUCTURALLY_FEASIBLE"
                ),
            }
        },
    }


def test_b3_room_adapter_is_score_owner_not_major_mover_room_proxy():
    result = build_live_context(
        **_inputs(),
        room_adapter=_room_adapter(room_pct=8.0),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert result["room_adapter_used_for_scoring"] is True
    assert result["major_mover_room_used_for_scoring"] is False
    assert result["fast_qualification_used_for_scoring"] is True
    assert row["room_score"] == 40.0
    assert row["room_pct"] == 8.0
    assert row["nearest_supply"]["timeframe"] == "4h"
    assert row["major_htf_supply"]["timeframe"] == "4h"
    assert row["room_source_status"] == "AVAILABLE"
    # Major-Mover proxy says blocked, but is no longer room authority.
    assert all(
        x["type"] != "INSIDE_MAJOR_SUPPLY"
        for x in row["penalties"]
    )


def test_b3_hard_block_maps_to_zero_room_and_existing_supply_penalty():
    result = build_live_context(
        **_inputs(),
        room_adapter=_room_adapter(
            room_pct=0.0,
            hard_block=True,
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["room_score"] == 0.0
    assert any(
        x["type"] == "INSIDE_MAJOR_SUPPLY"
        and x["source"] == "ROOM_ADAPTER"
        for x in row["penalties"]
    )


def test_b3_explicit_open_room_scores_full_without_fabricated_supply():
    result = build_live_context(
        **_inputs(),
        room_adapter=_room_adapter(
            room_pct=None,
            open_room=True,
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["room_score"] == 100.0
    assert row["room_pct"] is None
    assert row["nearest_supply"] is None
    assert row["major_htf_supply"] is None


def test_b3_stale_room_fails_closed_to_null():
    result = build_live_context(
        **_inputs(),
        room_adapter=_room_adapter(
            source_evaluated_at="2026-10-07T23:40:00Z",
        ),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert ROOM_SOURCE_MAX_AGE_SECONDS == 900.0
    assert row["room_source_status"] == "STALE_REJECTED"
    assert row["room_score"] is None
    assert row["room_evidence"] == {}


def test_b3_missing_room_adapter_does_not_fallback_to_major_mover_room():
    result = build_live_context(
        **_inputs(),
        evaluated_at=NOW,
    )
    row = result["rows"]["AAAUSDT"]

    assert row["room_score"] is None
    assert row["room_source_status"] == "MISSING"
    assert result["room_adapter_used_for_scoring"] is False
    assert result["major_mover_room_used_for_scoring"] is False
