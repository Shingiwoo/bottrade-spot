from __future__ import annotations

"""SPOT V4 P1 V2 ranking semantic correction.

V1 treated canonical TP1 distance as a fallback ``remaining_edge_pct`` even when
support/resistance explicitly reported OPEN_ROOM_NO_ACTIVE_RESISTANCE.  That is
useful as a TP1 milestone, but it is not a structural ceiling and must not be
presented to the later target/runner research as remaining structural edge.

V2 preserves the V1 score model and thresholds.  It only removes that TP1
fallback for open-room rows and attaches explicit edge provenance.  It remains
read-only and cannot create READY or mutate canonical execution policy.
"""

from dataclasses import replace
import math
from typing import Any, Mapping

from .ranking import OpportunityRank, as_dict as _v1_as_dict, evaluate_opportunity as _v1_evaluate

VERSION = "SPOT_V4_OPPORTUNITY_RANKING_V2"
EXECUTION_EFFECT = "NONE"

EDGE_EXPLICIT = "EXPLICIT_PRE_ENTRY_EDGE"
EDGE_STRUCTURAL_ROOM = "STRUCTURAL_RESISTANCE_ROOM"
EDGE_OPEN_UNBOUNDED = "OPEN_ROOM_UNBOUNDED"
EDGE_TP1_PROXY = "CANONICAL_TP1_PROXY"
EDGE_UNKNOWN = "UNKNOWN"


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _room_state(row: Mapping[str, Any]) -> str:
    snr = _map(row.get("support_resistance"))
    return str(snr.get("room_state") or _map(row.get("research_plan")).get("room_state") or "").upper()


def _canonical_tp1_distance_pct(row: Mapping[str, Any]) -> float | None:
    entry = _float(row.get("entry_reference"))
    plan = _map(row.get("research_plan"))
    tp1 = _float(plan.get("tp1"))
    if entry and tp1 and tp1 > entry:
        return (tp1 / entry - 1.0) * 100.0
    return None


def edge_provenance(row: Mapping[str, Any]) -> str:
    if _float(row.get("remaining_edge_pct")) is not None:
        return EDGE_EXPLICIT
    snr = _map(row.get("support_resistance"))
    room = _float(snr.get("nearest_resistance_room_pct"))
    if room is not None:
        return EDGE_STRUCTURAL_ROOM
    if _room_state(row) == "OPEN_ROOM_NO_ACTIVE_RESISTANCE":
        return EDGE_OPEN_UNBOUNDED
    if _canonical_tp1_distance_pct(row) is not None:
        return EDGE_TP1_PROXY
    return EDGE_UNKNOWN


def _normalized_for_v2(row: Mapping[str, Any]) -> dict[str, Any]:
    """Remove only the misleading open-room TP1 remaining-edge fallback."""
    result = dict(row)
    provenance = edge_provenance(row)
    if provenance == EDGE_OPEN_UNBOUNDED and _float(row.get("remaining_edge_pct")) is None:
        plan = dict(_map(row.get("research_plan")))
        plan.pop("tp1", None)
        result["research_plan"] = plan
    return result


def evaluate_opportunity(row: Mapping[str, Any], *, lifecycle_state: str | None = None) -> OpportunityRank:
    ranked = _v1_evaluate(_normalized_for_v2(row), lifecycle_state=lifecycle_state)
    return replace(ranked, version=VERSION)


def as_dict(rank: OpportunityRank, *, source_row: Mapping[str, Any] | None = None) -> dict[str, Any]:
    result = _v1_as_dict(rank)
    result["version"] = VERSION
    if source_row is None:
        result["remaining_edge_provenance"] = EDGE_UNKNOWN
        result["canonical_tp1_distance_pct"] = None
        return result
    provenance = edge_provenance(source_row)
    result["remaining_edge_provenance"] = provenance
    tp1_distance = _canonical_tp1_distance_pct(source_row)
    result["canonical_tp1_distance_pct"] = round(tp1_distance, 6) if tp1_distance is not None else None
    result["open_room_unbounded"] = provenance == EDGE_OPEN_UNBOUNDED
    return result


__all__ = [
    "EDGE_EXPLICIT",
    "EDGE_OPEN_UNBOUNDED",
    "EDGE_STRUCTURAL_ROOM",
    "EDGE_TP1_PROXY",
    "EDGE_UNKNOWN",
    "VERSION",
    "as_dict",
    "edge_provenance",
    "evaluate_opportunity",
]
