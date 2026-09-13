from __future__ import annotations

"""Target-aware room comparator for Spot V4.

Research/shadow only. This module does not mutate READY eligibility.
It compares the active fixed 4% room rule with a risk-normalized room rule:

    achievable_rr_to_resistance = structural_room_pct / structural_risk_pct

A finite-room setup passes the shadow rule only when the room to the nearest
active resistance can still support the existing minimum reward:risk. Open-room
setups remain eligible for downstream target construction, while an entry inside
active resistance fails closed.

The purpose is to test whether the historical fixed 4% gate is still the right
proxy now that target construction is adaptive and strategy/profile-specific.
"""

from dataclasses import asdict, dataclass
from math import isfinite
from typing import Any, Mapping

MODEL = "SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
DEFAULT_FIXED_ROOM_PCT = 4.0
DEFAULT_MIN_REWARD_RISK = 2.0


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _first_float(*values: Any) -> float | None:
    for value in values:
        number = _float(value)
        if number is not None:
            return number
    return None


def _canonical_geometry(record: Mapping[str, Any]) -> tuple[float | None, float | None, float | None]:
    canonical = _map(record.get("canonical_signal")) or record
    plan = _map(record.get("research_plan"))
    entry = _first_float(canonical.get("entry_reference"), record.get("entry_reference"), plan.get("entry_reference"))
    invalid = _first_float(
        canonical.get("invalid_below"), canonical.get("invalid"),
        record.get("invalid_below"), plan.get("invalid_below"), plan.get("invalid"),
    )
    tp1 = _first_float(canonical.get("tp1"), record.get("tp1"), plan.get("tp1"))
    if tp1 is None:
        targets = canonical.get("targets")
        if isinstance(targets, list) and targets:
            first = targets[0]
            tp1 = _first_float(first.get("price") if isinstance(first, Mapping) else first)
    return entry, invalid, tp1


def _room(record: Mapping[str, Any]) -> tuple[float | None, bool, bool]:
    snr = _map(record.get("support_resistance"))
    nested = _map(record.get("room_recompute"))
    room_pct = _first_float(
        record.get("room_pct"), record.get("room_to_resistance_pct"),
        nested.get("room_pct"), snr.get("nearest_resistance_room_pct"),
    )
    inside = bool(snr.get("inside_active_resistance") or record.get("inside_active_resistance"))
    nearest = snr.get("nearest_resistance")
    has_resistance = isinstance(nearest, Mapping)
    room_state = str(snr.get("room_state") or _map(record.get("research_plan")).get("room_state") or "").upper()
    open_room = room_state == "OPEN_ROOM_NO_ACTIVE_RESISTANCE" or (bool(snr) and not has_resistance and room_pct is None)
    return room_pct, inside, open_room


@dataclass(frozen=True)
class TargetAwareRoomDecision:
    model: str
    schema_version: str
    execution_effect: str
    valid_geometry: bool
    baseline_fixed4_pass: bool
    target_aware_pass: bool
    disposition: str
    reason: str
    entry: float | None
    invalid_below: float | None
    canonical_tp1: float | None
    structural_risk_pct: float | None
    canonical_tp1_edge_pct: float | None
    canonical_tp1_rr: float | None
    room_pct: float | None
    min_reward_risk: float
    required_room_for_min_rr_pct: float | None
    achievable_rr_to_resistance: float | None
    inside_active_resistance: bool
    open_room: bool
    production_room_policy_changed: bool = False
    ready_mutation: bool = False
    live_order_change: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_target_aware_room(
    record: Mapping[str, Any],
    *,
    fixed_room_pct: float = DEFAULT_FIXED_ROOM_PCT,
    min_reward_risk: float = DEFAULT_MIN_REWARD_RISK,
) -> TargetAwareRoomDecision:
    entry, invalid, tp1 = _canonical_geometry(record)
    room_pct, inside, open_room = _room(record)
    min_rr = max(0.0, float(min_reward_risk))
    fixed_min = max(0.0, float(fixed_room_pct))

    valid = bool(entry is not None and invalid is not None and entry > 0 and 0 < invalid < entry)
    risk_pct = ((entry - invalid) / entry * 100.0) if valid else None
    tp1_edge = ((tp1 / entry - 1.0) * 100.0) if valid and tp1 is not None and tp1 > entry else None
    tp1_rr = (tp1_edge / risk_pct) if tp1_edge is not None and risk_pct and risk_pct > 0 else None
    required_room = risk_pct * min_rr if risk_pct is not None else None
    achievable_rr = (room_pct / risk_pct) if room_pct is not None and risk_pct and risk_pct > 0 else None

    baseline = bool(not inside and (open_room or (room_pct is not None and room_pct + 1e-9 >= fixed_min)))

    if not valid:
        target_pass = False
        reason = "STRUCTURAL_RISK_GEOMETRY_REQUIRED"
    elif inside:
        target_pass = False
        reason = "INSIDE_ACTIVE_RESISTANCE"
    elif open_room:
        # Open room has no finite structural ceiling. TP construction and RR remain
        # downstream responsibilities; this room comparator does not manufacture TP1.
        target_pass = True
        reason = "OPEN_ROOM_DEFER_TARGET_CONSTRUCTION"
    elif room_pct is None:
        target_pass = False
        reason = "FINITE_ROOM_VALUE_REQUIRED"
    elif required_room is None:
        target_pass = False
        reason = "REQUIRED_ROOM_UNAVAILABLE"
    elif room_pct + 1e-9 < required_room:
        target_pass = False
        reason = "ROOM_CANNOT_SUPPORT_MIN_RR"
    else:
        target_pass = True
        reason = "ROOM_SUPPORTS_MIN_RR"

    if not baseline and target_pass:
        disposition = "WOULD_RESCUE_FIXED4"
    elif baseline and not target_pass:
        disposition = "WOULD_REJECT_FIXED4"
    elif baseline and target_pass:
        disposition = "PASS_BOTH"
    else:
        disposition = "BLOCK_BOTH"

    return TargetAwareRoomDecision(
        model=MODEL,
        schema_version=SCHEMA_VERSION,
        execution_effect=EXECUTION_EFFECT,
        valid_geometry=valid,
        baseline_fixed4_pass=baseline,
        target_aware_pass=target_pass,
        disposition=disposition,
        reason=reason,
        entry=entry,
        invalid_below=invalid,
        canonical_tp1=tp1,
        structural_risk_pct=None if risk_pct is None else round(risk_pct, 8),
        canonical_tp1_edge_pct=None if tp1_edge is None else round(tp1_edge, 8),
        canonical_tp1_rr=None if tp1_rr is None else round(tp1_rr, 8),
        room_pct=None if room_pct is None else round(room_pct, 8),
        min_reward_risk=min_rr,
        required_room_for_min_rr_pct=None if required_room is None else round(required_room, 8),
        achievable_rr_to_resistance=None if achievable_rr is None else round(achievable_rr, 8),
        inside_active_resistance=inside,
        open_room=open_room,
    )


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "EXECUTION_EFFECT",
    "TargetAwareRoomDecision",
    "evaluate_target_aware_room",
]
