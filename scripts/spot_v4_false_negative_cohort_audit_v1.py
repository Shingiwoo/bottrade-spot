#!/usr/bin/env python3
from __future__ import annotations

"""Read-only v3.3.35 -> V4 false-negative cohort audit.

Consumes the append-only ``forward_high_mover_v3335.jsonl`` journal and measures
how far each eventual high mover progressed *before* its first +4% forward
milestone.  This gives V4 a stable recall denominator without treating mutable
``latest_primary_blocker`` as historical truth.

The audit never changes runtime state, strategy thresholds, canonical READY, or
production gates.  It uses only the Python standard library.
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import json
import math
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FALSE_NEGATIVE_COHORT_AUDIT_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"

READY_BEFORE_4 = "READY_BEFORE_4"
ARMED_BEFORE_4 = "ARMED_BEFORE_4_MISSED_READY"
WATCH_BEFORE_4 = "WATCH_BEFORE_4_NO_ARMED"
DISCOVERY_BEFORE_4 = "DISCOVERY_BEFORE_4_NO_WATCH"
LATE_OR_MISSED = "LATE_OR_MISSED_DISCOVERY"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _before_or_at(row: Mapping[str, Any], stage_key: str) -> bool:
    stage = _ts(row.get(stage_key))
    milestone = _ts(row.get("first_4pct_at"))
    return stage is not None and milestone is not None and stage <= milestone


def _lead_minutes(row: Mapping[str, Any], stage_key: str) -> float | None:
    stage = _ts(row.get(stage_key))
    milestone = _ts(row.get("first_4pct_at"))
    if stage is None or milestone is None:
        return None
    return round((milestone - stage).total_seconds() / 60.0, 6)


def load_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="strict") as handle:
        for lineno, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"JSONL_INVALID_LINE:{lineno}") from exc
            if not isinstance(row, dict):
                raise RuntimeError(f"JSONL_ROW_NOT_OBJECT:{lineno}")
            rows.append(row)
    return rows


def _classify(rows: list[Mapping[str, Any]]) -> str:
    if any(_before_or_at(row, "first_ready_at") for row in rows):
        return READY_BEFORE_4
    if any(_before_or_at(row, "first_armed_at") for row in rows):
        return ARMED_BEFORE_4
    if any(_before_or_at(row, "first_watch_at") for row in rows):
        return WATCH_BEFORE_4
    if any(_before_or_at(row, "first_discovered_at") for row in rows):
        return DISCOVERY_BEFORE_4
    return LATE_OR_MISSED


def _representative(rows: list[Mapping[str, Any]], classification: str) -> Mapping[str, Any]:
    stage_key = {
        READY_BEFORE_4: "first_ready_at",
        ARMED_BEFORE_4: "first_armed_at",
        WATCH_BEFORE_4: "first_watch_at",
        DISCOVERY_BEFORE_4: "first_discovered_at",
    }.get(classification)
    candidates = rows
    if stage_key:
        eligible = [row for row in rows if _before_or_at(row, stage_key)]
        if eligible:
            candidates = eligible

    def key(row: Mapping[str, Any]) -> tuple[float, float, float]:
        lead = _lead_minutes(row, stage_key) if stage_key else None
        max_return = _float(row.get("max_forward_return_pct")) or 0.0
        checkpoint = _ts(row.get("checkpoint_at"))
        # Prefer the longest genuinely early lead, then larger realized movement,
        # then the earlier checkpoint.  This is deterministic and documented.
        return (
            lead if lead is not None else -1e18,
            max_return,
            -(checkpoint.timestamp() if checkpoint else 0.0),
        )

    return max(candidates, key=key)


def build_report(rows: list[Mapping[str, Any]], *, high_mover_pct: float = 20.0) -> dict[str, Any]:
    threshold = max(0.0, float(high_mover_pct))
    high_rows = [row for row in rows if (_float(row.get("max_forward_return_pct")) or 0.0) + 1e-12 >= threshold]
    grouped: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in high_rows:
        symbol = str(row.get("symbol") or "").upper()
        if symbol:
            grouped[symbol].append(row)

    symbol_rows: list[dict[str, Any]] = []
    latest_blockers = Counter()
    for symbol in sorted(grouped):
        cohort = grouped[symbol]
        classification = _classify(cohort)
        rep = _representative(cohort, classification)
        ready_ever = any(_ts(row.get("first_ready_at")) is not None for row in cohort)
        max_return = max((_float(row.get("max_forward_return_pct")) or 0.0) for row in cohort)
        stage_key = {
            READY_BEFORE_4: "first_ready_at",
            ARMED_BEFORE_4: "first_armed_at",
            WATCH_BEFORE_4: "first_watch_at",
            DISCOVERY_BEFORE_4: "first_discovered_at",
        }.get(classification)
        blocker = str(rep.get("latest_primary_blocker") or "")
        if blocker:
            latest_blockers[blocker] += 1
        symbol_rows.append({
            "symbol": symbol,
            "classification": classification,
            "observation_count": len(cohort),
            "ready_ever": ready_ever,
            "max_forward_return_pct": round(max_return, 6),
            "representative_observation_id": rep.get("observation_id"),
            "representative_checkpoint_at": rep.get("checkpoint_at"),
            "representative_checkpoint_price": rep.get("checkpoint_price"),
            "representative_checkpoint_change_24h_pct": rep.get("checkpoint_change_24h_pct"),
            "representative_first_4pct_at": rep.get("first_4pct_at"),
            "representative_stage_at": rep.get(stage_key) if stage_key else None,
            "lead_minutes_before_4pct": _lead_minutes(rep, stage_key) if stage_key else None,
            "latest_primary_blocker_snapshot_only": blocker or None,
        })

    counts = Counter(row["classification"] for row in symbol_rows)
    no_ready = sum(not row["ready_ever"] for row in symbol_rows)
    armed_misses = [row for row in symbol_rows if row["classification"] == ARMED_BEFORE_4]
    armed_misses.sort(
        key=lambda row: (
            -(float(row["lead_minutes_before_4pct"]) if row["lead_minutes_before_4pct"] is not None else -1e18),
            -float(row["max_forward_return_pct"]),
            row["symbol"],
        )
    )

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": "NO",
        "methodology": {
            "high_mover_threshold_pct": threshold,
            "first_milestone_pct": 4.0,
            "denominator": "UNIQUE_SYMBOL_WITH_ANY_OBSERVATION_MAX_FORWARD_RETURN_AT_OR_ABOVE_THRESHOLD",
            "stage_priority": [READY_BEFORE_4, ARMED_BEFORE_4, WATCH_BEFORE_4, DISCOVERY_BEFORE_4, LATE_OR_MISSED],
            "representative": "MAX_STAGE_LEAD_BEFORE_FIRST_4PCT_THEN_MAX_FORWARD_RETURN_THEN_EARLIEST_CHECKPOINT",
            "latest_primary_blocker_warning": "MUTABLE_SNAPSHOT_ONLY_NOT_HISTORICAL_BLOCKER_AT_STAGE",
        },
        "journal_row_count": len(rows),
        "high_mover_observation_count": len(high_rows),
        "high_mover_symbol_count": len(symbol_rows),
        "ready_ever_symbol_count": len(symbol_rows) - no_ready,
        "no_ready_ever_symbol_count": no_ready,
        "classification_counts": dict(sorted(counts.items())),
        "armed_before_4_missed_ready_count": len(armed_misses),
        "latest_primary_blocker_snapshot_counts": dict(latest_blockers.most_common()),
        "top_armed_before_4_misses": armed_misses[:20],
        "symbols": symbol_rows,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    counts = report.get("classification_counts") or {}
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"JOURNAL_ROW_COUNT={report.get('journal_row_count')}")
    print(f"HIGH_MOVER_OBSERVATION_COUNT={report.get('high_mover_observation_count')}")
    print(f"HIGH_MOVER_SYMBOL_COUNT={report.get('high_mover_symbol_count')}")
    print(f"READY_EVER_SYMBOL_COUNT={report.get('ready_ever_symbol_count')}")
    print(f"NO_READY_EVER_SYMBOL_COUNT={report.get('no_ready_ever_symbol_count')}")
    for key in (READY_BEFORE_4, ARMED_BEFORE_4, WATCH_BEFORE_4, DISCOVERY_BEFORE_4, LATE_OR_MISSED):
        print(f"{key}_COUNT={int(counts.get(key, 0))}")
    print("LATEST_PRIMARY_BLOCKER_WARNING=MUTABLE_SNAPSHOT_ONLY_NOT_HISTORICAL_BLOCKER_AT_STAGE")
    for row in report.get("top_armed_before_4_misses") or []:
        print("ARMED_MISS=" + json.dumps(row, sort_keys=True))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Spot V4 false-negative cohort audit")
    parser.add_argument("--journal", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--high-mover-pct", type=float, default=20.0)
    args = parser.parse_args()

    rows = load_rows(args.journal.resolve())
    report = build_report(rows, high_mover_pct=args.high_mover_pct)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
