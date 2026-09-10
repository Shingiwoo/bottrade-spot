#!/usr/bin/env python3
"""Research-only Strategy Matrix promotion registry + conservative arbitrator.

This observer consumes the existing SPOT_V4_STRATEGY_MATRIX_SHADOW_V1 summary.
It NEVER mutates canonical READY, strategy ownership, paper execution, Telegram,
or live order state. Promotion candidates are reviewable metadata only.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import os
from pathlib import Path
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1"
SOURCE_SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
READY_ALLOWED = False

PROMOTION_CANDIDATE = "PROMOTION_CANDIDATE"
VALIDATION = "VALIDATION"
WAIT_SAMPLE = "WAIT_SAMPLE"
EVIDENCE_MISSING = "EVIDENCE_MISSING"

# Frozen from the 2026-09-10 forward-evidence review. This registry is policy
# metadata, not an adaptive model: outcome fields are forbidden from arbitration.
CELL_STATUS: dict[str, str] = {
    "FAST_MOMENTUM": PROMOTION_CANDIDATE,
    "MEDIUM_MOMENTUM": PROMOTION_CANDIDATE,
    "MEDIUM_TREND_FOLLOWING": PROMOTION_CANDIDATE,
    "SWING_MOMENTUM": PROMOTION_CANDIDATE,
    "FAST_PULLBACK": VALIDATION,
    "MEDIUM_PULLBACK": VALIDATION,
    "SWING_PULLBACK": VALIDATION,
    "SWING_TREND_FOLLOWING": VALIDATION,
    "FAST_BREAKOUT": WAIT_SAMPLE,
    "MEDIUM_BREAKOUT": WAIT_SAMPLE,
    "SWING_BREAKOUT": WAIT_SAMPLE,
    "FAST_REVERSAL_EXHAUSTION": EVIDENCE_MISSING,
    "MEDIUM_REVERSAL_EXHAUSTION": EVIDENCE_MISSING,
    "SWING_REVERSAL_RECLAIM": EVIDENCE_MISSING,
}

LANES = ("FAST", "MEDIUM", "SWING")


def _split_cell(cell: str) -> tuple[str, str]:
    cell = str(cell).upper().strip()
    for lane in LANES:
        prefix = lane + "_"
        if cell.startswith(prefix):
            return lane, cell[len(prefix):]
    return "UNKNOWN", cell


def validate_source(summary: Mapping[str, Any]) -> list[str]:
    """Return contract violations. Empty list means safe to observe."""
    errors: list[str] = []
    if summary.get("model") != SOURCE_MODEL:
        errors.append("SOURCE_MODEL_MISMATCH")
    if str(summary.get("schema_version")) != SOURCE_SCHEMA_VERSION:
        errors.append("SOURCE_SCHEMA_MISMATCH")
    if summary.get("execution_effect") != "NONE":
        errors.append("SOURCE_EXECUTION_EFFECT_NOT_NONE")
    for key in (
        "production_mutation",
        "strategy_mutation",
        "ready_mutation",
        "telegram_mutation",
        "live_order_change",
        "selection_uses_outcome",
    ):
        if bool(summary.get(key)):
            errors.append(f"SOURCE_UNSAFE_{key.upper()}")
    if summary.get("outcome_selection_feedback") not in (None, "FORBIDDEN"):
        errors.append("SOURCE_OUTCOME_FEEDBACK_NOT_FORBIDDEN")
    return errors


def arbitrate(matched_cells: Sequence[str]) -> dict[str, Any]:
    """Conservative, outcome-blind arbitration over current matrix matches."""
    normalized = sorted({str(cell).upper().strip() for cell in matched_cells if str(cell).strip()})
    known = [cell for cell in normalized if cell in CELL_STATUS]
    unknown = [cell for cell in normalized if cell not in CELL_STATUS]
    promotable = [cell for cell in known if CELL_STATUS[cell] == PROMOTION_CANDIDATE]

    base: dict[str, Any] = {
        "matched_cells": normalized,
        "known_matches": known,
        "unknown_matches": unknown,
        "promotable_matches": promotable,
        "secondary_matches": [cell for cell in known if cell not in promotable],
        "primary_cell": None,
        "primary_lane": None,
        "primary_strategy": None,
        "confidence": "NONE",
        "promotable": False,
        "ready_allowed": False,
        "execution_effect": EXECUTION_EFFECT,
    }

    if unknown:
        base.update(
            conflict_state="UNKNOWN_CELL_CONFLICT",
            arbitration_reason="UNKNOWN_MATRIX_CELL_PRESENT",
        )
        return base

    if not promotable:
        base.update(
            conflict_state="NO_PROMOTABLE_MATCH",
            arbitration_reason="NO_PROMOTION_CANDIDATE_CELL_MATCHED",
        )
        return base

    families = {_split_cell(cell)[1] for cell in promotable}
    if len(families) > 1:
        base.update(
            conflict_state="STRATEGY_CONFLICT_SHADOW",
            arbitration_reason="MULTIPLE_PROMOTABLE_STRATEGY_FAMILIES",
            secondary_matches=[cell for cell in known],
        )
        return base

    lanes = {_split_cell(cell)[0] for cell in promotable}
    if len(lanes) > 1:
        base.update(
            conflict_state="LANE_CONFLICT_SHADOW",
            arbitration_reason="SAME_STRATEGY_FAMILY_MATCHED_MULTIPLE_LANES",
            secondary_matches=[cell for cell in known],
        )
        return base

    primary = promotable[0]
    lane, strategy = _split_cell(primary)
    base.update(
        primary_cell=primary,
        primary_lane=lane,
        primary_strategy=strategy,
        confidence="PROMOTION_CANDIDATE_REVIEWABLE",
        promotable=True,
        conflict_state="NONE",
        arbitration_reason="SINGLE_UNCONFLICTED_PROMOTION_CANDIDATE",
        secondary_matches=[cell for cell in known if cell != primary],
    )
    return base


def build_snapshot(summary: Mapping[str, Any]) -> dict[str, Any]:
    violations = validate_source(summary)
    observed_at = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    if violations:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "observed_at": observed_at,
            "source_model": summary.get("model"),
            "source_observed_at": summary.get("observed_at"),
            "integrity": "FAIL",
            "integrity_violations": violations,
            "execution_effect": EXECUTION_EFFECT,
            "ready_allowed": READY_ALLOWED,
            "production_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "routes": [],
        }

    routes: list[dict[str, Any]] = []
    state_counts: Counter[str] = Counter()
    for match in summary.get("active_matches") or []:
        if not isinstance(match, Mapping):
            continue
        decision = arbitrate(match.get("matched_cells") or [])
        state_counts[str(decision["conflict_state"])] += 1
        routes.append({
            "detection_id": match.get("detection_id"),
            "symbol": match.get("symbol"),
            "detection_at": match.get("detection_at"),
            "age_min": match.get("age_min"),
            "macro_regime": match.get("macro_regime"),
            **decision,
        })

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at,
        "source_model": SOURCE_MODEL,
        "source_schema_version": SOURCE_SCHEMA_VERSION,
        "source_observed_at": summary.get("observed_at"),
        "integrity": "PASS",
        "integrity_violations": [],
        "registry_evidence_as_of": "2026-09-10",
        "registry": dict(CELL_STATUS),
        "registry_counts": dict(Counter(CELL_STATUS.values())),
        "route_count": len(routes),
        "route_state_counts": dict(sorted(state_counts.items())),
        "routes": routes,
        "outcome_used_for_arbitration": False,
        "execution_effect": EXECUTION_EFFECT,
        "ready_allowed": READY_ALLOWED,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }


def _atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def main() -> int:
    parser = argparse.ArgumentParser()
    root = Path("/home/coin_screener_v4_0_0_rc1_1")
    parser.add_argument(
        "--source",
        type=Path,
        default=root / "research/spot_v4_strategy_matrix_shadow_v1/latest_summary.json",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=root / "research/spot_v4_strategy_matrix_promotion_arbitrator_v1/latest.json",
    )
    args = parser.parse_args()
    source = json.loads(args.source.read_text(encoding="utf-8"))
    snapshot = build_snapshot(source)
    _atomic_json(args.output, snapshot)
    print(json.dumps(snapshot, ensure_ascii=False, sort_keys=True))
    return 0 if snapshot["integrity"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
