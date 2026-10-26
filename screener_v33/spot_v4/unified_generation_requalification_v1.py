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
SCHEMA_VERSION = "1.6.0"
UPSTREAM_MODEL = "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1"
OPPORTUNITY_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"
GENERATION_REQUEST_MODEL = "SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1"
GENERATION_REQUEST_READY = "GENERATION_REQUEST_READY"
GENERATION_REQUEST_CONSUMED = "GENERATION_REQUEST_CONSUMED"
GENERATION_SOURCE_SONAR = "SONAR_ACTIONABLE_CANONICAL_BRIDGE"
ACTIONABLE_SONAR_ACTIONS = {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}
GENERATION_REQUEST_FUTURE_TOLERANCE_SECONDS = 5.0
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


def _fast_strength_episode_ids(opportunity: Mapping[str, Any]) -> set[str]:
    out: set[str] = set()
    for source in opportunity.get("source_provenance") or []:
        if not isinstance(source, Mapping):
            continue
        if str(source.get("source") or "").upper() != "FAST_STRENGTH":
            continue
        payload = source.get("payload")
        if not isinstance(payload, Mapping):
            continue
        episode_id = str(payload.get("episode_id") or "")
        if episode_id:
            out.add(episode_id)
    return out


def _request_provenance(request: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(request, Mapping):
        return None
    payload = request.get("generation_request")
    if not isinstance(payload, Mapping):
        return None
    return {
        "generation_source": GENERATION_SOURCE_SONAR,
        "request_id": str(payload.get("request_id") or request.get("request_id") or ""),
        "sonar_decision_id": str(payload.get("sonar_decision_id") or request.get("sonar_decision_id") or ""),
        "fast_strength_episode_id": str(payload.get("fast_strength_episode_id") or request.get("fast_strength_episode_id") or ""),
        "sonar_action": str(payload.get("sonar_action") or request.get("sonar_action") or ""),
        "sonar_decision_at": payload.get("sonar_decision_at") or request.get("sonar_decision_at"),
        "sonar_evaluated_at": payload.get("sonar_evaluated_at") or request.get("sonar_evaluated_at"),
    }


def _ready_requests_by_opportunity(
    state: Mapping[str, Any] | None,
    *,
    evaluated_at: datetime,
    max_age_minutes: float,
) -> dict[str, Mapping[str, Any]]:
    if not isinstance(state, Mapping):
        return {}
    if str(state.get("model") or "") != GENERATION_REQUEST_MODEL:
        raise ValueError("PHASE4_SONAR_REQUEST_MODEL_MISMATCH")
    source_time = _parse_dt(state.get("evaluated_at"))
    if source_time is None:
        raise ValueError("PHASE4_SONAR_REQUEST_TIME_INVALID")
    age = (evaluated_at - source_time).total_seconds()
    if age < -GENERATION_REQUEST_FUTURE_TOLERANCE_SECONDS:
        raise ValueError("PHASE4_SONAR_REQUEST_FROM_FUTURE")
    if age > float(max_age_minutes) * 60.0:
        return {}

    out: dict[str, Mapping[str, Any]] = {}
    request_ids: set[str] = set()
    for row in state.get("rows") or []:
        if not isinstance(row, Mapping):
            continue
        if str(row.get("state") or "") != GENERATION_REQUEST_READY or row.get("request_ready") is not True:
            continue
        payload = row.get("generation_request")
        if not isinstance(payload, Mapping):
            raise ValueError("PHASE4_SONAR_REQUEST_PAYLOAD_MISSING")
        opportunity_id = str(row.get("opportunity_id") or "")
        request_id = str(row.get("request_id") or "")
        symbol = str(row.get("symbol") or "").upper()
        episode_id = str(row.get("fast_strength_episode_id") or "")
        decision_id = str(row.get("sonar_decision_id") or "")
        action = str(row.get("sonar_action") or "")
        exact = {
            "request_id": request_id,
            "symbol": symbol,
            "opportunity_id": opportunity_id,
            "fast_strength_episode_id": episode_id,
            "sonar_decision_id": decision_id,
            "sonar_action": action,
        }
        for key, expected in exact.items():
            actual = str(payload.get(key) or "")
            if actual != expected:
                raise ValueError(f"PHASE4_SONAR_REQUEST_IDENTITY_MISMATCH:{key}")
        if not opportunity_id or not request_id or not symbol or not episode_id or not decision_id or action not in ACTIONABLE_SONAR_ACTIONS:
            raise ValueError("PHASE4_SONAR_REQUEST_IDENTITY_INCOMPLETE")
        if request_id in request_ids:
            raise ValueError("PHASE4_SONAR_REQUEST_ID_DUPLICATE")
        if opportunity_id in out:
            raise ValueError("PHASE4_SONAR_REQUEST_OPPORTUNITY_DUPLICATE")
        request_ids.add(request_id)
        out[opportunity_id] = row
    return out


def _request_binding_failure(
    request: Mapping[str, Any] | None,
    *,
    phase3: Mapping[str, Any],
    opportunity: Mapping[str, Any],
) -> str | None:
    if not isinstance(request, Mapping):
        return None
    if str(request.get("symbol") or "").upper() != str(phase3.get("symbol") or "").upper():
        return "SONAR_REQUEST_SYMBOL_MISMATCH"
    episode_id = str(request.get("fast_strength_episode_id") or "")
    if episode_id not in _fast_strength_episode_ids(opportunity):
        return "SONAR_REQUEST_CURRENT_OPPORTUNITY_EPISODE_MISMATCH"
    return None


def _set_request_consumption(
    row: dict[str, Any],
    request: Mapping[str, Any] | None,
    *,
    state: str,
    reason: str,
    generation_id: str | None = None,
) -> None:
    if not isinstance(request, Mapping):
        return
    provenance = _request_provenance(request) or {}
    row["sonar_generation_request"] = {
        "input_state": request.get("state"),
        "request_id": request.get("request_id"),
        "opportunity_id": request.get("opportunity_id"),
        "fast_strength_episode_id": request.get("fast_strength_episode_id"),
        "sonar_decision_id": request.get("sonar_decision_id"),
        "sonar_action": request.get("sonar_action"),
        "consumption_state": state,
        "reason": reason,
        "generation_id": generation_id,
        "generation_source": provenance.get("generation_source"),
    }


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
    market_context_id: str | None,
    invalidation_research_id: str | None,
    market_data_as_of: Any,
    generation_request: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    generation = {
        "generation_id": _generation_id(opportunity_id, seq),
        "generation_seq": seq,
        "owner_opportunity_id": opportunity_id,
        "birth_market_context_id": market_context_id,
        "birth_invalidation_research_id": invalidation_research_id,
        "birth_market_data_as_of": _iso(market_data_as_of),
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
    provenance = _request_provenance(generation_request)
    if provenance is not None:
        generation.update(provenance)
    return generation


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
    generation_request: Mapping[str, Any] | None = None,
    request_binding_failure: str | None = None,
) -> dict[str, Any]:
    row = _base_row(phase3, opportunity, evaluated_at=evaluated_at)
    reference = row["entry_reference_observed"]
    ga = _anchor(phase3.get("generation_invalidation"))
    ta = _anchor(phase3.get("thesis_invalidation"))
    row["source_telemetry"] = _opportunity_telemetry(opportunity)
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

    if request_binding_failure:
        _set_request_consumption(row, generation_request, state="WAIT_CURRENT_OPPORTUNITY_BINDING", reason=request_binding_failure)
        generation_request = None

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
        if generation_request is not None:
            _set_request_consumption(row, generation_request, state="WAIT_PHASE4_GEOMETRY", reason="PHASE4_EXISTING_GEOMETRY_NOT_READY")
        return row
    if phase3.get("research_disposition") == "WAIT_RETEST_CANDIDATE":
        row["lifecycle_state"] = "WAIT_RETEST_CANDIDATE"
        if generation_request is not None:
            _set_request_consumption(row, generation_request, state="WAIT_PHASE4_RETEST", reason="PHASE4_EXISTING_RETEST_POLICY_WAIT")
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
        market_context_id=str(row.get("market_context_id") or "") or None,
        invalidation_research_id=str(row.get("invalidation_research_id") or "") or None,
        market_data_as_of=row.get("phase3_market_data_as_of"),
        generation_request=generation_request,
    )
    row["generation_seq"] = 1
    row["generation"] = generation
    row["generation_alive"] = True
    row["wait_since"] = None
    row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
    if generation_request is not None:
        _set_request_consumption(
            row,
            generation_request,
            state=GENERATION_REQUEST_CONSUMED,
            reason="SONAR_REQUEST_OPENED_INITIAL_GENERATION",
            generation_id=generation["generation_id"],
        )
    return row


def _transition_row(
    phase3: Mapping[str, Any],
    opportunity: Mapping[str, Any],
    prior: Mapping[str, Any],
    *,
    evaluated_at: datetime,
    generation_request: Mapping[str, Any] | None = None,
    request_binding_failure: str | None = None,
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

    current_owner = str(row.get("opportunity_id") or "")
    for candidate in (prior_gen, last_terminal):
        if not isinstance(candidate, Mapping):
            continue
        declared_owner = str(candidate.get("owner_opportunity_id") or "")
        if declared_owner and declared_owner != current_owner:
            raise ValueError("PHASE4_PRIOR_GENERATION_OWNER_MISMATCH")

    row["generation_seq"] = int(prior.get("generation_seq") or 0)
    row["generation"] = prior_gen
    row["last_terminal_generation"] = last_terminal
    row["opportunity_persistent"] = True
    row["thesis_alive"] = bool(prior.get("thesis_alive", True))
    row["generation_alive"] = bool(prior_gen and prior_gen.get("status") == "ACTIVE_RESEARCH")
    row["wait_since"] = prior.get("wait_since")
    row["anti_chase"] = {
        "research_threshold_pct": REENTRY_PREMIUM_WATCH_PCT,
        "canonical_threshold": False,
        "reentry_premium_pct": None,
        "fresh_15m_rebase_confirmed": False,
        "state": "NOT_EVALUATED",
    }

    if request_binding_failure:
        _set_request_consumption(row, generation_request, state="WAIT_CURRENT_OPPORTUNITY_BINDING", reason=request_binding_failure)
        generation_request = None

    if row["generation_alive"] and prior_gen:
        frozen_ga = _anchor({"anchor": prior_gen.get("generation_anchor_5m")})
        frozen_ta = _anchor({"anchor": prior_gen.get("thesis_anchor_15m")})
        if reference is None or frozen_ga is None or frozen_ta is None:
            row["lifecycle_state"] = "WAIT_INTEGRITY"
            if generation_request is not None:
                _set_request_consumption(row, generation_request, state="WAIT_PHASE4_INTEGRITY", reason="ACTIVE_GENERATION_FROZEN_GEOMETRY_INVALID")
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
            if generation_request is not None:
                _set_request_consumption(row, generation_request, state="WAIT_PHASE4_REQUALIFICATION", reason="CURRENT_GENERATION_THESIS_INVALIDATED")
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
            if generation_request is not None:
                _set_request_consumption(row, generation_request, state="WAIT_PHASE4_REQUALIFICATION", reason="CURRENT_GENERATION_INVALIDATED_REQUIRE_EXISTING_REQUALIFICATION")
            return row

        if generation_request is not None:
            request_id = str(generation_request.get("request_id") or "")
            if request_id and request_id == str(prior_gen.get("request_id") or ""):
                row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
                _set_request_consumption(row, generation_request, state=GENERATION_REQUEST_CONSUMED, reason="IDEMPOTENT_EXISTING_GENERATION_REUSE", generation_id=str(prior_gen.get("generation_id") or "") or None)
                return row

            valid_geometry = (
                bool(phase3.get("geometry_complete"))
                and reference is not None
                and ga is not None
                and ta is not None
                and reference > ga["price"]
                and reference > ta["price"]
            )
            if not valid_geometry:
                row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
                _set_request_consumption(row, generation_request, state="WAIT_PHASE4_GEOMETRY", reason="NEW_SONAR_EPISODE_CURRENT_GEOMETRY_NOT_READY")
                return row
            if phase3.get("research_disposition") == "WAIT_RETEST_CANDIDATE":
                row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
                _set_request_consumption(row, generation_request, state="WAIT_PHASE4_RETEST", reason="NEW_SONAR_EPISODE_EXISTING_RETEST_POLICY_WAIT")
                return row

            reset_since = prior_gen.get("started_at") or prior.get("evaluated_at")
            fresh15 = _fresh_low_then_hh(phase3, "15m", since=reset_since)
            prior_origin = _float(prior_gen.get("origin_reference"))
            premium = ((reference / prior_origin - 1.0) * 100.0 if reference is not None and prior_origin not in (None, 0) else None)
            anti_state = "CLEAR"
            if premium is not None and premium >= REENTRY_PREMIUM_WATCH_PCT:
                anti_state = "REBASED_AFTER_EXPANSION" if fresh15.get("confirmed") else "CHASE_PREMIUM_WITHOUT_REBASE"
            row["anti_chase"] = {
                "research_threshold_pct": REENTRY_PREMIUM_WATCH_PCT,
                "canonical_threshold": False,
                "reentry_premium_pct": premium,
                "fresh_15m_rebase_confirmed": bool(fresh15.get("confirmed")),
                "state": anti_state,
            }
            if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE":
                row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
                _set_request_consumption(row, generation_request, state="WAIT_PHASE4_ANTI_CHASE", reason="NEW_SONAR_EPISODE_PREMIUM_REQUIRES_15M_REBASE")
                return row

            terminal = dict(prior_gen)
            terminal["status"] = "TERMINAL_RESEARCH"
            terminal["terminal_at"] = _iso(evaluated_at)
            terminal["terminal_reason"] = "SUPERSEDED_BY_SONAR_ACTIONABLE_EPISODE"
            next_seq = int(prior.get("generation_seq") or 0) + 1
            generation = _open_generation(
                opportunity_id=str(row["opportunity_id"]),
                seq=next_seq,
                now=evaluated_at,
                reference=reference,
                generation_anchor=ga,
                thesis_anchor=ta,
                support_resistance_geometry=phase3.get("support_resistance_geometry"),
                parent_generation_id=str(prior_gen.get("generation_id") or "") or None,
                market_context_id=str(row.get("market_context_id") or "") or None,
                invalidation_research_id=str(row.get("invalidation_research_id") or "") or None,
                market_data_as_of=row.get("phase3_market_data_as_of"),
                generation_request=generation_request,
            )
            row["generation_seq"] = next_seq
            row["generation"] = generation
            row["last_terminal_generation"] = terminal
            row["generation_alive"] = True
            row["thesis_alive"] = True
            row["wait_since"] = None
            row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
            _set_request_consumption(row, generation_request, state=GENERATION_REQUEST_CONSUMED, reason="NEW_ACTIONABLE_SONAR_EPISODE_FRESH_GENERATION", generation_id=generation["generation_id"])
            return row

        row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
        return row

    wait_since = prior.get("wait_since") or (last_terminal or {}).get("terminal_at") or prior.get("evaluated_at")
    wait_dt = _parse_dt(wait_since) or evaluated_at
    fresh5 = _fresh_low_then_hh(phase3, "5m", since=wait_dt)
    fresh15 = _fresh_low_then_hh(phase3, "15m", since=wait_dt)

    prior_origin = _float((last_terminal or {}).get("origin_reference"))
    premium = ((reference / prior_origin - 1.0) * 100.0 if reference is not None and prior_origin not in (None, 0) else None)
    anti_state = "CLEAR"
    if premium is not None and premium >= REENTRY_PREMIUM_WATCH_PCT:
        anti_state = "REBASED_AFTER_EXPANSION" if fresh15.get("confirmed") else "CHASE_PREMIUM_WITHOUT_REBASE"
    row["anti_chase"] = {
        "research_threshold_pct": REENTRY_PREMIUM_WATCH_PCT,
        "canonical_threshold": False,
        "reentry_premium_pct": premium,
        "fresh_15m_rebase_confirmed": bool(fresh15.get("confirmed")),
        "state": anti_state,
    }

    if not bool(prior.get("thesis_alive", True)):
        if not fresh15.get("confirmed"):
            row["thesis_alive"] = False
            row["generation_alive"] = False
            row["wait_since"] = wait_since
            row["lifecycle_state"] = "THESIS_INVALIDATED_RESEARCH"
            if generation_request is not None:
                _set_request_consumption(row, generation_request, state="WAIT_PHASE4_REQUALIFICATION", reason="THESIS_RESET_NOT_CONFIRMED")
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
        if generation_request is not None:
            _set_request_consumption(row, generation_request, state="WAIT_PHASE4_GEOMETRY", reason="PHASE4_EXISTING_GEOMETRY_NOT_READY")
        return row
    if phase3.get("research_disposition") == "WAIT_RETEST_CANDIDATE":
        row["generation_alive"] = False
        row["wait_since"] = wait_since
        row["lifecycle_state"] = "WAIT_RETEST_CANDIDATE"
        if generation_request is not None:
            _set_request_consumption(row, generation_request, state="WAIT_PHASE4_RETEST", reason="PHASE4_EXISTING_RETEST_POLICY_WAIT")
        return row
    if not fresh5.get("confirmed"):
        row["generation_alive"] = False
        row["wait_since"] = wait_since
        row["lifecycle_state"] = "WAIT_REBASE_CANDIDATE" if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE" else "WAIT_REQUALIFICATION"
        if generation_request is not None:
            _set_request_consumption(
                row,
                generation_request,
                state="WAIT_PHASE4_ANTI_CHASE" if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE" else "WAIT_PHASE4_REQUALIFICATION",
                reason="PHASE4_15M_REBASE_REQUIRED" if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE" else "PHASE4_FRESH_5M_REQUALIFICATION_REQUIRED",
            )
        return row
    if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE":
        row["generation_alive"] = False
        row["wait_since"] = wait_since
        row["lifecycle_state"] = "WAIT_REBASE_CANDIDATE"
        if generation_request is not None:
            _set_request_consumption(row, generation_request, state="WAIT_PHASE4_ANTI_CHASE", reason="PHASE4_15M_REBASE_REQUIRED")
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
        market_context_id=str(row.get("market_context_id") or "") or None,
        invalidation_research_id=str(row.get("invalidation_research_id") or "") or None,
        market_data_as_of=row.get("phase3_market_data_as_of"),
        generation_request=generation_request,
    )
    row["generation_seq"] = next_seq
    row["generation"] = generation
    row["generation_alive"] = True
    row["thesis_alive"] = True
    row["wait_since"] = None
    row["lifecycle_state"] = "GENERATION_ACTIVE_RESEARCH"
    row["fresh_requalification"] = {"5m": fresh5, "15m_rebase": fresh15}
    if generation_request is not None:
        _set_request_consumption(
            row,
            generation_request,
            state=GENERATION_REQUEST_CONSUMED,
            reason="SONAR_REQUEST_CONSUMED_AFTER_EXISTING_REQUALIFICATION",
            generation_id=generation["generation_id"],
        )
    return row


def build_generation_registry(
    *,
    invalidation_state: Mapping[str, Any],
    opportunity_state: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    generation_request_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
    generation_request_max_age_minutes: float = 3.0,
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
    ready_requests = _ready_requests_by_opportunity(
        generation_request_state,
        evaluated_at=now,
        max_age_minutes=generation_request_max_age_minutes,
    )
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
        generation_request = ready_requests.get(oid)
        request_binding_failure = _request_binding_failure(
            generation_request,
            phase3=phase3,
            opportunity=opportunity,
        )
        current = (
            _transition_row(
                phase3,
                opportunity,
                prior,
                evaluated_at=now,
                generation_request=generation_request,
                request_binding_failure=request_binding_failure,
            )
            if prior
            else _initial_row(
                phase3,
                opportunity,
                evaluated_at=now,
                generation_request=generation_request,
                request_binding_failure=request_binding_failure,
            )
        )
        contexts.append(current)

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), row["opportunity_id"]))
    states = Counter(str(row.get("lifecycle_state") or "UNKNOWN") for row in contexts)
    anti = Counter(
        str((row.get("anti_chase") or {}).get("state") or "UNKNOWN")
        for row in contexts
    )
    active = sum(bool(row.get("generation_alive")) for row in contexts)
    request_consumed = sum(
        1
        for row in contexts
        if isinstance(row.get("sonar_generation_request"), Mapping)
        and row["sonar_generation_request"].get("consumption_state") == GENERATION_REQUEST_CONSUMED
    )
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
            "sonar_generation_requests_ready": len(ready_requests),
            "sonar_generation_requests_consumed": request_consumed,
        },
        "contexts": contexts,
        "opportunity_identity_preserved": True,
        "generation_ownership_policy": "EXACT_OPPORTUNITY_ID_V1",
        "cross_opportunity_generation_reuse": False,
        "sonar_generation_request_consumer": True,
        "sonar_generation_request_model": GENERATION_REQUEST_MODEL,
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
    current_rows = [
        row for row in current_state.get("contexts") or []
        if isinstance(row, Mapping)
    ]
    current_ids = {
        str(row.get("opportunity_id") or "")
        for row in current_rows
        if row.get("opportunity_id")
    }
    events = []

    # A generation cannot remain current after its owning Opportunity leaves the
    # current registry. Historical ledgers previously had no explicit close edge
    # for this transition, which made old ACTIVE_RESEARCH events ambiguous.
    # Emit an additive ownership-ended event; do not mutate the archived row or
    # infer a thesis/price invalidation that was never observed.
    for oid, old in prior.items():
        if oid in current_ids:
            continue
        old_generation = (
            old.get("generation")
            if isinstance(old.get("generation"), Mapping)
            else None
        )
        if not old_generation or old_generation.get("status") != "ACTIVE_RESEARCH":
            continue
        owner = str(old_generation.get("owner_opportunity_id") or oid)
        if owner != oid:
            raise ValueError("PHASE4_PRIOR_GENERATION_OWNER_MISMATCH")
        events.append({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "event": "GENERATION_OWNERSHIP_ENDED",
            "observed_at": current_state.get("evaluated_at"),
            "opportunity_id": oid,
            "generation_owner_opportunity_id": owner,
            "market_context_id": old.get("market_context_id"),
            "invalidation_research_id": old.get("invalidation_research_id"),
            "phase3_market_data_as_of": old.get("phase3_market_data_as_of"),
            "symbol": old.get("symbol"),
            "generation_seq": int(old.get("generation_seq") or 0),
            "generation_id": old_generation.get("generation_id"),
            "generation_birth_market_context_id": old_generation.get("birth_market_context_id"),
            "generation_birth_market_data_as_of": old_generation.get("birth_market_data_as_of"),
            "lifecycle_state": "HISTORICAL_ONLY",
            "terminal_reason": "OPPORTUNITY_NOT_CURRENT",
            "historical_only": True,
            "opportunity_persistent": False,
            "execution_effect": EXECUTION_EFFECT,
            "decision_authority": DECISION_AUTHORITY,
        })

    for row in current_rows:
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
            # Future event rows retain existing Phase3/Market Context
            # lineage without creating new identity or Stage authority.
            # Historical archived events remain immutable.
            "market_context_id": row.get("market_context_id"),
            "invalidation_research_id": row.get("invalidation_research_id"),
            "phase3_market_data_as_of": row.get("phase3_market_data_as_of"),
            "symbol": row.get("symbol"),
            "generation_seq": seq,
            "generation_id": (
                row.get("generation", {}).get("generation_id")
                if isinstance(row.get("generation"), Mapping)
                else None
            ),
            "generation_owner_opportunity_id": (
                row.get("generation", {}).get("owner_opportunity_id")
                if isinstance(row.get("generation"), Mapping)
                else oid
            ),
            "generation_birth_market_context_id": (
                row.get("generation", {}).get("birth_market_context_id")
                if isinstance(row.get("generation"), Mapping)
                else None
            ),
            "generation_birth_market_data_as_of": (
                row.get("generation", {}).get("birth_market_data_as_of")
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
            "generation_source": (
                row.get("generation", {}).get("generation_source")
                if isinstance(row.get("generation"), Mapping)
                else None
            ),
            "sonar_request_id": (
                row.get("sonar_generation_request", {}).get("request_id")
                if isinstance(row.get("sonar_generation_request"), Mapping)
                else None
            ),
            "sonar_request_consumption_state": (
                row.get("sonar_generation_request", {}).get("consumption_state")
                if isinstance(row.get("sonar_generation_request"), Mapping)
                else None
            ),
            "execution_effect": EXECUTION_EFFECT,
            "decision_authority": DECISION_AUTHORITY,
        })
    return events


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "REENTRY_PREMIUM_WATCH_PCT",
    "GENERATION_REQUEST_MODEL",
    "GENERATION_REQUEST_READY",
    "GENERATION_REQUEST_CONSUMED",
    "GENERATION_SOURCE_SONAR",
    "build_generation_registry",
    "classify_generation_changes",
]
