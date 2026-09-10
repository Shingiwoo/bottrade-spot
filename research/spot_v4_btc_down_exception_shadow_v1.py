#!/usr/bin/env python3
"""Spot V4 Counter-BTC Expansion market/regime overlay shadow V1.

Research-only causal overlay for Spot LONG candidates while BTC 15m and 1h
returns are both negative. It does NOT replace or assign the existing Rise
Profile primary_profile. Rise Profile remains the movement-shape/persistence
owner; Strategy Matrix remains the thesis owner; Entry Planner remains the
entry-policy/causal-geometry owner.

The overlay identifies two prospective subtypes:
- ACTIVE_COUNTER_BTC_LEADER
- BTC_PULLBACK_CONTINUATION

Outcome fields are audit-only and never selection inputs. The overlay cannot
create canonical READY or authorize execution.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

MODEL = "SPOT_V4_COUNTER_BTC_EXPANSION_OVERLAY_SHADOW_V1"
MARKET_OVERLAY = "COUNTER_BTC_EXPANSION"
SIGNAL_PLANE = "RESEARCH"
SIGNAL_ELIGIBILITY = "RESEARCH"
EXECUTION_MODE_ELIGIBILITY = ("SIMULATE",)


@dataclass(frozen=True)
class ShadowDecision:
    action: str
    reason: str
    state: str
    subtype: str | None = None
    market_overlay: str | None = None
    canonical_ready_allowed: bool = False
    canonical_execution_eligible: bool = False
    execution_effect: str = "NONE"
    outcome_used_for_selection: bool = False
    primary_profile_mutation: bool = False
    strategy_mutation: bool = False


def _f(row: Mapping[str, Any], key: str) -> float | None:
    value = row.get(key)
    try:
        return None if value is None else float(value)
    except (TypeError, ValueError):
        return None


def _decision(action: str, reason: str, state: str, subtype: str | None = None) -> ShadowDecision:
    return ShadowDecision(
        action=action,
        reason=reason,
        state=state,
        subtype=subtype,
        market_overlay=MARKET_OVERLAY if subtype is not None else None,
    )


def classify_candidate(row: Mapping[str, Any]) -> ShadowDecision:
    """Classify only contemporaneous point-in-time market/context features."""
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
        return _decision("WAIT_CONTEXT", "INCOMPLETE_CAUSAL_FEATURES", "INCOMPLETE")

    if not (btc15 < 0.0 and btc1h < 0.0):
        return _decision("OUT_OF_SCOPE", "BTC_NOT_STRICT_DOWN", "OUT_OF_SCOPE")

    # This is descriptive shadow geometry only. It does not replace the active
    # production MIN_ROOM_PCT=4.0 gate or Entry Planner geometry checks.
    if room1h >= -0.75:
        return _decision("WAIT_ROOM", "INSUFFICIENT_COUNTER_BTC_SHADOW_ROOM", "ROOM_CONSTRAINED")

    if move <= 0.0:
        return _decision("WAIT_REQUALIFICATION", "CHECKPOINT_IGNITION_NOT_ACTIVE", "WEAK_IGNITION")

    if rs15 > 0.0 and (coin1h <= 0.0 or rs1h <= 0.0):
        return _decision("BLOCK_SHADOW", "MICRO_SPIKE_WITHOUT_1H_CONFIRMATION", "MICRO_SPIKE")

    if rs4h >= 1.0 and rs1h < 0.55 and rs15 < 0.20:
        return _decision("WAIT_REQUALIFICATION", "HTF_LEADER_CURRENT_EDGE_DECAY", "DECAYING_LEADER")

    if coin1h >= 0.25 and rs1h >= 0.50 and rs15 >= 0.25:
        if move >= 2.0 and btc_stress == "WEAK" and usdt1h is not None and usdt1h > 0.0:
            return _decision(
                "WAIT_REQUALIFICATION",
                "RISK_OFF_LATE_EXTENSION",
                "LATE_COUNTER_BTC_EXTENSION",
                "ACTIVE_COUNTER_BTC_LEADER",
            )
        return _decision(
            "ALLOW_SHADOW",
            "ACTIVE_COUNTER_BTC_LEADERSHIP",
            "COUNTER_BTC_OVERLAY_ACTIVE",
            "ACTIVE_COUNTER_BTC_LEADER",
        )

    macro_not_riskoff = btc_stress not in {"WEAK", "STRESS"} or (
        usdt1h is not None and usdt1h <= 0.0
    )
    if move >= 0.50 and coin1h > 0.0 and rs15 >= 0.25 and macro_not_riskoff:
        return _decision(
            "ALLOW_SHADOW",
            "BTC_PULLBACK_WITH_COIN_IGNITION_AND_ROOM",
            "COUNTER_BTC_OVERLAY_ACTIVE",
            "BTC_PULLBACK_CONTINUATION",
        )

    if coin1h > 0.0 and rs15 > 0.0 and rs1h > 0.0 and rs4h > 0.0:
        return _decision(
            "ALLOW_SHADOW_REVIEW",
            "POSITIVE_MULTI_TF_RELATIVE_STRENGTH",
            "BORDERLINE_LEADER",
        )

    return _decision(
        "WAIT_REQUALIFICATION",
        "COUNTER_BTC_EDGE_NOT_CONFIRMED",
        "UNCONFIRMED",
    )


def audit_fixture(row: Mapping[str, Any]) -> dict[str, Any]:
    """Attach audit-only outcome without changing the frozen decision."""
    decision = classify_candidate(row)
    forward_max = _f(row, "forward_max_pct")
    source_primary_profile = row.get("primary_profile")
    source_strategy_cell = row.get("strategy_cell") or row.get("matrix_cell")
    return {
        "model": MODEL,
        "symbol": row.get("symbol"),
        "detection_id": row.get("detection_id"),
        "source_primary_profile": source_primary_profile,
        "source_strategy_cell": source_strategy_cell,
        "market_overlay": decision.market_overlay,
        "counter_btc_subtype": decision.subtype,
        "decision": decision.action,
        "decision_reason": decision.reason,
        "state": decision.state,
        "signal_plane": SIGNAL_PLANE,
        "signal_eligibility": SIGNAL_ELIGIBILITY,
        "execution_mode_eligibility": list(EXECUTION_MODE_ELIGIBILITY),
        "canonical_ready_allowed": decision.canonical_ready_allowed,
        "canonical_execution_eligible": decision.canonical_execution_eligible,
        "execution_effect": decision.execution_effect,
        "outcome_used_for_selection": decision.outcome_used_for_selection,
        "primary_profile_mutation": decision.primary_profile_mutation,
        "strategy_mutation": decision.strategy_mutation,
        "forward_max_pct_audit_only": forward_max,
        "hit_4pct_audit_only": None if forward_max is None else forward_max >= 4.0,
    }
