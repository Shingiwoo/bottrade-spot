#!/usr/bin/env python3
from __future__ import annotations

"""Read-only 4% vs 3% vs 2% room-threshold sensitivity on exact R2 evidence.

This tool does not mutate Spot V4. It consumes an already validated
SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2 report and asks two distinct
questions without conflating them:

1. Does the rearm adapter falsely block source S/R evidence that already says
   room_gate_pass=True but exposes no numeric room percentage?
2. After correcting only that adapter mismatch, what additional candidates
   appear if the numeric minimum-room threshold is hypothetically 3% or 2%
   instead of the production 4%?

`ROOM_PCT_REQUIRED` remains fail-closed unless the source room contract itself
already says room_valid=True with room_pct=None. Other room provenance blockers
and every non-room blocker are preserved.
"""

import argparse
from collections import Counter
from datetime import datetime
import json
import math
from pathlib import Path
import re
from typing import Any, Mapping, Optional

MODEL = "SPOT_V4_ROOM_THRESHOLD_SENSITIVITY_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2"
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
ROOM_THRESHOLD_ACTIVE_CHANGE = "NO"

PRIMARY = ("TUTUSDT", "REDUSDT", "LAUSDT", "XAIUSDT")
CONTROLS = ("ACEUSDT", "EDENUSDT", "GPSUSDT", "ONGUSDT", "OPNUSDT")
DEFAULT_THRESHOLDS = (4.0, 3.0, 2.0)

ROOM_BELOW_RE = re.compile(r"^ROOM_BELOW_MIN:([0-9]+(?:\.[0-9]+)?)<([0-9]+(?:\.[0-9]+)?)$")
ROOM_PROVENANCE_BLOCKERS = {
    "ROOM_RECOMPUTE_REQUIRED",
    "ROOM_EVIDENCE_GENERATION_MISMATCH",
    "ROOM_EVIDENCE_PREDATES_TRIGGER",
}


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_thresholds(text: str) -> tuple[float, ...]:
    values: list[float] = []
    for token in str(text).split(","):
        token = token.strip()
        if not token:
            continue
        value = float(token)
        if value <= 0 or value > 10:
            raise ValueError(f"ROOM_THRESHOLD_OUT_OF_RANGE:{value}")
        if value not in values:
            values.append(value)
    if not values:
        raise ValueError("ROOM_THRESHOLDS_EMPTY")
    return tuple(values)


def _accepted_at_key(value: Any) -> tuple[int, str]:
    text = str(value or "")
    try:
        return (0, datetime.fromisoformat(text.replace("Z", "+00:00")).isoformat())
    except ValueError:
        return (1, text)


def _room_adapter_mismatch(room: Mapping[str, Any], blockers: list[str]) -> bool:
    """Source room gate passes, but adapter asks for a numeric room anyway."""
    return bool(
        room.get("room_valid") is True
        and fnum(room.get("room_pct")) is None
        and "ROOM_PCT_REQUIRED" in blockers
    )


def _numeric_room_from_blockers(blockers: list[str]) -> Optional[float]:
    values: list[float] = []
    for blocker in blockers:
        match = ROOM_BELOW_RE.match(str(blocker))
        if match:
            values.append(float(match.group(1)))
    if not values:
        return None
    return min(values)


def _adjust_blockers(
    blockers: list[str],
    room: Mapping[str, Any],
    *,
    threshold: float,
) -> dict[str, Any]:
    room_pct = fnum(room.get("room_pct"))
    blocker_room_pct = _numeric_room_from_blockers(blockers)
    if room_pct is None:
        room_pct = blocker_room_pct

    adapter_mismatch = _room_adapter_mismatch(room, blockers)
    source_room_pass_without_numeric = bool(
        room.get("room_valid") is True and room_pct is None
    )
    provenance_blocked = any(item in ROOM_PROVENANCE_BLOCKERS for item in blockers)

    # Numeric threshold counterfactual is allowed only when room provenance is
    # otherwise intact. A zero room remains blocked at all tested thresholds and
    # safely covers the inside-resistance case.
    numeric_threshold_pass = bool(
        room_pct is not None
        and room_pct + 1e-9 >= float(threshold)
        and not provenance_blocked
    )
    source_contract_pass = bool(
        source_room_pass_without_numeric
        and not provenance_blocked
    )
    room_pass_cf = bool(numeric_threshold_pass or source_contract_pass)

    adjusted: list[str] = []
    removed: list[str] = []
    for blocker in blockers:
        text = str(blocker)
        if ROOM_BELOW_RE.match(text):
            if numeric_threshold_pass:
                removed.append(text)
                continue
            adjusted.append(text)
            continue
        if text == "ROOM_PCT_REQUIRED":
            if source_contract_pass:
                removed.append(text)
                continue
            adjusted.append(text)
            continue
        if text == "ROOM_INVALID_CURRENT_GENERATION":
            if room_pass_cf:
                removed.append(text)
                continue
            adjusted.append(text)
            continue
        adjusted.append(text)

    # If the source had a 4%-formatted blocker and still fails a lower threshold,
    # keep it as evidence rather than fabricating a new production blocker string.
    adjusted = list(dict.fromkeys(adjusted))
    removed = list(dict.fromkeys(removed))
    return {
        "threshold_pct": float(threshold),
        "room_pct": room_pct,
        "source_room_valid": room.get("room_valid"),
        "source_room_minimum_pct": fnum(room.get("minimum_room_pct")),
        "source_contract_pass_without_numeric": source_contract_pass,
        "adapter_mismatch_candidate": adapter_mismatch,
        "numeric_threshold_pass": numeric_threshold_pass,
        "room_pass_counterfactual": room_pass_cf,
        "provenance_blocked": provenance_blocked,
        "removed_room_blockers": removed,
        "remaining_blockers": adjusted,
        "threshold_only_candidate": len(adjusted) == 0,
    }


def _outcome(lane: Mapping[str, Any]) -> str:
    replay = amap(lane.get("ordered_tp1_replay"))
    return str(replay.get("state") or "NO_REPLAY")


def build_report(source: Mapping[str, Any], thresholds: tuple[float, ...]) -> dict[str, Any]:
    if str(source.get("model") or "") != SOURCE_MODEL:
        raise RuntimeError(f"SOURCE_MODEL_MISMATCH:{source.get('model')}!=${SOURCE_MODEL}")
    summary = amap(source.get("summary"))
    if summary.get("primary_identity_integrity_pass") is not True:
        raise RuntimeError("SOURCE_PRIMARY_IDENTITY_INTEGRITY_NOT_PASS")
    if alist(source.get("frame_errors")):
        raise RuntimeError("SOURCE_FRAME_ERRORS_PRESENT")

    source_rows = {
        str(row.get("symbol") or ""): row
        for row in alist(source.get("symbols"))
        if isinstance(row, Mapping)
    }
    missing = [symbol for symbol in PRIMARY if symbol not in source_rows]
    if missing:
        raise RuntimeError("SOURCE_PRIMARY_SYMBOL_MISSING:" + ",".join(missing))

    generation_rows: list[dict[str, Any]] = []
    for symbol, source_row in source_rows.items():
        cohort = "PRIMARY" if symbol in PRIMARY else "CONTROL" if symbol in CONTROLS else "OTHER"
        for generation in alist(source_row.get("generations")):
            if not isinstance(generation, Mapping):
                continue
            lane = amap(generation.get("current"))
            if not lane.get("acceptance_found"):
                continue
            blockers = [str(item) for item in alist(lane.get("blockers"))]
            room = amap(lane.get("room"))
            sensitivity = {
                f"{threshold:g}": _adjust_blockers(blockers, room, threshold=threshold)
                for threshold in thresholds
            }
            generation_rows.append({
                "symbol": symbol,
                "cohort": cohort,
                "observation_id": source_row.get("observation_id"),
                "generation_number": generation.get("generation_number"),
                "trigger_at": generation.get("original_trigger_at"),
                "accepted_at": lane.get("accepted_at"),
                "first_4pct_at": source_row.get("first_4pct_at"),
                "original_blockers": blockers,
                "source_room": dict(room),
                "source_strategy_ready_executable_shadow": lane.get("strategy_ready_executable_shadow"),
                "source_counterfactual_ready": lane.get("counterfactual_ready"),
                "ordered_tp1_replay_state": _outcome(lane),
                "sensitivity": sensitivity,
            })

    threshold_summaries: dict[str, Any] = {}
    for threshold in thresholds:
        key = f"{threshold:g}"
        candidates = [row for row in generation_rows if amap(amap(row.get("sensitivity")).get(key)).get("threshold_only_candidate")]
        primary_candidates = [row for row in candidates if row.get("cohort") == "PRIMARY"]
        control_candidates = [row for row in candidates if row.get("cohort") == "CONTROL"]

        def earliest_by_symbol(rows: list[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
            selected: dict[str, Mapping[str, Any]] = {}
            for row in sorted(rows, key=lambda item: (str(item.get("symbol") or ""), _accepted_at_key(item.get("accepted_at")))):
                selected.setdefault(str(row.get("symbol") or ""), row)
            return list(selected.values())

        earliest_primary = earliest_by_symbol(primary_candidates)
        earliest_control = earliest_by_symbol(control_candidates)
        primary_outcomes = Counter(str(row.get("ordered_tp1_replay_state") or "NO_REPLAY") for row in earliest_primary)
        resolved = primary_outcomes.get("TP1_FIRST", 0) + primary_outcomes.get("STOP_FIRST", 0)
        precision = (
            round(primary_outcomes.get("TP1_FIRST", 0) / resolved * 100.0, 3)
            if resolved else None
        )
        adapter_candidates = [
            row for row in generation_rows
            if amap(amap(row.get("sensitivity")).get(key)).get("adapter_mismatch_candidate")
        ]
        numeric_candidates = [
            row for row in candidates
            if amap(amap(row.get("sensitivity")).get(key)).get("numeric_threshold_pass")
        ]
        threshold_summaries[key] = {
            "threshold_pct": threshold,
            "accepted_generation_count": len(generation_rows),
            "primary_candidate_generation_count": len(primary_candidates),
            "primary_candidate_symbol_count": len(earliest_primary),
            "control_pressure_generation_count": len(control_candidates),
            "control_pressure_symbol_count": len(earliest_control),
            "adapter_mismatch_accepted_generation_count": len(adapter_candidates),
            "numeric_threshold_candidate_generation_count": len(numeric_candidates),
            "earliest_primary_outcomes": dict(primary_outcomes),
            "earliest_primary_resolved_count": resolved,
            "earliest_primary_tp1_rate_pct": precision,
            "earliest_primary_candidates": [
                {
                    "symbol": row.get("symbol"),
                    "generation_number": row.get("generation_number"),
                    "accepted_at": row.get("accepted_at"),
                    "room_pct": amap(amap(row.get("sensitivity")).get(key)).get("room_pct"),
                    "adapter_mismatch_candidate": amap(amap(row.get("sensitivity")).get(key)).get("adapter_mismatch_candidate"),
                    "outcome": row.get("ordered_tp1_replay_state"),
                }
                for row in earliest_primary
            ],
        }

    keys = [f"{threshold:g}" for threshold in thresholds]
    baseline_key = keys[0]
    baseline = amap(threshold_summaries.get(baseline_key))
    for key in keys:
        item = threshold_summaries[key]
        item["incremental_primary_symbols_vs_first_threshold"] = (
            int(item.get("primary_candidate_symbol_count") or 0)
            - int(baseline.get("primary_candidate_symbol_count") or 0)
        )
        item["incremental_control_symbols_vs_first_threshold"] = (
            int(item.get("control_pressure_symbol_count") or 0)
            - int(baseline.get("control_pressure_symbol_count") or 0)
        )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "room_threshold_active_change": ROOM_THRESHOLD_ACTIVE_CHANGE,
        "source_model": SOURCE_MODEL,
        "source_report_model": source.get("model"),
        "methodology": {
            "primary_identity_reused_from_r2": True,
            "thresholds_pct": list(thresholds),
            "candidate_selection_uses_future_outcome": False,
            "source_room_valid_true_plus_none_is_policy_pass": True,
            "room_pct_required_removed_only_when_source_room_valid_true": True,
            "numeric_room_threshold_recomputed": True,
            "room_provenance_blockers_preserved": True,
            "non_room_blockers_preserved": True,
            "inside_resistance_zero_room_not_rescued": True,
            "canonical_ready_created": False,
            "active_config_mutated": False,
        },
        "summary": {
            "source_primary_identity_integrity_pass": True,
            "accepted_generation_count": len(generation_rows),
            "primary_accepted_generation_count": sum(row.get("cohort") == "PRIMARY" for row in generation_rows),
            "control_accepted_generation_count": sum(row.get("cohort") == "CONTROL" for row in generation_rows),
            "adapter_mismatch_generation_count": sum(
                any(amap(amap(row.get("sensitivity")).get(key)).get("adapter_mismatch_candidate") for key in keys)
                for row in generation_rows
            ),
            "thresholds": threshold_summaries,
        },
        "generations": generation_rows,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("summary"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print("ROOM_THRESHOLD_ACTIVE_CHANGE=NO")
    print(f"ADAPTER_MISMATCH_GENERATION_COUNT={summary.get('adapter_mismatch_generation_count')}")
    for key, item in amap(summary.get("thresholds")).items():
        row = amap(item)
        print("THRESHOLD=" + json.dumps({
            "threshold_pct": row.get("threshold_pct"),
            "primary_candidate_generations": row.get("primary_candidate_generation_count"),
            "primary_candidate_symbols": row.get("primary_candidate_symbol_count"),
            "control_pressure_generations": row.get("control_pressure_generation_count"),
            "control_pressure_symbols": row.get("control_pressure_symbol_count"),
            "incremental_primary_symbols_vs_first": row.get("incremental_primary_symbols_vs_first_threshold"),
            "incremental_control_symbols_vs_first": row.get("incremental_control_symbols_vs_first_threshold"),
            "primary_tp1_rate_pct": row.get("earliest_primary_tp1_rate_pct"),
            "primary_outcomes": row.get("earliest_primary_outcomes"),
            "primary_candidates": row.get("earliest_primary_candidates"),
        }, sort_keys=True))


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only Spot V4 room 4/3/2 sensitivity forensic")
    parser.add_argument("--r2-report", type=Path, required=True)
    parser.add_argument("--json-out", type=Path, required=True)
    parser.add_argument("--thresholds", default="4,3,2")
    args = parser.parse_args()

    source = json.loads(args.r2_report.read_text(encoding="utf-8"))
    thresholds = parse_thresholds(args.thresholds)
    report = build_report(source, thresholds)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
