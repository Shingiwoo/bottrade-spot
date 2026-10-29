from __future__ import annotations

"""Research-only Phase 6 Final Qualification for the Unified BS spine.

Consumes Phase-5 entry-policy candidates and evaluates whether the exact
opportunity/generation has enough *causal* evidence to proceed toward Phase 7.

This layer intentionally has no canonical READY authority. Missing strategy /
profile / room evidence is WAIT, never inferred from symbol-only joins or future
outcomes.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import math
from typing import Any, Mapping

from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    REENTRY_PREMIUM_WATCH_PCT,
)

from screener_v33.spot_v4.dual_invalidation_v1 import (
    LANE_EXECUTION_TIMEFRAMES,
    LANE_THESIS_TIMEFRAMES,
    select_thesis_invalidation,
)

MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
SCHEMA_VERSION = "2.0.0"
UPSTREAM_MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
MARKET_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
EVIDENCE_MODEL = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"

EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "RESEARCH_ONLY"
MIN_ROOM_PCT = 4.0
CANONICAL_LANES = frozenset({"FAST", "MEDIUM", "SWING"})
LANE_INVALIDATION_TIMEFRAMES = LANE_EXECUTION_TIMEFRAMES
LANE_INVALIDATION_POLICY_ID = "LANE_AWARE_STRUCTURAL_INVALIDATION_V1"
LANE_THESIS_INVALIDATION_POLICY_ID = "LANE_NATIVE_THESIS_INVALIDATION_V1"
NORMAL_LANE_REQUALIFICATION_REASONS = frozenset({
    "NO_REVIEWABLE_MATCH",
    "INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES",
    "PROFILE_NOT_REVIEWABLE",
})

OPPORTUNITY_MUTATION = False
MARKET_CONTEXT_MUTATION = False
STRATEGY_MUTATION = False
ENTRY_MUTATION = False
INVALIDATION_MUTATION = False
TARGET_MUTATION = False
READY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
BE_MUTATION = False
LIVE_ORDER_CHANGE = False

CONFLICT_STATES = {
    "V4_POSITION_ACTIVE_SHADOW",
    "V4_READY",
    "V4_SHADOW_READY",
}


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(value: Any) -> str | None:
    dt = _parse_dt(value)
    return dt.isoformat().replace("+00:00", "Z") if dt else None


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _normalized_invalidation_candidate(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    anchor = value.get("anchor")
    if not isinstance(anchor, Mapping):
        return None
    price = _float(anchor.get("price"))
    timeframe = str(value.get("timeframe") or anchor.get("timeframe") or "").lower()
    if price is None or price <= 0 or timeframe not in {"5m", "15m", "1h", "4h", "1d"}:
        return None
    normalized_anchor = dict(anchor)
    normalized_anchor["price"] = price
    normalized_anchor["timeframe"] = timeframe
    return {
        "scope": value.get("scope"),
        "timeframe": timeframe,
        "anchor": normalized_anchor,
        "canonical_sl": False,
        "stop_widening": "FORBIDDEN",
        "provenance": value.get("provenance"),
        "causal_boundary_verified": value.get("causal_boundary_verified"),
    }


def _invalidation_candidates(
    row: Mapping[str, Any],
    evidence: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    values: list[Any] = []
    supplied = row.get("invalidation_candidates")
    if isinstance(supplied, list):
        values.extend(supplied)
    values.extend([
        row.get("candidate_invalidation"),
        row.get("thesis_invalidation_reference"),
    ])
    if isinstance(evidence, Mapping):
        native = evidence.get("lane_native_invalidation_candidates")
        if isinstance(native, list):
            values.extend(native)
    result: list[dict[str, Any]] = []
    seen: set[tuple[str, float]] = set()
    for value in values:
        candidate = _normalized_invalidation_candidate(value)
        if candidate is None:
            continue
        key = (candidate["timeframe"], float(candidate["anchor"]["price"]))
        if key in seen:
            continue
        seen.add(key)
        result.append(candidate)
    return result


def _select_lane_invalidation(
    row: Mapping[str, Any],
    *,
    lane: str,
    evidence: Mapping[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    allowed = LANE_INVALIDATION_TIMEFRAMES[lane]
    entry = _float(row.get("candidate_entry_reference"))
    candidates = _invalidation_candidates(row, evidence)
    valid = [
        candidate for candidate in candidates
        if candidate["timeframe"] in allowed
        and entry is not None
        and 0 < float(candidate["anchor"]["price"]) < entry
        and candidate.get("causal_boundary_verified") is True
    ]
    by_tf = {candidate["timeframe"]: candidate for candidate in valid}
    selected = next((by_tf[tf] for tf in allowed if tf in by_tf), None)
    provenance = {
        "policy_id": LANE_INVALIDATION_POLICY_ID,
        "lane": lane,
        "execution_timeframe": "5m",
        "allowed_structural_timeframes": list(allowed),
        "available_candidate_timeframes": sorted({c["timeframe"] for c in candidates}),
        "selected_timeframe": selected.get("timeframe") if selected else None,
        "selected_scope": selected.get("scope") if selected else None,
        "selected_provenance": selected.get("provenance") if selected else None,
        "fallback_used": bool(selected and selected.get("timeframe") != allowed[0]),
        "fail_closed": selected is None,
        "strategy_profile_used_for_selection": False,
        "selection_authority": "PHASE6_CANONICAL_LANE_ONLY",
    }
    return selected, provenance


def _select_lane_thesis_invalidation(
    row: Mapping[str, Any],
    *,
    lane: str,
    evidence: Mapping[str, Any] | None,
    risk_ceiling_pct: Any,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    candidates = _invalidation_candidates(row, evidence)
    selected, selection = select_thesis_invalidation(
        lane=lane,
        candidates=candidates,
        entry_reference=row.get("candidate_entry_reference"),
        side=row.get("side"),
        risk_ceiling_pct=risk_ceiling_pct,
    )
    selection["policy_id"] = LANE_THESIS_INVALIDATION_POLICY_ID
    selection["available_candidate_timeframes"] = sorted(
        {candidate["timeframe"] for candidate in candidates}
    )
    selection["thesis_timeframes"] = list(LANE_THESIS_TIMEFRAMES[lane])
    selection["stop_widening"] = "FORBIDDEN"
    return selected, selection


def _sl_pivot_scope_observation(
    row: Mapping[str, Any], selected: Mapping[str, Any],
) -> dict[str, Any]:
    """Observation only: selected LONG SL versus causal 5m/15m pivots."""
    out: dict[str, Any] = {
        "model": "FAST_SL_PIVOT_SCOPE_OBSERVATION_V1",
        "decision_authority": "NONE", "used_for_decision": False,
        "stop_widening": "FORBIDDEN", "status": "UNKNOWN_CAUSAL_PIVOT",
        "execution_pivot_relation": "UNKNOWN", "thesis_pivot_relation": "UNKNOWN",
        "execution_pivot_price": None, "thesis_pivot_price": None,
    }
    if str(row.get("side") or "LONG").upper() != "LONG":
        out["status"] = "NOT_APPLICABLE"
        return out
    stop = _float((selected.get("anchor") or {}).get("price"))
    entry = _float(row.get("candidate_entry_reference"))
    if stop is None or entry is None or not 0 < stop < entry:
        return out
    if selected.get("causal_boundary_verified") is not True:
        return out
    as_of = _parse_dt(row.get("evaluated_at"))
    candidates: dict[str, float] = {}
    for candidate in _invalidation_candidates(row):
        tf = candidate.get("timeframe")
        if tf not in ("5m", "15m") or candidate.get("causal_boundary_verified") is not True or tf in candidates:
            continue
        anchor = candidate.get("anchor") or {}
        stamp = anchor.get("confirmed_at")
        confirmed = _parse_dt(stamp)
        if stamp not in (None, "") and confirmed is None:
            continue
        if confirmed is not None and (as_of is None or confirmed > as_of):
            continue
        candidates[tf] = float(anchor["price"])
    for tf, key in (("5m", "execution"), ("15m", "thesis")):
        pivot = candidates.get(tf)
        if pivot is None:
            continue
        out[f"{key}_pivot_price"] = pivot
        if stop == pivot:
            relation = "UNBUFFERED_SWING_TOUCH" if tf == "5m" else "ON_THESIS_PIVOT"
        elif stop < pivot:
            relation = "BELOW_EXECUTION_PIVOT" if tf == "5m" else "BELOW_THESIS_PIVOT"
        else:
            relation = "ABOVE_EXECUTION_PIVOT" if tf == "5m" else "MICRO_ONLY_ABOVE_THESIS"
        out[f"{key}_pivot_relation"] = relation
    if out["execution_pivot_relation"] == "UNBUFFERED_SWING_TOUCH":
        out["status"] = "REVIEW_UNBUFFERED_SWING_TOUCH"
    elif out["thesis_pivot_relation"] == "MICRO_ONLY_ABOVE_THESIS":
        out["status"] = "REVIEW_MICRO_ONLY_THESIS_SCOPE"
    elif out["execution_pivot_relation"] != "UNKNOWN":
        out["status"] = "OBSERVED_NOT_SAFETY_CERTIFICATE"
    return out


def _support_safe_invalidation(
    row: Mapping[str, Any],
    *,
    lane: str,
    selected: Mapping[str, Any],
    selection: Mapping[str, Any],
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    geometry = (
        row.get("support_resistance_geometry")
        if isinstance(row.get("support_resistance_geometry"), Mapping)
        else {}
    )
    result = dict(selection)
    result["support_safety_policy"] = "FROZEN_SNR_STRUCTURAL_BUFFER_V1"
    result["support_geometry_available"] = bool(geometry.get("available"))
    result["support_geometry_causal"] = (
        geometry.get("causal_boundary_verified") is True
    )
    result["support_safe_reselection"] = False
    result["support_safe_status"] = "NOT_APPLICABLE"

    if not geometry or not geometry.get("available"):
        result["support_safe_status"] = "NO_ACTIVE_SNR_GEOMETRY"
        return dict(selected), result
    if geometry.get("causal_boundary_verified") is not True:
        result["support_safe_status"] = "NONCAUSAL_SNR_GEOMETRY"
        return None, result

    side = str(row.get("side") or "LONG").upper()
    entry = _float(row.get("candidate_entry_reference"))
    selected_price = _float((selected.get("anchor") or {}).get("price"))
    if entry is None or selected_price is None:
        result["support_safe_status"] = "INVALID_ENTRY_OR_STOP"
        return None, result

    allowed = LANE_INVALIDATION_TIMEFRAMES[lane]
    if side == "LONG":
        zone = (
            geometry.get("nearest_support")
            if isinstance(geometry.get("nearest_support"), Mapping)
            else None
        )
        structural = _float(geometry.get("structural_invalid_long"))
        boundary_name = "support"
        unsafe = bool(
            zone
            and structural is not None
            and selected_price > structural
        )
        valid_replacement = bool(
            zone
            and structural is not None
            and 0 < structural < entry
            and str(zone.get("timeframe") or "").lower() in allowed
        )
    elif side == "SHORT":
        zone = (
            geometry.get("nearest_resistance")
            if isinstance(geometry.get("nearest_resistance"), Mapping)
            else None
        )
        structural = _float(geometry.get("structural_invalid_short"))
        boundary_name = "resistance"
        unsafe = bool(
            zone
            and structural is not None
            and selected_price < structural
        )
        valid_replacement = bool(
            zone
            and structural is not None
            and structural > entry
            and str(zone.get("timeframe") or "").lower() in allowed
        )
    else:
        result["support_safe_status"] = "UNSUPPORTED_SIDE"
        return None, result

    if not zone or structural is None:
        result["support_safe_status"] = f"NO_ACTIVE_{boundary_name.upper()}_BOUNDARY"
        return dict(selected), result

    result["structural_zone"] = dict(zone)
    result["required_structural_price"] = structural
    result["original_selected_price"] = selected_price

    if not unsafe:
        result["support_safe_status"] = "SAFE_OUTSIDE_BUFFERED_ZONE"
        return dict(selected), result

    if not valid_replacement:
        result["support_safe_status"] = "UNSAFE_NO_LANE_LEGAL_BUFFERED_REPLACEMENT"
        return None, result

    tf = str(zone.get("timeframe") or "").lower()
    replacement = {
        "scope": "STRUCTURAL_SUPPORT" if side == "LONG" else "STRUCTURAL_RESISTANCE",
        "timeframe": tf,
        "anchor": {
            "price": structural,
            "timeframe": tf,
            "label": boundary_name.upper() + "_BUFFERED_INVALIDATION",
            "pivot_at": zone.get("origin_at"),
            "confirmed_at": zone.get("available_at"),
            "policy": geometry.get("policy"),
        },
        "canonical_sl": False,
        "stop_widening": "FORBIDDEN",
        "provenance": "PHASE4_FROZEN_SNR_STRUCTURAL_BUFFER",
        "causal_boundary_verified": True,
    }
    result["support_safe_reselection"] = True
    result["support_safe_status"] = "RESELECTED_TO_BUFFERED_STRUCTURAL_BOUNDARY"
    result["selected_timeframe"] = tf
    result["selected_scope"] = replacement["scope"]
    result["selected_provenance"] = replacement["provenance"]
    result["selected_price"] = structural
    return replacement, result


def _momentum_flow_gate(row: Mapping[str, Any]) -> dict[str, Any]:
    evidence = (
        row.get("entry_momentum_flow_guard")
        if isinstance(row.get("entry_momentum_flow_guard"), Mapping)
        else {}
    )
    if not evidence:
        return {
            "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
            "gate_pass": False,
            "state": "WAIT_MOMENTUM_EVIDENCE_MISSING",
            "closed_bar_only": True,
        }
    out = dict(evidence)
    if out.get("closed_bar_only") is not True:
        out["gate_pass"] = False
        out["state"] = "WAIT_NONCAUSAL_MOMENTUM_EVIDENCE"
    return out


def _execution_readiness_gate(row: Mapping[str, Any]) -> dict[str, Any]:
    evidence = (
        row.get("entry_execution_readiness")
        if isinstance(row.get("entry_execution_readiness"), Mapping)
        else {}
    )
    if not evidence:
        return {
            "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
            "gate_pass": False,
            "state": "WAIT_EXECUTION_EVIDENCE_MISSING",
            "causal_boundary_verified": False,
        }
    out = dict(evidence)
    if out.get("causal_boundary_verified") is not True:
        out["gate_pass"] = False
        out["state"] = "WAIT_NONCAUSAL_EXECUTION_EVIDENCE"
    return out


def _active_resistance_gate(row: Mapping[str, Any]) -> dict[str, Any]:
    geometry = (
        row.get("entry_support_resistance_geometry")
        if isinstance(row.get("entry_support_resistance_geometry"), Mapping)
        else {}
    )
    gate = (
        geometry.get("resistance_entry_gate")
        if isinstance(geometry.get("resistance_entry_gate"), Mapping)
        else {}
    )
    if not geometry:
        return {
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": True,
            "state": "NO_SNR_EVIDENCE_FAIL_SOFT_COMPAT",
            "causal_boundary_verified": None,
        }
    if geometry.get("causal_boundary_verified") is not True:
        return {
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": False,
            "state": "WAIT_NONCAUSAL_RESISTANCE_EVIDENCE",
            "causal_boundary_verified": False,
        }
    if not gate:
        inside = bool(geometry.get("inside_active_resistance"))
        return {
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": not inside,
            "state": (
                "WAIT_INSIDE_ACTIVE_RESISTANCE"
                if inside
                else "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT"
            ),
            "inside_active_resistance": inside,
            "nearest_resistance": geometry.get("nearest_resistance"),
            "nearest_resistance_room_pct": geometry.get("nearest_resistance_room_pct"),
            "causal_boundary_verified": True,
        }
    out = dict(gate)
    out["causal_boundary_verified"] = True
    out["market_data_as_of"] = geometry.get("market_data_as_of")
    return out


def _qid(opportunity_id: str, generation_id: str | None) -> str:
    raw = f"{MODEL}|{opportunity_id}|{generation_id or 'WAIT'}".encode()
    return "FQ-" + hashlib.sha256(raw).hexdigest()[:20]


def _wait(base: dict[str, Any], status: str, reason: str) -> dict[str, Any]:
    base.update({
        "qualification_status": status,
        "qualification_pass": False,
        "requires_phase7_target_exit": False,
        "reason_codes": [reason],
    })
    return base


def _evidence_index(state: Mapping[str, Any] | None) -> dict[tuple[str, str], dict[str, Any]]:
    """Index research annotations only.

    Research-sector input is optional and can never block canonical/core
    qualification. A wrong research model is therefore ignored rather than
    promoted into a pipeline-wide failure.
    """
    if not isinstance(state, Mapping):
        return {}
    if state.get("model") not in (None, EVIDENCE_MODEL):
        return {}
    out: dict[tuple[str, str], dict[str, Any]] = {}
    for row in state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        if oid and gid:
            out[(oid, gid)] = dict(row)
    return out


def _market_index(state: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    if str(state.get("model") or "") != MARKET_MODEL:
        raise ValueError("PHASE6_MARKET_MODEL_MISMATCH")
    out: dict[str, dict[str, Any]] = {}
    for row in state.get("contexts") or []:
        if isinstance(row, Mapping) and row.get("opportunity_id"):
            out[str(row["opportunity_id"])] = dict(row)
    return out


def _liquidity_snapshot(raw: Mapping[str, Any] | None) -> dict[str, Any]:
    raw = raw if isinstance(raw, Mapping) else {}
    bid = _float(raw.get("bid_price"))
    ask = _float(raw.get("ask_price"))
    spread = None
    if bid is not None and ask is not None and bid > 0 and ask >= bid:
        mid = (bid + ask) / 2.0
        spread = (ask - bid) / mid * 100.0 if mid else None
    return {
        "observed_at": raw.get("observed_at"),
        "exchange_status": raw.get("exchange_status"),
        "is_spot_trading_allowed": raw.get("is_spot_trading_allowed"),
        "bid_price": bid,
        "ask_price": ask,
        "bid_qty": _float(raw.get("bid_qty")),
        "ask_qty": _float(raw.get("ask_qty")),
        "quote_volume_24h": _float(raw.get("quote_volume_24h")),
        "spread_pct": spread,
        "execution_filters_deferred_to_be": True,
    }


def _room_snapshot(
    market: Mapping[str, Any],
) -> dict[str, Any]:
    """Core room gate from causal Phase-2 market context only.

    Strategy Matrix / profile research is intentionally excluded. The user
    minimum tradable-room rule remains 4%, using the currently available
    closed-bar 4H-high proxy until a dedicated room sector is explicitly
    promoted.
    """
    coin = market.get("coin_context") if isinstance(market.get("coin_context"), Mapping) else {}
    f1 = _float(coin.get("from_1h_high_pct"))
    f4 = _float(coin.get("from_4h_high_pct"))
    room_1h = max(0.0, -f1) if f1 is not None else None
    room_4h = max(0.0, -f4) if f4 is not None else None
    return {
        "room_pct": room_4h,
        "room_source": "PHASE2_CAUSAL_4H_HIGH_PROXY_V1" if room_4h is not None else None,
        "minimum_room_pct": MIN_ROOM_PCT,
        "causal_proxy_to_1h_high_pct": room_1h,
        "causal_proxy_to_4h_high_pct": room_4h,
        "research_sector_used": False,
        "phase7_target_geometry_deferred": True,
    }


def _research_annotation(
    evidence: Mapping[str, Any] | None,
    *,
    now: datetime,
    evidence_max_age_minutes: float,
) -> dict[str, Any]:
    """Return sanitized research metadata without decision authority."""
    base = {
        "authority": "RESEARCH_ANNOTATION",
        "used_for_decision": False,
        "status": "ABSENT",
        "lane": None,
        "strategy_id": None,
        "profile_id": None,
        "market_context_compatible": None,
        "room_pct": None,
        "risk_max_pct": None,
        "evidence_as_of": None,
        "lane_used_for_decision": False,
        "lane_authority": "RESEARCH_ANNOTATION",
        "source_evidence_status": None,
        "source_reason_codes": [],
    }
    if not isinstance(evidence, Mapping):
        return base

    base["source_evidence_status"] = str(evidence.get("evidence_status") or "") or None
    base["source_reason_codes"] = [
        str(value)
        for value in (evidence.get("reason_codes") or [])
        if value not in (None, "")
    ]

    ev_time = _parse_dt(evidence.get("evidence_as_of"))
    base["evidence_as_of"] = _iso(ev_time)
    if ev_time is None:
        base["status"] = "IGNORED_TIME_MISSING"
        return base
    age = (now - ev_time).total_seconds()
    if age < -1.0:
        base["status"] = "IGNORED_FUTURE"
        return base
    if age > float(evidence_max_age_minutes) * 60.0:
        base["status"] = "IGNORED_STALE"
        return base
    if evidence.get("causal_identity_verified") is not True:
        source_status = str(base.get("source_evidence_status") or "")
        source_reasons = set(base.get("source_reason_codes") or [])
        if (
            source_status == "WAIT_STRATEGY_PROFILE"
            and source_reasons
            and source_reasons.issubset(NORMAL_LANE_REQUALIFICATION_REASONS)
        ):
            # No reviewable Lane owner is a normal fail-closed requalification
            # state, not a data/integrity fault. Canonical Lane remains absent
            # and READY stays blocked.
            base["status"] = "WAIT_REVIEWABLE_LANE"
            return base
        base["status"] = "IGNORED_UNVERIFIED"
        return base

    base.update({
        "status": "AVAILABLE_EXACT_IDENTITY",
        "lane": evidence.get("lane"),
        "strategy_id": evidence.get("strategy_id"),
        "profile_id": evidence.get("profile_id"),
        "market_context_compatible": evidence.get("market_context_compatible"),
        "room_pct": evidence.get("room_pct"),
        "risk_max_pct": evidence.get("risk_max_pct"),
    })
    return base


def _classify(
    row: Mapping[str, Any],
    *,
    now: datetime,
    activation: datetime,
    market: Mapping[str, Any] | None,
    evidence: Mapping[str, Any] | None,
    liquidity: Mapping[str, Any] | None,
    owner: Mapping[str, Any] | None,
    evidence_max_age_minutes: float,
) -> dict[str, Any]:
    oid = str(row.get("opportunity_id") or "")
    gid = str(row.get("generation_id") or "")
    base = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "qualification_id": _qid(oid, gid or None),
        "opportunity_id": oid,
        "entry_policy_id": row.get("entry_policy_id"),
        "generation_id": gid or None,
        "generation_seq": row.get("generation_seq"),
        "generation_source": row.get("generation_source"),
        "sonar_request_id": row.get("sonar_request_id"),
        "sonar_decision_id": row.get("sonar_decision_id"),
        "fast_strength_episode_id": row.get("fast_strength_episode_id"),
        "sonar_action": row.get("sonar_action"),
        "sonar_decision_at": row.get("sonar_decision_at"),
        "sonar_evaluated_at": row.get("sonar_evaluated_at"),
        "sonar_lineage_decision_authority": "NONE",
        "sonar_lineage_used_for_qualification": False,
        "symbol": row.get("symbol"),
        "side": row.get("side"),
        "evaluated_at": _iso(now),
        "upstream_evaluated_at": row.get("evaluated_at"),
        "entry_policy_status": row.get("entry_policy_status"),
        "candidate_entry_reference": row.get("candidate_entry_reference"),
        "entry_reference_observed": row.get("entry_reference_observed"),
        "entry_drift_pct_from_origin": row.get("entry_drift_pct_from_origin"),
        "execution_anti_chase_gate": None,
        "candidate_invalidation": None,
        "execution_invalidation": None,
        "thesis_invalidation": None,
        "execution_invalidation_selection": None,
        "thesis_invalidation_selection": None,
        "thesis_structural_risk_pct": None,
        "phase5_generation_invalidation": row.get("candidate_invalidation"),
        "phase5_thesis_invalidation_reference": row.get("thesis_invalidation_reference"),
        "phase5_invalidation_candidates": list(row.get("invalidation_candidates") or []),
        "support_resistance_geometry": dict(row.get("support_resistance_geometry") or {}),
        "entry_support_resistance_geometry": dict(
            row.get("entry_support_resistance_geometry") or {}
        ),
        "active_resistance_gate": None,
        "entry_execution_readiness": dict(row.get("entry_execution_readiness") or {}),
        "execution_readiness_gate": None,
        "entry_momentum_flow_guard": dict(row.get("entry_momentum_flow_guard") or {}),
        "momentum_flow_gate": None,
        "generation_risk_pct": row.get("generation_risk_pct"),
        "selected_structural_risk_pct": None,
        "invalidation_selection": None,
        "anti_chase": dict(row.get("anti_chase") or {}),
        "market_context_id": row.get("market_context_id"),
        "lane": None,
        "strategy_id": None,
        "profile_id": None,
        "market_context_compatible": None,
        "room_evidence": None,
        "risk_policy": None,
        "liquidity": _liquidity_snapshot(liquidity),
        "owner_conflict": None,
        "research_annotations": {},
        "research_dependency_used_for_decision": False,
        "lane_evidence_used_for_decision": False,
        "lane_evidence_binding_mismatches": [],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "retrospective_join": False,
        "symbol_only_strategy_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
        "target_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "targets_exit_deferred_to_phase7": True,
        "canonical_ready_deferred_to_phase8": True,
    }

    if str(row.get("entry_policy_status") or "") != "ENTRYABLE_RESEARCH_CANDIDATE":
        return _wait(base, "WAIT_ENTRY_POLICY", "PHASE5_NOT_ENTRYABLE")

    started = _parse_dt(row.get("generation_started_at"))
    if started is None:
        return _wait(base, "WAIT_INTEGRITY", "GENERATION_START_TIME_MISSING")
    if started < activation:
        return _wait(
            base,
            "OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE",
            "PRE_PHASE6_CANDIDATE_NO_RETROACTIVE_QUALIFICATION",
        )

    if not isinstance(market, Mapping):
        return _wait(base, "WAIT_MARKET_CONTEXT", "MARKET_CONTEXT_MISSING")
    if str(market.get("market_context_id") or "") != str(row.get("market_context_id") or ""):
        return _wait(base, "WAIT_MARKET_CONTEXT", "MARKET_CONTEXT_ID_MISMATCH")
    if not bool(market.get("context_complete")) or not bool(market.get("causal_boundary_verified")):
        return _wait(base, "WAIT_MARKET_CONTEXT", "MARKET_CONTEXT_INCOMPLETE_OR_NONCAUSAL")

    # Phase handoff must be exact for the current Phase-5 generation/context.
    # The evidence producer may preserve the first verified Lane snapshot for
    # the same generation across market-context refreshes, but every fresh
    # evidence envelope still carries the *current* handoff identity. This
    # prevents a prior-cycle (< freshness TTL) evidence file from being reused
    # when Phase 6 is invoked independently of the same-cycle orchestrator.
    if isinstance(evidence, Mapping):
        binding_fields = (
            "opportunity_id",
            "generation_id",
            "market_context_id",
            "entry_policy_id",
            "symbol",
            "side",
        )
        mismatches = [
            field
            for field in binding_fields
            if str(evidence.get(field) or "") != str(row.get(field) or "")
        ]
        if mismatches:
            base["lane_evidence_binding_mismatches"] = mismatches
            return _wait(
                base,
                "WAIT_LANE_EVIDENCE",
                "CANONICAL_LANE_EVIDENCE_EXACT_BINDING_MISMATCH",
            )

    anti_state = str((row.get("anti_chase") or {}).get("state") or "NOT_EVALUATED")
    if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE":
        return _wait(base, "WAIT_ANTI_CHASE", "ANTI_CHASE_REBASE_REQUIRED")

    # Repair R1: Phase 4's existing 3% re-entry premium is also the bounded
    # stale-plan ceiling for an already-active generation. Phase 4 previously
    # evaluated that premium only on re-entry/new-episode paths, allowing an
    # active frozen origin to remain ENTRYABLE after price had expanded far
    # beyond it. Final Qualification owns the last causal closed-price check
    # before READY, so fail closed here and require a fresh rebase/generation.
    entry_reference = _float(row.get("candidate_entry_reference"))
    observed_reference = _float(row.get("entry_reference_observed"))
    entry_drift_pct = _float(row.get("entry_drift_pct_from_origin"))
    if (
        entry_drift_pct is None
        and entry_reference not in (None, 0)
        and observed_reference is not None
        and observed_reference > 0
    ):
        entry_drift_pct = (observed_reference / entry_reference - 1.0) * 100.0
    drift_gate = {
        "policy": "ACTIVE_GENERATION_EXECUTION_REBASE_V1",
        "threshold_pct": float(REENTRY_PREMIUM_WATCH_PCT),
        "entry_reference": entry_reference,
        "observed_reference": observed_reference,
        "entry_drift_pct": entry_drift_pct,
        "gate_pass": None,
        "state": "WAIT_ENTRY_DRIFT_EVIDENCE",
        "source_threshold": "PHASE4_REENTRY_PREMIUM_WATCH_PCT",
        "canonical_qualification_gate": True,
    }
    if entry_reference is None or entry_reference <= 0 or observed_reference is None or observed_reference <= 0 or entry_drift_pct is None:
        base["execution_anti_chase_gate"] = drift_gate
        return _wait(base, "WAIT_ANTI_CHASE", "EXECUTION_ENTRY_DRIFT_EVIDENCE_MISSING")
    drift_gate["gate_pass"] = entry_drift_pct < float(REENTRY_PREMIUM_WATCH_PCT)
    drift_gate["state"] = (
        "PASS_ENTRY_DRIFT_WITHIN_REBASE_LIMIT"
        if drift_gate["gate_pass"]
        else "WAIT_ENTRY_DRIFT_REBASE_REQUIRED"
    )
    base["execution_anti_chase_gate"] = drift_gate
    base["entry_drift_pct_from_origin"] = entry_drift_pct
    if drift_gate["gate_pass"] is not True:
        return _wait(base, "WAIT_ANTI_CHASE", "EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED")

    # Lane is now a canonical required sector. Strategy/Profile and the
    # lane-specific research risk cap remain non-authoritative annotations.
    base["research_annotations"] = {
        "strategy_profile": _research_annotation(
            evidence,
            now=now,
            evidence_max_age_minutes=evidence_max_age_minutes,
        )
    }
    lane_annotation = base["research_annotations"]["strategy_profile"]
    if lane_annotation.get("status") == "WAIT_REVIEWABLE_LANE":
        return _wait(
            base,
            "WAIT_LANE_EVIDENCE",
            "CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE",
        )
    if lane_annotation.get("status") != "AVAILABLE_EXACT_IDENTITY":
        return _wait(
            base,
            "WAIT_LANE_EVIDENCE",
            f"CANONICAL_LANE_EVIDENCE_{lane_annotation.get('status') or 'ABSENT'}",
        )
    lane = str(lane_annotation.get("lane") or "").upper()
    if lane not in CANONICAL_LANES:
        return _wait(base, "WAIT_LANE_EVIDENCE", "CANONICAL_LANE_MISSING_OR_INVALID")
    base["lane"] = lane
    base["lane_evidence_used_for_decision"] = True
    lane_annotation["lane_used_for_decision"] = True
    lane_annotation["lane_authority"] = "CANONICAL_INPUT"

    if lane == "SWING":
        swing_bias = (
            evidence.get("swing_bias_regime")
            if isinstance(evidence, Mapping)
            and isinstance(evidence.get("swing_bias_regime"), Mapping)
            else {}
        )
        base["swing_bias_regime"] = dict(swing_bias)
        if swing_bias.get("gate_pass") is not True:
            return _wait(
                base,
                "WAIT_LANE_EVIDENCE",
                str(swing_bias.get("status") or "SWING_1W_BIAS_REGIME_NOT_ALLOWED"),
            )

    selected_invalidation, invalidation_selection = _select_lane_invalidation(
        row,
        lane=lane,
        evidence=evidence,
    )
    base["invalidation_selection"] = invalidation_selection
    if selected_invalidation is None:
        return _wait(
            base,
            "WAIT_INVALIDATION_AUTHORITY",
            "LANE_STRUCTURAL_INVALIDATION_EVIDENCE_MISSING",
        )
    selected_invalidation, invalidation_selection = _support_safe_invalidation(
        row,
        lane=lane,
        selected=selected_invalidation,
        selection=invalidation_selection,
    )
    base["invalidation_selection"] = invalidation_selection
    if selected_invalidation is None:
        return _wait(
            base,
            "WAIT_SUPPORT_SAFE_INVALIDATION",
            "STRUCTURAL_STOP_NOT_SUPPORT_SAFE",
        )
    # Keep observational FAST metadata outside canonical invalidation.selection.
    # Phase 7 and Phase 8 copy that selection into the immutable READY plan.
    if lane == "FAST":
        base["sl_pivot_scope_observation"] = _sl_pivot_scope_observation(
            row, selected_invalidation
        )
    execution_invalidation = dict(selected_invalidation)
    execution_invalidation["source_scope"] = execution_invalidation.get("scope")
    execution_invalidation["scope"] = "EXECUTION"
    execution_invalidation["role"] = "EXECUTION_INVALIDATION"
    execution_invalidation["automatic_stop_widening"] = False
    execution_invalidation["economic_stop_mutation"] = False
    base["candidate_invalidation"] = execution_invalidation
    base["execution_invalidation"] = dict(execution_invalidation)
    invalidation_selection = dict(invalidation_selection)
    invalidation_selection["effective_scope"] = "EXECUTION"
    base["invalidation_selection"] = invalidation_selection
    base["execution_invalidation_selection"] = dict(invalidation_selection)

    thesis_invalidation, thesis_selection = _select_lane_thesis_invalidation(
        row,
        lane=lane,
        evidence=evidence,
        risk_ceiling_pct=lane_annotation.get("risk_max_pct"),
    )
    base["thesis_invalidation"] = dict(thesis_invalidation) if thesis_invalidation else None
    base["thesis_invalidation_selection"] = thesis_selection
    base["thesis_structural_risk_pct"] = (
        thesis_selection.get("selected_risk_pct")
        if isinstance(thesis_selection, Mapping)
        else None
    )
    base["risk_policy"] = {
        "generation_risk_pct": _float(row.get("generation_risk_pct")),
        "execution_structural_risk_pct": (
            invalidation_selection.get("selected_risk_pct")
            if isinstance(invalidation_selection, Mapping)
            else None
        ),
        "selected_structural_risk_pct": (
            invalidation_selection.get("selected_risk_pct")
            if isinstance(invalidation_selection, Mapping)
            else None
        ),
        "thesis_structural_risk_pct": _float(base.get("thesis_structural_risk_pct")),
        "risk_max_pct": (
            _float(lane_annotation.get("risk_max_pct"))
            if lane in {"MEDIUM", "SWING"}
            else None
        ),
        "policy_source": "PHASE6_DUAL_INVALIDATION_V1",
        "research_lane_cap_used": lane in {"MEDIUM", "SWING"},
        "stop_widening": "FORBIDDEN",
    }
    if lane in {"MEDIUM", "SWING"}:
        if thesis_invalidation is None:
            return _wait(
                base,
                "WAIT_THESIS_INVALIDATION",
                "LANE_NATIVE_THESIS_INVALIDATION_EVIDENCE_MISSING",
            )
        if thesis_selection.get("status") == "WAIT_BETTER_ENTRY":
            return _wait(
                base,
                "WAIT_BETTER_ENTRY",
                "THESIS_STRUCTURAL_RISK_EXCEEDS_LANE_CAP",
            )
        if thesis_selection.get("status") != "PASS":
            return _wait(
                base,
                "WAIT_THESIS_INVALIDATION",
                str(thesis_selection.get("reason") or thesis_selection.get("status") or "THESIS_INVALIDATION_NOT_VALID"),
            )

    resistance_gate = _active_resistance_gate(row)
    base["active_resistance_gate"] = resistance_gate
    if resistance_gate.get("gate_pass") is not True:
        return _wait(
            base,
            "WAIT_ACTIVE_RESISTANCE",
            str(resistance_gate.get("state") or "ACTIVE_RESISTANCE_NOT_ACCEPTED"),
        )

    # S6 needs the momentum/flow evidence even when the legacy 15M/5M timing
    # gate is still waiting. Compute both first, but preserve the existing #865
    # decision precedence: execution-readiness WAIT still wins before momentum.
    execution_gate = _execution_readiness_gate(row)
    if lane == "SWING":
        execution_gate = dict(execution_gate)
        execution_gate["canonical_blocking"] = False
        execution_gate["canonical_role"] = "NON_BLOCKING_SUB_4H_OBSERVATION"
        execution_gate["delegated_entry_authority"] = "LANE_ENTRY_TIMING_4H_TRIGGER"
    base["execution_readiness_gate"] = execution_gate
    momentum_flow = _momentum_flow_gate(row)
    base["momentum_flow_gate"] = momentum_flow

    if lane != "SWING" and execution_gate.get("gate_pass") is not True:
        return _wait(
            base,
            "WAIT_EXECUTION_READINESS",
            str(execution_gate.get("state") or "EXECUTION_NOT_READY"),
        )
    if momentum_flow.get("gate_pass") is not True:
        return _wait(
            base,
            "WAIT_MOMENTUM_FLOW",
            str(momentum_flow.get("state") or "MOMENTUM_FLOW_NOT_READY"),
        )

    entry_reference = _float(row.get("candidate_entry_reference"))
    selected_price = _float(selected_invalidation["anchor"].get("price"))
    selected_risk = (
        (entry_reference - selected_price) / entry_reference * 100.0
        if entry_reference not in (None, 0)
        and selected_price is not None
        and 0 < selected_price < entry_reference
        else None
    )
    if selected_risk is None or selected_risk <= 0:
        return _wait(
            base,
            "WAIT_INVALIDATION_AUTHORITY",
            "LANE_STRUCTURAL_INVALIDATION_RISK_INVALID",
        )
    base["selected_structural_risk_pct"] = selected_risk

    room = _room_snapshot(market)
    room["authority"] = "RESEARCH_ANNOTATION"
    room["used_for_decision"] = False
    base["room_evidence"] = room
    base["research_annotations"]["room_proxy"] = dict(room)

    generation_risk = _float(row.get("generation_risk_pct"))
    structural_risk = _float(base.get("selected_structural_risk_pct"))
    thesis_risk = _float(base.get("thesis_structural_risk_pct"))
    lane_risk_cap = _float(lane_annotation.get("risk_max_pct"))
    base["risk_policy"] = {
        "generation_risk_pct": generation_risk,
        "execution_structural_risk_pct": structural_risk,
        "selected_structural_risk_pct": structural_risk,
        "thesis_structural_risk_pct": thesis_risk,
        "risk_max_pct": lane_risk_cap if lane in {"MEDIUM", "SWING"} else None,
        "policy_source": "PHASE6_DUAL_INVALIDATION_V1",
        "research_lane_cap_used": lane in {"MEDIUM", "SWING"},
        "stop_widening": "FORBIDDEN",
    }
    if generation_risk is None or generation_risk <= 0:
        return _wait(base, "WAIT_RISK_POLICY", "GENERATION_RISK_INVALID")
    if structural_risk is None or structural_risk <= 0:
        return _wait(base, "WAIT_RISK_POLICY", "STRUCTURAL_RISK_INVALID")

    owner_state = str((owner or {}).get("state") or "")
    conflict = owner_state in CONFLICT_STATES
    base["owner_conflict"] = {
        "state": owner_state or None,
        "conflict": conflict,
        "generation_id": (owner or {}).get("generation_id") if isinstance(owner, Mapping) else None,
    }
    if conflict:
        return _wait(base, "WAIT_OWNER_CONFLICT", "ACTIVE_CANONICAL_SYMBOL_OWNER_EXISTS")

    liq = base["liquidity"]
    if not liq.get("observed_at"):
        return _wait(base, "WAIT_LIQUIDITY", "LIQUIDITY_SNAPSHOT_MISSING")
    if str(liq.get("exchange_status") or "") != "TRADING" or liq.get("is_spot_trading_allowed") is not True:
        return _wait(base, "REJECT_RESEARCH_CANDIDATE", "SPOT_SYMBOL_NOT_TRADING")
    bid = _float(liq.get("bid_price"))
    ask = _float(liq.get("ask_price"))
    if bid is None or ask is None or bid <= 0 or ask < bid:
        return _wait(base, "WAIT_LIQUIDITY", "BEST_BID_ASK_INVALID")

    base.update({
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "qualification_pass": True,
        "requires_phase7_target_exit": True,
        "reason_codes": [
            "PHASE5_ENTRYABLE",
            "POST_PHASE6_ACTIVATION_CANDIDATE",
            "MARKET_CONTEXT_CAUSAL_COMPLETE",
            "CANONICAL_LANE_FROM_EXACT_GENERATION_EVIDENCE",
            "DUAL_INVALIDATION_MODEL_ACTIVE",
            "EXECUTION_INVALIDATION_SELECTED",
            "LANE_NATIVE_THESIS_INVALIDATION_SELECTED" if lane in {"MEDIUM", "SWING"} else "FAST_THESIS_INVALIDATION_NON_BLOCKING",
            "SUPPORT_SAFE_STRUCTURAL_INVALIDATION_VALIDATED",
            "ACTIVE_RESISTANCE_ENTRY_GATE_CLEAR_OR_ACCEPTED",
            (
                "SWING_4H_ENTRY_TRIGGER_DELEGATED_TO_CANONICAL_LANE_TIMING"
                if lane == "SWING"
                else "ADAPTIVE_15M_5M_EXECUTION_READINESS_CONFIRMED"
            ),
            "FRESH_ENTRY_MOMENTUM_FLOW_CONFIRMED_OR_CAUTION",
            "STRATEGY_PROFILE_RESEARCH_EXCLUDED_FROM_DECISION_DEPENDENCY",
            "RESEARCH_ROOM_PROXY_EXCLUDED_FROM_DECISION_DEPENDENCY",
            "PHASE5_STRUCTURAL_RISK_VALID",
            "ANTI_CHASE_CLEAR_OR_NOT_APPLICABLE",
            "EXECUTION_ENTRY_DRIFT_WITHIN_REBASE_LIMIT",
            "NO_ACTIVE_CANONICAL_SYMBOL_CONFLICT",
            "SPOT_MARKET_EXECUTABILITY_VISIBLE",
        ],
    })
    return base


def build_qualification_registry(
    *,
    entry_policy_state: Mapping[str, Any],
    market_context_state: Mapping[str, Any],
    qualification_evidence_state: Mapping[str, Any] | None = None,
    liquidity_by_symbol: Mapping[str, Mapping[str, Any]] | None = None,
    owner_state: Mapping[str, Mapping[str, Any]] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    activation_watermark: Any = None,
    upstream_max_age_minutes: float = 15.0,
    evidence_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(entry_policy_state.get("model") or "") != UPSTREAM_MODEL:
        raise ValueError("PHASE6_ENTRY_POLICY_MODEL_MISMATCH")

    source_time = _parse_dt(entry_policy_state.get("evaluated_at"))
    if source_time is None:
        raise ValueError("PHASE6_UPSTREAM_TIME_INVALID")
    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    age = (now - source_time).total_seconds()
    if age < -1.0:
        raise ValueError("PHASE6_UPSTREAM_FROM_FUTURE")
    if age > float(upstream_max_age_minutes) * 60.0:
        raise ValueError("PHASE6_UPSTREAM_STALE")

    inherited = _parse_dt((prior_state or {}).get("activation_watermark"))
    activation = _parse_dt(activation_watermark) or inherited or now

    market = _market_index(market_context_state)
    evidence = _evidence_index(qualification_evidence_state)
    liquidity_by_symbol = liquidity_by_symbol or {}
    owner_state = owner_state or {}

    upstream_rows = [
        row for row in entry_policy_state.get("contexts") or []
        if isinstance(row, Mapping)
    ]
    ids = [str(row.get("opportunity_id") or "") for row in upstream_rows]
    if any(not oid for oid in ids):
        raise ValueError("PHASE6_OPPORTUNITY_ID_MISSING")
    if len(ids) != len(set(ids)):
        raise ValueError("PHASE6_OPPORTUNITY_ID_DUPLICATE")

    contexts: list[dict[str, Any]] = []
    for row in upstream_rows:
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        symbol = str(row.get("symbol") or "")
        contexts.append(_classify(
            row,
            now=now,
            activation=activation,
            market=market.get(oid),
            evidence=evidence.get((oid, gid)),
            liquidity=liquidity_by_symbol.get(symbol),
            owner=owner_state.get(symbol),
            evidence_max_age_minutes=evidence_max_age_minutes,
        ))

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), str(row.get("opportunity_id") or "")))
    statuses = Counter(str(row.get("qualification_status") or "UNKNOWN") for row in contexts)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "upstream": {
            "model": UPSTREAM_MODEL,
            "schema_version": entry_policy_state.get("schema_version"),
            "evaluated_at": _iso(source_time),
            "source_snapshot_age_seconds": age,
            "opportunity_count": len(upstream_rows),
            "market_model": market_context_state.get("model"),
            "evidence_model": (
                qualification_evidence_state.get("model")
                if isinstance(qualification_evidence_state, Mapping)
                else None
            ),
        },
        "counts": {
            "opportunities": len(contexts),
            "qualified_research_candidates": sum(
                row.get("qualification_status") == "QUALIFIED_RESEARCH_CANDIDATE"
                for row in contexts
            ),
            "qualification_statuses": dict(sorted(statuses.items())),
        },
        "qualification_semantics": {
            "outcomes": ["QUALIFIED_RESEARCH_CANDIDATE", "WAIT_*", "REJECT_RESEARCH_CANDIDATE"],
            "minimum_room_pct": None,
            "lane_policy": "REQUIRED_EXACT_GENERATION_CANONICAL_FAST_MEDIUM_SWING_V1",
            "strategy_profile_join": "LANE_REQUIRED_EXACT_IDENTITY_STRATEGY_PROFILE_RESEARCH_ONLY",
            "research_sector_decision_dependency": "STRATEGY_PROFILE_FORBIDDEN_UNTIL_EXPLICIT_CANONICAL_PROMOTION",
            "room_policy": "RESEARCH_ANNOTATION_ONLY_UNTIL_EXPLICIT_PROMOTION",
            "minimum_tp1_policy": "DEFER_PHASE7_AT_LEAST_4PCT_AND_2R",
            "risk_policy": "PHASE6_DUAL_INVALIDATION_V1_WAIT_BETTER_ENTRY_NO_STOP_WIDENING",
            "invalidation_policy": LANE_INVALIDATION_POLICY_ID,
            "thesis_invalidation_policy": LANE_THESIS_INVALIDATION_POLICY_ID,
            "active_resistance_policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "execution_readiness_policy": "LANE_SPECIALIZED_SWING_4H_TRIGGER_MEDIUM_FAST_ADAPTIVE_15M_5M_V1",
            "momentum_flow_policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
            "symbol_only_strategy_join": "FORBIDDEN",
            "liquidity": "CURRENT_PUBLIC_EXECUTABILITY_TELEMETRY_ONLY",
            "exchange_order_filters": "DEFER_TO_BE",
            "targets_exit": "DEFER_PHASE7",
            "canonical_ready": "DEFER_PHASE8",
            "pre_activation_candidate": "OBSERVE_ONLY",
        },
        "opportunity_identity_preserved": True,
        "generation_identity_preserved": True,
        "opportunity_mutation": OPPORTUNITY_MUTATION,
        "market_context_mutation": MARKET_CONTEXT_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "entry_mutation": ENTRY_MUTATION,
        "invalidation_mutation": INVALIDATION_MUTATION,
        "target_mutation": TARGET_MUTATION,
        "ready_mutation": READY_MUTATION,
        "paper_mutation": PAPER_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "be_mutation": BE_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "contexts": contexts,
    }


def _signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    execution = (
        row.get("execution_invalidation")
        if isinstance(row.get("execution_invalidation"), Mapping)
        else {}
    )
    execution_anchor = (
        execution.get("anchor")
        if isinstance(execution.get("anchor"), Mapping)
        else {}
    )
    thesis = (
        row.get("thesis_invalidation")
        if isinstance(row.get("thesis_invalidation"), Mapping)
        else {}
    )
    thesis_anchor = (
        thesis.get("anchor")
        if isinstance(thesis.get("anchor"), Mapping)
        else {}
    )
    return (
        row.get("qualification_status"),
        row.get("generation_id"),
        execution.get("timeframe"),
        execution_anchor.get("price"),
        thesis.get("timeframe"),
        thesis_anchor.get("price"),
        tuple(row.get("reason_codes") or []),
    )


# C1: retain only causal, already-evaluated execution inputs in Phase-6 events.
# No later candles, derived BUY suggestion, symbol-only joins or new authority.
_EXECUTION_EVENT_FIELDS = (
    "policy",
    "gate_pass",
    "state",
    "mode",
    "causal_boundary_verified",
    "setup_authority_timeframe",
    "entry_structure_timeframe",
    "execution_timeframe",
    "latest_15m_high_label",
    "latest_15m_low_label",
    "last_15m_event_direction",
    "close_15m_above_ema13",
    "ema13_hold_bars_15m",
    "latest_5m_high_label",
    "latest_5m_low_label",
    "last_5m_event_direction",
    "close_5m_above_ema13",
    "micro_high_reclaim_5m",
    "resistance_breakout_accepted",
)


def _execution_event_evidence(row: Mapping[str, Any]) -> dict[str, Any] | None:
    gate = row.get("execution_readiness_gate")
    if not isinstance(gate, Mapping):
        return None
    return {key: gate[key] for key in _EXECUTION_EVENT_FIELDS if key in gate}


def classify_qualification_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        str(row.get("opportunity_id")): row
        for row in ((prior_state or {}).get("contexts") or [])
        if isinstance(row, Mapping) and row.get("opportunity_id")
    }
    events: list[dict[str, Any]] = []
    for row in current_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        old = prior.get(oid)
        if old is None:
            event = "FINAL_QUALIFICATION_INITIALIZED"
        elif _signature(old) != _signature(row):
            event = (
                "QUALIFIED_RESEARCH_CANDIDATE_OPENED"
                if row.get("qualification_status") == "QUALIFIED_RESEARCH_CANDIDATE"
                else "FINAL_QUALIFICATION_STATE_CHANGED"
            )
        else:
            continue
        events.append({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "event": event,
            "evaluated_at": current_state.get("evaluated_at"),
            "activation_watermark": current_state.get("activation_watermark"),
            "opportunity_id": oid,
            "qualification_id": row.get("qualification_id"),
            "generation_id": row.get("generation_id"),
            "symbol": row.get("symbol"),
            "qualification_status": row.get("qualification_status"),
            # Exact as-of causal provenance for natural MEDIUM/SWING WAIT replay.
            # Values are copied from the frozen Phase-6 decision, never re-fetched.
            "market_context_id": row.get("market_context_id"),
            "entry_policy_id": row.get("entry_policy_id"),
            "lane": row.get("lane"),
            "reason_codes": list(row.get("reason_codes") or []),
            "execution_readiness_gate": _execution_event_evidence(row),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        })
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_qualification_registry",
    "classify_qualification_changes",
]
