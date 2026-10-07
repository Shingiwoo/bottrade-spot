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
]
