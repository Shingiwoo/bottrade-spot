from __future__ import annotations

"""Persistent parent-thesis / child-execution lifecycle for Spot V4 MEDIUM/SWING.

The existing Phase-4 generation lifecycle remains the child execution owner.
This module adds a separate parent thesis after canonical Lane and S4 dual
invalidation are available.

Key invariant:
    child execution INVALID != parent thesis INVALID

A parent thesis is terminal only when its frozen lane-native HTF invalidation
is confirmed by a causal closed bar on the thesis timeframe. No stale child
generation may be reused for re-entry.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
from typing import Any, Mapping


MODEL = "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1"
SCHEMA_VERSION = "1.1.0"
GENERATION_MODEL = "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1"
QUALIFICATION_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
EVIDENCE_MODEL = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"

PARENT_LANES = frozenset({"MEDIUM", "SWING"})
PARENT_STATES = frozenset({
    "BUILDING",
    "CONFIRMED",
    "WAIT_ENTRY",
    "ACTIVE",
    "EXECUTION_FAILED_WAIT_REENTRY",
    "DEGRADED",
    "INVALID",
})

DECISION_AUTHORITY = "CANONICAL_MEDIUM_SWING_PARENT_THESIS"
EXECUTION_EFFECT = "NONE"
CANONICAL_DEPENDENCY = "MEDIUM_SWING_PARENT_THESIS"
CANONICAL_CONSUMER_GATE = "PHASE7_PHASE8_CANONICAL_ADMISSION"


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
    return number if number == number else None


def _thesis_id(
    *,
    opportunity_id: str,
    lane: str,
    root_generation_id: str,
    market_context_id: str,
) -> str:
    raw = (
        f"{MODEL}|{opportunity_id}|{lane}|{root_generation_id}|"
        f"{market_context_id}"
    ).encode("utf-8")
    return "TH-" + hashlib.sha256(raw).hexdigest()[:20]


def _current_generation(row: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(row, Mapping):
        return None
    generation = row.get("generation")
    if not isinstance(generation, Mapping):
        return None
    if str(generation.get("status") or "") != "ACTIVE_RESEARCH":
        return None
    return dict(generation)


def _last_terminal_generation(row: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(row, Mapping):
        return None
    value = row.get("last_terminal_generation")
    return dict(value) if isinstance(value, Mapping) else None


def _normalized_thesis_invalidation(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, Mapping):
        return None
    anchor = value.get("anchor")
    if not isinstance(anchor, Mapping):
        return None
    price = _float(anchor.get("price"))
    timeframe = str(value.get("timeframe") or anchor.get("timeframe") or "").lower()
    if price is None or price <= 0 or timeframe not in {"1h", "4h", "1d"}:
        return None
    result = dict(value)
    result["scope"] = "THESIS"
    result["timeframe"] = timeframe
    result["anchor"] = dict(anchor)
    result["anchor"]["price"] = price
    result["anchor"]["timeframe"] = timeframe
    result["canonical_sl"] = False
    result["automatic_stop_widening"] = False
    result["economic_stop_mutation"] = False
    result["stop_widening"] = "FORBIDDEN"
    return result


def _qualification_index(state: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            continue
        if oid in result:
            raise ValueError("PARENT_THESIS_QUALIFICATION_OPPORTUNITY_DUPLICATE")
        result[oid] = dict(row)
    return result


def _evidence_index(state: Mapping[str, Any] | None) -> dict[tuple[str, str], dict[str, Any]]:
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
            raise ValueError("PARENT_THESIS_EVIDENCE_IDENTITY_DUPLICATE")
        result[key] = dict(row)
    return result


def _prior_index(state: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in ((state or {}).get("contexts") or []):
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            continue
        if oid in result:
            raise ValueError("PARENT_THESIS_PRIOR_OPPORTUNITY_DUPLICATE")
        result[oid] = dict(row)
    return result


def _htf_packet(
    *,
    symbol: str,
    opportunity_id: str,
    generation_id: str | None,
    market_context_id: str | None,
    evidence_index: Mapping[tuple[str, str], Mapping[str, Any]],
    current_htf_by_symbol: Mapping[str, Mapping[str, Any]] | None,
) -> tuple[dict[str, Any] | None, str]:
    external = (current_htf_by_symbol or {}).get(symbol)
    if isinstance(external, Mapping):
        return dict(external), "CURRENT_HTF_BY_SYMBOL"
    if generation_id and market_context_id:
        evidence = evidence_index.get((opportunity_id, generation_id))
        if (
            isinstance(evidence, Mapping)
            and str(evidence.get("market_context_id") or "") == str(market_context_id)
        ):
            packet = evidence.get("native_htf_structure")
            if isinstance(packet, Mapping):
                return dict(packet), "EXACT_GENERATION_MARKET_CONTEXT_QUALIFICATION_EVIDENCE"
    return None, "UNAVAILABLE"


def _thesis_health(
    *,
    parent: Mapping[str, Any],
    htf_packet: Mapping[str, Any] | None,
    current_reference: Any,
    evaluated_at: datetime,
) -> dict[str, Any]:
    invalidation = _normalized_thesis_invalidation(parent.get("thesis_invalidation"))
    side = str(parent.get("side") or "").upper()
    if invalidation is None or side not in {"LONG", "BUY", "SHORT", "SELL"}:
        return {
            "state": "UNKNOWN",
            "confirmed_invalid": False,
            "degraded": False,
            "reason": "PARENT_THESIS_GEOMETRY_INVALID",
        }
    if side == "BUY":
        side = "LONG"
    if side == "SELL":
        side = "SHORT"

    timeframe = invalidation["timeframe"]
    anchor = float(invalidation["anchor"]["price"])
    reference = _float(current_reference)
    degraded = bool(
        reference is not None
        and (
            (side == "LONG" and reference <= anchor)
            or (side == "SHORT" and reference >= anchor)
        )
    )

    packet = htf_packet if isinstance(htf_packet, Mapping) else {}
    timeframes = packet.get("timeframes") if isinstance(packet.get("timeframes"), Mapping) else {}
    snapshot = timeframes.get(timeframe)
    if not isinstance(snapshot, Mapping):
        return {
            "state": "DEGRADED" if degraded else "UNKNOWN",
            "confirmed_invalid": False,
            "degraded": degraded,
            "timeframe": timeframe,
            "anchor_price": anchor,
            "latest_close": None,
            "reason": (
                "PRICE_BREACHED_THESIS_BOUNDARY_AWAIT_HTF_CLOSE"
                if degraded
                else "CURRENT_THESIS_TIMEFRAME_EVIDENCE_UNAVAILABLE"
            ),
        }
    if (
        snapshot.get("status") != "PASS"
        or snapshot.get("available") is not True
        or snapshot.get("causal_boundary_verified") is not True
    ):
        return {
            "state": "DEGRADED" if degraded else "UNKNOWN",
            "confirmed_invalid": False,
            "degraded": degraded,
            "timeframe": timeframe,
            "anchor_price": anchor,
            "latest_close": _float(snapshot.get("latest_close")),
            "reason": "THESIS_TIMEFRAME_NOT_CAUSAL_OR_AVAILABLE",
        }

    closed_bar_cutoff = _parse_dt(snapshot.get("closed_bar_cutoff"))
    if closed_bar_cutoff is None or closed_bar_cutoff > evaluated_at:
        return {
            "state": "DEGRADED" if degraded else "UNKNOWN",
            "confirmed_invalid": False,
            "degraded": degraded,
            "timeframe": timeframe,
            "anchor_price": anchor,
            "latest_close": _float(snapshot.get("latest_close")),
            "closed_bar_cutoff": _iso(closed_bar_cutoff),
            "reason": "THESIS_TIMEFRAME_CAUSAL_CUTOFF_INVALID",
        }

    latest_close = _float(snapshot.get("latest_close"))
    if latest_close is None:
        return {
            "state": "DEGRADED" if degraded else "UNKNOWN",
            "confirmed_invalid": False,
            "degraded": degraded,
            "timeframe": timeframe,
            "anchor_price": anchor,
            "latest_close": None,
            "reason": "THESIS_TIMEFRAME_CLOSE_MISSING",
        }

    confirmed_invalid = (
        (side == "LONG" and latest_close <= anchor)
        or (side == "SHORT" and latest_close >= anchor)
    )
    if confirmed_invalid:
        return {
            "state": "INVALID",
            "confirmed_invalid": True,
            "degraded": True,
            "timeframe": timeframe,
            "anchor_price": anchor,
            "latest_close": latest_close,
            "closed_bar_cutoff": snapshot.get("closed_bar_cutoff"),
            "reason": "LANE_NATIVE_HTF_CLOSE_BREACHED_FROZEN_THESIS_BOUNDARY",
        }
    return {
        "state": "HEALTHY",
        "confirmed_invalid": False,
        "degraded": degraded,
        "timeframe": timeframe,
        "anchor_price": anchor,
        "latest_close": latest_close,
        "closed_bar_cutoff": snapshot.get("closed_bar_cutoff"),
        "reason": "LANE_NATIVE_HTF_CLOSE_PRESERVES_PARENT_THESIS",
    }


def _base(
    *,
    generation_row: Mapping[str, Any],
    evaluated_at: datetime,
) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "opportunity_id": generation_row.get("opportunity_id"),
        "symbol": generation_row.get("symbol"),
        "side": generation_row.get("side"),
        "evaluated_at": _iso(evaluated_at),
        "generation_lifecycle_state": generation_row.get("lifecycle_state"),
        "entry_reference_observed": _float(generation_row.get("entry_reference_observed")),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": False,
        "canonical_dependency": CANONICAL_DEPENDENCY,
        "canonical_consumer_gate": CANONICAL_CONSUMER_GATE,
        "future_source_read": False,
        "outcome_source_read": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _open_parent(
    *,
    generation_row: Mapping[str, Any],
    qualification: Mapping[str, Any],
    evidence_index: Mapping[tuple[str, str], Mapping[str, Any]],
    current_htf_by_symbol: Mapping[str, Mapping[str, Any]] | None,
    evaluated_at: datetime,
) -> dict[str, Any] | None:
    lane = str(qualification.get("lane") or "").upper()
    if lane not in PARENT_LANES:
        return None
    generation_id = str(qualification.get("generation_id") or "")
    market_context_id = str(qualification.get("market_context_id") or "")
    current_generation = _current_generation(generation_row)
    current_generation_id = (
        str(current_generation.get("generation_id") or "")
        if current_generation
        else ""
    )
    generation_market_context_id = str(generation_row.get("market_context_id") or "")
    if (
        not generation_id
        or not market_context_id
        or generation_id != current_generation_id
        or market_context_id != generation_market_context_id
    ):
        return None

    base = _base(generation_row=generation_row, evaluated_at=evaluated_at)
    invalidation = _normalized_thesis_invalidation(qualification.get("thesis_invalidation"))
    thesis_id = _thesis_id(
        opportunity_id=str(base.get("opportunity_id") or ""),
        lane=lane,
        root_generation_id=generation_id,
        market_context_id=market_context_id,
    )
    status = str(qualification.get("qualification_status") or "")
    qualified = qualification.get("qualification_pass") is True
    packet, packet_source = _htf_packet(
        symbol=str(base.get("symbol") or ""),
        opportunity_id=str(base.get("opportunity_id") or ""),
        generation_id=generation_id,
        market_context_id=market_context_id,
        evidence_index=evidence_index,
        current_htf_by_symbol=current_htf_by_symbol,
    )
    health = (
        _thesis_health(
            parent={
                "thesis_invalidation": invalidation,
                "side": base.get("side"),
            },
            htf_packet=packet,
            current_reference=generation_row.get("entry_reference_observed"),
            evaluated_at=evaluated_at,
        )
        if invalidation is not None
        else {
            "state": "UNKNOWN",
            "confirmed_invalid": False,
            "degraded": False,
            "reason": "PARENT_THESIS_INVALIDATION_MISSING",
        }
    )
    health["source"] = packet_source
    if invalidation is None:
        state = "BUILDING"
    elif health.get("confirmed_invalid") is True:
        state = "INVALID"
    elif health.get("state") != "HEALTHY":
        state = "WAIT_ENTRY"
    elif qualified:
        state = "ACTIVE"
    else:
        state = "WAIT_ENTRY"

    base.update({
        "thesis_id": thesis_id,
        "lane": lane,
        "root_generation_id": generation_id,
        "generation_id": generation_id,
        "market_context_id": market_context_id,
        "origin_market_context_id": market_context_id,
        "thesis_invalidation": invalidation,
        "thesis_invalidation_frozen": invalidation is not None,
        "thesis_state": state,
        "thesis_started_at": _iso(evaluated_at),
        "thesis_confirmed_at": _iso(evaluated_at) if invalidation is not None else None,
        "thesis_invalidated_at": _iso(evaluated_at) if state == "INVALID" else None,
        "thesis_health": health,
        "execution_attempt_count": 1 if qualified else 0,
        "successful_reentry_count": 0,
        "last_execution_generation_id": generation_id if qualified else None,
        "execution_failed_generation_id": None,
        "execution_failed_at": None,
        "fresh_generation_required": state == "INVALID",
        "reentry_eligible": False,
        "reentry_reason": None,
        "stale_generation_reuse_blocked": False,
        "new_thesis_required": state == "INVALID",
        "qualification_status": status,
        "qualification_pass": qualified,
        "reason_codes": (
            [
                "LANE_NATIVE_PARENT_THESIS_INVALID_AT_CREATION",
                "NO_REENTRY_FROM_TERMINAL_PARENT_THESIS",
            ]
            if state == "INVALID"
            else [
                "LANE_NATIVE_PARENT_THESIS_CREATED",
                "FROZEN_PARENT_THESIS_INVALIDATION"
                if invalidation
                else "WAIT_PARENT_THESIS_INVALIDATION",
                "CURRENT_LANE_NATIVE_HTF_EVIDENCE_CONFIRMED"
                if health.get("state") == "HEALTHY"
                else "WAIT_EXACT_CAUSAL_PARENT_THESIS_EVIDENCE",
            ]
        ),
    })
    return base


def _decorate_canonical_dependency(row: Mapping[str, Any]) -> dict[str, Any]:
    result = dict(row)
    lane = str(result.get("lane") or "").upper()
    state = str(result.get("thesis_state") or "")
    identity = {
        "opportunity_id": result.get("opportunity_id"),
        "generation_id": result.get("generation_id"),
        "market_context_id": result.get("market_context_id"),
        "lane": lane or None,
        "thesis_id": result.get("thesis_id"),
    }
    exact_identity = bool(
        identity["opportunity_id"]
        and identity["generation_id"]
        and identity["market_context_id"]
        and identity["thesis_id"]
        and lane in PARENT_LANES
    )

    if state == "INVALID" or result.get("new_thesis_required") is True:
        dependency_status = "PARENT_THESIS_INVALID_NEW_THESIS_REQUIRED"
    elif state == "DEGRADED":
        dependency_status = "WAIT_PARENT_HTF_REVALIDATION"
    elif result.get("stale_generation_reuse_blocked") is True:
        dependency_status = "WAIT_FRESH_GENERATION_STALE_CHILD_BLOCKED"
    elif state == "EXECUTION_FAILED_WAIT_REENTRY":
        dependency_status = "WAIT_FRESH_GENERATION"
    elif state == "CONFIRMED":
        dependency_status = "WAIT_FRESH_CHILD_GENERATION"
    elif state == "BUILDING":
        dependency_status = "WAIT_PARENT_THESIS_CONFIRMATION"
    elif state == "WAIT_ENTRY":
        dependency_status = "WAIT_CURRENT_CHILD_ENTRY_QUALIFICATION"
    elif state == "ACTIVE" and not exact_identity:
        dependency_status = "WAIT_EXACT_PARENT_CHILD_IDENTITY"
    elif state == "ACTIVE":
        dependency_status = "PARENT_THESIS_ACTIVE_EXACT_CHILD"
    else:
        dependency_status = "WAIT_PARENT_THESIS_STATE"

    result["canonical_parent_eligible"] = bool(
        state == "ACTIVE"
        and exact_identity
        and result.get("fresh_generation_required") is not True
        and result.get("stale_generation_reuse_blocked") is not True
        and result.get("new_thesis_required") is not True
        and (result.get("thesis_health") or {}).get("state") == "HEALTHY"
    )
    result["canonical_dependency_status"] = dependency_status
    result["canonical_identity"] = identity
    return result


def _transition_parent(
    *,
    generation_row: Mapping[str, Any],
    qualification: Mapping[str, Any] | None,
    prior: Mapping[str, Any],
    evidence_index: Mapping[tuple[str, str], Mapping[str, Any]],
    current_htf_by_symbol: Mapping[str, Mapping[str, Any]] | None,
    evaluated_at: datetime,
) -> dict[str, Any]:
    row = _base(generation_row=generation_row, evaluated_at=evaluated_at)
    for field in (
        "thesis_id",
        "lane",
        "root_generation_id",
        "origin_market_context_id",
        "thesis_invalidation",
        "thesis_invalidation_frozen",
        "thesis_started_at",
        "thesis_confirmed_at",
        "execution_attempt_count",
        "successful_reentry_count",
        "last_execution_generation_id",
        "execution_failed_generation_id",
        "execution_failed_at",
    ):
        row[field] = prior.get(field)

    row["market_context_id"] = (
        (qualification or {}).get("market_context_id")
        or generation_row.get("market_context_id")
        or prior.get("market_context_id")
    )
    row["thesis_invalidated_at"] = prior.get("thesis_invalidated_at")
    row["fresh_generation_required"] = bool(prior.get("fresh_generation_required"))
    row["reentry_eligible"] = bool(prior.get("reentry_eligible"))
    row["reentry_reason"] = prior.get("reentry_reason")
    row["stale_generation_reuse_blocked"] = False
    row["new_thesis_required"] = bool(prior.get("new_thesis_required"))
    row["qualification_status"] = (qualification or {}).get("qualification_status")
    row["qualification_pass"] = (qualification or {}).get("qualification_pass") is True

    # Terminal parent thesis never resurrects implicitly. A future independent
    # thesis must receive a new thesis_id through an explicit later policy.
    if str(prior.get("thesis_state") or "") == "INVALID":
        row["thesis_state"] = "INVALID"
        row["reentry_eligible"] = False
        row["fresh_generation_required"] = True
        row["new_thesis_required"] = True
        row["thesis_health"] = dict(prior.get("thesis_health") or {})
        row["reason_codes"] = ["PARENT_THESIS_ALREADY_TERMINAL_NEW_THESIS_REQUIRED"]
        row["generation_id"] = None
        return row

    current_generation = _current_generation(generation_row)
    current_generation_id = (
        str(current_generation.get("generation_id") or "")
        if current_generation
        else ""
    )
    symbol = str(row.get("symbol") or "")
    oid = str(row.get("opportunity_id") or "")
    packet, packet_source = _htf_packet(
        symbol=symbol,
        opportunity_id=oid,
        generation_id=current_generation_id or None,
        market_context_id=str(generation_row.get("market_context_id") or "") or None,
        evidence_index=evidence_index,
        current_htf_by_symbol=current_htf_by_symbol,
    )
    health = _thesis_health(
        parent=prior,
        htf_packet=packet,
        current_reference=generation_row.get("entry_reference_observed"),
        evaluated_at=evaluated_at,
    )
    health["source"] = packet_source
    row["thesis_health"] = health

    if health.get("confirmed_invalid") is True:
        row["thesis_state"] = "INVALID"
        row["thesis_invalidated_at"] = _iso(evaluated_at)
        row["generation_id"] = None
        row["reentry_eligible"] = False
        row["fresh_generation_required"] = True
        row["new_thesis_required"] = True
        row["reason_codes"] = [
            "LANE_NATIVE_PARENT_THESIS_INVALIDATED",
            "NO_REENTRY_FROM_TERMINAL_PARENT_THESIS",
        ]
        return row

    lifecycle = str(generation_row.get("lifecycle_state") or "")
    terminal = _last_terminal_generation(generation_row)

    # A price breach without causal close confirmation degrades the thesis and
    # blocks re-entry. It does not terminate the parent.
    if health.get("state") == "DEGRADED":
        row["thesis_state"] = "DEGRADED"
        row["generation_id"] = current_generation_id or None
        row["reentry_eligible"] = False
        row["fresh_generation_required"] = True
        row["reentry_reason"] = "AWAIT_LANE_NATIVE_HTF_CLOSE_CONFIRMATION"
        row["reason_codes"] = ["PARENT_THESIS_DEGRADED_NOT_TERMINAL"]
        return row

    if health.get("state") != "HEALTHY":
        row["thesis_state"] = "WAIT_ENTRY"
        row["generation_id"] = current_generation_id or None
        row["reentry_eligible"] = False
        row["fresh_generation_required"] = bool(prior.get("fresh_generation_required"))
        row["reentry_reason"] = "WAIT_EXACT_CAUSAL_PARENT_THESIS_EVIDENCE"
        row["reason_codes"] = ["PARENT_THESIS_CURRENT_HTF_EVIDENCE_NOT_CONFIRMED"]
        return row

    failure_states = {
        "WAIT_REQUALIFICATION",
        "WAIT_REBASE_CANDIDATE",
        "WAIT_RETEST_CANDIDATE",
        # Phase-4 legacy 15M thesis failure is execution-scale for MEDIUM/SWING.
        "THESIS_INVALIDATED_RESEARCH",
    }
    if lifecycle in failure_states and not current_generation:
        failed_id = str((terminal or {}).get("generation_id") or prior.get("generation_id") or prior.get("last_execution_generation_id") or "")
        row["thesis_state"] = "EXECUTION_FAILED_WAIT_REENTRY"
        row["generation_id"] = None
        row["last_execution_generation_id"] = failed_id or row.get("last_execution_generation_id")
        row["execution_failed_generation_id"] = failed_id or None
        row["execution_failed_at"] = (
            (terminal or {}).get("terminal_at")
            or prior.get("execution_failed_at")
            or _iso(evaluated_at)
        )
        row["fresh_generation_required"] = True
        row["reentry_eligible"] = health.get("state") == "HEALTHY"
        row["reentry_reason"] = (
            "PARENT_THESIS_HEALTHY_REQUIRE_FRESH_CAUSAL_GENERATION"
            if row["reentry_eligible"]
            else "PARENT_THESIS_CURRENT_HTF_NOT_CONFIRMED"
        )
        row["reason_codes"] = [
            "CHILD_EXECUTION_FAILED_PARENT_THESIS_PRESERVED",
            "FRESH_GENERATION_REQUIRED_FOR_REENTRY",
        ]
        if lifecycle == "THESIS_INVALIDATED_RESEARCH":
            row["reason_codes"].append(
                "LEGACY_15M_THESIS_FAILURE_NOT_PARENT_HTF_INVALIDATION"
            )
        return row

    if current_generation:
        row["generation_id"] = current_generation_id
        prior_failed_id = str(prior.get("execution_failed_generation_id") or "")
        was_waiting = str(prior.get("thesis_state") or "") in {
            "EXECUTION_FAILED_WAIT_REENTRY",
            "DEGRADED",
            "WAIT_ENTRY",
        }

        if prior_failed_id and current_generation_id == prior_failed_id:
            row["thesis_state"] = "EXECUTION_FAILED_WAIT_REENTRY"
            row["fresh_generation_required"] = True
            row["reentry_eligible"] = False
            row["stale_generation_reuse_blocked"] = True
            row["reentry_reason"] = "STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN"
            row["reason_codes"] = [
                "STALE_GENERATION_REUSE_BLOCKED",
                "FRESH_GENERATION_REQUIRED_FOR_REENTRY",
            ]
            return row

        q_gid = str((qualification or {}).get("generation_id") or "")
        q_lane = str((qualification or {}).get("lane") or "").upper()
        q_market_context_id = str((qualification or {}).get("market_context_id") or "")
        generation_market_context_id = str(generation_row.get("market_context_id") or "")
        exact_current_qualification = bool(
            qualification
            and q_gid == current_generation_id
            and q_lane == str(prior.get("lane") or "").upper()
            and q_market_context_id
            and q_market_context_id == generation_market_context_id
        )
        if not exact_current_qualification:
            row["thesis_state"] = "WAIT_ENTRY"
            row["fresh_generation_required"] = bool(prior_failed_id)
            row["reentry_eligible"] = False
            row["reentry_reason"] = "WAIT_EXACT_CURRENT_GENERATION_QUALIFICATION"
            row["reason_codes"] = ["CURRENT_CHILD_GENERATION_NOT_EXACTLY_QUALIFIED"]
            return row

        if (qualification or {}).get("qualification_pass") is not True:
            row["thesis_state"] = "WAIT_ENTRY"
            row["fresh_generation_required"] = bool(prior_failed_id)
            row["reentry_eligible"] = False
            row["reentry_reason"] = "CURRENT_FRESH_GENERATION_WAIT_ENTRY_GATES"
            row["reason_codes"] = ["PARENT_THESIS_HEALTHY_CHILD_WAIT_ENTRY"]
            return row

        row["thesis_state"] = "ACTIVE"
        row["fresh_generation_required"] = False
        row["reentry_eligible"] = False
        row["reentry_reason"] = None
        row["last_execution_generation_id"] = current_generation_id
        if was_waiting and current_generation_id != str(prior.get("generation_id") or ""):
            row["successful_reentry_count"] = int(prior.get("successful_reentry_count") or 0) + 1
            row["execution_attempt_count"] = int(prior.get("execution_attempt_count") or 0) + 1
            row["reason_codes"] = [
                "FRESH_CHILD_EXECUTION_REENTRY_ACCEPTED",
                "PARENT_THESIS_ID_PRESERVED",
            ]
        else:
            row["execution_attempt_count"] = max(
                1,
                int(prior.get("execution_attempt_count") or 0),
            )
            row["reason_codes"] = ["PARENT_THESIS_ACTIVE_CHILD_EXECUTION_ACTIVE"]
        return row

    # Parent is structurally intact but no active child exists and no explicit
    # execution terminal state was available.
    row["generation_id"] = None
    row["thesis_state"] = "CONFIRMED" if health.get("state") == "HEALTHY" else "WAIT_ENTRY"
    row["reentry_eligible"] = False
    row["fresh_generation_required"] = bool(prior.get("fresh_generation_required"))
    row["reentry_reason"] = "WAIT_FRESH_CHILD_GENERATION"
    row["reason_codes"] = ["PARENT_THESIS_PERSISTENT_NO_ACTIVE_CHILD"]
    return row


def build_parent_thesis_registry(
    *,
    generation_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    qualification_evidence_state: Mapping[str, Any] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    current_htf_by_symbol: Mapping[str, Mapping[str, Any]] | None = None,
    evaluated_at: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(generation_state.get("model") or "") != GENERATION_MODEL:
        raise ValueError("PARENT_THESIS_GENERATION_MODEL_MISMATCH")
    if str(qualification_state.get("model") or "") != QUALIFICATION_MODEL:
        raise ValueError("PARENT_THESIS_QUALIFICATION_MODEL_MISMATCH")
    if qualification_evidence_state is None:
        raise ValueError("PARENT_THESIS_EVIDENCE_REQUIRED")
    if str(qualification_evidence_state.get("model") or "") != EVIDENCE_MODEL:
        raise ValueError("PARENT_THESIS_EVIDENCE_MODEL_MISMATCH")

    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    source_time = _parse_dt(generation_state.get("evaluated_at"))
    qualification_time = _parse_dt(qualification_state.get("evaluated_at"))
    evidence_time = _parse_dt(qualification_evidence_state.get("evaluated_at"))
    if source_time is None or qualification_time is None or evidence_time is None:
        raise ValueError("PARENT_THESIS_UPSTREAM_TIME_MISSING")
    for label, stamp in (
        ("GENERATION", source_time),
        ("QUALIFICATION", qualification_time),
        ("EVIDENCE", evidence_time),
    ):
        age = (now - stamp).total_seconds()
        if age < -1.0:
            raise ValueError(f"PARENT_THESIS_{label}_FROM_FUTURE")
        if age > float(upstream_max_age_minutes) * 60.0:
            raise ValueError(f"PARENT_THESIS_{label}_STALE")

    generation_rows = [
        dict(row)
        for row in generation_state.get("contexts") or []
        if isinstance(row, Mapping)
    ]
    generation_index: dict[str, dict[str, Any]] = {}
    for row in generation_rows:
        oid = str(row.get("opportunity_id") or "")
        if not oid:
            raise ValueError("PARENT_THESIS_OPPORTUNITY_ID_MISSING")
        if oid in generation_index:
            raise ValueError("PARENT_THESIS_GENERATION_OPPORTUNITY_DUPLICATE")
        generation_index[oid] = row

    qualification_index = _qualification_index(qualification_state)
    evidence_index = _evidence_index(qualification_evidence_state)
    prior_index = _prior_index(prior_state)

    active_oids = set(generation_index)
    # Persist existing parent theses only while the upstream opportunity still
    # exists. No orphan parent campaign is carried after upstream removal.
    candidate_oids = sorted(active_oids)

    contexts: list[dict[str, Any]] = []
    for oid in candidate_oids:
        generation_row = generation_index[oid]
        qualification = qualification_index.get(oid)
        prior = prior_index.get(oid)

        if prior:
            current = _transition_parent(
                generation_row=generation_row,
                qualification=qualification,
                prior=prior,
                evidence_index=evidence_index,
                current_htf_by_symbol=current_htf_by_symbol,
                evaluated_at=now,
            )
            contexts.append(_decorate_canonical_dependency(current))
            continue

        if not isinstance(qualification, Mapping):
            continue
        opened = _open_parent(
            generation_row=generation_row,
            qualification=qualification,
            evidence_index=evidence_index,
            current_htf_by_symbol=current_htf_by_symbol,
            evaluated_at=now,
        )
        if opened is not None:
            contexts.append(_decorate_canonical_dependency(opened))

    contexts.sort(key=lambda row: (str(row.get("symbol") or ""), str(row.get("opportunity_id") or "")))
    state_counts = Counter(str(row.get("thesis_state") or "UNKNOWN") for row in contexts)
    dependency_counts = Counter(
        str(row.get("canonical_dependency_status") or "UNKNOWN")
        for row in contexts
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "upstream": {
            "generation_model": GENERATION_MODEL,
            "generation_evaluated_at": _iso(source_time),
            "qualification_model": QUALIFICATION_MODEL,
            "qualification_evaluated_at": _iso(qualification_time),
            "evidence_model": EVIDENCE_MODEL if qualification_evidence_state is not None else None,
        },
        "counts": {
            "parent_theses": len(contexts),
            "states": dict(sorted(state_counts.items())),
            "active": sum(row.get("thesis_state") == "ACTIVE" for row in contexts),
            "execution_failed_wait_reentry": sum(
                row.get("thesis_state") == "EXECUTION_FAILED_WAIT_REENTRY"
                for row in contexts
            ),
            "invalid": sum(row.get("thesis_state") == "INVALID" for row in contexts),
            "canonical_parent_eligible": sum(
                row.get("canonical_parent_eligible") is True for row in contexts
            ),
            "canonical_dependency_statuses": dict(sorted(dependency_counts.items())),
        },
        "identity_contract": "THESIS_ID_PERSISTS_ACROSS_FRESH_CHILD_GENERATIONS",
        "reentry_contract": "EXECUTION_FAILURE_REQUIRES_FRESH_GENERATION",
        "terminal_contract": "PARENT_INVALID_ONLY_ON_LANE_NATIVE_HTF_CLOSE_CONFIRMATION",
        "legacy_phase4_15m_thesis_semantics": "EXECUTION_SCALE_ONLY_FOR_MEDIUM_SWING_PARENT",
        "stop_widening": "FORBIDDEN",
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


def _signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    health = row.get("thesis_health") if isinstance(row.get("thesis_health"), Mapping) else {}
    return (
        row.get("thesis_id"),
        row.get("thesis_state"),
        row.get("generation_id"),
        row.get("execution_failed_generation_id"),
        row.get("successful_reentry_count"),
        health.get("state"),
        health.get("latest_close"),
        tuple(row.get("reason_codes") or []),
    )


def classify_parent_thesis_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = _prior_index(prior_state)
    events: list[dict[str, Any]] = []
    for row in current_state.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        oid = str(row.get("opportunity_id") or "")
        old = prior.get(oid)
        if old is None:
            event = "PARENT_THESIS_INITIALIZED"
        elif _signature(old) == _signature(row):
            continue
        elif row.get("thesis_state") == "INVALID":
            event = "PARENT_THESIS_INVALIDATED"
        elif row.get("thesis_state") == "EXECUTION_FAILED_WAIT_REENTRY":
            event = "EXECUTION_FAILED_PARENT_THESIS_ALIVE"
        elif (
            row.get("thesis_state") == "ACTIVE"
            and int(row.get("successful_reentry_count") or 0)
            > int(old.get("successful_reentry_count") or 0)
        ):
            event = "FRESH_CHILD_EXECUTION_REENTRY_OPENED"
        elif row.get("thesis_state") == "DEGRADED":
            event = "PARENT_THESIS_DEGRADED"
        else:
            event = "PARENT_THESIS_STATE_CHANGED"
        events.append({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "event": event,
            "observed_at": current_state.get("evaluated_at"),
            "opportunity_id": oid,
            "thesis_id": row.get("thesis_id"),
            "lane": row.get("lane"),
            "generation_id": row.get("generation_id"),
            "thesis_state": row.get("thesis_state"),
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        })
    return events


# L4, observational-only lane pattern read model. FAST has no parent thesis.
# This deliberately does not feed _open_parent/_transition_parent or READY.
# Every lane owns its evidence; a failed FAST 1H pattern cannot invalidate
# an independent 1D/4H SWING pattern or reuse another generation.
LANE_PATTERN_SOURCE_TIMEFRAMES_V1 = {
    "FAST": ("15m", "1h"),
    "MEDIUM": ("4h", "1h"),
    "SWING": ("1d", "4h"),
}
_LANE_PATTERN_STATUSES = frozenset(
    {"FORMING", "CONFIRMED", "FAILED", "UNAVAILABLE"}
)
_LANE_PATTERN_DIRECTIONS = frozenset(
    {"BULLISH", "BEARISH", "UNRESOLVED"}
)
_LANE_PATTERN_LABELS = frozenset({
    "DOUBLE_BOTTOM", "DOUBLE_TOP", "BULLISH_FLAG", "BEARISH_FLAG",
    "ASCENDING_TRIANGLE", "DESCENDING_TRIANGLE", "FALLING_WEDGE",
    "RISING_WEDGE", "INVERSE_HEAD_AND_SHOULDERS", "HEAD_AND_SHOULDERS",
    "CUP_AND_HANDLE", "BEARISH_PENNANT", "SYMMETRICAL_TRIANGLE",
    "SYMMETRICAL_PENNANT",
})


def build_lane_pattern_confluence_watch_v1(
    *,
    native_htf: Mapping[str, Any],
    opportunity_id: str,
    market_context_id: str,
    episode_index: int,
    symbol: str,
    market_data_as_of: Any,
    evaluated_at: Any,
    generation_id: str | None = None,
    fast_15m: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Read-only three-lane evidence with strict current-source identity.

    Missing FAST 15m detector data remains PARTIAL, not an inferred signal.
    No lane is allowed to mutate another lane's thesis, owner or READY.
    """
    from screener_v33.spot_v4.native_htf_structure_v1 import MODEL as NATIVE_MODEL

    now = _parse_dt(evaluated_at)
    source_asof = _parse_dt(market_data_as_of)
    context = native_htf if isinstance(native_htf, Mapping) else {}
    observed = _parse_dt(context.get("market_data_as_of"))
    normalized_symbol = str(symbol or "").upper().strip()
    source_symbol = str(context.get("symbol") or "").upper().strip()
    oid = str(opportunity_id or "").strip()
    mcid = str(market_context_id or "").strip()
    base: dict[str, Any] = {
        "model": "SPOT_V4_THREE_LANE_PATTERN_CONFLUENCE_WATCH_V1",
        "schema_version": "1.0.0",
        "status": "WAIT_CAUSAL_SOURCE",
        "symbol": normalized_symbol or None,
        "opportunity_id": oid or None,
        "market_context_id": mcid or None,
        "episode_index": episode_index,
        "generation_id": generation_id,
        "market_data_as_of": _iso(source_asof),
        "evaluated_at": _iso(now),
        "lanes": {},
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "stage_carryover_authorized": False,
        "single_canonical_owner_preserved": True,
    }
    if (
        not oid or not mcid or not normalized_symbol
        or not isinstance(episode_index, int) or isinstance(episode_index, bool)
        or episode_index < 1
        or not isinstance(generation_id, (str, type(None)))
        or context.get("model") != NATIVE_MODEL
        or source_symbol != normalized_symbol
        or context.get("status") != "PASS"
        or context.get("complete") is not True
        or context.get("causal_boundary_verified") is not True
        or source_asof is None or observed != source_asof or now is None
        or source_asof > now or (now - source_asof).total_seconds() > 900
    ):
        base["reason"] = "MISSING_STALE_OR_IDENTITY_MISMATCH_NATIVE_SOURCE"
        return base

    frames = context.get("timeframes")
    if not isinstance(frames, Mapping):
        base["reason"] = "NATIVE_TIMEFRAMES_UNAVAILABLE"
        return base

    # A separate 15m packet must prove the same exact opportunity episode and
    # market-context identity. Never borrow 1h evidence to fill a missing 15m.
    # The native HTF contract owns 1h/4h/1d only. FAST 15m must originate
    # from the distinct, current-episode signed 15m packet below; accepting an
    # embedded HTF["15m"] would bypass exact opportunity/market-context/episode
    # matching and could mislabel a stale 15m pattern as a current FAST trigger.
    # Missing 15m stays FAST PARTIAL; unaffected MEDIUM/SWING evidence survives.
    frames = {tf: value for tf, value in frames.items() if tf != "15m"}
    fast_error = None
    if fast_15m is not None:
        from screener_v33.spot_v4.native_htf_structure_v1 import (
            FAST_15M_PATTERN_MODEL_V1,
        )
        packet = fast_15m if isinstance(fast_15m, Mapping) else {}
        if (
            packet.get("model") != FAST_15M_PATTERN_MODEL_V1
            or packet.get("status") != "PASS_FAST_15M_WATCH_ONLY"
            or packet.get("decision_authority") != "NONE"
            or packet.get("execution_effect") != "NONE"
            or packet.get("ready_mutation") is not False
            or packet.get("paper_mutation") is not False
            or packet.get("be_mutation") is not False
            or packet.get("telegram_mutation") is not False
            or packet.get("live_order_change") is not False
            or packet.get("causal_boundary_verified") is not True
            or str(packet.get("symbol") or "").upper() != normalized_symbol
            or str(packet.get("opportunity_id") or "") != oid
            or str(packet.get("market_context_id") or "") != mcid
            or packet.get("episode_index") != episode_index
            or _parse_dt(packet.get("market_data_as_of")) != source_asof
            or not isinstance(packet.get("snapshot"), Mapping)
        ):
            fast_error = "15m:INVALID_FAST_SOURCE_OR_EXACT_IDENTITY"
        else:
            frames["15m"] = packet["snapshot"]

    for lane, timeframes in LANE_PATTERN_SOURCE_TIMEFRAMES_V1.items():
        lane_rows = []
        missing = []
        for tf in timeframes:
            if tf == "15m" and fast_error:
                missing.append(fast_error)
                continue
            packet = frames.get(tf)
            if not isinstance(packet, Mapping):
                missing.append(tf + ":DATA_UNAVAILABLE")
                continue
            cutoff = _parse_dt(packet.get("closed_bar_cutoff"))
            patterns = packet.get("pattern_evidence")
            if (
                packet.get("status") != "PASS"
                or packet.get("causal_boundary_verified") is not True
                or cutoff is None or cutoff > source_asof
                or not isinstance(patterns, Mapping)
            ):
                missing.append(tf + ":INVALID_OR_FUTURE_CLOSED_BAR")
                continue
            tf_rows = []
            valid = True
            for label, item in sorted(patterns.items()):
                if not isinstance(item, Mapping):
                    valid = False
                    break
                evidence_close = _parse_dt(item.get("source_close_time"))
                state = item.get("pattern_status")
                direction = item.get("direction")
                confirmation = _parse_dt(item.get("confirmation_close_time"))
                pivot_confirmed = _parse_dt(item.get("pivot_confirmation_time"))
                anchors = item.get("pivot_anchors")
                anchor_times_valid = (
                    isinstance(anchors, list)
                    and all(
                        isinstance(anchor, Mapping)
                        and _parse_dt(anchor.get("confirmed_at")) is not None
                        and _parse_dt(anchor["confirmed_at"]) <= cutoff
                        and (
                            pivot_confirmed is None
                            or _parse_dt(anchor["confirmed_at"]) <= pivot_confirmed
                        )
                        for anchor in anchors
                    )
                )
                if (
                    item.get("pattern_label") != label
                    or item.get("timeframe") != tf
                    or item.get("causal_boundary_verified") is not True
                    or item.get("decision_authority") != "NONE"
                    or item.get("ready_mutation") is not False
                    or evidence_close != cutoff
                    or label not in _LANE_PATTERN_LABELS
                    or state not in _LANE_PATTERN_STATUSES
                    or direction not in _LANE_PATTERN_DIRECTIONS
                    or (pivot_confirmed is not None and pivot_confirmed > cutoff)
                    or (anchors is not None and not anchor_times_valid)
                    or (state == "CONFIRMED" and (
                        pivot_confirmed is None
                        or not anchor_times_valid
                        or not anchors
                        or confirmation is None
                        or confirmation > cutoff
                        or direction == "UNRESOLVED"
                        or (
                            label in ("SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT")
                            and item.get("breakout_direction") != direction
                        )
                    ))
                ):
                    valid = False
                    break
                tf_rows.append({
                    "label": label,
                    "timeframe": tf,
                    "pattern_status": state,
                    "direction": direction,
                    "source_close_time": _iso(cutoff),
                    "confirmation_close_time": _iso(confirmation),
                })
            if not valid or len(tf_rows) != 14:
                missing.append(tf + ":PATTERN_PROVENANCE_UNVERIFIED")
                continue
            lane_rows.extend(tf_rows)
        base["lanes"][lane] = {
            "status": "PASS_OBSERVATIONAL" if not missing else "PARTIAL",
            "timeframes_required": list(timeframes),
            "missing_or_invalid": missing,
            "patterns": lane_rows,
            # PASS_OBSERVATIONAL attests source validity, NOT confirmation of
            # a native 15m entry pattern or canonical READY authorization.
            # Keep timeframe-specific counts to prevent a 1h pattern from
            # masquerading as a confirmed FAST 15m trigger.
            "confirmation_by_timeframe": {
                tf: {
                    "source_status": (
                        "DATA_UNAVAILABLE"
                        if any(reason.startswith(tf + ":") for reason in missing)
                        else "CAUSALLY_VERIFIED"
                    ),
                    "confirmed_bullish": sum(
                        item["pattern_status"] == "CONFIRMED"
                        and item["direction"] == "BULLISH"
                        for item in lane_rows if item["timeframe"] == tf
                    ),
                    "confirmed_bearish_risk_watch": sum(
                        item["pattern_status"] == "CONFIRMED"
                        and item["direction"] == "BEARISH"
                        for item in lane_rows if item["timeframe"] == tf
                    ),
                    "forming": sum(
                        item["pattern_status"] == "FORMING"
                        for item in lane_rows if item["timeframe"] == tf
                    ),
                }
                for tf in timeframes
            },
            "confirmed_bullish": sum(
                x["pattern_status"] == "CONFIRMED" and x["direction"] == "BULLISH"
                for x in lane_rows
            ),
            "confirmed_bearish_risk_watch": sum(
                x["pattern_status"] == "CONFIRMED" and x["direction"] == "BEARISH"
                for x in lane_rows
            ),
            "canonical_ready_authorized": False,
            "cross_lane_invalidation": False,
        }
    base["status"] = (
        "PASS_ALL_LANES_WATCH_ONLY"
        if all(v["status"] == "PASS_OBSERVATIONAL" for v in base["lanes"].values())
        else "PARTIAL_LANE_PATTERN_WATCH_ONLY"
    )
    return base


def attest_three_lane_parent_child_watch_v1(
    *,
    pattern_watch: Mapping[str, Any],
    parent_state: Mapping[str, Any],
    generation_state: Mapping[str, Any],
    evaluated_at: Any,
) -> dict[str, Any]:
    """Pure L4 cross-lane attestation, without a second canonical owner.

    This *never* approves READY/entry. An active MEDIUM/SWING parent only
    earns a contextual exact-child match when source IDs, freshness,
    frozen thesis, and Generation all agree; FAST is watch-only.
    """
    now = _parse_dt(evaluated_at)
    observed = _parse_dt(pattern_watch.get("evaluated_at"))
    pa = _parse_dt(parent_state.get("evaluated_at"))
    ga = _parse_dt(generation_state.get("evaluated_at"))
    safe = {
        "model": "SPOT_V4_L4_THREE_LANE_PARENT_CHILD_ATTESTATION_WATCH_V1",
        "schema_version": "1.0.0",
        "status": "WAIT_SOURCE_PROVENANCE",
        "symbol": pattern_watch.get("symbol"),
        "lanes": {},
        "canonical_owner_status": "NOT_ATTESTED",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if (
        pattern_watch.get("model") != "SPOT_V4_THREE_LANE_PATTERN_CONFLUENCE_WATCH_V1"
        or pattern_watch.get("status") not in {
            "PASS_ALL_LANES_WATCH_ONLY", "PARTIAL_LANE_PATTERN_WATCH_ONLY"
        }
        or pattern_watch.get("decision_authority") != "NONE"
        or pattern_watch.get("ready_mutation") is not False
        or parent_state.get("model") != MODEL
        or parent_state.get("ready_mutation") is not False
        or parent_state.get("be_mutation") is not False
        or generation_state.get("model") != GENERATION_MODEL
        or generation_state.get("ready_mutation", False) is not False
        or generation_state.get("live_order_change", False) is not False
        or not isinstance(parent_state.get("contexts"), list)
        or not isinstance(generation_state.get("contexts"), list)
        or not isinstance(pattern_watch.get("lanes"), Mapping)
        or not all(x in pattern_watch["lanes"] for x in ("FAST", "MEDIUM", "SWING"))
        or now is None
        or any(t is None or t > now or (now - t).total_seconds() > 900
               for t in (observed, pa, ga))
    ):
        safe["reason"] = "MISSING_OR_STALE_SOURCE"
        return safe
    symbol = str(pattern_watch.get("symbol") or "")
    oid = str(pattern_watch.get("opportunity_id") or "")
    mcid = str(pattern_watch.get("market_context_id") or "")
    gid = str(pattern_watch.get("generation_id") or "")
    if not symbol or not oid or not mcid or not gid:
        safe["reason"] = "EXACT_CURRENT_GENERATION_IDENTITY_REQUIRED"
        return safe
    parents = [
        r for r in parent_state.get("contexts", [])
        if isinstance(r, Mapping)
        and str(r.get("symbol") or "") == symbol
        and str(r.get("opportunity_id") or "") == oid
        and r.get("lane") in PARENT_LANES
    ]
    generations = [
        r for r in generation_state.get("contexts", [])
        if isinstance(r, Mapping)
        and str(r.get("symbol") or "") == symbol
        and str(r.get("opportunity_id") or "") == oid
        and str(r.get("market_context_id") or "") == mcid
        and isinstance(r.get("generation"), Mapping)
        and r["generation"].get("generation_id") == gid
        and r.get("generation_alive") is True
    ]
    active_claims = [
        r for r in parent_state.get("contexts", [])
        if isinstance(r, Mapping) and r.get("symbol") == symbol
        and r.get("thesis_state") == "ACTIVE"
        and r.get("canonical_parent_eligible") is True
    ]
    conflicting = len(active_claims) > 1 or len(generations) != 1
    safe["lanes"]["FAST"] = {
        "status": "OBSERVATION_ONLY_NO_PARENT", "ready_authorized": False,
        "pattern_status": pattern_watch["lanes"]["FAST"].get("status"),
    }
    for lane in ("MEDIUM", "SWING"):
        matches = [r for r in parents if r.get("lane") == lane]
        state = "WAIT_PARENT_CURRENT"
        reason = "MISSING_OR_MULTIPLE_PARENT_THESIS"
        parent_id = None
        if len(matches) == 1:
            r = matches[0]
            parent_id = r.get("thesis_id")
            ident = r.get("canonical_identity") or {}
            invalidation = r.get("thesis_invalidation")
            invalidation = invalidation if isinstance(invalidation, Mapping) else {}
            anchor = invalidation.get("anchor")
            native_tf = "1h" if lane == "MEDIUM" else "4h"
            close_at = _parse_dt((r.get("thesis_health") or {}).get("closed_bar_cutoff"))
            exactly_current = (
                not conflicting and r.get("thesis_state") == "ACTIVE"
                and r.get("canonical_parent_eligible") is True
                and r.get("generation_id") == gid
                and r.get("market_context_id") == mcid
                and ident.get("opportunity_id") == oid
                and ident.get("generation_id") == gid
                and ident.get("market_context_id") == mcid
                and ident.get("lane") == lane
                and ident.get("thesis_id") == parent_id
                and bool(parent_id)
                and r.get("thesis_invalidation_frozen") is True
                and invalidation.get("scope") == "THESIS"
                and invalidation.get("timeframe") == native_tf
                and isinstance(anchor, Mapping)
                and anchor.get("timeframe") == native_tf
                and r.get("fresh_generation_required") is not True
                and r.get("stale_generation_reuse_blocked") is not True
                and r.get("new_thesis_required") is not True
                and (r.get("thesis_health") or {}).get("state") == "HEALTHY"
                and close_at is not None and close_at <= observed
            )
            if exactly_current:
                state = "EXACT_PARENT_CHILD_CONTEXT_WATCH_ONLY"
                reason = "IDENTITY_AND_HTF_CONFIRMED_OBSERVATION"
            else:
                reason = (
                    "OWNER_COLLISION_OR_GENERATION_MISMATCH" if conflicting
                    else "PARENT_NOT_ACTIVE_OR_NOT_EXACTLY_CURRENT"
                )
        safe["lanes"][lane] = {
            "status": state, "reason": reason, "thesis_id": parent_id,
            "pattern_status": pattern_watch["lanes"][lane].get("status"),
            "ready_authorized": False,
        }
    safe["status"] = (
        "PASS_CONTEXTUAL_WATCH_ONLY"
        if any(safe["lanes"][x]["status"] == "EXACT_PARENT_CHILD_CONTEXT_WATCH_ONLY"
               for x in ("MEDIUM", "SWING"))
        else "WAIT_PARENT_CHILD_CURRENT"
    )
    safe["canonical_owner_status"] = (
        "MULTIPLE_ACTIVE_PARENT_CLAIMS_BLOCKED" if len(active_claims) > 1
        else "NOT_ATTESTED"
    )
    return safe


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "PARENT_LANES",
    "PARENT_STATES",
    "DECISION_AUTHORITY",
    "CANONICAL_DEPENDENCY",
    "CANONICAL_CONSUMER_GATE",
    "build_parent_thesis_registry",
    "classify_parent_thesis_changes",
    "build_lane_pattern_confluence_watch_v1",
    "attest_three_lane_parent_child_watch_v1",
]
