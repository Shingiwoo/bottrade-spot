from __future__ import annotations

import copy
from typing import Any

from .config import CONFIG


def _float(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def plan_source(record: dict[str, Any]) -> dict[str, Any]:
    """Return the authoritative plan object without mutating the record."""
    source = record.get("trade_reference")
    if isinstance(source, dict):
        return source
    source = record.get("trade_plan")
    if isinstance(source, dict):
        return source
    return record


def derive_plan_blockers(plan: dict[str, Any]) -> list[str]:
    """Derive deterministic blockers for every incomplete trade plan.

    Existing domain blockers remain authoritative. Geometry checks are added
    only when the corresponding defect is observable from the payload.
    """
    blockers: list[str] = []
    existing = plan.get("plan_blockers", [])
    if isinstance(existing, (list, tuple, set)):
        blockers.extend(str(item) for item in existing if str(item))
    singular = plan.get("plan_blocker")
    if singular:
        blockers.append(str(singular))

    entry = _float(plan.get("entry_reference"))
    zone = plan.get("entry_zone")
    invalid = _float(plan.get("invalid_below"))
    targets = plan.get("targets")

    if entry is None or entry <= 0:
        blockers.append("ENTRY_REFERENCE_MISSING_OR_NON_POSITIVE")

    lower: float | None = None
    upper: float | None = None
    if not isinstance(zone, (list, tuple)) or len(zone) != 2:
        blockers.append("ENTRY_ZONE_MISSING_OR_INVALID")
    else:
        lower = _float(zone[0])
        upper = _float(zone[1])
        if (
            lower is None
            or upper is None
            or lower <= 0
            or upper < lower
        ):
            blockers.append("ENTRY_ZONE_GEOMETRY_INVALID")

    if invalid is None:
        blockers.append("INVALIDATION_MISSING")
    elif lower is not None and invalid >= lower:
        blockers.append("INVALIDATION_NOT_BELOW_ENTRY_ZONE")
    elif entry is not None and invalid >= entry:
        blockers.append("INVALIDATION_NOT_BELOW_ENTRY")

    normalized_targets: list[float] = []
    if not isinstance(targets, list) or not targets:
        blockers.append("TARGETS_MISSING")
    else:
        for target in targets:
            value = _float(
                target.get("price") if isinstance(target, dict) else target
            )
            if value is None or value <= 0:
                blockers.append("TARGET_PRICE_INVALID")
                continue
            normalized_targets.append(value)
        if len(normalized_targets) >= 2 and any(
            current >= following
            for current, following in zip(
                normalized_targets,
                normalized_targets[1:],
            )
        ):
            blockers.append("TARGETS_NOT_STRICTLY_ASCENDING")
        if (
            entry is not None
            and normalized_targets
            and normalized_targets[0] <= entry
        ):
            blockers.append("TP1_NOT_ABOVE_ENTRY")

    risk_pct = _float(plan.get("risk_pct"))
    risk_cap_pct = _float(plan.get("risk_cap_pct"))
    if (
        risk_pct is not None
        and risk_cap_pct is not None
        and risk_pct > risk_cap_pct
    ):
        blockers.append("RISK_EXCEEDS_MODE_MAX")

    tp1_pct = _float(plan.get("tp1_pct"))
    tp1_cap_pct = _float(plan.get("tp1_cap_pct"))
    if (
        tp1_pct is not None
        and tp1_cap_pct is not None
        and tp1_pct > tp1_cap_pct
    ):
        blockers.append("TP1_EXCEEDS_MODE_CAP")

    rr = _float(plan.get("rr"))
    if rr is not None and rr <= 0:
        blockers.append("REWARD_RISK_NON_POSITIVE")
    elif (
        rr is not None
        and rr + float(CONFIG["RR_COMPARISON_EPSILON"])
        < float(CONFIG["RR_MIN"])
    ):
        blockers.append("REWARD_RISK_BELOW_MIN")

    deduplicated = list(dict.fromkeys(blockers))
    if plan.get("complete") is False and not deduplicated:
        deduplicated.append("TRADE_PLAN_INCOMPLETE_UNCLASSIFIED")
    return deduplicated


def ensure_plan_blockers(plan: dict[str, Any]) -> dict[str, Any]:
    """Return a defensive copy with deterministic blocker ownership."""
    updated = copy.deepcopy(plan)
    updated["plan_blockers"] = derive_plan_blockers(updated)
    return updated


def trade_plan_evidence(record: dict[str, Any]) -> dict[str, Any]:
    raw_source = copy.deepcopy(plan_source(record))
    top_level_blockers = record.get("plan_blockers", [])
    if isinstance(top_level_blockers, (list, tuple, set)):
        merged = list(raw_source.get("plan_blockers", []))
        merged.extend(
            str(item) for item in top_level_blockers if str(item)
        )
        if merged:
            raw_source["plan_blockers"] = list(dict.fromkeys(merged))
    source = ensure_plan_blockers(raw_source)
    blockers = list(source.get("plan_blockers", []))
    plan_complete = bool(source.get("complete", not blockers)) and not blockers
    phase = record.get("recent_impulse_phase", {})
    if not isinstance(phase, dict):
        phase = {}
    return {
        "trade_reference": source,
        "plan_status": "COMPLETE" if plan_complete else "BLOCKED",
        "plan_blockers": blockers,
        "risk_pct": source.get("risk_pct"),
        "tp1_pct": source.get("tp1_pct"),
        "reward_risk": source.get("rr"),
        "entry_reference": source.get("entry_reference"),
        "entry_zone": source.get("entry_zone"),
        "invalid_below": source.get("invalid_below"),
        "targets": source.get("targets", []),
        "trigger_source": source.get("trigger_source"),
        "recent_peak": phase.get("peak_price"),
        "drawdown_from_peak": phase.get("drawdown_from_peak_pct"),
    }


def blocked_trade_plan_invariant(record: dict[str, Any]) -> dict[str, Any]:
    status = str(record.get("status", ""))
    evidence = trade_plan_evidence(record)
    blocked = evidence["plan_blockers"]
    ok = status != "BLOCKED_TRADE_PLAN" or bool(blocked)
    return {
        "ok": ok,
        "status": status,
        "plan_blockers": blocked,
        "failure": (
            None if ok else "FAIL_BLOCKED_TRADE_PLAN_WITHOUT_REASON"
        ),
    }
