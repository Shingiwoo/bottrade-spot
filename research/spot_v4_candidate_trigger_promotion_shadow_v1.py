#!/usr/bin/env python3
"""Spot V4 candidate -> trigger/promotion shadow V1.

Research-only classifier. It never mutates canonical READY or execution state.
Outcome fields may be supplied for audit reporting, but are never used by
``classify_candidate``.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Any

MODEL = "SPOT_V4_CANDIDATE_TRIGGER_PROMOTION_SHADOW_V1"

HARD_BLOCKER_PREFIXES = (
    "ROOM_INVALID_CURRENT_GENERATION",
    "ROOM_BELOW_MIN:",
    "ROOM_PCT_REQUIRED",
    "FRESH_STRUCTURE_REQUIRED",
    "FRESH_BASE_OR_HIGHER_LOW_REQUIRED",
    "CONTINUATION_ACCEPTANCE_REQUIRED",
    "SUPPORT_REVALIDATION_REQUIRED",
    "SUPPORT_MATURITY_REQUIRED",
    "RISK_GEOMETRY_REVALIDATION_REQUIRED",
    "STOP_SAFETY_REVALIDATION_REQUIRED",
    "ANTI_CHASE_REVALIDATION_REQUIRED",
)


@dataclass(frozen=True)
class ShadowDecision:
    action: str
    reason: str
    canonical_ready_allowed: bool = False
    execution_effect: str = "NONE"
    outcome_used_for_selection: bool = False


def _has_hard_blocker(blockers: Iterable[str]) -> bool:
    return any(
        any(str(blocker).startswith(prefix) for prefix in HARD_BLOCKER_PREFIXES)
        for blocker in blockers
    )


def classify_candidate(row: Mapping[str, Any]) -> ShadowDecision:
    """Classify one causal candidate using only contemporaneous features."""
    if not bool(row.get("geometry_valid")):
        return ShadowDecision("NO_SHADOW", "GEOMETRY_NOT_VALID")

    readiness = int(row.get("execution_readiness_score") or 0)
    if readiness < 4:
        return ShadowDecision("WAIT_READINESS_REQUALIFICATION", f"EXECUTION_READINESS_{readiness}_LT4")

    if not bool(row.get("trigger_stage")):
        return ShadowDecision("WAIT_TRIGGER_STAGE", "TRIGGER_STAGE_NOT_REACHED")

    blockers = tuple(str(v) for v in (row.get("blockers") or ()))
    if _has_hard_blocker(blockers):
        return ShadowDecision("HOLD_HARD_BLOCKER", "HARD_CAUSAL_BLOCKER_PRESENT")

    # Bounded V1 hypothesis from the 2026-09-09 cohort: readiness=5 is a
    # review fast-path candidate; readiness=4 remains confirmation-only.
    if readiness >= 5:
        return ShadowDecision("PROMOTION_REVIEW_SHADOW", "EXECUTION_READINESS_5_WITH_CLEAN_GEOMETRY_TRIGGER")

    return ShadowDecision("HOLD_CONFIRMATION_SHADOW", "EXECUTION_READINESS_4_REQUIRES_ADDITIONAL_CONFIRMATION")


def audit_fixture(row: Mapping[str, Any]) -> dict[str, Any]:
    decision = classify_candidate(row)
    return {
        "model": MODEL,
        "symbol": row.get("symbol"),
        "decision": decision.action,
        "decision_reason": decision.reason,
        "canonical_ready_allowed": decision.canonical_ready_allowed,
        "execution_effect": decision.execution_effect,
        "outcome_used_for_selection": decision.outcome_used_for_selection,
        "forward_max_pct_audit_only": row.get("forward_max_pct"),
        "hit_4pct_audit_only": (
            None if row.get("forward_max_pct") is None
            else float(row["forward_max_pct"]) >= 4.0
        ),
    }
