from __future__ import annotations

"""Causal MTF ENTRY_CANDIDATE -> V4 requalification bridge.

The bridge accepts active MTF Lifecycle V2 ENTRY_CANDIDATE evidence as a bounded
V4 discovery and trigger-requalification input. Structural risk still constructs
a 2R TP1, but finite distance to resistance is observational. The structural
room hard gate is only entry containment inside active resistance, matching the
Planner/Promotion contract.

This does not relax support maturity, risk caps, stop safety, SMC direction,
persistent acceptance, freshness, anti-chase, or any live-order protection.
It never creates canonical READY.
"""

from datetime import UTC, datetime, timedelta
from math import isfinite
from typing import Any, Mapping

MODEL = "SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1"
SCHEMA_VERSION = "1.2.0"
LIFECYCLE_VERSION = "MTF_LIFECYCLE_V2"
ELIGIBLE_PHASE = "ENTRY_CANDIDATE"
ELIGIBLE_STAGES = frozenset({"ENTRY_REFINEMENT_15M", "W3_ENTRY_CANDIDATE"})
TRIGGER_SOURCE = "MTF_LIFECYCLE_V2_ENTRY_CANDIDATE"
TARGET_AWARE_POLICY = "MTF_TARGET_AWARE_ENTRY_GEOMETRY_V2"
DEFAULT_MIN_REWARD_RISK = 2.0
LEGACY_ROOM_GATE_ADAPTER_PCT = 4.0
ROOM_GATE_POLICY = "INSIDE_ACTIVE_RESISTANCE_ONLY"
ROOM_DISTANCE_HARD_GATE = False


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if isfinite(number) else None


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _candidate_at(row: Mapping[str, Any]) -> datetime | None:
    stamp = _ts(row.get("latest_stage_at"))
    if stamp is not None:
        return stamp
    sent = row.get("sent_phases") if isinstance(row.get("sent_phases"), Mapping) else {}
    entry = sent.get(ELIGIBLE_PHASE) if isinstance(sent.get(ELIGIBLE_PHASE), Mapping) else {}
    stamp = _ts(entry.get("at"))
    if stamp is not None:
        return stamp
    return _ts(row.get("first_alerted_at") or row.get("first_candle_at"))


def active_entry_candidates(
    payload: Mapping[str, Any],
    *,
    now: datetime,
    max_age_minutes: float = 90.0,
) -> dict[str, dict[str, Any]]:
    clock = now.astimezone(UTC) if now.tzinfo else now.replace(tzinfo=UTC)
    if str(payload.get("lifecycle_version") or "") != LIFECYCLE_VERSION:
        return {}
    alerts = payload.get("alerts") if isinstance(payload.get("alerts"), Mapping) else {}
    result: dict[str, dict[str, Any]] = {}
    max_age = max(1.0, float(max_age_minutes))
    for raw in alerts.values():
        if not isinstance(raw, Mapping):
            continue
        row = dict(raw)
        symbol = str(row.get("symbol") or "").upper().strip()
        if not symbol:
            continue
        if str(row.get("terminal_status") or "").upper() == "INVALID":
            continue
        if str(row.get("latest_phase") or "").upper() != ELIGIBLE_PHASE:
            continue
        stage = str(row.get("latest_stage") or "").upper()
        if stage not in ELIGIBLE_STAGES:
            continue
        candidate_at = _candidate_at(row)
        if candidate_at is None:
            continue
        age_minutes = (clock - candidate_at).total_seconds() / 60.0
        if age_minutes < -1.0 or age_minutes > max_age:
            continue
        normalized = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "lifecycle_version": LIFECYCLE_VERSION,
            "symbol": symbol,
            "setup_id": str(row.get("setup_id") or ""),
            "candidate_at": candidate_at.isoformat(),
            "stage": stage,
            "phase": ELIGIBLE_PHASE,
            "confluence_score_research": row.get("confluence_score_research"),
            "fib_30m_zone": row.get("fib_30m_zone"),
            "fvg_overlaps_30m_fib": row.get("fvg_overlaps_30m_fib"),
            "demand_overlaps_30m_fib": row.get("demand_overlaps_30m_fib"),
            "volume_15m": row.get("volume_15m"),
            "entry_authority": "REQUALIFICATION_INPUT_ONLY",
        }
        prior = result.get(symbol)
        prior_at = _ts((prior or {}).get("candidate_at"))
        if prior is None or prior_at is None or candidate_at >= prior_at:
            result[symbol] = normalized
    return result


def merge_live_universe(
    base_universe: list[dict[str, Any]],
    candidates: Mapping[str, Mapping[str, Any]],
    *,
    cutover: datetime,
    max_symbols: int,
    bridge_lookback_minutes: float = 360.0,
) -> tuple[list[dict[str, Any]], int]:
    floor = cutover.astimezone(UTC) if cutover.tzinfo else cutover.replace(tzinfo=UTC)
    lookback = timedelta(minutes=max(30.0, float(bridge_lookback_minutes)))
    merged: dict[str, dict[str, Any]] = {}
    for raw in base_universe:
        if not isinstance(raw, Mapping):
            continue
        symbol = str(raw.get("symbol") or "").upper()
        if symbol:
            item = dict(raw)
            item.setdefault("discovery_source", "V3335_SYMBOL_DISCOVERY")
            merged[symbol] = item

    added = 0
    for symbol, raw_candidate in candidates.items():
        candidate = dict(raw_candidate)
        candidate_at = _ts(candidate.get("candidate_at"))
        if candidate_at is None or candidate_at < floor:
            continue
        anchor = max(floor, candidate_at - lookback)
        if symbol in merged:
            current = merged[symbol]
            old_anchor = _ts(current.get("scan_anchor_at"))
            if old_anchor is None or anchor < old_anchor:
                current["scan_anchor_at"] = anchor
            current["mtf_entry_candidate"] = candidate
            current["discovery_source"] = "V3335_PLUS_MTF_ENTRY_CANDIDATE"
            current["priority"] = (9, 0.0, 0.0, candidate_at.timestamp())
            continue
        merged[symbol] = {
            "symbol": symbol,
            "observation": {
                "origin_observation_id": f"MTF-V2:{candidate.get('setup_id') or symbol}",
                "first_discovered_at": candidate_at.isoformat(),
                "last_observed_at": candidate_at.isoformat(),
                "mtf_entry_bridge_only": True,
            },
            "scan_anchor_at": anchor,
            "priority": (10, 0.0, 0.0, candidate_at.timestamp()),
            "discovery_source": "MTF_ENTRY_CANDIDATE_V2",
            "mtf_entry_candidate": candidate,
        }
        added += 1

    rows = list(merged.values())
    rows.sort(key=lambda row: tuple(row.get("priority") or (0, 0, 0, 0)), reverse=True)
    return rows[: max(1, int(max_symbols))], added


def _is_finite_room_failure(value: str) -> bool:
    token = str(value).upper()
    if "INSIDE_ACTIVE_RESISTANCE" in token:
        return False
    return token == "ROOM_NOT_OPEN" or token.startswith((
        "NEAREST_RESISTANCE_ROOM_BELOW_MIN",
        "ROOM_BELOW_MIN",
        "ROOM_CANNOT_SUPPORT_MIN_RR",
        "FINITE_ROOM_REQUIRED",
        "ROOM_CANNOT_SUPPORT_TP1_2R",
    ))


def _target_aware_geometry(result: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    out = dict(result)
    plan = dict(_map(out.get("research_plan")))
    selected = _map(_map(out.get("execution_support")).get("selected"))
    entry = _float(plan.get("entry_reference") or out.get("entry_reference"))
    invalid = _float(plan.get("invalid_below") or selected.get("invalid_below"))

    ti = _map(out.get("target_intelligence_v2_features"))
    full_snr = _map(ti.get("support_resistance"))
    limited_snr = dict(_map(out.get("support_resistance")))
    snr = full_snr or limited_snr
    room_state = str(snr.get("room_state") or limited_snr.get("room_state") or "").upper()
    room_pct = _float(
        snr.get("nearest_resistance_room_pct")
        if snr.get("nearest_resistance_room_pct") is not None
        else limited_snr.get("nearest_resistance_room_pct")
    )
    inside = bool(snr.get("inside_active_resistance") or limited_snr.get("inside_active_resistance"))
    open_room = room_state == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"

    geometry: dict[str, Any] = {
        "model": TARGET_AWARE_POLICY,
        "schema_version": "2.0.0",
        "applied": False,
        "pass": False,
        "reason": "STRUCTURAL_GEOMETRY_REQUIRED",
        "entry_reference": entry,
        "invalid_below": invalid,
        "structural_risk_pct": None,
        "min_reward_risk": DEFAULT_MIN_REWARD_RISK,
        "required_tp1_edge_pct": None,
        "actual_room_pct": room_pct,
        "open_room": open_room,
        "inside_active_resistance": inside,
        "room_gate_policy": ROOM_GATE_POLICY,
        "room_distance_hard_gate": ROOM_DISTANCE_HARD_GATE,
        "finite_room_observation": None,
        "legacy_fixed4_global_changed": False,
        "strategy_ready_recomputed": False,
    }
    if entry is None or invalid is None or entry <= 0 or not (0 < invalid < entry):
        out["mtf_target_aware_entry_geometry"] = geometry
        return out, geometry

    risk = entry - invalid
    risk_pct = risk / entry * 100.0
    required_edge_pct = risk_pct * DEFAULT_MIN_REWARD_RISK
    tp1 = entry + risk * DEFAULT_MIN_REWARD_RISK
    geometry.update({
        "structural_risk_pct": round(risk_pct, 8),
        "required_tp1_edge_pct": round(required_edge_pct, 8),
        "tp1": round(tp1, 10),
        "rr_tp1": DEFAULT_MIN_REWARD_RISK,
    })

    if inside:
        geometry["reason"] = "INSIDE_ACTIVE_RESISTANCE"
        geometry["finite_room_observation"] = "INSIDE_ACTIVE_RESISTANCE"
    else:
        geometry["pass"] = True
        if open_room:
            geometry["reason"] = "OPEN_ROOM_SUPPORTS_TARGET_CONSTRUCTION"
            geometry["finite_room_observation"] = "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
        elif room_pct is None:
            geometry["reason"] = "FINITE_ROOM_OBSERVATIONAL_MISSING"
            geometry["finite_room_observation"] = "FINITE_ROOM_MISSING_OBSERVATIONAL"
        elif room_pct + 1e-9 < required_edge_pct:
            geometry["reason"] = "FINITE_ROOM_OBSERVATIONAL_BELOW_TP1_2R"
            geometry["finite_room_observation"] = "FINITE_ROOM_BELOW_TP1_2R_OBSERVATIONAL"
        else:
            geometry["reason"] = "FINITE_ROOM_OBSERVATIONAL_COVERS_TP1_2R"
            geometry["finite_room_observation"] = "FINITE_ROOM_COVERS_TP1_2R"

    if not geometry["pass"]:
        out["mtf_target_aware_entry_geometry"] = geometry
        return out, geometry

    failures_before = [str(item) for item in plan.get("failures", []) if str(item)]
    finite_room_failures_removed = [item for item in failures_before if _is_finite_room_failure(item)]
    failures = [item for item in failures_before if not _is_finite_room_failure(item)]
    # INSIDE_ACTIVE_RESISTANCE is never stripped; the function returned above
    # when current S/R explicitly reports containment, and textual containment
    # failures remain as a second fail-closed boundary.
    plan.update({
        "state": "COUNTERFACTUAL_READY" if not failures else "COUNTERFACTUAL_NOT_READY",
        "failures": sorted(set(failures)),
        "entry_reference": round(entry, 10),
        "invalid_below": round(invalid, 10),
        "risk_pct": round(risk_pct, 6),
        "tp1": round(tp1, 10),
        "rr_tp1": DEFAULT_MIN_REWARD_RISK,
        "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE" if open_room else "PASS",
        "target_aware_room_policy": TARGET_AWARE_POLICY,
        "room_gate_policy": ROOM_GATE_POLICY,
        "room_distance_hard_gate": ROOM_DISTANCE_HARD_GATE,
        "target_aware_required_room_pct_observational": round(required_edge_pct, 8),
        "target_aware_actual_room_pct": None if room_pct is None else round(room_pct, 8),
        "finite_room_failures_removed": finite_room_failures_removed,
    })

    limited_snr.update({
        "room_gate_pass": True,
        "room_state": plan["room_state"],
        "nearest_resistance_room_pct": room_pct,
        "nearest_resistance_room_pct_actual": room_pct,
        "minimum_room_pct": round(required_edge_pct, 8),
        "minimum_room_pct_observational": round(required_edge_pct, 8),
        "target_aware_room_pass": True,
        "target_aware_room_policy": TARGET_AWARE_POLICY,
        "room_gate_policy": ROOM_GATE_POLICY,
        "room_distance_hard_gate": ROOM_DISTANCE_HARD_GATE,
        "legacy_room_gate_adapter_used": False,
    })
    strategy_ready_recomputed = bool(
        plan["state"] == "COUNTERFACTUAL_READY"
        and bool(out.get("trigger_valid") or out.get("canonical_trigger_valid"))
    )
    geometry.update({
        "applied": True,
        "legacy_room_gate_adapter_used": False,
        "legacy_room_gate_adapter_pct": None,
        "finite_room_failures_removed": finite_room_failures_removed,
        "strategy_ready_recomputed": strategy_ready_recomputed,
    })
    out["research_plan"] = plan
    out["support_resistance"] = limited_snr
    out["mtf_target_aware_entry_geometry"] = geometry
    if strategy_ready_recomputed:
        out["strategy_ready_executable_shadow"] = True
        out["mtf_target_aware_strategy_ready_recomputed"] = True
    return out, geometry


def requalify_trigger(
    evaluated: Mapping[str, Any],
    candidate: Mapping[str, Any] | None,
    *,
    decision_at: Any,
    max_lead_minutes: float = 360.0,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    result = dict(evaluated)
    if not isinstance(candidate, Mapping):
        return result, None
    symbol = str(result.get("symbol") or candidate.get("symbol") or "").upper()
    candidate_symbol = str(candidate.get("symbol") or "").upper()
    if symbol and candidate_symbol and symbol != candidate_symbol:
        return result, None
    stage = str(candidate.get("stage") or "").upper()
    if stage not in ELIGIBLE_STAGES:
        return result, None
    candidate_at = _ts(candidate.get("candidate_at"))
    accepted_at = _ts(decision_at)
    if candidate_at is None or accepted_at is None:
        return result, None
    lead_minutes = (accepted_at - candidate_at).total_seconds() / 60.0
    if lead_minutes < -1e-6 or lead_minutes > max(1.0, float(max_lead_minutes)):
        return result, None

    canonical_before = bool(result.get("trigger_valid") or result.get("canonical_trigger_valid"))
    if not canonical_before:
        result["trigger_valid"] = True

    result, geometry = _target_aware_geometry(result)
    geometry_applied = bool(geometry.get("applied"))
    provenance = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "trigger_source": TRIGGER_SOURCE,
        "symbol": candidate_symbol or symbol,
        "setup_id": candidate.get("setup_id"),
        "candidate_at": candidate_at.isoformat(),
        "decision_at": accepted_at.isoformat(),
        "candidate_stage": stage,
        "lead_minutes": round(lead_minutes, 6),
        "causal_order_pass": True,
        "canonical_trigger_valid_before": canonical_before,
        "trigger_override_applied": not canonical_before,
        "target_aware_entry_geometry": geometry,
        "room_policy_changed": geometry_applied,
        "tp1_policy_changed": geometry_applied,
        "strategy_ready_recomputed": bool(geometry.get("strategy_ready_recomputed")),
        "legacy_fixed4_global_changed": False,
        "risk_policy_changed": False,
        "support_policy_changed": False,
        "smc_policy_changed": False,
        "anti_chase_policy_changed": False,
        "persistent_acceptance_policy_changed": False,
        "live_order_change": False,
    }
    result["mtf_entry_requalification"] = provenance
    return result, provenance


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "LIFECYCLE_VERSION",
    "TARGET_AWARE_POLICY",
    "active_entry_candidates",
    "merge_live_universe",
    "requalify_trigger",
]
