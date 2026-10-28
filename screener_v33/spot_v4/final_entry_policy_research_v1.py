from __future__ import annotations

"""Research-only Phase 5 final entry-policy candidate layer.

Consumes SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1 and converts the
persistent opportunity/generation lifecycle into an explicit entry-policy
state. It never creates a canonical signal, order, paper trade, Telegram
message, target plan, or BE handoff.

Important activation rule: generations that were already active before the
Phase-5 activation watermark are observation-only. This prevents retroactive
entry candidates on deployment.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
SCHEMA_VERSION = "1.7.0"
UPSTREAM_MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "NONE"

OPPORTUNITY_MUTATION = False
MARKET_CONTEXT_MUTATION = False
STRATEGY_MUTATION = False
ENTRY_MUTATION = False
INVALIDATION_MUTATION = False
READY_MUTATION = False
PAPER_MUTATION = False
TELEGRAM_MUTATION = False
BE_MUTATION = False
LIVE_ORDER_CHANGE = False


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


def _risk_pct(reference: float | None, anchor: float | None) -> float | None:
    if reference in (None, 0) or anchor is None:
        return None
    return (reference - anchor) / reference * 100.0


def _policy_id(opportunity_id: str, generation_id: str | None, generation_seq: int) -> str:
    raw = f"{MODEL}|{opportunity_id}|{generation_id or 'WAIT'}|{generation_seq}".encode()
    return "EP-" + hashlib.sha256(raw).hexdigest()[:20]


def _anchor(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    price = _float(value.get("price"))
    if price is None:
        return None
    return {
        "price": price,
        "timeframe": value.get("timeframe"),
        "label": value.get("label"),
        "pivot_at": value.get("pivot_at"),
        "confirmed_at": value.get("confirmed_at"),
        "policy": value.get("policy"),
    }


def _base(row: Mapping[str, Any], *, evaluated_at: datetime) -> dict[str, Any]:
    generation = row.get("generation") if isinstance(row.get("generation"), Mapping) else {}
    generation_id = generation.get("generation_id")
    generation_seq = int(row.get("generation_seq") or 0)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "entry_policy_id": _policy_id(
            str(row.get("opportunity_id") or ""),
            str(generation_id) if generation_id else None,
            generation_seq,
        ),
        "opportunity_id": row.get("opportunity_id"),
        "invalidation_research_id": row.get("invalidation_research_id"),
        "market_context_id": row.get("market_context_id"),
        "symbol": row.get("symbol"),
        "side": row.get("side"),
        "source_class": row.get("source_class"),
        "sources": list(row.get("sources") or []),
        "evaluated_at": _iso(evaluated_at),
        "upstream_evaluated_at": row.get("evaluated_at"),
        "phase4_lifecycle_state": row.get("lifecycle_state"),
        "generation_seq": generation_seq,
        "generation_id": generation_id,
        "parent_generation_id": generation.get("parent_generation_id"),
        "generation_started_at": generation.get("started_at"),
        "generation_source": generation.get("generation_source"),
        "sonar_request_id": generation.get("request_id"),
        "sonar_decision_id": generation.get("sonar_decision_id"),
        "fast_strength_episode_id": generation.get("fast_strength_episode_id"),
        "sonar_action": generation.get("sonar_action"),
        "sonar_decision_at": generation.get("sonar_decision_at"),
        "sonar_evaluated_at": generation.get("sonar_evaluated_at"),
        "sonar_lineage_decision_authority": "NONE",
        "thesis_alive": bool(row.get("thesis_alive")),
        "generation_alive": bool(row.get("generation_alive")),
        "phase3_geometry_complete": bool(row.get("phase3_geometry_complete")),
        "phase3_micro_guard_state": row.get("phase3_micro_guard_state"),
        "phase3_research_disposition": row.get("phase3_research_disposition"),
        "anti_chase": dict(row.get("anti_chase") or {}),
        "entry_reference_observed": _float(row.get("entry_reference_observed")),
        "source_telemetry": dict(row.get("source_telemetry") or {}),
        "support_resistance_geometry": dict(
            generation.get("support_resistance_at_birth") or {}
        ),
        "entry_support_resistance_geometry": dict(
            row.get("current_support_resistance_geometry") or {}
        ),
        "entry_execution_readiness": dict(
            row.get("current_execution_readiness") or {}
        ),
        "entry_momentum_flow_guard": dict(
            row.get("current_momentum_flow_guard") or {}
        ),
        "adaptive_current_admission_bridge": None,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "retrospective_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "opportunity_mutation": False,
        "market_context_mutation": False,
        "strategy_mutation": False,
        "entry_mutation": False,
        "invalidation_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "targets_deferred_to_phase7": True,
        "final_qualification_deferred_to_phase6": True,
    }


def _wait_policy(base: dict[str, Any], status: str, reason: str) -> dict[str, Any]:
    base.update({
        "entry_policy_status": status,
        "entry_method_candidate": None,
        "candidate_entry_reference": None,
        "candidate_invalidation": None,
        "invalidation_candidates": [],
        "thesis_invalidation_reference": None,
        "generation_risk_pct": None,
        "thesis_risk_pct": None,
        "entry_drift_pct_from_origin": None,
        "requires_final_qualification": False,
        "reason_codes": [reason],
    })
    return base


def _adaptive_current_admission_bridge(row: Mapping[str, Any]) -> dict[str, Any]:
    """Allow current causal S4/S5/S6 evidence to supersede a generic retest wait.

    This bridge is intentionally narrow.  It never opens a Generation, changes
    the frozen entry/anchors, or bypasses M19.  It only prevents the M13
    research-only thesis-risk disposition from making the current admission
    gates unreachable after an already-active Generation has formed.
    """
    disposition = str(row.get("phase3_research_disposition") or "")
    micro = str(row.get("phase3_micro_guard_state") or "")
    execution = (
        row.get("current_execution_readiness")
        if isinstance(row.get("current_execution_readiness"), Mapping)
        else {}
    )
    geometry = (
        row.get("current_support_resistance_geometry")
        if isinstance(row.get("current_support_resistance_geometry"), Mapping)
        else {}
    )
    resistance = (
        geometry.get("resistance_entry_gate")
        if isinstance(geometry.get("resistance_entry_gate"), Mapping)
        else {}
    )
    momentum = (
        row.get("current_momentum_flow_guard")
        if isinstance(row.get("current_momentum_flow_guard"), Mapping)
        else {}
    )
    allowed_modes = {"NORMAL_RETEST", "SHALLOW_ACCEPTANCE", "REACCELERATION"}
    failures: list[str] = []
    if disposition != "WAIT_RETEST_CANDIDATE":
        failures.append("PHASE3_DISPOSITION_NOT_WAIT_RETEST")
    if micro != "CLEAR":
        failures.append("MICRO_GUARD_NOT_CLEAR")
    if execution.get("causal_boundary_verified") is not True:
        failures.append("EXECUTION_READINESS_NONCAUSAL")
    if execution.get("gate_pass") is not True:
        failures.append("EXECUTION_READINESS_NOT_READY")
    if str(execution.get("mode") or "") not in allowed_modes:
        failures.append("EXECUTION_MODE_NOT_ADAPTIVE_ENTRY_MODE")
    if geometry.get("causal_boundary_verified") is not True:
        failures.append("CURRENT_SNR_NONCAUSAL")
    if resistance.get("gate_pass") is not True:
        failures.append("ACTIVE_RESISTANCE_NOT_CLEARED")
    if momentum.get("closed_bar_only") is not True:
        failures.append("MOMENTUM_FLOW_NONCLOSED_BAR")
    if momentum.get("gate_pass") is not True:
        failures.append("MOMENTUM_FLOW_NOT_READY")
    return {
        "policy": "M18_ADAPTIVE_CURRENT_ADMISSION_BRIDGE_V1",
        "gate_pass": not failures,
        "state": (
            "CURRENT_CAUSAL_ENTRY_EVIDENCE_ACCEPTED"
            if not failures
            else "CURRENT_CAUSAL_ENTRY_EVIDENCE_NOT_SUFFICIENT"
        ),
        "phase3_research_disposition": disposition,
        "phase3_micro_guard_state": micro,
        "execution_state": execution.get("state"),
        "execution_mode": execution.get("mode"),
        "resistance_state": resistance.get("state"),
        "momentum_flow_state": momentum.get("state"),
        "failure_reasons": failures,
        "frozen_generation_mutation": False,
        "current_price_reanchor": False,
        "final_qualification_still_required": True,
    }


def _classify(
    row: Mapping[str, Any],
    *,
    evaluated_at: datetime,
    activation_watermark: datetime,
) -> dict[str, Any]:
    base = _base(row, evaluated_at=evaluated_at)
    lifecycle = str(row.get("lifecycle_state") or "")
    generation = row.get("generation") if isinstance(row.get("generation"), Mapping) else None

    mapping = {
        "WAIT_INTEGRITY": ("WAIT_INTEGRITY", "UPSTREAM_INTEGRITY_WAIT"),
        "WAIT_GEOMETRY": ("WAIT_GEOMETRY", "GEOMETRY_NOT_ENTRYABLE"),
        "WAIT_RETEST_CANDIDATE": ("WAIT_RETEST", "STRUCTURAL_RETEST_REQUIRED"),
        "WAIT_REQUALIFICATION": ("WAIT_REQUALIFICATION", "FRESH_5M_REQUALIFICATION_REQUIRED"),
        "WAIT_REBASE_CANDIDATE": ("WAIT_REBASE", "FRESH_15M_REBASE_REQUIRED"),
        "THESIS_INVALIDATED_RESEARCH": ("WAIT_THESIS_RESET", "THESIS_15M_INVALIDATED"),
    }
    if lifecycle in mapping:
        return _wait_policy(base, *mapping[lifecycle])

    if lifecycle != "GENERATION_ACTIVE_RESEARCH" or not generation:
        return _wait_policy(base, "WAIT_INTEGRITY", "ACTIVE_GENERATION_MISSING")

    started = _parse_dt(generation.get("started_at"))
    if started is None:
        return _wait_policy(base, "WAIT_INTEGRITY", "GENERATION_START_TIME_INVALID")
    if started < activation_watermark:
        result = _wait_policy(
            base,
            "OBSERVE_PRE_ACTIVATION_GENERATION",
            "PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY",
        )
        result["generation_started_at"] = _iso(started)
        return result

    if not bool(row.get("thesis_alive")):
        return _wait_policy(base, "WAIT_THESIS_RESET", "THESIS_NOT_ALIVE")
    if not bool(row.get("phase3_geometry_complete")):
        return _wait_policy(base, "WAIT_GEOMETRY", "PHASE3_GEOMETRY_INCOMPLETE")

    disposition = str(row.get("phase3_research_disposition") or "")
    micro = str(row.get("phase3_micro_guard_state") or "")
    anti = row.get("anti_chase") if isinstance(row.get("anti_chase"), Mapping) else {}
    anti_state = str(anti.get("state") or "NOT_EVALUATED")

    adaptive_bridge = _adaptive_current_admission_bridge(row)
    base["adaptive_current_admission_bridge"] = adaptive_bridge
    bridged_wait_retest = bool(
        disposition == "WAIT_RETEST_CANDIDATE"
        and adaptive_bridge.get("gate_pass") is True
    )

    if disposition == "WAIT_RETEST_CANDIDATE" and not bridged_wait_retest:
        return _wait_policy(base, "WAIT_RETEST", "PHASE3_RETEST_REQUIRED")
    if disposition == "DEEPER_STRUCTURAL_ANCHOR_CANDIDATE" or micro not in ("CLEAR",):
        return _wait_policy(
            base,
            "WAIT_RETEST",
            "MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP",
        )
    if disposition != "GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE" and not bridged_wait_retest:
        return _wait_policy(base, "WAIT_GEOMETRY", "PHASE3_ENTRY_GEOMETRY_NOT_ACCEPTED")
    if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE":
        return _wait_policy(base, "WAIT_REBASE", "ANTI_CHASE_REBASE_REQUIRED")

    origin = _float(generation.get("origin_reference"))
    observed = _float(row.get("entry_reference_observed"))
    gen_anchor = _anchor(generation.get("generation_anchor_5m"))
    thesis_anchor = _anchor(generation.get("thesis_anchor_15m"))
    if origin is None or gen_anchor is None or thesis_anchor is None:
        return _wait_policy(base, "WAIT_INTEGRITY", "FROZEN_GENERATION_GEOMETRY_MISSING")

    gen_risk = _risk_pct(origin, gen_anchor["price"])
    thesis_risk = _risk_pct(origin, thesis_anchor["price"])
    if gen_risk is None or thesis_risk is None or gen_risk <= 0 or thesis_risk <= 0:
        return _wait_policy(base, "WAIT_GEOMETRY", "FROZEN_ANCHOR_NOT_BELOW_ENTRY")

    drift = (
        (observed / origin - 1.0) * 100.0
        if observed is not None and origin not in (None, 0)
        else None
    )
    base.update({
        "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
        "entry_method_candidate": "CAUSAL_GENERATION_CONFIRMATION",
        "entry_reference_type": "FROZEN_GENERATION_ORIGIN",
        "candidate_entry_reference": origin,
        "candidate_invalidation": {
            "scope": "GENERATION",
            "timeframe": "5m",
            "anchor": gen_anchor,
            "canonical_sl": False,
            "stop_widening": "FORBIDDEN",
            "role": "EXECUTION_GENERATION_CANDIDATE_ONLY",
        },
        "invalidation_candidates": [
            {
                "scope": "GENERATION",
                "timeframe": "5m",
                "anchor": gen_anchor,
                "canonical_sl": False,
                "stop_widening": "FORBIDDEN",
                "provenance": "PHASE4_FROZEN_GENERATION_ANCHOR_5M",
                "causal_boundary_verified": True,
            },
            {
                "scope": "THESIS",
                "timeframe": "15m",
                "anchor": thesis_anchor,
                "canonical_sl": False,
                "stop_widening": "FORBIDDEN",
                "provenance": "PHASE4_FROZEN_THESIS_ANCHOR_15M",
                "causal_boundary_verified": True,
            },
        ],
        "thesis_invalidation_reference": {
            "scope": "THESIS",
            "timeframe": "15m",
            "anchor": thesis_anchor,
            "canonical_sl": False,
            "stop_widening": "FORBIDDEN",
            "provenance": "PHASE4_FROZEN_THESIS_ANCHOR_15M",
            "causal_boundary_verified": True,
        },
        "generation_risk_pct": gen_risk,
        "thesis_risk_pct": thesis_risk,
        "entry_drift_pct_from_origin": drift,
        "requires_final_qualification": True,
        "reason_codes": [
            "POST_ACTIVATION_GENERATION",
            "THESIS_ALIVE",
            "FROZEN_5M_INVALIDATION_ACCEPTED",
            "MICRO_GUARD_CLEAR",
            *(
                ["ADAPTIVE_CURRENT_ADMISSION_BRIDGE_PASS"]
                if bridged_wait_retest
                else []
            ),
            "ANTI_CHASE_NOT_BLOCKING",
        ],
    })
    return base


def build_entry_policy_registry(
    *,
    generation_state: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    activation_watermark: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(generation_state.get("model") or "") != UPSTREAM_MODEL:
        raise ValueError("PHASE5_GENERATION_MODEL_MISMATCH")

    source_time = _parse_dt(generation_state.get("evaluated_at"))
    if source_time is None:
        raise ValueError("PHASE5_UPSTREAM_TIME_INVALID")
    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    age = (now - source_time).total_seconds()
    if age < -1.0:
        raise ValueError("PHASE5_UPSTREAM_FROM_FUTURE")
    if age > float(upstream_max_age_minutes) * 60.0:
        raise ValueError("PHASE5_UPSTREAM_STALE")

    inherited_watermark = _parse_dt((prior_state or {}).get("activation_watermark"))
    watermark = _parse_dt(activation_watermark) or inherited_watermark or now

    upstream_rows = [
        row for row in generation_state.get("contexts") or []
        if isinstance(row, Mapping)
    ]
    ids = [str(row.get("opportunity_id") or "") for row in upstream_rows]
    if any(not oid for oid in ids):
        raise ValueError("PHASE5_OPPORTUNITY_ID_MISSING")
    if len(ids) != len(set(ids)):
        raise ValueError("PHASE5_OPPORTUNITY_ID_DUPLICATE")

    contexts = [
        _classify(row, evaluated_at=now, activation_watermark=watermark)
        for row in upstream_rows
    ]
    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), str(row.get("opportunity_id") or "")))
    statuses = Counter(str(row.get("entry_policy_status") or "UNKNOWN") for row in contexts)
    entryable = sum(row.get("entry_policy_status") == "ENTRYABLE_RESEARCH_CANDIDATE" for row in contexts)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(watermark),
        "upstream": {
            "model": UPSTREAM_MODEL,
            "schema_version": generation_state.get("schema_version"),
            "evaluated_at": _iso(source_time),
            "source_snapshot_age_seconds": age,
            "opportunity_count": len(upstream_rows),
        },
        "counts": {
            "opportunities": len(contexts),
            "entryable_research_candidates": entryable,
            "entry_policy_statuses": dict(sorted(statuses.items())),
        },
        "entry_policy_semantics": {
            "entry_reference": "FROZEN_GENERATION_ORIGIN",
            "entry_invalidation": "FROZEN_5M_GENERATION_ANCHOR",
            "thesis_invalidation": "FROZEN_15M_THESIS_ANCHOR",
            "micro_invalidation": "WAIT_RETEST_NOT_AUTO_WIDEN",
            "anti_chase": "INHERIT_PHASE4_REBASE_REQUIREMENT",
            "pre_activation_generation": "OBSERVE_ONLY",
            "room_gate": "DEFER_PHASE6_FINAL_QUALIFICATION",
            "targets_exit": "DEFER_PHASE7",
            "stop_widening": "FORBIDDEN",
        },
        "opportunity_identity_preserved": True,
        "generation_identity_preserved": True,
        "opportunity_mutation": OPPORTUNITY_MUTATION,
        "market_context_mutation": MARKET_CONTEXT_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "entry_mutation": ENTRY_MUTATION,
        "invalidation_mutation": INVALIDATION_MUTATION,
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
    invalidation = row.get("candidate_invalidation")
    anchor = invalidation.get("anchor") if isinstance(invalidation, Mapping) else None
    return (
        row.get("entry_policy_status"),
        row.get("generation_id"),
        row.get("candidate_entry_reference"),
        anchor.get("price") if isinstance(anchor, Mapping) else None,
        tuple(row.get("reason_codes") or []),
    )


def classify_entry_policy_changes(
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
            event = "ENTRY_POLICY_INITIALIZED"
        elif _signature(old) != _signature(row):
            event = (
                "ENTRYABLE_RESEARCH_CANDIDATE_OPENED"
                if row.get("entry_policy_status") == "ENTRYABLE_RESEARCH_CANDIDATE"
                else "ENTRY_POLICY_STATE_CHANGED"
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
            "entry_policy_id": row.get("entry_policy_id"),
            "generation_id": row.get("generation_id"),
            "symbol": row.get("symbol"),
            "entry_policy_status": row.get("entry_policy_status"),
            "candidate_entry_reference": row.get("candidate_entry_reference"),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        })
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "build_entry_policy_registry",
    "classify_entry_policy_changes",
]
