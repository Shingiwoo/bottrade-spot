#!/usr/bin/env python3
from __future__ import annotations

"""Research-only matrix gate for requalification-aware early entry.

The gate does not change Strategy Matrix thresholds. It consumes the matched
cells produced by the existing Strategy Matrix after requalification-aware
geometry has been evaluated. It only classifies shadow readiness; it cannot
create canonical READY, paper fills, Telegram signals, or live orders.
"""

from dataclasses import dataclass
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_EARLY_ENTRY_REQUALIFICATION_MATRIX_GATE_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
SELECTION_USES_OUTCOME = False

STRONG_CELLS = frozenset(
    {
        "FAST_MOMENTUM",
        "MEDIUM_MOMENTUM",
        "MEDIUM_BREAKOUT",
    }
)

REQUALIFICATION_BLOCKED = "REQUALIFICATION_BLOCKED"
WATCH_NO_STRONG_MATRIX = "WATCH_NO_STRONG_MATRIX"
WATCH_SINGLE_STRONG_CELL = "WATCH_SINGLE_STRONG_CELL"
ARMED_STRONG_CONFLUENCE = "ARMED_STRONG_CONFLUENCE"
HIGH_CONFIDENCE_WAIT_GEOMETRY = "HIGH_CONFIDENCE_WAIT_GEOMETRY"
HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW = "HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW"


@dataclass(frozen=True)
class GateDecision:
    state: str
    strong_cells: tuple[str, ...]
    strong_cell_count: int
    requalification_eligible: bool
    geometry_complete: bool
    high_confidence: bool
    execution_effect: str = EXECUTION_EFFECT


def _normalize_cells(cells: Iterable[Any] | None) -> tuple[str, ...]:
    values = {
        str(item).strip().upper()
        for item in (cells or [])
        if str(item).strip()
    }
    return tuple(sorted(values))


def evaluate_gate(
    *,
    requalification_eligible: bool,
    matched_cells: Iterable[Any] | None,
    geometry_complete: bool = False,
) -> GateDecision:
    """Classify one requalified candidate without creating execution state."""

    matched = set(_normalize_cells(matched_cells))
    strong = tuple(sorted(matched & STRONG_CELLS))
    count = len(strong)

    if not requalification_eligible:
        state = REQUALIFICATION_BLOCKED
    elif count == 0:
        state = WATCH_NO_STRONG_MATRIX
    elif count == 1:
        state = WATCH_SINGLE_STRONG_CELL
    elif count == 2:
        state = ARMED_STRONG_CONFLUENCE
    elif not geometry_complete:
        state = HIGH_CONFIDENCE_WAIT_GEOMETRY
    else:
        state = HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW

    return GateDecision(
        state=state,
        strong_cells=strong,
        strong_cell_count=count,
        requalification_eligible=bool(requalification_eligible),
        geometry_complete=bool(geometry_complete),
        high_confidence=(count == len(STRONG_CELLS)),
    )


def evaluate_payload(payload: Mapping[str, Any]) -> dict[str, Any]:
    decision = evaluate_gate(
        requalification_eligible=bool(payload.get("requalification_eligible")),
        matched_cells=payload.get("matched_cells") or [],
        geometry_complete=bool(payload.get("geometry_complete")),
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "selection_uses_outcome": SELECTION_USES_OUTCOME,
        "ready_mutation": False,
        "strategy_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "trigger_contract": {
            "primary_structure_tf": "15m",
            "execution_precision_tf": "5m",
            "one_hour_role": "CONTEXT_NOT_TRIGGER",
        },
        "required_high_confidence_cells": sorted(STRONG_CELLS),
        "state": decision.state,
        "strong_cells": list(decision.strong_cells),
        "strong_cell_count": decision.strong_cell_count,
        "requalification_eligible": decision.requalification_eligible,
        "geometry_complete": decision.geometry_complete,
        "high_confidence": decision.high_confidence,
    }
