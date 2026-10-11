from __future__ import annotations

"""Lane-aware entry timing for Spot V4 MEDIUM/SWING.

This module does not own Lane selection and does not create READY. It consumes:
- exact-generation Final Qualification state;
- exact-generation Phase-6 evidence;
- persistent S5 parent thesis state.

MEDIUM timing:
    4H setup/thesis compatible -> 1H compatible -> 15M acceptance
    -> optional 5M precision -> entry window.

SWING timing:
    D1/4H parent compatible -> 1H confirmation/reacceleration
    -> 15M acceptance -> optional 5M precision -> entry window.

5M precision is optional, but explicit 5M LH+LL remains a child-execution
blocker. It never invalidates the parent thesis by itself.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
from typing import Any, Mapping


MODEL = "SPOT_V4_LANE_ENTRY_TIMING_V1"
SCHEMA_VERSION = "1.1.0"
QUALIFICATION_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
EVIDENCE_MODEL = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"
PARENT_MODEL = "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1"

LANES = frozenset({"MEDIUM", "SWING"})
ENTRY_READY = "ENTRY_TIMING_READY"
DECISION_AUTHORITY = "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING"
EXECUTION_EFFECT = "NONE"
CANONICAL_DEPENDENCY = "MEDIUM_SWING_LANE_ENTRY_TIMING"
CANONICAL_CONSUMER_GATE = "PHASE7_PHASE8_CANONICAL_ADMISSION"
REQUIRED_PARENT_AUTHORITY = "CANONICAL_MEDIUM_SWING_PARENT_THESIS"
REQUIRED_PARENT_DEPENDENCY = "MEDIUM_SWING_PARENT_THESIS"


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


def _timing_id(opportunity_id: str, generation_id: str, lane: str) -> str:
    raw = f"{MODEL}|{opportunity_id}|{generation_id}|{lane}".encode()
    return "LT-" + hashlib.sha256(raw).hexdigest()[:20]


def _index_exact(state: Mapping[str, Any] | None) -> dict[tuple[str, str], dict[str, Any]]:
    result: dict[tuple[str, str], dict[str, Any]] = {}
    for row in ((state or {}).get("contexts") or []):
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        if not oid or not gid:
            continue
        key = (oid, gid)
        if key in result:
            raise ValueError("LANE_TIMING_EXACT_IDENTITY_DUPLICATE")
        result[key] = dict(row)
    return result


def _index_parent(state: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in ((state or {}).get("contexts") or []):
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            continue
        if oid in result:
            raise ValueError("LANE_TIMING_PARENT_OPPORTUNITY_DUPLICATE")
        result[oid] = dict(row)
    return result


def _structure(snapshot: Mapping[str, Any] | None, side: str) -> dict[str, Any]:
    snap = snapshot if isinstance(snapshot, Mapping) else {}
    structure = snap.get("structure") if isinstance(snap.get("structure"), Mapping) else {}
    event = structure.get("last_event") if isinstance(structure.get("last_event"), Mapping) else {}
    high = str(structure.get("latest_high_label") or "").upper() or None
    low = str(structure.get("latest_low_label") or "").upper() or None
    bias = str(structure.get("bias") or "").upper() or None
    direction = str(event.get("direction") or "").upper() or None

    if side == "LONG":
        supportive_pair = high == "HH" and low == "HL"
        supportive_break = bias == "BULLISH" and direction == "BULLISH"
        opposing_pair = high == "LH" and low == "LL"
        opposing_break = bias == "BEARISH" and direction == "BEARISH"
    else:
        supportive_pair = high == "LH" and low == "LL"
        supportive_break = bias == "BEARISH" and direction == "BEARISH"
        opposing_pair = high == "HH" and low == "HL"
        opposing_break = bias == "BULLISH" and direction == "BULLISH"

    supportive = bool((supportive_pair or supportive_break) and not (opposing_pair or opposing_break))
    opposing = bool((opposing_pair or opposing_break) and not (supportive_pair or supportive_break))
    state = "SUPPORTIVE" if supportive else "OPPOSING" if opposing else "MIXED"
    return {
        "state": state,
        "supportive": supportive,
        "high_label": high,
        "low_label": low,
        "bias": bias,
        "last_event_direction": direction,
    }


def _precision_state(execution: Mapping[str, Any], side: str) -> dict[str, Any]:
    high5 = str(execution.get("latest_5m_high_label") or "").upper() or None
    low5 = str(execution.get("latest_5m_low_label") or "").upper() or None
    event5 = str(execution.get("last_5m_event_direction") or "").upper() or None
    # An absent EMA observation is UNKNOWN, not confirmed below EMA.
    # SHORT must not treat None as False (or a missing hold counter as zero).
    ema5 = execution.get("close_5m_above_ema13")
    above5 = ema5 is True
    below5 = ema5 is False

    if side == "LONG":
        bearish = high5 == "LH" and low5 == "LL"
        bullish = (high5 == "HH" and low5 == "HL") or (
            event5 == "BULLISH" and low5 == "HL" and above5
        )
    else:
        bearish = high5 == "HH" and low5 == "HL"
        bullish = (high5 == "LH" and low5 == "LL") or (
            event5 == "BEARISH" and high5 == "LH" and below5
        )

    if bearish:
        state = "EXPLICIT_MICRO_OPPOSITION"
    elif bullish:
        state = "PRECISION_CONFIRMED"
    else:
        state = "PRECISION_OPTIONAL_NOT_CONFIRMED"
    return {
        "state": state,
        "precision_confirmed": bullish,
        "explicit_micro_opposition": bearish,
        "high_5m": high5,
        "low_5m": low5,
        "event_5m": event5,
        "close_5m_above_ema13": ema5 if isinstance(ema5, bool) else None,
    }


def _acceptance_15m(execution: Mapping[str, Any], side: str) -> dict[str, Any]:
    high15 = str(execution.get("latest_15m_high_label") or "").upper() or None
    low15 = str(execution.get("latest_15m_low_label") or "").upper() or None
    event15 = str(execution.get("last_15m_event_direction") or "").upper() or None
    # An absent EMA observation is UNKNOWN, not confirmed below EMA.
    # SHORT must not treat None as False (or a missing hold counter as zero).
    ema15 = execution.get("close_15m_above_ema13")
    above15 = ema15 is True
    below15 = ema15 is False
    raw_hold15 = execution.get("ema13_hold_bars_15m")
    hold15 = int(raw_hold15 or 0)
    breakout = execution.get("resistance_breakout_accepted") is True

    if side == "LONG":
        hard_reset = low15 == "LL"
        structural_acceptance = low15 == "HL" and (
            event15 == "BULLISH" or above15 or breakout
        )
        reclaim_acceptance = event15 == "BULLISH" and above15
        hold_acceptance = above15 and hold15 >= 4 and low15 != "LL"
    else:
        hard_reset = high15 == "HH"
        structural_acceptance = high15 == "LH" and (
            event15 == "BEARISH" or below15
        )
        reclaim_acceptance = event15 == "BEARISH" and below15
        hold_acceptance = below15 and raw_hold15 is not None and hold15 == 0 and high15 != "HH"

    accepted = bool(
        not hard_reset
        and (structural_acceptance or reclaim_acceptance or hold_acceptance)
    )
    mode = (
        "15M_STRUCTURE_ACCEPTANCE"
        if structural_acceptance
        else "15M_RECLAIM_BOS_ACCEPTANCE"
        if reclaim_acceptance
        else "15M_EMA_ACCEPTANCE"
        if hold_acceptance
        else None
    )
    return {
        "accepted": accepted,
        "hard_reset": hard_reset,
        "mode": mode,
        "high_15m": high15,
        "low_15m": low15,
        "event_15m": event15,
        "close_15m_above_ema13": ema15 if isinstance(ema15, bool) else None,
        "ema13_hold_bars_15m": hold15,
        "resistance_breakout_accepted": breakout,
    }


def _base(q: Mapping[str, Any], *, evaluated_at: datetime) -> dict[str, Any]:
    oid = str(q.get("opportunity_id") or "")
    gid = str(q.get("generation_id") or "")
    lane = str(q.get("lane") or "").upper()
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "timing_id": _timing_id(oid, gid, lane) if oid and gid and lane else None,
        "opportunity_id": oid or None,
        "generation_id": gid or None,
        "market_context_id": q.get("market_context_id"),
        "symbol": q.get("symbol"),
        "side": str(q.get("side") or "LONG").upper(),
        "lane": lane or None,
        "evaluated_at": _iso(evaluated_at),
        "timing_status": "WAIT_INTEGRITY",
        "entry_window_open": False,
        "setup_authority": None,
        "thesis_authority": None,
        "confirmation_authority": None,
        "entry_structure_authority": None,
        "execution_precision_authority": None,
        "entry_timing_mode": None,
        "parent_thesis_id": None,
        "parent_thesis_state": None,
        "parent_reentry_eligible": None,
        "canonical_timing_eligible": False,
        "canonical_dependency_status": "WAIT_INTEGRITY",
        "canonical_identity": None,
        "reason_codes": [],
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": False,
        "canonical_dependency": CANONICAL_DEPENDENCY,
        "canonical_consumer_gate": CANONICAL_CONSUMER_GATE,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _finalize_canonical_dependency(base: dict[str, Any]) -> dict[str, Any]:
    identity = {
        "opportunity_id": base.get("opportunity_id"),
        "generation_id": base.get("generation_id"),
        "market_context_id": base.get("market_context_id"),
        "lane": base.get("lane"),
        "timing_id": base.get("timing_id"),
        "parent_thesis_id": base.get("parent_thesis_id"),
    }
    exact_identity = all(identity.values())
    eligible = bool(
        base.get("entry_window_open") is True
        and base.get("timing_status") == ENTRY_READY
        and exact_identity
    )
    base["canonical_identity"] = identity
    base["canonical_timing_eligible"] = eligible
    base["canonical_dependency_status"] = (
        "LANE_ENTRY_TIMING_OPEN_EXACT_CHILD"
        if eligible
        else str(base.get("timing_status") or "WAIT_INTEGRITY")
    )
    return base


def _wait(base: dict[str, Any], status: str, *reasons: str) -> dict[str, Any]:
    base["timing_status"] = status
    base["entry_window_open"] = False
    base["reason_codes"] = [reason for reason in reasons if reason]
    return _finalize_canonical_dependency(base)


def _classify(
    q: Mapping[str, Any],
    *,
    evidence: Mapping[str, Any] | None,
    parent: Mapping[str, Any] | None,
    evaluated_at: datetime,
) -> dict[str, Any]:
    base = _base(q, evaluated_at=evaluated_at)
    lane = str(base.get("lane") or "")
    side = str(base.get("side") or "LONG")
    if side == "BUY":
        side = "LONG"
    elif side == "SELL":
        side = "SHORT"
    base["side"] = side

    if lane not in LANES:
        return _wait(base, "OUT_OF_SCOPE_FAST_OR_UNKNOWN", "S6_MEDIUM_SWING_ONLY")
    if side not in {"LONG", "SHORT"}:
        return _wait(base, "WAIT_SIDE", "SIDE_UNSUPPORTED")

    gid = str(base.get("generation_id") or "")
    oid = str(base.get("opportunity_id") or "")
    market_context_id = str(base.get("market_context_id") or "")
    symbol = str(base.get("symbol") or "")
    if not gid or not oid or not market_context_id or not symbol:
        return _wait(base, "WAIT_IDENTITY", "EXACT_GENERATION_IDENTITY_MISSING")

    ev = evidence if isinstance(evidence, Mapping) else {}
    ev_side = str(ev.get("side") or "").upper()
    if ev_side == "BUY":
        ev_side = "LONG"
    elif ev_side == "SELL":
        ev_side = "SHORT"
    if (
        str(ev.get("opportunity_id") or "") != oid
        or str(ev.get("generation_id") or "") != gid
        or str(ev.get("market_context_id") or "") != market_context_id
        or str(ev.get("symbol") or "") != symbol
        or str(ev.get("lane") or "").upper() != lane
        or ev_side != side
    ):
        return _wait(base, "WAIT_IDENTITY", "QUALIFICATION_EVIDENCE_IDENTITY_MISMATCH")

    lane_gate = (
        ev.get("lane_structure_compatibility")
        if isinstance(ev.get("lane_structure_compatibility"), Mapping)
        else {}
    )
    if lane_gate.get("compatible") is not True or lane_gate.get("status") != "PASS":
        return _wait(base, "WAIT_HTF_COMPATIBILITY", "LANE_NATIVE_HTF_THESIS_NOT_COMPATIBLE")

    p = parent if isinstance(parent, Mapping) else {}
    base["parent_thesis_id"] = p.get("thesis_id")
    base["parent_thesis_state"] = p.get("thesis_state")
    base["parent_reentry_eligible"] = p.get("reentry_eligible")
    if not p or str(p.get("lane") or "").upper() != lane:
        return _wait(base, "WAIT_PARENT_THESIS", "EXACT_PARENT_THESIS_MISSING")
    if str(p.get("opportunity_id") or "") != oid:
        return _wait(base, "WAIT_PARENT_THESIS", "PARENT_OPPORTUNITY_ID_MISMATCH")
    if str(p.get("generation_id") or "") != gid:
        return _wait(base, "WAIT_PARENT_THESIS", "PARENT_GENERATION_ID_MISMATCH")
    if str(p.get("market_context_id") or "") != market_context_id:
        return _wait(base, "WAIT_PARENT_THESIS", "PARENT_MARKET_CONTEXT_ID_MISMATCH")
    if str(p.get("thesis_state") or "") in {"INVALID", "DEGRADED"}:
        return _wait(base, "WAIT_PARENT_THESIS", "PARENT_THESIS_NOT_HEALTHY")
    if str(p.get("thesis_state") or "") != "ACTIVE":
        return _wait(base, "WAIT_PARENT_THESIS", "PARENT_THESIS_NOT_ACTIVE")
    if p.get("stale_generation_reuse_blocked") is True:
        return _wait(base, "WAIT_PARENT_THESIS", "STALE_GENERATION_REUSE_BLOCKED")
    failed_gid = str(p.get("execution_failed_generation_id") or "")
    if failed_gid and gid == failed_gid:
        return _wait(base, "WAIT_PARENT_THESIS", "FRESH_GENERATION_REQUIRED")
    if p.get("fresh_generation_required") is True:
        return _wait(base, "WAIT_PARENT_THESIS", "FRESH_GENERATION_REQUIRED")
    if p.get("canonical_parent_eligible") is not True:
        return _wait(base, "WAIT_PARENT_THESIS", "PARENT_CANONICAL_ELIGIBILITY_REQUIRED")
    parent_identity = p.get("canonical_identity") if isinstance(p.get("canonical_identity"), Mapping) else {}
    if (
        str(parent_identity.get("opportunity_id") or "") != oid
        or str(parent_identity.get("generation_id") or "") != gid
        or str(parent_identity.get("market_context_id") or "") != market_context_id
        or str(parent_identity.get("lane") or "").upper() != lane
        or str(parent_identity.get("thesis_id") or "") != str(p.get("thesis_id") or "")
    ):
        return _wait(base, "WAIT_PARENT_THESIS", "PARENT_CANONICAL_IDENTITY_MISMATCH")

    execution_invalid = (
        q.get("execution_invalidation")
        if isinstance(q.get("execution_invalidation"), Mapping)
        else None
    )
    selection = (
        q.get("execution_invalidation_selection")
        if isinstance(q.get("execution_invalidation_selection"), Mapping)
        else {}
    )
    if execution_invalid is None:
        return _wait(base, "WAIT_SUPPORT_SAFE", "EXECUTION_INVALIDATION_MISSING")
    support_state = str(selection.get("support_safe_status") or "")
    if support_state.startswith("UNSAFE_"):
        return _wait(base, "WAIT_SUPPORT_SAFE", "EXECUTION_INVALIDATION_NOT_SUPPORT_SAFE")

    resistance = (
        q.get("active_resistance_gate")
        if isinstance(q.get("active_resistance_gate"), Mapping)
        else {}
    )
    if resistance.get("gate_pass") is not True:
        return _wait(base, "WAIT_RESISTANCE", str(resistance.get("state") or "RESISTANCE_GATE_NOT_PASS"))

    momentum = (
        q.get("momentum_flow_gate")
        if isinstance(q.get("momentum_flow_gate"), Mapping)
        else {}
    )
    if momentum.get("gate_pass") is not True:
        return _wait(base, "WAIT_MOMENTUM_FLOW", str(momentum.get("state") or "MOMENTUM_FLOW_NOT_PASS"))

    execution = (
        q.get("execution_readiness_gate")
        if isinstance(q.get("execution_readiness_gate"), Mapping)
        else {}
    )
    if execution.get("causal_boundary_verified") is not True:
        return _wait(base, "WAIT_EXECUTION_EVIDENCE", "NONCAUSAL_15M_5M_EXECUTION_EVIDENCE")

    native = ev.get("native_htf_structure") if isinstance(ev.get("native_htf_structure"), Mapping) else {}
    timeframes = native.get("timeframes") if isinstance(native.get("timeframes"), Mapping) else {}

    base["setup_authority"] = {
        "timeframe": "4h" if lane == "MEDIUM" else "1d+4h",
        "source": "S2_NATIVE_HTF_STRUCTURE",
        "status": "INTACT",
    }
    base["thesis_authority"] = {
        "timeframe": "1h" if lane == "MEDIUM" else "4h",
        "source": "S5_PARENT_THESIS",
        "thesis_id": p.get("thesis_id"),
        "status": p.get("thesis_state"),
    }

    if lane == "SWING":
        one_h = _structure(
            timeframes.get("1h") if isinstance(timeframes.get("1h"), Mapping) else None,
            side,
        )
        base["confirmation_authority"] = {
            "timeframe": "1h",
            "source": "S2_NATIVE_HTF_STRUCTURE",
            **one_h,
        }
        if one_h.get("supportive") is not True:
            return _wait(base, "WAIT_1H_CONFIRMATION", "SWING_1H_REACCELERATION_NOT_CONFIRMED")
    else:
        base["confirmation_authority"] = {
            "timeframe": "1h",
            "source": "S3_MEDIUM_NATIVE_HTF_COMPATIBILITY",
            "status": "CONFIRMED",
        }

    acceptance = _acceptance_15m(execution, side)
    base["entry_structure_authority"] = {
        "timeframe": "15m",
        "source": "PHASE3_ADAPTIVE_EXECUTION_EVIDENCE",
        **acceptance,
    }
    if acceptance.get("hard_reset") is True:
        return _wait(base, "WAIT_15M_RESET", "15M_STRUCTURE_RESET_REQUIRED")
    if acceptance.get("accepted") is not True:
        return _wait(base, "WAIT_15M_ACCEPTANCE", "15M_RECLAIM_HL_BOS_ACCEPTANCE_NOT_CONFIRMED")

    precision = _precision_state(execution, side)
    base["execution_precision_authority"] = {
        "timeframe": "5m",
        "source": "PHASE3_ADAPTIVE_EXECUTION_EVIDENCE",
        "required": False,
        **precision,
    }
    if precision.get("explicit_micro_opposition") is True:
        return _wait(
            base,
            "WAIT_5M_MICRO_EXECUTION",
            "5M_EXPLICIT_BEARISH_STRUCTURE_BLOCKS_CHILD_NOT_PARENT",
        )

    base["entry_window_open"] = True
    base["timing_status"] = ENTRY_READY
    base["entry_timing_mode"] = (
        "15M_PRIMARY_WITH_5M_PRECISION"
        if precision.get("precision_confirmed") is True
        else "15M_PRIMARY_5M_OPTIONAL"
    )
    base["reason_codes"] = [
        f"{lane}_LANE_NATIVE_TIMING_CONFIRMED",
        "15M_PRIMARY_ENTRY_STRUCTURE_ACCEPTED",
        "5M_PRECISION_CONFIRMED"
        if precision.get("precision_confirmed") is True
        else "5M_PRECISION_OPTIONAL_NOT_REQUIRED",
        "PARENT_THESIS_HEALTHY",
        "SUPPORT_SAFE_EXECUTION_INVALIDATION_PRESERVED",
        "ACTIVE_RESISTANCE_GATE_PRESERVED",
        "MOMENTUM_FLOW_GATE_PRESERVED",
    ]
    return _finalize_canonical_dependency(base)


def build_lane_entry_timing_registry(
    *,
    qualification_state: Mapping[str, Any],
    qualification_evidence_state: Mapping[str, Any],
    parent_thesis_state: Mapping[str, Any],
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(qualification_state.get("model") or "") != QUALIFICATION_MODEL:
        raise ValueError("LANE_TIMING_QUALIFICATION_MODEL_MISMATCH")
    if str(qualification_evidence_state.get("model") or "") != EVIDENCE_MODEL:
        raise ValueError("LANE_TIMING_EVIDENCE_MODEL_MISMATCH")
    if str(parent_thesis_state.get("model") or "") != PARENT_MODEL:
        raise ValueError("LANE_TIMING_PARENT_MODEL_MISMATCH")
    if str(parent_thesis_state.get("decision_authority") or "") != REQUIRED_PARENT_AUTHORITY:
        raise ValueError("LANE_TIMING_PARENT_AUTHORITY_NOT_CANONICAL")
    if str(parent_thesis_state.get("canonical_dependency") or "") != REQUIRED_PARENT_DEPENDENCY:
        raise ValueError("LANE_TIMING_PARENT_DEPENDENCY_MISMATCH")
    if parent_thesis_state.get("shadow_only") is not False:
        raise ValueError("LANE_TIMING_PARENT_STILL_SHADOW")

    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    for label, state in (
        ("QUALIFICATION", qualification_state),
        ("EVIDENCE", qualification_evidence_state),
        ("PARENT", parent_thesis_state),
    ):
        stamp = _parse_dt(state.get("evaluated_at"))
        if stamp is None:
            raise ValueError(f"LANE_TIMING_{label}_TIME_MISSING")
        age = (now - stamp).total_seconds()
        if age < -1.0:
            raise ValueError(f"LANE_TIMING_{label}_FROM_FUTURE")
        if age > float(upstream_max_age_minutes) * 60.0:
            raise ValueError(f"LANE_TIMING_{label}_STALE")

    evidence = _index_exact(qualification_evidence_state)
    parents = _index_parent(parent_thesis_state)

    contexts: list[dict[str, Any]] = []
    for raw in qualification_state.get("contexts") or []:
        if not isinstance(raw, Mapping):
            continue
        lane = str(raw.get("lane") or "").upper()
        if lane not in LANES:
            continue
        oid = str(raw.get("opportunity_id") or "")
        gid = str(raw.get("generation_id") or "")
        contexts.append(
            _classify(
                raw,
                evidence=evidence.get((oid, gid)),
                parent=parents.get(oid),
                evaluated_at=now,
            )
        )

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), str(row.get("opportunity_id") or "")))
    statuses = Counter(str(row.get("timing_status") or "UNKNOWN") for row in contexts)
    dependency_statuses = Counter(
        str(row.get("canonical_dependency_status") or "UNKNOWN")
        for row in contexts
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "counts": {
            "contexts": len(contexts),
            "entry_timing_ready": sum(row.get("entry_window_open") is True for row in contexts),
            "canonical_timing_eligible": sum(
                row.get("canonical_timing_eligible") is True for row in contexts
            ),
            "statuses": dict(sorted(statuses.items())),
            "canonical_dependency_statuses": dict(sorted(dependency_statuses.items())),
        },
        "authority_contract": {
            "MEDIUM": {
                "setup": "4H",
                "thesis": "1H",
                "entry_structure": "15M",
                "execution_precision": "5M_OPTIONAL_EXPLICIT_OPPOSITION_BLOCKS_CHILD",
            },
            "SWING": {
                "setup": "D1_4H",
                "thesis": "4H",
                "confirmation": "1H",
                "entry_structure": "15M",
                "execution_precision": "5M_OPTIONAL_EXPLICIT_OPPOSITION_BLOCKS_CHILD",
            },
        },
        "parent_contract": "CANONICAL_ACTIVE_EXACT_PARENT_REQUIRED_FOR_CHILD_ENTRY",
        "legacy_timing_contract": "15M_PRIMARY_5M_REFINEMENT_PRESERVED_AND_LANE_SPECIALIZED",
        "canonical_dependency": CANONICAL_DEPENDENCY,
        "canonical_consumer_gate": CANONICAL_CONSUMER_GATE,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "contexts": contexts,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "ENTRY_READY",
    "DECISION_AUTHORITY",
    "CANONICAL_DEPENDENCY",
    "CANONICAL_CONSUMER_GATE",
    "build_lane_entry_timing_registry",
]
