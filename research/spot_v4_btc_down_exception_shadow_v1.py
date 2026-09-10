#!/usr/bin/env python3
"""Spot V4 BTC-down exception shadow V1.

Research-only, causal classifier for Spot LONG candidates while BTC 15m and 1h
returns are both negative. It never mutates canonical READY or execution state.
Outcome fields are audit-only and must never be used by classify_candidate().

V1 intentionally uses broad state classification rather than fitted production
thresholds. Thresholds are hypotheses from a small settled cohort and require
prospective validation before any promotion.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

MODEL = "SPOT_V4_BTC_DOWN_EXCEPTION_SHADOW_V1"


@dataclass(frozen=True)
class ShadowDecision:
    action: str
    reason: str
    state: str
    canonical_ready_allowed: bool = False
    execution_effect: str = "NONE"
    outcome_used_for_selection: bool = False


def _f(row: Mapping[str, Any], key: str) -> float | None:
    value = row.get(key)
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def classify_candidate(row: Mapping[str, Any]) -> ShadowDecision:
    """Classify using contemporaneous point-in-time features only."""
    btc15 = _f(row, "btc_ret_15m_pct")
    btc1h = _f(row, "btc_ret_1h_pct")
    coin1h = _f(row, "coin_ret_1h_pct")
    rs15 = _f(row, "rs_15m_vs_btc_pp")
    rs1h = _f(row, "rs_1h_vs_btc_pp")
    rs4h = _f(row, "rs_4h_vs_btc_pp")
    room1h = _f(row, "distance_prev_1h_high_pct")
    move = _f(row, "move_from_checkpoint_pct")

    required = (btc15, btc1h, coin1h, rs15, rs1h, rs4h, room1h, move)
    if any(v is None for v in required):
        return ShadowDecision("WAIT_CONTEXT", "INCOMPLETE_CAUSAL_FEATURES", "INCOMPLETE")

    if not (btc15 < 0.0 and btc1h < 0.0):
        return ShadowDecision("OUT_OF_SCOPE", "BTC_NOT_STRICT_DOWN", "OUT_OF_SCOPE")

    # Obvious weak/no-ignition region from the forensic cohort. Kept shadow-only.
    if move <= 0.341:
        return ShadowDecision("BLOCK_SHADOW", "INSUFFICIENT_CHECKPOINT_IGNITION", "WEAK_IGNITION")

    # Positive 15m impulse without current 1h leadership is treated as micro spike.
    if rs15 > 0.0 and (coin1h <= 0.0 or rs1h <= 0.0):
        return ShadowDecision("BLOCK_SHADOW", "MICRO_SPIKE_WITHOUT_1H_CONFIRMATION", "MICRO_SPIKE")

    # Strong old 4h leadership whose 1h/15m edge has materially collapsed.
    if rs4h >= 1.0 and rs1h < 0.55 and rs15 < 0.20:
        return ShadowDecision("WAIT_REQUALIFICATION", "HTF_LEADER_CURRENT_EDGE_DECAY", "DECAYING_LEADER")

    # Structural ceiling: current cohort winners had materially more room. This is
    # deliberately WAIT, not a production rejection, until prospective evidence.
    if room1h >= -0.615:
        return ShadowDecision("WAIT_ROOM", "NEAR_PREVIOUS_1H_HIGH", "ROOM_CONSTRAINED")

    # Active cross-TF leadership. 15m remains timing evidence; 1h is confirmation.
    if coin1h > 0.0 and rs1h >= 0.50 and rs15 >= 0.25:
        return ShadowDecision("ALLOW_SHADOW", "ACTIVE_COUNTER_BTC_LEADERSHIP", "ACTIVE_COUNTER_BTC_LEADER")

    # Borderline path: positive 1h coin return and positive RS across all horizons,
    # but not enough evidence for active-leader state. Preserve for observation.
    if coin1h > 0.0 and rs15 > 0.0 and rs1h > 0.0 and rs4h > 0.0:
        return ShadowDecision("ALLOW_SHADOW_REVIEW", "POSITIVE_MULTI_TF_RELATIVE_STRENGTH", "BORDERLINE_LEADER")

    return ShadowDecision("WAIT_REQUALIFICATION", "COUNTER_BTC_EDGE_NOT_CONFIRMED", "UNCONFIRMED")


def audit_fixture(row: Mapping[str, Any]) -> dict[str, Any]:
    decision = classify_candidate(row)
    forward_max = _f(row, "forward_max_pct")
    return {
        "model": MODEL,
        "symbol": row.get("symbol"),
        "detection_id": row.get("detection_id"),
        "decision": decision.action,
        "decision_reason": decision.reason,
        "state": decision.state,
        "canonical_ready_allowed": decision.canonical_ready_allowed,
        "execution_effect": decision.execution_effect,
        "outcome_used_for_selection": decision.outcome_used_for_selection,
        "forward_max_pct_audit_only": forward_max,
        "hit_4pct_audit_only": None if forward_max is None else forward_max >= 4.0,
    }
