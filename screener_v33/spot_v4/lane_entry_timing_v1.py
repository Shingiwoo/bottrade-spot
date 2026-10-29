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
    1W bias/regime -> 1D closed-candle confirmation -> fresh 4H trigger
    -> entry window. 1W need not flip bullish first; an intact bullish 1W is
    additional trend reinforcement. Sub-4H evidence is non-canonical for SWING.

MEDIUM retains its existing 15M primary / optional 5M precision contract.
"""

from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
from typing import Any, Mapping

from screener_v33.spot_v4.lane_native_compatibility_v1 import (
    evaluate_confirmation_role,
    evaluate_trigger_role,
)


MODEL = "SPOT_V4_LANE_ENTRY_TIMING_V1"
SCHEMA_VERSION = "2.0.0"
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
    if lane != "SWING" and execution.get("causal_boundary_verified") is not True:
        return _wait(base, "WAIT_EXECUTION_EVIDENCE", "NONCAUSAL_15M_5M_EXECUTION_EVIDENCE")

    native = ev.get("native_htf_structure") if isinstance(ev.get("native_htf_structure"), Mapping) else {}
    timeframes = native.get("timeframes") if isinstance(native.get("timeframes"), Mapping) else {}

    if lane == "SWING":
        bias = (
            ev.get("swing_bias_regime")
            if isinstance(ev.get("swing_bias_regime"), Mapping)
            else {}
        )
        base["setup_authority"] = {
            "timeframe": "1w",
            "source": "S3_EXACT_SWING_WEEKLY_BIAS",
            **dict(bias),
        }
        if bias.get("gate_pass") is not True:
            return _wait(
                base,
                "WAIT_1W_BIAS",
                str(bias.get("status") or "SWING_1W_BIAS_REGIME_NOT_ALLOWED"),
            )

        confirmation = evaluate_confirmation_role(
            timeframes.get("1d") if isinstance(timeframes.get("1d"), Mapping) else None,
            side=side,
        )
        base["thesis_authority"] = {
            **confirmation,
            "timeframe": "1d",
            "source": "S2_NATIVE_HTF_STRUCTURE_PLUS_S5_PARENT_THESIS",
            "thesis_id": p.get("thesis_id"),
            "parent_status": p.get("thesis_state"),
        }
        base["confirmation_authority"] = {
            **confirmation,
            "timeframe": "1d",
            "source": "S2_NATIVE_HTF_STRUCTURE",
        }
        if confirmation.get("confirmed") is not True:
            return _wait(
                base,
                "WAIT_1D_CONFIRMATION",
                "SWING_1D_CLOSED_CANDLE_CONFIRMATION_REQUIRED",
            )

        trigger = evaluate_trigger_role(
            timeframes.get("4h") if isinstance(timeframes.get("4h"), Mapping) else None,
            side=side,
            after=confirmation.get("confirmed_at"),
        )
        base["entry_structure_authority"] = {
            **trigger,
            "timeframe": "4h",
            "source": "S2_NATIVE_HTF_STRUCTURE",
        }
        if trigger.get("triggered") is not True:
            return _wait(
                base,
                "WAIT_4H_TRIGGER",
                str(trigger.get("status") or "SWING_4H_TRIGGER_REQUIRED"),
            )

        base["execution_precision_authority"] = {
            "timeframe": None,
            "source": "SWING_4H_TRIGGER_IS_CANONICAL_ENTRY_AUTHORITY",
            "required": False,
            "sub_4h_canonical": False,
        }
        base["entry_window_open"] = True
        base["timing_status"] = ENTRY_READY
        base["entry_timing_mode"] = "1W_BIAS_1D_CONFIRMATION_4H_TRIGGER"
        base["reason_codes"] = [
            "SWING_1W_BIAS_REGIME_ALLOWED",
            (
                "SWING_1W_TREND_REINFORCEMENT"
                if bias.get("trend_reinforcement") is True
                else "SWING_1W_REVERSAL_OR_TRANSITION_REGIME_ALLOWED"
            ),
            "SWING_1D_CLOSED_CANDLE_CONFIRMATION_PASS",
            "SWING_4H_FRESH_TRIGGER_PASS",
            "PARENT_THESIS_HEALTHY",
            "SUPPORT_SAFE_EXECUTION_INVALIDATION_PRESERVED",
            "ACTIVE_RESISTANCE_GATE_PRESERVED",
            "MOMENTUM_FLOW_GATE_PRESERVED",
        ]
        return _finalize_canonical_dependency(base)

    base["setup_authority"] = {
        "timeframe": "4h",
        "source": "S2_NATIVE_HTF_STRUCTURE",
        "status": "INTACT",
    }
    base["thesis_authority"] = {
        "timeframe": "1h",
        "source": "S5_PARENT_THESIS",
        "thesis_id": p.get("thesis_id"),
        "status": p.get("thesis_state"),
    }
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
                "bias": "1W_REGIME_NOT_ALL_TF_DIRECTIONAL_GATE",
                "confirmation": "1D_CLOSED_CANDLE",
                "entry_structure": "4H_FRESH_TRIGGER_AFTER_1D",
                "execution_precision": "SUB_4H_NOT_CANONICAL",
                "trend_reinforcement": "1W_DIRECTIONAL_AND_INTACT_ADDS_STRENGTH",
            },
        },
        "parent_contract": "CANONICAL_ACTIVE_EXACT_PARENT_REQUIRED_FOR_CHILD_ENTRY",
        "legacy_timing_contract": "MEDIUM_15M_5M_PRESERVED_SWING_RECONCILED_TO_1W_1D_4H",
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


# C1 RESEARCH-ONLY prospective evidence. Canonical timing/READY is untouched.
# Phase6 WAIT leaves S5 parent WAIT_ENTRY; research must not bypass it.
def build_swing_holdout_preregistrations(
    *,
    qualification_state: Mapping[str, Any],
    qualification_evidence_state: Mapping[str, Any],
    parent_thesis_state: Mapping[str, Any],
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    """Pre-register exact-generation 1H-supportive/15M-denied SWING, no outcomes."""
    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    for label, state, model in (
        ("QUALIFICATION", qualification_state, QUALIFICATION_MODEL),
        ("EVIDENCE", qualification_evidence_state, EVIDENCE_MODEL),
        ("PARENT", parent_thesis_state, PARENT_MODEL),
    ):
        if state.get("model") != model:
            raise ValueError(f"SWING_HOLDOUT_{label}_MODEL_MISMATCH")
        stamp = _parse_dt(state.get("evaluated_at"))
        if stamp is None or not -1 <= (now - stamp).total_seconds() <= upstream_max_age_minutes * 60:
            raise ValueError(f"SWING_HOLDOUT_{label}_ASOF_STALE_OR_INVALID")
    if (
        parent_thesis_state.get("decision_authority") != REQUIRED_PARENT_AUTHORITY
        or parent_thesis_state.get("canonical_dependency") != REQUIRED_PARENT_DEPENDENCY
        or parent_thesis_state.get("shadow_only") is not False
    ):
        raise ValueError("SWING_HOLDOUT_PARENT_AUTHORITY_MISMATCH")
    evidence_index = _index_exact(qualification_evidence_state)
    parent_index = _index_parent(parent_thesis_state)
    registrations = []
    for q in qualification_state.get("contexts") or []:
        if not isinstance(q, Mapping) or str(q.get("lane") or "").upper() != "SWING":
            continue
        if q.get("qualification_status") != "WAIT_EXECUTION_READINESS":
            continue
        oid, gid, mc = (str(q.get(k) or "") for k in (
            "opportunity_id", "generation_id", "market_context_id",
        ))
        side = str(q.get("side") or "").upper()
        side = {"BUY": "LONG", "SELL": "SHORT"}.get(side, side)
        if not all((oid, gid, mc, q.get("symbol"))) or side not in {"LONG", "SHORT"}:
            continue
        ev, parent = evidence_index.get((oid, gid)), parent_index.get(oid)
        if not isinstance(ev, Mapping) or not isinstance(parent, Mapping):
            continue
        if any(str(ev.get(k) or "") != str(q.get(k) or "") for k in (
            "opportunity_id", "generation_id", "market_context_id",
            "symbol", "entry_policy_id",
        )):
            continue
        if str(ev.get("side") or "").upper() != str(q.get("side") or "").upper():
            continue
        if str(ev.get("lane") or "").upper() != "SWING" or ev.get("causal_identity_verified") is not True:
            continue
        if any(str(parent.get(k) or "") != str(q.get(k) or "") for k in (
            "opportunity_id", "generation_id", "market_context_id", "symbol",
        )):
            continue
        parent_side = str(parent.get("side") or "").upper()
        parent_side = {"BUY": "LONG", "SELL": "SHORT"}.get(parent_side, parent_side)
        if (
            parent_side != side
            or parent.get("lane") != "SWING"
            or parent.get("thesis_state") != "WAIT_ENTRY"
            or (parent.get("thesis_health") or {}).get("state") != "HEALTHY"
            or parent.get("thesis_invalidation_frozen") is not True
            or parent.get("fresh_generation_required") is True
            or parent.get("stale_generation_reuse_blocked") is True
            or parent.get("new_thesis_required") is True
            or not parent.get("thesis_id")
        ):
            continue
        comp = ev.get("lane_structure_compatibility") or {}
        native = ev.get("native_htf_structure") or {}
        frames = native.get("timeframes") or {}
        cutoffs = native.get("closed_bar_cutoffs") or {}
        if (
            comp.get("compatible") is not True
            or comp.get("status") != "PASS"
            or native.get("status") != "PASS"
            or native.get("complete") is not True
            or native.get("causal_boundary_verified") is not True
        ):
            continue
        asof = min(_parse_dt(qualification_state["evaluated_at"]),
                   _parse_dt(qualification_evidence_state["evaluated_at"]),
                   _parse_dt(parent_thesis_state["evaluated_at"]))
        evidence_asof = _parse_dt(ev.get("evidence_as_of"))
        native_asof = _parse_dt(native.get("market_data_as_of"))
        if evidence_asof is None or evidence_asof > asof or (
            native_asof is not None and native_asof > asof
        ):
            continue
        valid_htf = True
        for tf in ("1h", "4h", "1d"):
            frame = frames.get(tf) or {}
            cutoff = _parse_dt(cutoffs.get(tf) or frame.get("closed_bar_cutoff"))
            if (
                frame.get("status") != "PASS"
                or frame.get("available") is not True
                or frame.get("causal_boundary_verified") is not True
                or cutoff is None or cutoff > asof
            ):
                valid_htf = False
        if not valid_htf:
            continue
        confirmation = _structure(frames.get("1h"), side)
        if confirmation.get("supportive") is not True:
            continue
        if (q.get("active_resistance_gate") or {}).get("gate_pass") is not True:
            continue
        if (q.get("momentum_flow_gate") or {}).get("gate_pass") is not True:
            continue
        if not isinstance(q.get("execution_invalidation"), Mapping):
            continue
        if str((q.get("execution_invalidation_selection") or {}).get("support_safe_status") or "") not in {
            "SAFE_OUTSIDE_BUFFERED_ZONE", "RESELECTED_TO_BUFFERED_STRUCTURAL_BOUNDARY",
        }:
            continue
        if (q.get("anti_chase") or {}).get("state") != "CLEAR":
            continue
        gate = q.get("execution_readiness_gate") or {}
        if gate.get("causal_boundary_verified") is not True or gate.get("gate_pass") is not False:
            continue
        # Distinguish a genuine 15M denial from an unrelated 5M execution WAIT.
        if not str(gate.get("state") or "").startswith("WAIT_15M_"):
            continue
        cutoff15 = _parse_dt(gate.get("closed_bar_cutoff_15m"))
        if cutoff15 is not None and cutoff15 > asof:
            continue
        acceptance = _acceptance_15m(gate, side)
        if acceptance["accepted"] is True or acceptance["hard_reset"] is True:
            continue
        if (
            not acceptance["high_15m"] or not acceptance["low_15m"]
            or not isinstance(acceptance["close_15m_above_ema13"], bool)
        ):
            continue
        precision = _precision_state(gate, side)
        if precision["explicit_micro_opposition"] is True:
            continue
        try:
            entry = float(q.get("candidate_entry_reference"))
            stop = float((q["execution_invalidation"].get("anchor") or {}).get("price"))
        except (TypeError, ValueError, KeyError):
            continue
        if not all(map(math.isfinite, (entry, stop))) or entry <= 0 or stop <= 0:
            continue
        structural_risk_pct = abs(stop - entry) / entry * 100
        if not 0 < structural_risk_pct <= 10:
            continue
        if (side == "LONG" and stop >= entry) or (side == "SHORT" and stop <= entry):
            continue
        identity = {
            "opportunity_id": oid, "generation_id": gid,
            "market_context_id": mc, "symbol": q["symbol"],
            "side": side, "lane": "SWING", "parent_thesis_id": parent["thesis_id"],
        }
        frozen = {
            "identity": identity,
            "source_as_of": {
                "qualification": qualification_state["evaluated_at"],
                "evidence": qualification_evidence_state["evaluated_at"],
                "parent": parent_thesis_state["evaluated_at"],
                "evidence_as_of": ev.get("evidence_as_of"),
                "htf_closed_bar_cutoffs": {
                    tf: cutoffs.get(tf) or (frames.get(tf) or {}).get("closed_bar_cutoff")
                    for tf in ("1h", "4h", "1d")
                },
            },
            "parent": {
                "state": parent["thesis_state"], "health": "HEALTHY",
                "thesis_invalidation": parent.get("thesis_invalidation"),
            },
            "one_h_confirmation": confirmation,
            "fifteen_minute_acceptance": acceptance,
            "fifteen_minute_causal_cutoff": {
                "source_phase3_causal_boundary_verified": True,
                "closed_bar_cutoff": _iso(cutoff15),
                "exact_cutoff_proven": cutoff15 is not None,
                "policy_promotion_requires_cutoff_provenance": True,
            },
            "five_minute_precision": precision,
            "phase6_execution_gate": {
                "state": gate.get("state"), "gate_pass": False,
                "causal_boundary_verified": True,
            },
            "phase6_other_gates": {
                "active_resistance": True, "momentum_flow": True,
                "anti_chase": (q.get("anti_chase") or {}).get("state"),
                "support_safe": (q.get("execution_invalidation_selection") or {}).get("support_safe_status"),
            },
            "entry_reference": entry,
            "execution_invalidation": q.get("execution_invalidation"),
            "outcome_contract": {
                "independent_future_closed_bars_required": True,
                "first_full_bar_only_after": _iso(now),
                "maturity_at": _iso(now + timedelta(days=7)),
                "horizon_hours": 168,
                "tp1_minimum_pct": max(4.0, 2.0 * structural_risk_pct),
                "tp1_required_rr": 2.0,
                "stop_reference": stop,
                "outcome_states": ["TP1_FIRST", "STOP_FIRST", "AMBIGUOUS_SAME_BAR", "UNMATURED", "INSUFFICIENT_BARS"],
                "mae_mfe_required": True,
                "fees_slippage_required_before_net_performance_claim": True,
                "outcome_not_available_at_registration": True,
            },
            "counterfactual": "SWING_1H_PRIMARY_15M_OPTIONAL_RESEARCH_ONLY",
        }
        raw = json.dumps(frozen, sort_keys=True, separators=(",", ":"), allow_nan=False)
        # One immutable enrollment per generation/side, even if MC refreshes.
        # The first market_context_id is frozen as part of the actual evidence.
        key = "|".join((oid, gid, side))
        bucket = int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % 5
        registrations.append({
            "registration_id": "SH-" + hashlib.sha256(key.encode()).hexdigest()[:20],
            "registered_at": _iso(now),
            "cohort_split": "HOLDOUT_20" if bucket == 0 else "DEVELOPMENT_80",
            "input_sha256": hashlib.sha256(raw.encode()).hexdigest(),
            "frozen": frozen,
            "comparison_status": "PENDING_INDEPENDENT_OUTCOME",
            "denominator_role": "REJECTED_BY_15M_ASOF",
            "canonical_ready_eligible": False,
            "strategy_promotion": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })
    registrations.sort(key=lambda r: r["registration_id"])
    return {
        "model": "SPOT_V4_SWING_OPTIONAL_15M_PROSPECTIVE_COHORT_C1",
        "schema_version": "1.0.0",
        "observed_at": _iso(now),
        "preregister_only": True,
        "selection_uses_outcome": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "automatic_promotion": False,
        "counts": {"preregistered": len(registrations)},
        "registrations": registrations,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "ENTRY_READY",
    "DECISION_AUTHORITY",
    "CANONICAL_DEPENDENCY",
    "CANONICAL_CONSUMER_GATE",
    "build_lane_entry_timing_registry",
    "build_swing_holdout_preregistrations",
]
