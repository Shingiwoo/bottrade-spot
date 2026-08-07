"""Strict promotion bridge from gainer diagnostics into a pre-pump Main lane.

v3.3.33 adds three quality controls proven necessary by the LQTY/FF shadow
window: premium-zone setups must retest, role-reversal support must mature, and
ranking persistence must be observed before a diagnostic can advance to the
execution trigger state.
"""

from __future__ import annotations

from typing import Any, Mapping

from .config import CONFIG


PRE_PUMP_MODE = "PRE_PUMP_STRUCTURE_ARMED"
PRE_PUMP_WATCH = "PRE_PUMP_WATCH"
PRE_PUMP_ARMED = "ARMED"


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _event_key(event: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(event, Mapping):
        return None
    return {
        "direction": str(event.get("direction", "")),
        "kind": str(event.get("kind", "")),
        "level": event.get("level"),
        "event_at": event.get("event_at"),
        "close": event.get("close"),
    }


def evaluate_pre_pump_structure(
    *,
    current_price: float,
    features: Mapping[str, Any],
    smc: Mapping[str, Any],
    support_resistance: Mapping[str, Any],
) -> dict[str, Any]:
    """Return a deterministic pre-pump promotion decision.

    Structural failures reject promotion. Quality conditions that can improve
    through time (support maturity, premium retest and rank persistence) retain
    the candidate but hold it at WATCH/WAIT_RETEST instead of READY eligibility.
    """
    enabled = bool(CONFIG.get("PRE_PUMP_STRUCTURE_PROMOTION_ENABLED", True))
    setup = smc.get("setup_structure") if isinstance(smc, Mapping) else None
    internal = smc.get("internal_execution") if isinstance(smc, Mapping) else None
    setup = setup if isinstance(setup, Mapping) else {}
    internal = internal if isinstance(internal, Mapping) else {}
    direction_gate = smc.get("ready_direction_gate") if isinstance(smc, Mapping) else None
    direction_gate = direction_gate if isinstance(direction_gate, Mapping) else {}
    phase = features.get("recent_impulse_phase") if isinstance(features, Mapping) else None
    phase = phase if isinstance(phase, Mapping) else {}

    setup_event = setup.get("bullish_bos_after_choch") or setup.get("last_event")
    internal_event = internal.get("last_event")
    setup_fresh = bool(setup.get("fresh_bullish_choch_then_bos", False))
    setup_bullish = str(setup.get("bias", "")) == "BULLISH"
    internal_bearish = str((internal_event or {}).get("direction", "")) == "BEARISH"
    execution_score = int(smc.get("execution_readiness_score", 0) or 0)
    execution_min = int(CONFIG.get("PRE_PUMP_EXECUTION_SCORE_MIN", 4))
    phase_name = str(phase.get("phase", "UNKNOWN"))
    post_pump = phase_name == "POST_PUMP_RETRACE"

    trigger_event = None
    if (
        isinstance(internal_event, Mapping)
        and str(internal_event.get("direction", "")) == "BULLISH"
        and str(internal_event.get("kind", "")) == "BOS"
    ):
        trigger_event = internal_event
    elif isinstance(setup_event, Mapping):
        trigger_event = setup_event
    trigger_reference = _float((trigger_event or {}).get("level"), current_price)
    if trigger_reference <= 0:
        trigger_reference = current_price

    chase_pct = (
        max(0.0, (current_price / trigger_reference - 1.0) * 100.0)
        if trigger_reference > 0 else 999.0
    )
    max_chase_pct = float(CONFIG.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5))

    room = support_resistance.get("nearest_resistance_room_pct")
    room_pct = None if room is None else _float(room)
    room_pass = bool(support_resistance.get("room_gate_pass", False))
    resistance = support_resistance.get("nearest_resistance")
    resistance_above = True
    if isinstance(resistance, Mapping):
        resistance_top = _float(resistance.get("top"))
        resistance_above = resistance_top > current_price

    support = support_resistance.get("nearest_support")
    support_candidate = support_resistance.get("nearest_support_candidate") or support
    support_maturity_pass = bool(
        support_resistance.get(
            "support_maturity_gate_pass",
            bool(support and (support or {}).get("maturity_pass", True)),
        )
    )
    require_mature_support = bool(CONFIG.get("PRE_PUMP_REQUIRE_MATURE_SUPPORT", True))

    dealing_zone = str((smc.get("dealing_range") or {}).get("zone", "UNKNOWN"))
    premium_zone = bool(
        dealing_zone == "PREMIUM"
        or "PREMIUM_ZONE" in set(smc.get("warnings", []) or [])
    )
    premium_retest_required = bool(
        premium_zone and CONFIG.get("PRE_PUMP_PREMIUM_REQUIRES_RETEST", True)
    )
    support_retest_required = bool(require_mature_support and not support_maturity_pass)
    retest_required = bool(premium_retest_required or support_retest_required)

    persistence = features.get("gainer_persistence") if isinstance(features, Mapping) else None
    persistence = persistence if isinstance(persistence, Mapping) else {}
    persistence_observed = bool(persistence)
    persistence_min = int(CONFIG.get("PRE_PUMP_GAINER_PERSISTENCE_MIN_SCANS", 2))
    persistence_count = int(persistence.get("consecutive_scans", 0) or 0)
    persistence_pass = bool(
        not persistence_observed or persistence_count >= persistence_min
    )

    blockers: list[str] = []
    if not enabled:
        blockers.append("PRE_PUMP_PROMOTION_DISABLED")
    if not setup_fresh:
        blockers.append("FRESH_SETUP_BULLISH_CHOCH_BOS_REQUIRED")
    if not setup_bullish:
        blockers.append("SETUP_STRUCTURE_NOT_BULLISH")
    if internal_bearish:
        blockers.append("LATEST_INTERNAL_BREAK_BEARISH")
    if not bool(direction_gate.get("passed", False)):
        blockers.append("SMC_DIRECTION_GATE_NOT_PASSED")
    if execution_score < execution_min:
        blockers.append("EXECUTION_READINESS_BELOW_MIN")
    if post_pump:
        blockers.append("POST_PUMP_RETRACE_REQUIRES_REARM")
    if chase_pct > max_chase_pct:
        blockers.append("PRE_PUMP_CHASE_TOO_FAR")
    if not resistance_above:
        blockers.append("NEAREST_RESISTANCE_NOT_ABOVE_PRICE")

    structural_blockers = list(blockers)
    eligible = not structural_blockers
    status = None
    soft_blockers: list[str] = []
    if eligible:
        if support_retest_required:
            status = "WAIT_RETEST"
            soft_blockers.append("ROLE_REVERSAL_SUPPORT_NOT_MATURE")
            if premium_retest_required:
                soft_blockers.append("PREMIUM_ZONE_RETEST_REQUIRED")
        elif premium_retest_required:
            # Premium score-4 structures are observable but never directly
            # READY.  Revalidation must prove touch -> acceptance -> later hold.
            status = PRE_PUMP_ARMED
            soft_blockers.append("PREMIUM_ZONE_TWO_STAGE_RETEST_REQUIRED")
        elif not persistence_pass:
            status = PRE_PUMP_WATCH
            soft_blockers.append("GAINER_PERSISTENCE_NOT_CONFIRMED")
        elif room_pass and room_pct is not None:
            status = "WAIT_TRIGGER"
        else:
            status = PRE_PUMP_WATCH
            soft_blockers.append(
                "CANONICAL_ROOM_UNAVAILABLE"
                if room_pct is None else "WAIT_RESISTANCE_BREAK_RETEST"
            )
    blockers.extend(soft_blockers)

    return {
        "eligible": eligible,
        "mode": PRE_PUMP_MODE,
        "status": status,
        "trigger_reference": round(trigger_reference, 10),
        "trigger_event": _event_key(trigger_event),
        "setup_event": _event_key(setup_event),
        "internal_event": _event_key(internal_event),
        "execution_readiness_score": execution_score,
        "execution_readiness_min": execution_min,
        "room_pct": None if room_pct is None else round(room_pct, 4),
        "room_gate_pass": room_pass,
        "nearest_resistance": resistance,
        "nearest_support": support,
        "nearest_support_candidate": support_candidate,
        "support_maturity_gate_pass": support_maturity_pass,
        "retest_required": retest_required,
        "retest_reasons": soft_blockers,
        "retest_zone": support_candidate,
        "premium_zone": premium_zone,
        "dealing_range_zone": dealing_zone,
        "gainer_persistence": dict(persistence),
        "gainer_persistence_pass": persistence_pass,
        "gainer_persistence_min_scans": persistence_min,
        "chase_distance_pct": round(chase_pct, 4),
        "max_chase_distance_pct": max_chase_pct,
        "phase": phase_name,
        "blockers": list(dict.fromkeys(blockers)),
        "warnings": [
            "LEGACY_RSI_STOCH_HTF_ALIGNMENT_NOT_HARD_BLOCKING",
            "DIAGNOSTIC_PROMOTION_REQUIRES_REVALIDATION",
        ] if eligible else [],
        "execution_stage": (
            "ARMED" if status == PRE_PUMP_ARMED else "WATCH"
        ),
        "policy": "STRICT_DIAGNOSTIC_TO_PRE_PUMP_PROMOTION_V3335",
    }


__all__ = [
    "PRE_PUMP_MODE",
    "PRE_PUMP_WATCH",
    "PRE_PUMP_ARMED",
    "evaluate_pre_pump_structure",
]
