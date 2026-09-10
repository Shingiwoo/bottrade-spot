#!/usr/bin/env python3
"""Spot V4 Counter-BTC Expansion Profile shadow V1.

Research-only, causal profile for Spot LONG candidates while BTC 15m and 1h
returns are both negative. The objective is opportunity discovery during BTC
down regimes, not merely defensive filtering.

The profile separates two causal subtypes:
- ACTIVE_COUNTER_BTC_LEADER: independent cross-TF relative-strength expansion.
- BTC_PULLBACK_CONTINUATION: 15m ignition with structural room while broader
  macro context is not strongly risk-off.

It never mutates canonical READY or execution state. Outcome fields are
strictly audit-only and must never be used by classify_candidate(). Thresholds
remain prospective research hypotheses, not production policy.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

MODEL = "SPOT_V4_COUNTER_BTC_EXPANSION_PROFILE_SHADOW_V1"


@dataclass(frozen=True)
class ShadowDecision:
    action: str
    reason: str
    state: str
    subtype: str | None = None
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
    usdt1h = _f(row, "usdt_d_delta_1h_pp")
    btc_stress = str(row.get("btc_stress_state") or "").upper()

    required = (btc15, btc1h, coin1h, rs15, rs1h, rs4h, room1h, move)
    if any(v is None for v in required):
        return ShadowDecision("WAIT_CONTEXT", "INCOMPLETE_CAUSAL_FEATURES", "INCOMPLETE")

    if not (btc15 < 0.0 and btc1h < 0.0):
        return ShadowDecision("OUT_OF_SCOPE", "BTC_NOT_STRICT_DOWN", "OUT_OF_SCOPE")

    # Room is a gating dimension before classifying the opportunity subtype.
    # Keep this conservative and shadow-only; production anti-chase is unchanged.
    if room1h >= -0.75:
        return ShadowDecision("WAIT_ROOM", "INSUFFICIENT_STRUCTURAL_ROOM", "ROOM_CONSTRAINED")

    # A negative/flat checkpoint move is not yet an active 15m ignition.
    if move <= 0.0:
        return ShadowDecision("WAIT_REQUALIFICATION", "CHECKPOINT_IGNITION_NOT_ACTIVE", "WEAK_IGNITION")

    if rs15 > 0.0 and (coin1h <= 0.0 or rs1h <= 0.0):
        return ShadowDecision("BLOCK_SHADOW", "MICRO_SPIKE_WITHOUT_1H_CONFIRMATION", "MICRO_SPIKE")

    if rs4h >= 1.0 and rs1h < 0.55 and rs15 < 0.20:
        return ShadowDecision("WAIT_REQUALIFICATION", "HTF_LEADER_CURRENT_EDGE_DECAY", "DECAYING_LEADER")

    # Subtype 1: genuine independent leader while BTC is down.
    if coin1h >= 0.25 and rs1h >= 0.50 and rs15 >= 0.25:
        # A very extended checkpoint move under explicit BTC weakness + rising
        # USDT.D is retained for requalification instead of being chased. This
        # addresses the causal SQQQ failure without changing production gates.
        if move >= 2.0 and btc_stress == "WEAK" and usdt1h is not None and usdt1h > 0.0:
            return ShadowDecision(
                "WAIT_REQUALIFICATION",
                "RISK_OFF_LATE_EXTENSION",
                "LATE_COUNTER_BTC_EXTENSION",
                "ACTIVE_COUNTER_BTC_LEADER",
            )
        return ShadowDecision(
            "ALLOW_SHADOW",
            "ACTIVE_COUNTER_BTC_LEADERSHIP",
            "COUNTER_BTC_EXPANSION",
            "ACTIVE_COUNTER_BTC_LEADER",
        )

    # Subtype 2: BTC pullback, but coin has clean 15m ignition and room. This
    # deliberately permits cases such as AMD that are not strong RS1h leaders.
    macro_not_riskoff = btc_stress not in {"WEAK", "STRESS"} or (usdt1h is not None and usdt1h <= 0.0)
    if move >= 0.50 and coin1h > 0.0 and rs15 >= 0.25 and macro_not_riskoff:
        return ShadowDecision(
            "ALLOW_SHADOW",
            "BTC_PULLBACK_WITH_COIN_IGNITION_AND_ROOM",
            "COUNTER_BTC_EXPANSION",
            "BTC_PULLBACK_CONTINUATION",
        )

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
        "profile_subtype": decision.subtype,
        "canonical_ready_allowed": decision.canonical_ready_allowed,
        "execution_effect": decision.execution_effect,
        "outcome_used_for_selection": decision.outcome_used_for_selection,
        "forward_max_pct_audit_only": forward_max,
        "hit_4pct_audit_only": None if forward_max is None else forward_max >= 4.0,
    }
