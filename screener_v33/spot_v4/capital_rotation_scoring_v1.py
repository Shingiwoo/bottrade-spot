from __future__ import annotations

"""Dual-score engine for Capital Rotation V1.

Implements SOP V1.1 reference weights while preserving missing-data semantics.
Scores remain research/discovery only and cannot create BUY/READY authority.
"""

import math
from typing import Any, Mapping, Sequence

MODEL = "SPOT_V4_CAPITAL_ROTATION_SCORING_V1"
SCHEMA_VERSION = "1.6.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

ROTATION_WEIGHTS = {
    "sector_strength_score": 0.25,
    "trajectory_score": 0.20,
    "rs_acceleration_score": 0.15,
    "laggard_gap_score": 0.10,
    "oi_reservoir_score": 0.10,
    "room_score": 0.10,
    "base_structure_score": 0.10,
}

IGNITION_WEIGHTS = {
    "live_rs_score": 0.15,
    "rank_velocity_score": 0.20,
    "volume_acceleration_score": 0.15,
    "oi_impulse_score": 0.10,
    "immediate_buy_flow_score": 0.15,
    "structure_trigger_score": 0.15,
    "price_persistence_score": 0.10,
}

PENALTY_CAP = 40.0
HYPER_ARMED_MIN_IGNITION_EVIDENCE_COVERAGE = 0.60

CRITICAL_ROTATION_EVIDENCE = {
    "oi_reservoir_score": "OI_RESERVOIR_MISSING",
    "room_score": "ROOM_MISSING",
    "base_structure_score": "BASE_STRUCTURE_MISSING",
}

CRITICAL_IGNITION_EVIDENCE = {
    "live_rs_score": "LIVE_RS_MISSING",
    "oi_impulse_score": "OI_IMPULSE_MISSING",
    "immediate_buy_flow_score": "IMMEDIATE_BUY_FLOW_MISSING",
    "structure_trigger_score": "STRUCTURE_TRIGGER_MISSING",
}


def _num(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def clamp(value: float, low: float = 0.0, high: float = 100.0) -> float:
    return max(low, min(high, float(value)))


def _score_component(value: Any) -> float | None:
    parsed = _num(value)
    return None if parsed is None else clamp(parsed)


def weighted_score(
    components: Mapping[str, Any],
    weights: Mapping[str, float],
) -> dict[str, Any]:
    """Return exact score when complete; renormalized score when incomplete.

    Missing inputs are never silently converted to zero. The result carries
    component coverage + missing field names so low-fidelity historical replay
    remains auditable.
    """
    weighted = 0.0
    available_weight = 0.0
    normalized: dict[str, float | None] = {}
    missing: list[str] = []
    for key, weight in weights.items():
        value = _score_component(components.get(key))
        normalized[key] = value
        if value is None:
            missing.append(key)
            continue
        weighted += value * weight
        available_weight += weight

    if available_weight <= 0.0:
        score = None
        mode = "UNAVAILABLE"
    elif abs(available_weight - sum(weights.values())) < 1e-12:
        score = clamp(weighted)
        mode = "CANONICAL_FULL"
    else:
        score = clamp(weighted / available_weight)
        mode = "RENORMALIZED_AVAILABLE_COMPONENTS"

    coverage = (
        available_weight / sum(weights.values())
        if weights
        else 0.0
    )
    if abs(coverage - 1.0) < 1e-12:
        coverage = 1.0
    if score is not None:
        score = round(score, 10)
    return {
        "score": score,
        "components": normalized,
        "available_weight": round(available_weight, 10),
        "component_coverage": round(coverage, 10),
        "missing_components": missing,
        "calculation_mode": mode,
    }


def evidence_coverage_contract(
    *,
    rotation: Mapping[str, Any],
    ignition: Mapping[str, Any],
    trigger_accepted: bool | None,
    state_gate_applied: bool = False,
) -> dict[str, Any]:
    rotation_missing = {
        str(x) for x in (rotation.get("missing_components") or [])
    }
    ignition_missing = {
        str(x) for x in (ignition.get("missing_components") or [])
    }
    flags: list[str] = []

    if rotation_missing:
        flags.append("ROTATION_EVIDENCE_INCOMPLETE")
    if ignition_missing:
        flags.append("IGNITION_EVIDENCE_INCOMPLETE")

    for component, flag in CRITICAL_ROTATION_EVIDENCE.items():
        if component in rotation_missing:
            flags.append(flag)
    for component, flag in CRITICAL_IGNITION_EVIDENCE.items():
        if component in ignition_missing:
            flags.append(flag)

    if trigger_accepted is None:
        flags.append("TRIGGER_ACCEPTANCE_UNKNOWN")
    elif trigger_accepted is False:
        flags.append("STRUCTURE_TRIGGER_NOT_ACCEPTED")

    return {
        "rotation_evidence_coverage": _num(rotation.get("component_coverage")),
        "ignition_evidence_coverage": _num(ignition.get("component_coverage")),
        "critical_evidence_flags": sorted(set(flags)),
        "coverage_semantics": "WEIGHTED_AVAILABLE_COMPONENT_FRACTION",
        "state_gate_applied": bool(state_gate_applied),
    }


def hyper_armed_evidence_gate(
    *,
    state: str,
    ignition_evidence_coverage: Any,
    critical_evidence_flags: Sequence[str] | None,
) -> dict[str, Any]:
    flags = {str(item).upper() for item in (critical_evidence_flags or [])}
    coverage = _num(ignition_evidence_coverage)
    applied = str(state or "").upper() == "HYPER_ARMED"

    reasons: list[str] = []
    if applied:
        if (
            coverage is None
            or coverage < HYPER_ARMED_MIN_IGNITION_EVIDENCE_COVERAGE
        ):
            reasons.append("IGNITION_EVIDENCE_COVERAGE_BELOW_MINIMUM")
        if "LIVE_RS_MISSING" in flags:
            reasons.append("LIVE_RS_MISSING")

    passed: bool | None
    if not applied:
        passed = None
    else:
        passed = not reasons

    return {
        "applied": applied,
        "passed": passed,
        "reasons": reasons,
        "min_ignition_evidence_coverage": (
            HYPER_ARMED_MIN_IGNITION_EVIDENCE_COVERAGE
        ),
        "live_rs_required": True,
        "state_before_gate": state,
        "state_after_gate": (
            "PRE_HYPER_WATCH"
            if applied and passed is False
            else state
        ),
        "cap_state": "PRE_HYPER_WATCH",
    }


def rotation_potential(components: Mapping[str, Any]) -> dict[str, Any]:
    result = weighted_score(components, ROTATION_WEIGHTS)
    return {"rotation_potential": result["score"], **result}


def ignition_now(components: Mapping[str, Any]) -> dict[str, Any]:
    result = weighted_score(components, IGNITION_WEIGHTS)
    return {"ignition_now": result["score"], **result}


def freshness_factor(age_seconds: float | None) -> float:
    age = _num(age_seconds)
    if age is None or age < 0:
        return 0.0
    if age <= 120:
        return 1.0
    if age <= 300:
        return 0.85
    if age <= 900:
        return 0.60
    # Explicit <=0.40 after 15m. Decay to floor 0.10 by 60m.
    if age >= 3600:
        return 0.10
    fraction = (age - 900.0) / (3600.0 - 900.0)
    return 0.40 - 0.30 * fraction


def confidence(
    *,
    history_periods_available: int,
    sector_member_count: int,
    live_age_seconds: float | None,
) -> dict[str, Any]:
    history_conf = min(max(int(history_periods_available), 0) / 4.0, 1.0)
    sector_conf = min(max(int(sector_member_count), 0) / 8.0, 1.0)
    live_conf = freshness_factor(live_age_seconds)
    score = 100.0 * (
        0.40 * history_conf
        + 0.30 * sector_conf
        + 0.30 * live_conf
    )
    label = "HIGH" if score >= 80 else "MEDIUM" if score >= 60 else "LOW"
    return {
        "confidence_score": score,
        "confidence": label,
        "history_conf": history_conf,
        "sector_conf": sector_conf,
        "live_conf": live_conf,
    }


def normalize_penalties(raw: Sequence[Mapping[str, Any]] | None) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    total = 0.0
    for item in raw or []:
        if not isinstance(item, Mapping):
            continue
        penalty_type = str(item.get("type") or item.get("penalty") or "").strip().upper()
        points = _num(item.get("points"))
        if not penalty_type or points is None or points <= 0:
            continue
        points = min(float(points), PENALTY_CAP)
        rows.append({"type": penalty_type, "points": points})
        total += points
    total = min(PENALTY_CAP, total)
    return {
        "penalties": rows,
        "penalty_total": total,
        "penalty_cap": PENALTY_CAP,
    }


def final_priority(
    rotation_score: float | None,
    ignition_score: float | None,
    penalty_total: float,
) -> float | None:
    if rotation_score is None or ignition_score is None:
        return None
    return round(
        clamp(
            0.60 * float(rotation_score)
            + 0.40 * float(ignition_score)
            - min(PENALTY_CAP, max(0.0, float(penalty_total)))
        ),
        10,
    )


def ignition_ready_gate(
    *,
    trigger_accepted: Any,
    penalties: Sequence[Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    penalty_types = {
        str(item.get("type") or "").strip().upper()
        for item in (penalties or [])
        if isinstance(item, Mapping)
    }
    if "FAILED_RECLAIM" in penalty_types:
        return {
            "passed": False,
            "reason": "FAILED_RECLAIM",
            "required_trigger_accepted": True,
        }
    if "FAILED_BREAKOUT" in penalty_types:
        return {
            "passed": False,
            "reason": "FAILED_BREAKOUT",
            "required_trigger_accepted": True,
        }
    if trigger_accepted is True:
        return {
            "passed": True,
            "reason": "STRUCTURE_ACCEPTED",
            "required_trigger_accepted": True,
        }
    if trigger_accepted is False:
        return {
            "passed": False,
            "reason": "STRUCTURE_TRIGGER_NOT_ACCEPTED",
            "required_trigger_accepted": True,
        }
    return {
        "passed": False,
        "reason": "STRUCTURE_TRIGGER_UNKNOWN",
        "required_trigger_accepted": True,
    }


def classify_rotation_state(
    *,
    rotation_score: float | None,
    ignition_score: float | None,
    trigger_accepted: bool | None,
    penalties: Sequence[Mapping[str, Any]] | None = None,
    leader_history: bool = False,
    move_consumed_pct: float | None = None,
) -> dict[str, Any]:
    penalty_types = {
        str(item.get("type") or "").strip().upper()
        for item in (penalties or [])
        if isinstance(item, Mapping)
    }
    consumed = _num(move_consumed_pct)
    ignition_gate = ignition_ready_gate(
        trigger_accepted=trigger_accepted,
        penalties=penalties,
    )

    if "VERTICAL_CHASE" in penalty_types or "CHASE" in penalty_types:
        return {
            "state": "CHASE",
            "state_before_penalty": None,
            "downstream_hint": "CHASE",
            "penalty_override": "CHASE",
            "ignition_ready_gate": ignition_gate,
        }
    if "FAILED_BREAKOUT" in penalty_types or "FAILED_RECLAIM" in penalty_types:
        failure = (
            "FAILED_RECLAIM"
            if "FAILED_RECLAIM" in penalty_types
            else "FAILED_BREAKOUT"
        )
        return {
            "state": "ROTATION_WATCH",
            "state_before_penalty": None,
            "downstream_hint": "WAIT_RECLAIM",
            "penalty_override": failure,
            "ignition_ready_gate": ignition_gate,
        }

    if leader_history or (consumed is not None and consumed >= 70.0):
        state = "SECOND_LEG_WATCH"
        return {
            "state": state,
            "state_before_penalty": state,
            "downstream_hint": "REACCELERATION_REQUALIFICATION",
            "penalty_override": None,
            "ignition_ready_gate": ignition_gate,
        }

    if rotation_score is None:
        base = "INSUFFICIENT_DATA"
    elif rotation_score < 45.0:
        base = "LAGGARD_WEAK"
    elif ignition_score is None:
        base = "PRE_HYPER_WATCH" if rotation_score >= 60.0 else "ROTATION_WATCH"
    elif (
        rotation_score >= 60.0
        and ignition_score >= 75.0
        and ignition_gate["passed"] is True
    ):
        base = "IGNITION_READY"
    elif rotation_score >= 65.0 and ignition_score >= 60.0:
        base = "HYPER_ARMED"
    elif rotation_score >= 60.0 and ignition_score >= 40.0:
        base = "PRE_HYPER_WATCH"
    else:
        base = "ROTATION_WATCH"

    downgraded = base
    override = None
    if "OI_COLLAPSE" in penalty_types and base in {
        "IGNITION_READY",
        "HYPER_ARMED",
        "PRE_HYPER_WATCH",
    }:
        downgraded = "ROTATION_WATCH"
        override = "OI_COLLAPSE"
    if "RS_DETERIORATION" in penalty_types and base == "IGNITION_READY":
        downgraded = "HYPER_ARMED"
        override = "RS_DETERIORATION"

    hint = {
        "IGNITION_READY": "CONTINUE_TO_FAST_QUALIFICATION",
        "HYPER_ARMED": "WAIT_TRIGGER_OR_FAST_QUALIFICATION_CONTEXT",
        "PRE_HYPER_WATCH": "WATCH_IMMEDIATE_FLOW",
        "ROTATION_WATCH": "WATCH",
        "LAGGARD_WEAK": "DEPRIORITIZE",
        "INSUFFICIENT_DATA": "WAIT_DATA",
    }.get(downgraded, "WATCH")
    return {
        "state": downgraded,
        "state_before_penalty": base,
        "downstream_hint": hint,
        "penalty_override": override,
        "ignition_ready_gate": ignition_gate,
    }


def percentile_map(values: Mapping[str, float | None]) -> dict[str, float | None]:
    valid = sorted(
        float(value)
        for value in values.values()
        if value is not None and math.isfinite(float(value))
    )
    result: dict[str, float | None] = {}
    for key, value in values.items():
        if value is None or not valid:
            result[key] = None
            continue
        target = float(value)
        lower = sum(item < target for item in valid)
        equal = sum(item == target for item in valid)
        result[key] = (lower + 0.5 * equal) / len(valid) * 100.0
    return result


def build_scored_snapshot(
    memory_snapshot: Mapping[str, Any],
    sector_map: Mapping[str, Any],
    *,
    live_by_symbol: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Any]:
    live_by_symbol = live_by_symbol or {}
    memory_rows = {
        str(row.get("symbol") or "").upper(): row
        for row in (memory_snapshot.get("rows") or [])
        if isinstance(row, Mapping) and str(row.get("symbol") or "")
    }

    sectors = {
        str(sector.get("sector_id") or ""): sector
        for sector in (sector_map.get("sectors") or [])
        if isinstance(sector, Mapping) and str(sector.get("sector_id") or "")
    }

    memberships: dict[str, list[tuple[str, Mapping[str, Any]]]] = {}
    raw_gap: dict[str, float | None] = {}
    for sector_id, sector in sectors.items():
        for member in sector.get("members") or []:
            if not isinstance(member, Mapping):
                continue
            symbol = str(member.get("symbol") or "").upper()
            if not symbol:
                continue
            memberships.setdefault(symbol, []).append((sector_id, member))
            gap = _num(member.get("capital_gap_pct"))
            live = live_by_symbol.get(symbol) or {}
            flow_factor = _num(live.get("flow_present_factor"))
            rs_accel = _num(member.get("rs30_accel_raw"))
            eligible = (
                gap is not None
                and rs_accel is not None
                and rs_accel > 0.0
                and flow_factor is not None
                and flow_factor > 0.0
            )
            candidate = gap * clamp(flow_factor, 0.0, 1.0) if eligible else None
            current = raw_gap.get(symbol)
            if candidate is not None and (current is None or candidate > current):
                raw_gap[symbol] = candidate
            elif symbol not in raw_gap:
                raw_gap[symbol] = None

    gap_scores = percentile_map(raw_gap)

    candidates: list[dict[str, Any]] = []
    for symbol in sorted(memory_rows):
        memory = memory_rows[symbol]
        memberships_for_symbol = memberships.get(symbol) or []
        if not memberships_for_symbol:
            continue
        # If multi-sector, choose highest sector-strength context for ordering,
        # while retaining all memberships for observability.
        chosen_sector_id, chosen_member = max(
            memberships_for_symbol,
            key=lambda pair: _num(sectors[pair[0]].get("sector_strength_score")) or -1.0,
        )
        sector = sectors[chosen_sector_id]
        history = memory.get("history") if isinstance(memory.get("history"), Mapping) else {}
        rs = memory.get("relative_strength") if isinstance(memory.get("relative_strength"), Mapping) else {}
        live = live_by_symbol.get(symbol) or {}

        rotation_components = {
            "sector_strength_score": sector.get("sector_strength_score"),
            "trajectory_score": history.get("trajectory_score"),
            "rs_acceleration_score": rs.get("rs30_accel_score"),
            "laggard_gap_score": gap_scores.get(symbol),
            "oi_reservoir_score": live.get("oi_reservoir_score"),
            "room_score": live.get("room_score"),
            "base_structure_score": live.get("base_structure_score"),
        }
        ignition_components = {
            key: live.get(key) for key in IGNITION_WEIGHTS
        }
        rotation = rotation_potential(rotation_components)
        ignition = ignition_now(ignition_components)
        penalty = normalize_penalties(
            live.get("penalties") if isinstance(live.get("penalties"), Sequence) else None
        )
        trigger_accepted = (
            live.get("trigger_accepted")
            if isinstance(live.get("trigger_accepted"), bool)
            else None
        )
        move_consumed_pct = (
            _num(live.get("move_consumed_pct"))
            if _num(live.get("move_consumed_pct")) is not None
            else _num(chosen_member.get("move_consumed_pct"))
        )
        evidence = evidence_coverage_contract(
            rotation=rotation,
            ignition=ignition,
            trigger_accepted=trigger_accepted,
            state_gate_applied=True,
        )
        state = classify_rotation_state(
            rotation_score=rotation["rotation_potential"],
            ignition_score=ignition["ignition_now"],
            trigger_accepted=trigger_accepted,
            penalties=penalty["penalties"],
            leader_history=bool(live.get("leader_history")),
            move_consumed_pct=move_consumed_pct,
        )
        state_before_evidence_gate = state["state"]
        hyper_gate = hyper_armed_evidence_gate(
            state=state_before_evidence_gate,
            ignition_evidence_coverage=evidence["ignition_evidence_coverage"],
            critical_evidence_flags=evidence["critical_evidence_flags"],
        )
        if hyper_gate["applied"] and hyper_gate["passed"] is False:
            state = {
                **state,
                "state": "PRE_HYPER_WATCH",
                "downstream_hint": "WATCH_IMMEDIATE_FLOW",
            }
        conf = confidence(
            history_periods_available=int(history.get("periods_available") or 0),
            sector_member_count=int(sector.get("observed_member_count") or 0),
            live_age_seconds=_num(live.get("age_seconds")),
        )
        candidates.append({
            "symbol": symbol,
            "sector_id": chosen_sector_id,
            "sector_memberships": sorted(pair[0] for pair in memberships_for_symbol),
            "scores": {
                "rotation_potential": rotation["rotation_potential"],
                "ignition_now": ignition["ignition_now"],
                "penalty_total": penalty["penalty_total"],
                "final_priority": final_priority(
                    rotation["rotation_potential"],
                    ignition["ignition_now"],
                    penalty["penalty_total"],
                ),
                **conf,
            },
            "rotation_components": rotation,
            "ignition_components": ignition,
            "rotation_evidence_coverage": evidence["rotation_evidence_coverage"],
            "ignition_evidence_coverage": evidence["ignition_evidence_coverage"],
            "critical_evidence_flags": evidence["critical_evidence_flags"],
            "evidence_coverage_contract": {
                "coverage_semantics": evidence["coverage_semantics"],
                "state_gate_applied": evidence["state_gate_applied"],
            },
            "penalties": penalty["penalties"],
            "rotation_state": state["state"],
            "state_before_penalty": state["state_before_penalty"],
            "state_before_evidence_gate": state_before_evidence_gate,
            "downstream_hint": state["downstream_hint"],
            "ignition_ready_gate": state["ignition_ready_gate"],
            "hyper_armed_evidence_gate": hyper_gate,
            "trigger_accepted": trigger_accepted,
            "move_consumed_pct": move_consumed_pct,
            "base_type": live.get("base_type"),
            "base_timestamp": live.get("base_timestamp"),
            "base_valid": (
                live.get("base_valid")
                if isinstance(live.get("base_valid"), bool)
                else None
            ),
            "reaccumulation_state": live.get("reaccumulation_state"),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        })

    candidates.sort(
        key=lambda row: (
            -(
                _num((row.get("scores") or {}).get("final_priority"))
                if _num((row.get("scores") or {}).get("final_priority")) is not None
                else -1.0
            ),
            -(
                _num((row.get("scores") or {}).get("rotation_potential"))
                if _num((row.get("scores") or {}).get("rotation_potential")) is not None
                else -1.0
            ),
            row["symbol"],
        )
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "snapshot_at": memory_snapshot.get("snapshot_at"),
        "source_memory_model": memory_snapshot.get("model"),
        "source_sector_model": sector_map.get("model"),
        "taxonomy_version": sector_map.get("taxonomy_version"),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "candidate_count": len(candidates),
        "candidates": candidates,
    }
