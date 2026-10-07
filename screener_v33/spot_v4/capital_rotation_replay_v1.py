from __future__ import annotations

"""Causal historical replay orchestration for Capital Rotation V1."""

from datetime import UTC, date, datetime, time, timedelta
from typing import Any, Mapping

from .capital_rotation_sector_map_v1 import build_sector_map
from .capital_rotation_scoring_v1 import build_scored_snapshot
from .capital_rotation_v1 import DailySeries, build_historical_memory_snapshot

MODEL = "SPOT_V4_CAPITAL_ROTATION_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"


def end_of_day_ms(day: date) -> int:
    stamp = datetime.combine(day, time(23, 59, 59, 999000), tzinfo=UTC)
    return int(stamp.timestamp() * 1000)


def research_split(day: date) -> str:
    if day.year < 2026:
        return "WARM_UP_OR_REFERENCE"
    return "RECENT_HOLDOUT"


def build_replay_day(
    *,
    day: date,
    series_by_symbol: Mapping[str, DailySeries],
    taxonomy: Mapping[str, Any],
) -> dict[str, Any]:
    observed_at_ms = end_of_day_ms(day)
    memory = build_historical_memory_snapshot(
        series_by_symbol,
        observed_at_ms=observed_at_ms,
    )
    if not memory.get("no_lookahead"):
        raise AssertionError("MEMORY_NO_LOOKAHEAD_FAIL")

    sector_map = build_sector_map(memory, taxonomy)
    scores = build_scored_snapshot(memory, sector_map, live_by_symbol={})

    max_source_ms = memory.get("max_source_timestamp_ms")
    causal = max_source_ms is None or int(max_source_ms) <= observed_at_ms
    if not causal:
        raise AssertionError("REPLAY_SOURCE_AFTER_OBSERVED_AT")

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "snapshot_at": memory["snapshot_at"],
        "snapshot_day": day.isoformat(),
        "research_split": research_split(day),
        "taxonomy_version": taxonomy.get("taxonomy_version"),
        "taxonomy_mode": taxonomy.get("taxonomy_mode"),
        "history_mode": "CANONICAL_SELF_DOWNLOADED",
        "max_source_timestamp_ms": max_source_ms,
        "max_source_timestamp": memory.get("max_source_timestamp"),
        "no_lookahead": causal,
        "future_outcome_read": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "memory": memory,
        "sector_map": sector_map,
        "scores": scores,
    }


def iter_days(start: date, end: date):
    if end < start:
        raise ValueError("END_BEFORE_START")
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def replay_summary(day_payload: Mapping[str, Any]) -> dict[str, Any]:
    memory = day_payload.get("memory") if isinstance(day_payload.get("memory"), Mapping) else {}
    sector_map = (
        day_payload.get("sector_map")
        if isinstance(day_payload.get("sector_map"), Mapping)
        else {}
    )
    scores = day_payload.get("scores") if isinstance(day_payload.get("scores"), Mapping) else {}
    candidates = [
        row for row in (scores.get("candidates") or [])
        if isinstance(row, Mapping)
    ]

    state_counts: dict[str, int] = {}
    for row in candidates:
        state = str(row.get("rotation_state") or "UNKNOWN")
        state_counts[state] = state_counts.get(state, 0) + 1

    top_rotation = sorted(
        candidates,
        key=lambda row: -float(
            (row.get("scores") or {}).get("rotation_potential")
            if (row.get("scores") or {}).get("rotation_potential") is not None
            else -1
        ),
    )[:20]

    return {
        "snapshot_at": day_payload.get("snapshot_at"),
        "snapshot_day": day_payload.get("snapshot_day"),
        "research_split": day_payload.get("research_split"),
        "no_lookahead": day_payload.get("no_lookahead"),
        "future_outcome_read": False,
        "taxonomy_version": day_payload.get("taxonomy_version"),
        "taxonomy_mode": day_payload.get("taxonomy_mode"),
        "memory_counts": memory.get("counts"),
        "taxonomy_coverage_pct": sector_map.get("taxonomy_coverage_pct"),
        "sector_count": (sector_map.get("counts") or {}).get("sectors"),
        "candidate_count": scores.get("candidate_count"),
        "state_counts": dict(sorted(state_counts.items())),
        "top_rotation": [
            {
                "symbol": row.get("symbol"),
                "sector_id": row.get("sector_id"),
                "rotation_state": row.get("rotation_state"),
                "rotation_potential": (row.get("scores") or {}).get("rotation_potential"),
                "ignition_now": (row.get("scores") or {}).get("ignition_now"),
                "confidence": (row.get("scores") or {}).get("confidence"),
            }
            for row in top_rotation
        ],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
    }
