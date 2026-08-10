from __future__ import annotations

"""SPOT V4 opportunity ranking and remaining-edge research.

The scorer is intentionally non-executing. It ranks already-discovered Spot
opportunities but never creates READY, changes canonical blockers, changes risk
or room thresholds, or mutates the paper executor.

A critical invariant is that post-entry outcomes (TP1/STOP, MFE/MAE, lifecycle
profit) are never read by the score. Those fields may be used later only to
evaluate whether a frozen ranking tier was useful.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import math
from typing import Any, Mapping

from .calibration import infer_prior_move_consumed_pct
from .promotion import (
    ARMED_WAIT_FINAL_TRIGGER,
    CANONICAL_READY,
    TERMINAL_WAIT_REARM,
    WATCH_ACCEPTED_CONFIRMATION_PENDING,
    WATCH_BLOCKED_SAFETY_GEOMETRY,
    WATCH_STRUCTURE_FORMING,
    evaluate_promotion,
)

VERSION = "SPOT_V4_OPPORTUNITY_RANKING_V1"
EXECUTION_EFFECT = "NONE"

HIGH_PRIORITY = "P1_HIGH_PRIORITY"
MEDIUM_PRIORITY = "P1_MEDIUM_PRIORITY"
MONITOR = "P1_MONITOR"
LOW_EDGE = "P1_LOW_EDGE"

# These fields are explicitly forbidden from score computation. Tests assert
# that changing them cannot change score or tier.
FORBIDDEN_OUTCOME_FIELDS = frozenset({
    "ordered_tp1_replay",
    "ordered_tp1_outcome",
    "canonical_outcome",
    "outcome",
    "mfe_pct",
    "mae_pct",
    "mfe_r",
    "mae_r",
    "highest_tp_hit",
    "closed_at",
    "exit_price",
    "net_pnl",
})


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    if text.endswith(" UTC"):
        text = text[:-4] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _support_selected(row: Mapping[str, Any]) -> Mapping[str, Any]:
    return _map(_map(row.get("execution_support")).get("selected"))


def _support_age_minutes(row: Mapping[str, Any]) -> float | None:
    selected = _support_selected(row)
    confirmed = _ts(selected.get("confirmed_at"))
    trigger = _ts(row.get("trigger_at") or row.get("accepted_at"))
    if confirmed is None or trigger is None:
        return None
    return max(0.0, (trigger - confirmed).total_seconds() / 60.0)


def _risk_pct(row: Mapping[str, Any]) -> float | None:
    selected = _support_selected(row)
    for value in (
        selected.get("risk_pct"),
        row.get("local_risk_pct"),
        _map(row.get("research_plan")).get("risk_pct"),
    ):
        number = _float(value)
        if number is not None:
            return number
    entry = _float(row.get("entry_reference"))
    invalid = _float(_map(row.get("research_plan")).get("invalid") or _map(row.get("research_plan")).get("invalid_below"))
    if entry and invalid and 0 < invalid < entry:
        return (entry - invalid) / entry * 100.0
    return None


def _room_pct(row: Mapping[str, Any]) -> float | None:
    snr = _map(row.get("support_resistance"))
    value = _float(snr.get("nearest_resistance_room_pct"))
    if value is not None:
        return value
    state = str(snr.get("room_state") or _map(row.get("research_plan")).get("room_state") or "").upper()
    if state == "OPEN_ROOM_NO_ACTIVE_RESISTANCE":
        return 999.0
    return None


def _remaining_edge_pct(row: Mapping[str, Any]) -> float | None:
    explicit = _float(row.get("remaining_edge_pct"))
    if explicit is not None:
        return explicit
    room = _room_pct(row)
    if room is not None and room < 900:
        return room
    entry = _float(row.get("entry_reference"))
    tp1 = _float(_map(row.get("research_plan")).get("tp1"))
    if entry and tp1 and tp1 > entry:
        return (tp1 / entry - 1.0) * 100.0
    return None


def _smc_score(row: Mapping[str, Any]) -> tuple[float | None, bool | None]:
    smc = _map(row.get("smc")) or _map(row.get("smc_confluence"))
    execution = _float(smc.get("execution_readiness_score") or smc.get("score"))
    direction = _map(smc.get("ready_direction_gate"))
    passed = bool(direction.get("passed")) if "passed" in direction else None
    return execution, passed


def _volume_ratio(row: Mapping[str, Any]) -> float | None:
    accel = _float(row.get("volume_accel"))
    minimum = _float(row.get("volume_accel_min"))
    if accel is None:
        return None
    if minimum is not None and minimum > 0:
        return accel / minimum
    return accel


def _chase_pct(row: Mapping[str, Any]) -> float | None:
    for value in (row.get("local_chase_pct"), row.get("chase_distance_pct")):
        number = _float(value)
        if number is not None:
            return number
    return None


def _calibration_adjustment(row: Mapping[str, Any]) -> tuple[float, list[str]]:
    """Use calibration only when it was trained on enough prior observations."""
    sample = int(_float(row.get("calibration_sample_size")) or 0)
    status = str(row.get("calibration_status") or "").upper()
    if sample < 20 or status == "INSUFFICIENT":
        return 0.0, ["CALIBRATION_NOT_BROAD_ENOUGH"]
    tp1 = _float(row.get("calibration_tp1_rate"))
    stop = _float(row.get("calibration_sl_first_rate"))
    if tp1 is not None and tp1 >= 0.65 and (stop is None or stop <= 0.35):
        return 6.0, ["CALIBRATED_FORWARD_EDGE"]
    if tp1 is not None and tp1 < 0.45:
        return -6.0, ["CALIBRATED_WEAK_EDGE"]
    return 0.0, ["CALIBRATION_NEUTRAL"]


@dataclass(frozen=True)
class OpportunityRank:
    score: float
    tier: str
    lifecycle_state: str
    reasons: tuple[str, ...]
    blockers: tuple[str, ...]
    prior_move_consumed_pct: float | None
    remaining_edge_pct: float | None
    risk_pct: float | None
    room_pct: float | None
    support_age_minutes: float | None
    volume_ratio: float | None
    chase_pct: float | None
    execution_effect: str = EXECUTION_EFFECT
    version: str = VERSION
    ready_created: bool = False


def evaluate_opportunity(row: Mapping[str, Any], *, lifecycle_state: str | None = None) -> OpportunityRank:
    """Rank one pre-entry opportunity without consulting future outcome fields."""
    promotion = evaluate_promotion(row)
    state = str(lifecycle_state or promotion.state).upper()
    blockers = tuple(promotion.blockers)
    reasons: list[str] = []

    lifecycle_points = {
        CANONICAL_READY: 34.0,
        ARMED_WAIT_FINAL_TRIGGER: 30.0,
        WATCH_ACCEPTED_CONFIRMATION_PENDING: 24.0,
        WATCH_BLOCKED_SAFETY_GEOMETRY: 10.0,
        WATCH_STRUCTURE_FORMING: 8.0,
        TERMINAL_WAIT_REARM: 0.0,
    }
    score = lifecycle_points.get(state, 6.0)
    reasons.append(f"LIFECYCLE_{state}")

    risk = _risk_pct(row)
    if risk is not None:
        if risk <= 2.0:
            score += 10.0
            reasons.append("COMPACT_RISK_LE_2P0")
        elif risk <= 2.5:
            score += 8.0
            reasons.append("COMPACT_RISK_LE_2P5")
        elif risk <= 3.25:
            score += 5.0
            reasons.append("RISK_LE_3P25")
        elif risk <= 4.0:
            score += 2.0
            reasons.append("RISK_WITHIN_CAP")
        else:
            score -= 14.0
            reasons.append("RISK_OUTSIDE_CAP")

    room = _room_pct(row)
    if room is not None:
        if room >= 900:
            score += 11.0
            reasons.append("OPEN_ROOM")
        elif room >= 8.0:
            score += 10.0
            reasons.append("ROOM_GE_8PCT")
        elif room >= 6.0:
            score += 8.0
            reasons.append("ROOM_GE_6PCT")
        elif room >= 4.0:
            score += 5.0
            reasons.append("ROOM_WITHIN_CANONICAL_MIN")
        else:
            score -= 14.0
            reasons.append("ROOM_BELOW_CANONICAL_MIN")

    support_age = _support_age_minutes(row)
    if support_age is not None:
        if support_age <= 5.0:
            score += 12.0
            reasons.append("SUPPORT_AGE_LE_5M")
        elif support_age <= 10.0:
            score += 9.0
            reasons.append("SUPPORT_AGE_LE_10M")
        elif support_age <= 20.0:
            score += 5.0
            reasons.append("SUPPORT_AGE_LE_20M")
        elif support_age <= 45.0:
            score += 1.0
            reasons.append("SUPPORT_AGE_LE_45M")
        else:
            score -= 4.0
            reasons.append("SUPPORT_STALE")

    volume_ratio = _volume_ratio(row)
    if volume_ratio is not None:
        if volume_ratio >= 1.5:
            score += 10.0
            reasons.append("VOLUME_REACCEL_STRONG")
        elif volume_ratio >= 1.2:
            score += 8.0
            reasons.append("VOLUME_REACCEL_BALANCED")
        elif volume_ratio >= 1.0:
            score += 5.0
            reasons.append("VOLUME_REACCEL_PASS")
        else:
            score -= 8.0
            reasons.append("VOLUME_REACCEL_BELOW_MIN")

    chase = _chase_pct(row)
    if chase is not None:
        if chase <= 0.30:
            score += 8.0
            reasons.append("CHASE_LE_0P30")
        elif chase <= 0.75:
            score += 6.0
            reasons.append("CHASE_LE_0P75")
        elif chase <= 1.25:
            score += 3.0
            reasons.append("CHASE_LE_1P25")
        elif chase <= 2.5:
            reasons.append("CHASE_WITHIN_CAP")
        else:
            score -= 12.0
            reasons.append("CHASE_OUTSIDE_CAP")

    smc_score, smc_direction = _smc_score(row)
    if smc_score is not None:
        if smc_score >= 5:
            score += 8.0
            reasons.append("SMC_EXECUTION_5")
        elif smc_score >= 4:
            score += 6.0
            reasons.append("SMC_EXECUTION_4")
        elif smc_score >= 3:
            score += 2.0
            reasons.append("SMC_EXECUTION_3")
        else:
            score -= 4.0
            reasons.append("SMC_EXECUTION_WEAK")
    if smc_direction is True:
        score += 3.0
        reasons.append("SMC_DIRECTION_PASS")
    elif smc_direction is False:
        score -= 8.0
        reasons.append("SMC_DIRECTION_FAIL")

    consumed = infer_prior_move_consumed_pct(row)
    remaining = _remaining_edge_pct(row)
    if remaining is not None:
        if remaining >= 12.0:
            score += 8.0
            reasons.append("REMAINING_EDGE_GE_12")
        elif remaining >= 8.0:
            score += 6.0
            reasons.append("REMAINING_EDGE_GE_8")
        elif remaining >= 4.0:
            score += 3.0
            reasons.append("REMAINING_EDGE_GE_4")
        else:
            score -= 12.0
            reasons.append("REMAINING_EDGE_BELOW_4")
    if consumed is not None:
        if consumed < 10.0:
            score += 3.0
            reasons.append("PRIOR_MOVE_NOT_CONSUMED")
        elif consumed >= 40.0 and (remaining is None or remaining < 8.0):
            score -= 8.0
            reasons.append("LATE_MOVE_CONSUMED")
        elif consumed >= 20.0 and (remaining is None or remaining < 6.0):
            score -= 4.0
            reasons.append("MOVE_MOSTLY_CONSUMED")

    calibration_delta, calibration_reasons = _calibration_adjustment(row)
    score += calibration_delta
    reasons.extend(calibration_reasons)

    score = round(max(0.0, min(100.0, score)), 3)
    if score >= 75.0:
        tier = HIGH_PRIORITY
    elif score >= 60.0:
        tier = MEDIUM_PRIORITY
    elif score >= 40.0:
        tier = MONITOR
    else:
        tier = LOW_EDGE

    # Safety geometry cannot be promoted to a high/medium ranking merely by
    # momentum. Trigger-only ARMED candidates may rank high because they still
    # must wait for the unchanged canonical trigger before READY.
    if state == WATCH_BLOCKED_SAFETY_GEOMETRY and tier in {HIGH_PRIORITY, MEDIUM_PRIORITY}:
        tier = MONITOR
        reasons.append("TIER_CAPPED_BY_SAFETY_GEOMETRY")
    if any(item in {"RISK", "ROOM", "SUPPORT", "SUPPORT_MATURITY", "CHASE"} for item in blockers):
        if tier in {HIGH_PRIORITY, MEDIUM_PRIORITY}:
            tier = MONITOR
            reasons.append("TIER_CAPPED_BY_CANONICAL_SAFETY_BLOCKER")
    if state == TERMINAL_WAIT_REARM:
        tier = LOW_EDGE

    return OpportunityRank(
        score=score,
        tier=tier,
        lifecycle_state=state,
        reasons=tuple(dict.fromkeys(reasons)),
        blockers=blockers,
        prior_move_consumed_pct=round(consumed, 6) if consumed is not None else None,
        remaining_edge_pct=round(remaining, 6) if remaining is not None else None,
        risk_pct=round(risk, 6) if risk is not None else None,
        room_pct=None if room is None or room >= 900 else round(room, 6),
        support_age_minutes=round(support_age, 3) if support_age is not None else None,
        volume_ratio=round(volume_ratio, 6) if volume_ratio is not None else None,
        chase_pct=round(chase, 6) if chase is not None else None,
    )


def as_dict(rank: OpportunityRank) -> dict[str, Any]:
    return {
        "version": rank.version,
        "execution_effect": rank.execution_effect,
        "score": rank.score,
        "tier": rank.tier,
        "lifecycle_state": rank.lifecycle_state,
        "reasons": list(rank.reasons),
        "blockers": list(rank.blockers),
        "prior_move_consumed_pct": rank.prior_move_consumed_pct,
        "remaining_edge_pct": rank.remaining_edge_pct,
        "risk_pct": rank.risk_pct,
        "room_pct": rank.room_pct,
        "support_age_minutes": rank.support_age_minutes,
        "volume_ratio": rank.volume_ratio,
        "chase_pct": rank.chase_pct,
        "ready_created": False,
        "outcome_fields_used": [],
    }


__all__ = [
    "HIGH_PRIORITY",
    "LOW_EDGE",
    "MEDIUM_PRIORITY",
    "MONITOR",
    "OpportunityRank",
    "VERSION",
    "as_dict",
    "evaluate_opportunity",
]
