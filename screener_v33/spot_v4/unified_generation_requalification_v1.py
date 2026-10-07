from __future__ import annotations

"""Research-only Phase 4 generation / requalification / anti-chase lifecycle.

Consumes the immutable Phase-3 invalidation geometry plus Phase-1 opportunity
provenance. It observes when one 5m generation is invalidated while the 15m
thesis remains alive, when a fresh causal structure may open a new research
generation, and when re-entry should wait for a fresh 15m base because price
has already advanced materially from the prior generation origin.

No output from this module has canonical READY, entry, SL, paper, Telegram,
BE, or live-order authority.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
SCHEMA_VERSION = "1.4.0"
UPSTREAM_MODEL = "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
OPPORTUNITY_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"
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

# Research telemetry only. This is not a canonical anti-chase threshold.
REENTRY_PREMIUM_WATCH_PCT = 3.0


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


def _generation_id(opportunity_id: str, seq: int) -> str:
    raw = f"{MODEL}|{opportunity_id}|{seq}".encode("utf-8")
    return "UG-" + hashlib.sha256(raw).hexdigest()[:20]


def _anchor(scope: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(scope, Mapping):
        return None
    anchor = scope.get("anchor")
    if not isinstance(anchor, Mapping):
        return None
    price = _float(anchor.get("price"))
    if price is None:
        return None
    return {
        "price": price,
        "timeframe": anchor.get("timeframe"),
        "label": anchor.get("label"),
        "pivot_at": anchor.get("pivot_at"),
        "confirmed_at": anchor.get("confirmed_at"),
        "policy": anchor.get("policy"),
    }


def _points(row: Mapping[str, Any], timeframe: str) -> list[Mapping[str, Any]]:
    structure = row.get("structure") if isinstance(row.get("structure"), Mapping) else {}
    frame = structure.get(timeframe) if isinstance(structure.get(timeframe), Mapping) else {}
    values = frame.get("latest_points")
    return [x for x in (values or []) if isinstance(x, Mapping)]


def _fresh_low_then_hh(
    row: Mapping[str, Any],
    timeframe: str,
    *,
    since: Any,
) -> dict[str, Any]:
    boundary = _parse_dt(since)
    if boundary is None:
        return {"confirmed": False, "low": None, "hh": None}
    lows = []
    highs = []
    for point in _points(row, timeframe):
        confirmed = _parse_dt(point.get("confirmed_at"))
        if confirmed is None or confirmed <= boundary:
            continue
        kind = str(point.get("kind") or "").upper()
        label = str(point.get("label") or "").upper()
        if kind == "LOW":
            lows.append((confirmed, point))
        elif kind == "HIGH" and label == "HH":
            highs.append((confirmed, point))
    for low_time, low in reversed(lows):
        later_hh = [item for item in highs if item[0] > low_time]
        if later_hh:
            hh_time, hh = later_hh[-1]
            return {
                "confirmed": True,
                "low": dict(low),
                "hh": dict(hh),
                "low_confirmed_at": _iso(low_time),
                "hh_confirmed_at": _iso(hh_time),
            }
    return {"confirmed": False, "low": None, "hh": None}


def _opportunity_telemetry(opportunity: Mapping[str, Any]) -> dict[str, Any]:
    pure = None
    fresh = None
    for source in opportunity.get("source_provenance") or []:
        if not isinstance(source, Mapping):
            continue
        if source.get("source") == "PURE_BS":
            pure = source
        elif source.get("source") == "FRESH_ROTATION":
            fresh = source
    pp = pure.get("payload") if isinstance(pure, Mapping) and isinstance(pure.get("payload"), Mapping) else {}
    fp = fresh.get("payload") if isinstance(fresh, Mapping) and isinstance(fresh.get("payload"), Mapping) else {}
    return {
        "pure_bs_generation_id": pp.get("generation_id"),
        "pure_bs_generation_trigger_at": pp.get("generation_trigger_at"),
        "pure_bs_current_move_pct": _float(pp.get("current_move_pct")),
        "pure_bs_peak_move_pct": _float(pp.get("peak_move_pct")),
        "fresh_rotation_change_24h_pct": _float(fp.get("change_24h_pct")),
        "fresh_rotation_room_to_30d_high_pct": _float(fp.get("room_to_30d_high_pct")),
    }


def _open_generation(
    *,
    opportunity_id: str,
    seq: int,
    now: datetime,
    reference: float,
    generation_anchor: Mapping[str, Any],
    thesis_anchor: Mapping[str, Any],
    support_resistance_geometry: Mapping[str, Any] | None,
    parent_generation_id: str | None,
) -> dict[str, Any]:
    return {
        "generation_id": _generation_id(opportunity_id, seq),
        "generation_seq": seq,
        "parent_generation_id": parent_generation_id,
        "started_at": _iso(now),
        "origin_reference": reference,
        "generation_anchor_5m": dict(generation_anchor),
        "thesis_anchor_15m": dict(thesis_anchor),
        "support_resistance_at_birth": (
            dict(support_resistance_geometry)
            if isinstance(support_resistance_geometry, Mapping)
            else {}
        ),
        "status": "ACTIVE_RESEARCH",
        "terminal_at": None,
        "terminal_reason": None,
    }


def _copy_generation(value: Any) -> dict[str, Any] | None:
    return dict(value) if isinstance(value, Mapping) else None


def _base_row(
    phase3: Mapping[str, Any],
    opportunity: Mapping[str, Any],
    *,
    evaluated_at: datetime,
) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "opportunity_id": phase3.get("opportunity_id"),
        "invalidation_research_id": phase3.get("invalidation_research_id"),
        "market_context_id": phase3.get("market_context_id"),
        "symbol": phase3.get("symbol"),
        "side": phase3.get("side"),
        "source_class": phase3.get("source_class"),
        "sources": list(phase3.get("sources") or []),
        "opportunity_first_seen_at": opportunity.get("first_seen_at"),
        "evaluated_at": _iso(evaluated_at),
        "phase3_market_data_as_of": phase3.get("market_data_as_of"),
        "entry_reference_observed": _float(phase3.get("entry_reference_observed")),
        "phase3_research_disposition": phase3.get("research_disposition"),
        "phase3_geometry_complete": bool(phase3.get("geometry_complete")),
        "phase3_micro_guard_state": (
            phase3.get("micro_invalidation_guard", {}).get("state")
            if isinstance(phase3.get("micro_invalidation_guard"), Mapping)
            else None
        ),
        "current_support_resistance_geometry": dict(
            phase3.get("support_resistance_geometry") or {}
        ),
        "current_execution_readiness": dict(
            phase3.get("execution_readiness") or {}
        ),
        "current_momentum_flow_guard": dict(
            phase3.get("momentum_flow_guard") or {}
        ),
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
    }


def _initial_row(
    phase3: Mapping[str, Any],
    opportunity: Mapping[str, Any],
    *,
    evaluated_at: datetime,
) -> dict[str, Any]:
    row = _base_row(phase3, opportunity, evaluated_at=evaluated_at)
    reference = row["entry_reference_observed"]
    ga = _anchor(phase3.get("generation_invalidation"))
    ta = _anchor(phase3.get("thesis_invalidation"))
    telemetry = _opportunity_telemetry(opportunity)
    row["source_telemetry"] = telemetry
    row["anti_chase"] = {
        "research_threshold_pct": REENTRY_PREMIUM_WATCH_PCT,
        "canonical_threshold": False,
        "reentry_premium_pct": None,
        "fresh_15m_rebase_confirmed": False,
        "state": "INITIAL_OBSERVATION",
    }
    row["generation_seq"] = 0
    row["generation"] = None
    row["opportunity_persistent"] = True
    row["thesis_alive"] = True
    row["generation_alive"] = False
    row["wait_since"] = _iso(evaluated_at)
    row["last_terminal_generation"] = None

    valid = (
        bool(phase3.get("geometry_complete"))
        and reference is not None
        and ga is not None
        and ta is not None
        and reference > ga["price"]
        and reference > ta["price"]
    )
    if not valid:
        row["lifecycle_state"] = "WAIT_GEOMETRY"
        return row
    if phase3.get("research_disposition") == "WAIT_RETEST_CANDIDATE":
        row["lifecycle_state"] = "WAIT_RETEST_CANDIDATE"
        return row

    generation = _open_generation(
        opportunity_id=str(row["opportunity_id"]),
        seq=1,
        now=evaluated_at,
        reference=reference,
        generation_anchor=ga,
        thesis_anchor=ta,
        support_resistance_geometry=phase3.get("support_resistance_geometry"),
        parent_generation_id=None,
    )
    row["generation_seq"] = 1
    row["generation"] = generation
    row["generation_alive"] = True
    row["wait_since"] = None
    row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
    return row


def _transition_row(
    phase3: Mapping[str, Any],
    opportunity: Mapping[str, Any],
    prior: Mapping[str, Any],
    *,
    evaluated_at: datetime,
) -> dict[str, Any]:
    row = _base_row(phase3, opportunity, evaluated_at=evaluated_at)
    row["source_telemetry"] = _opportunity_telemetry(opportunity)
    reference = row["entry_reference_observed"]
    ga = _anchor(phase3.get("generation_invalidation"))
    ta = _anchor(phase3.get("thesis_invalidation"))
    prior_gen = _copy_generation(prior.get("generation"))
    last_terminal = _copy_generation(prior.get("last_terminal_generation"))
    if prior_gen and prior_gen.get("status") != "ACTIVE_RESEARCH":
        last_terminal = prior_gen

    row["generation_seq"] = int(prior.get("generation_seq") or 0)
    row["generation"] = prior_gen
    row["last_terminal_generation"] = last_terminal
    row["opportunity_persistent"] = True
    row["thesis_alive"] = bool(prior.get("thesis_alive", True))
    row["generation_alive"] = bool(
        prior_gen and prior_gen.get("status") == "ACTIVE_RESEARCH"
    )
    row["wait_since"] = prior.get("wait_since")
    row["anti_chase"] = {
        "research_threshold_pct": REENTRY_PREMIUM_WATCH_PCT,
        "canonical_threshold": False,
        "reentry_premium_pct": None,
        "fresh_15m_rebase_confirmed": False,
        "state": "NOT_EVALUATED",
    }

    # Active generation: anchors are frozen at generation birth. They never
    # widen or trail as a side effect of later Phase-3 snapshots.
    if row["generation_alive"] and prior_gen:
        frozen_ga = _anchor({"anchor": prior_gen.get("generation_anchor_5m")})
        frozen_ta = _anchor({"anchor": prior_gen.get("thesis_anchor_15m")})
        if reference is None or frozen_ga is None or frozen_ta is None:
            row["lifecycle_state"] = "WAIT_INTEGRITY"
            return row
        if reference <= frozen_ta["price"]:
            terminal = dict(prior_gen)
            terminal["status"] = "TERMINAL_RESEARCH"
            terminal["terminal_at"] = _iso(evaluated_at)
            terminal["terminal_reason"] = "THESIS_INVALIDATED_15M"
            row["generation"] = None
            row["last_terminal_generation"] = terminal
            row["generation_alive"] = False
            row["thesis_alive"] = False
            row["wait_since"] = _iso(evaluated_at)
            row["lifecycle_state"] = "THESIS_INVALIDATED_RESEARCH"
            return row
        if reference <= frozen_ga["price"]:
            terminal = dict(prior_gen)
            terminal["status"] = "TERMINAL_RESEARCH"
            terminal["terminal_at"] = _iso(evaluated_at)
            terminal["terminal_reason"] = "GENERATION_INVALIDATED_5M"
            row["generation"] = None
            row["last_terminal_generation"] = terminal
            row["generation_alive"] = False
            row["thesis_alive"] = True
            row["wait_since"] = _iso(evaluated_at)
            row["lifecycle_state"] = "WAIT_REQUALIFICATION"
            return row
        row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
        return row

    wait_since = (
        prior.get("wait_since")
        or (last_terminal or {}).get("terminal_at")
        or prior.get("evaluated_at")
    )
    wait_dt = _parse_dt(wait_since) or evaluated_at
    fresh5 = _fresh_low_then_hh(phase3, "5m", since=wait_dt)
    fresh15 = _fresh_low_then_hh(phase3, "15m", since=wait_dt)

    prior_origin = _float((last_terminal or {}).get("origin_reference"))
    premium = (
        (reference / prior_origin - 1.0) * 100.0
        if reference is not None and prior_origin not in (None, 0)
        else None
    )
    anti_state = "CLEAR"
    if premium is not None and premium >= REENTRY_PREMIUM_WATCH_PCT:
        anti_state = (
            "REBASED_AFTER_EXPANSION"
            if fresh15.get("confirmed")
            else "CHASE_PREMIUM_WITHOUT_REBASE"
        )
    row["anti_chase"] = {
        "research_threshold_pct": REENTRY_PREMIUM_WATCH_PCT,
        "canonical_threshold": False,
        "reentry_premium_pct": premium,
        "fresh_15m_rebase_confirmed": bool(fresh15.get("confirmed")),
        "state": anti_state,
    }

    # A broken 15m thesis can only become a reset candidate after new causal
    # 15m low -> HH structure appears. Opportunity identity remains persistent.
    if not bool(prior.get("thesis_alive", True)):
        if not fresh15.get("confirmed"):
            row["thesis_alive"] = False
            row["generation_alive"] = False
            row["wait_since"] = wait_since
            row["lifecycle_state"] = "THESIS_INVALIDATED_RESEARCH"
            return row
        row["thesis_alive"] = True

    valid_geometry = (
        bool(phase3.get("geometry_complete"))
        and reference is not None
        and ga is not None
        and ta is not None
        and reference > ga["price"]
        and reference > ta["price"]
    )
    if not valid_geometry:
        row["generation_alive"] = False
        row["wait_since"] = wait_since
        row["lifecycle_state"] = "WAIT_GEOMETRY"
        return row
    if phase3.get("research_disposition") == "WAIT_RETEST_CANDIDATE":
        row["generation_alive"] = False
        row["wait_since"] = wait_since
        row["lifecycle_state"] = "WAIT_RETEST_CANDIDATE"
        return row
    if not fresh5.get("confirmed"):
        row["generation_alive"] = False
        row["wait_since"] = wait_since
        row["lifecycle_state"] = (
            "WAIT_REBASE_CANDIDATE"
            if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE"
            else "WAIT_REQUALIFICATION"
        )
        return row
    if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE":
        row["generation_alive"] = False
        row["wait_since"] = wait_since
        row["lifecycle_state"] = "WAIT_REBASE_CANDIDATE"
        return row

    next_seq = int(prior.get("generation_seq") or 0) + 1
    parent_id = (last_terminal or {}).get("generation_id")
    generation = _open_generation(
        opportunity_id=str(row["opportunity_id"]),
        seq=next_seq,
        now=evaluated_at,
        reference=reference,
        generation_anchor=ga,
        thesis_anchor=ta,
        support_resistance_geometry=phase3.get("support_resistance_geometry"),
        parent_generation_id=parent_id,
    )
    row["generation_seq"] = next_seq
    row["generation"] = generation
    row["generation_alive"] = True
    row["thesis_alive"] = True
    row["wait_since"] = None
    row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
    row["fresh_requalification"] = {
        "5m": fresh5,
        "15m_rebase": fresh15,
    }
    return row


def build_generation_registry(
    *,
    invalidation_state: Mapping[str, Any],
    opportunity_state: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(invalidation_state.get("model") or "") != UPSTREAM_MODEL:
        raise ValueError("PHASE4_INVALIDATION_MODEL_MISMATCH")
    if str(opportunity_state.get("model") or "") != OPPORTUNITY_MODEL:
        raise ValueError("PHASE4_OPPORTUNITY_MODEL_MISMATCH")

    source_time = _parse_dt(
        invalidation_state.get("market_data_as_of")
        or invalidation_state.get("evaluated_at")
    )
    if source_time is None:
        raise ValueError("PHASE4_UPSTREAM_TIME_INVALID")
    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    age = (now - source_time).total_seconds()
    if age < -1.0:
        raise ValueError("PHASE4_UPSTREAM_FROM_FUTURE")
    if age > float(upstream_max_age_minutes) * 60.0:
        raise ValueError("PHASE4_UPSTREAM_STALE")

    phase3_rows = [
        row for row in invalidation_state.get("contexts") or []
        if isinstance(row, Mapping)
    ]
    opportunities = {
        str(row.get("opportunity_id")): row
        for row in opportunity_state.get("opportunities") or []
        if isinstance(row, Mapping) and row.get("opportunity_id")
    }
    phase3_ids = [str(row.get("opportunity_id") or "") for row in phase3_rows]
    if any(not oid for oid in phase3_ids):
        raise ValueError("PHASE4_OPPORTUNITY_ID_MISSING")
    if len(phase3_ids) != len(set(phase3_ids)):
        raise ValueError("PHASE4_OPPORTUNITY_ID_DUPLICATE")
    if set(phase3_ids) != set(opportunities):
        raise ValueError("PHASE4_OPPORTUNITY_ID_PARITY_MISMATCH")

    prior_rows = {
        str(row.get("opportunity_id")): row
        for row in ((prior_state or {}).get("contexts") or [])
        if isinstance(row, Mapping) and row.get("opportunity_id")
    }
    contexts = []
    for phase3 in phase3_rows:
        oid = str(phase3["opportunity_id"])
        opportunity = opportunities[oid]
        prior = prior_rows.get(oid)
        current = (
            _transition_row(phase3, opportunity, prior, evaluated_at=now)
            if prior
            else _initial_row(phase3, opportunity, evaluated_at=now)
        )
        contexts.append(current)

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), row["opportunity_id"]))
    states = Counter(str(row.get("lifecycle_state") or "UNKNOWN") for row in contexts)
    anti = Counter(
        str((row.get("anti_chase") or {}).get("state") or "UNKNOWN")
        for row in contexts
    )
    active = sum(bool(row.get("generation_alive")) for row in contexts)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "upstream": {
            "model": UPSTREAM_MODEL,
            "schema_version": invalidation_state.get("schema_version"),
            "market_data_as_of": _iso(source_time),
            "age_seconds": age,
        },
        "counts": {
            "opportunities": len(contexts),
            "generation_active": active,
            "generation_inactive": len(contexts) - active,
            "lifecycle_states": dict(sorted(states.items())),
            "anti_chase_states": dict(sorted(anti.items())),
        },
        "contexts": contexts,
        "opportunity_identity_preserved": True,
        "stop_widening": "FORBIDDEN",
        "reentry_premium_watch_pct": REENTRY_PREMIUM_WATCH_PCT,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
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
    }


def classify_generation_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        str(row.get("opportunity_id")): row
        for row in ((prior_state or {}).get("contexts") or [])
        if isinstance(row, Mapping) and row.get("opportunity_id")
    }
    events = []
    for row in current_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        old = prior.get(oid)
        state = str(row.get("lifecycle_state") or "")
        seq = int(row.get("generation_seq") or 0)
        if old is None:
            event = "GENERATION_LIFECYCLE_INITIALIZED"
        else:
            old_state = str(old.get("lifecycle_state") or "")
            old_seq = int(old.get("generation_seq") or 0)
            if seq > old_seq:
                event = "FRESH_GENERATION_OPENED"
            elif state == old_state:
                continue
            elif state == "WAIT_REQUALIFICATION":
                event = "GENERATION_INVALIDATED"
            elif state == "THESIS_INVALIDATED_RESEARCH":
                event = "THESIS_INVALIDATED"
            elif state == "WAIT_REBASE_CANDIDATE":
                event = "ANTI_CHASE_WAIT_REBASE"
            else:
                event = "GENERATION_LIFECYCLE_STATE_CHANGED"
        events.append({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "event": event,
            "observed_at": current_state.get("evaluated_at"),
            "opportunity_id": oid,
            "symbol": row.get("symbol"),
            "generation_seq": seq,
            "generation_id": (
                row.get("generation", {}).get("generation_id")
                if isinstance(row.get("generation"), Mapping)
                else None
            ),
            "lifecycle_state": state,
            "anti_chase_state": (
                row.get("anti_chase", {}).get("state")
                if isinstance(row.get("anti_chase"), Mapping)
                else None
            ),
            "opportunity_persistent": True,
            "execution_effect": EXECUTION_EFFECT,
            "decision_authority": DECISION_AUTHORITY,
        })
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "REENTRY_PREMIUM_WATCH_PCT",
    "build_generation_registry",
    "classify_generation_changes",
]
