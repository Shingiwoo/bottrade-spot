from __future__ import annotations

"""Canonical Sonar -> Generation request contract for FAST.

This module is intentionally request-only.  It does not create or mutate a
Generation, Entry Policy, Qualification, Canonical READY, PAPER signal,
Telegram message, BE state, or LIVE order.

A request can become ready only when the current actionable Sonar decision,
the current active FAST Strength episode, and one existing Unified Opportunity
bind by exact episode provenance.  Symbol-only fallback is forbidden.
"""

from collections import Counter
from datetime import UTC, datetime
import hashlib
from typing import Any, Mapping

MODEL = "SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_MODELS = {
    "SPOT_V4_SONAR_ENTRY_DECISION_V1",
    "SPOT_V4_SONAR_ENTRY_DECISION_V1_FRESH_REGISTRY",
}
FAST_STRENGTH_MODEL = "SPOT_V4_FAST_STRENGTH_INGRESS_V1"
OPPORTUNITY_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"

ACTIONABLE_ACTIONS = {"DIRECT_ENTRY", "BREAKOUT_CONFIRMATION"}
PROHIBITED_STAGES = {"VERTICAL_CHASE", "FAILED_RECLAIM", "POST_EXPANSION_RETEST"}

WAIT_NOT_ACTIONABLE = "WAIT_NOT_ACTIONABLE"
WAIT_OPPORTUNITY_BINDING = "WAIT_OPPORTUNITY_BINDING"
WAIT_EPISODE_IDENTITY = "WAIT_EPISODE_IDENTITY"
WAIT_STALE = "WAIT_STALE"
GENERATION_REQUEST_READY = "GENERATION_REQUEST_READY"
GENERATION_REQUEST_CONSUMED = "GENERATION_REQUEST_CONSUMED"
SUPERSEDED = "SUPERSEDED"

ALLOWED_STATES = {
    WAIT_NOT_ACTIONABLE,
    WAIT_OPPORTUNITY_BINDING,
    WAIT_EPISODE_IDENTITY,
    WAIT_STALE,
    GENERATION_REQUEST_READY,
    GENERATION_REQUEST_CONSUMED,
    SUPERSEDED,
}

DEFAULT_DECISION_MAX_AGE_SECONDS = 120
DEFAULT_FAST_STRENGTH_MAX_AGE_SECONDS = 120
DEFAULT_OPPORTUNITY_MAX_AGE_SECONDS = 600
FUTURE_TOLERANCE_SECONDS = 5.0


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _iso(value: datetime | None = None) -> str:
    stamp = value or datetime.now(UTC)
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        stamp = value
    else:
        try:
            stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _age_seconds(value: Any, *, now: datetime) -> float | None:
    stamp = _parse_ts(value)
    if stamp is None:
        return None
    return (now - stamp).total_seconds()


def _symbol(value: Any) -> str:
    return str(value or "").strip().upper()


def _request_id(
    *,
    symbol: str,
    opportunity_id: str,
    fast_strength_episode_id: str,
    sonar_decision_id: str,
    sonar_action: str,
) -> str:
    raw = "|".join(
        (
            MODEL,
            symbol,
            opportunity_id,
            fast_strength_episode_id,
            sonar_decision_id,
            sonar_action,
        )
    ).encode("utf-8")
    return "SGR-" + hashlib.sha256(raw).hexdigest()[:24]


def _rows_by_symbol(payload: Mapping[str, Any] | None) -> dict[str, Mapping[str, Any]]:
    rows = _map(payload).get("rows") or []
    out: dict[str, Mapping[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        symbol = _symbol(row.get("symbol"))
        if symbol:
            out[symbol] = row
    return out


def _opportunities_by_symbol(
    payload: Mapping[str, Any] | None,
) -> dict[str, list[Mapping[str, Any]]]:
    rows = _map(payload).get("opportunities") or []
    out: dict[str, list[Mapping[str, Any]]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        symbol = _symbol(row.get("symbol"))
        if symbol:
            out.setdefault(symbol, []).append(row)
    return out


def _fast_episode_ids(opportunity: Mapping[str, Any]) -> set[str]:
    out: set[str] = set()
    for source in opportunity.get("source_provenance") or []:
        if not isinstance(source, Mapping):
            continue
        if str(source.get("source") or "").upper() != "FAST_STRENGTH":
            continue
        payload = _map(source.get("payload"))
        episode_id = str(payload.get("episode_id") or "")
        if episode_id:
            out.add(episode_id)
    return out


def _matching_opportunities(
    *,
    symbol: str,
    episode_id: str,
    opportunity_payload: Mapping[str, Any],
) -> list[Mapping[str, Any]]:
    return [
        row
        for row in _opportunities_by_symbol(opportunity_payload).get(symbol, [])
        if episode_id in _fast_episode_ids(row)
    ]


def _base_row(
    *,
    symbol: str,
    decision: Mapping[str, Any],
    now: datetime,
) -> dict[str, Any]:
    fast_ctx = _map(decision.get("fast_strength_context"))
    episode_id = str(
        decision.get("fast_strength_episode_id")
        or fast_ctx.get("episode_id")
        or ""
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "symbol": symbol,
        "state": WAIT_NOT_ACTIONABLE,
        "request_ready": False,
        "request_id": None,
        "opportunity_id": None,
        "generation_id": None,
        "market_context_id": None,
        "fast_strength_episode_id": episode_id or None,
        "sonar_decision_id": str(decision.get("decision_id") or "") or None,
        "sonar_decision_at": decision.get("decision_at"),
        "sonar_evaluated_at": decision.get("evaluated_at"),
        "sonar_action": str(decision.get("action") or "") or None,
        "sonar_entry_mode": decision.get("entry_mode"),
        "sonar_candidate_stage": decision.get("candidate_stage"),
        "sonar_decision_price": _map(decision.get("decision_snapshot")).get(
            "price_at_decision"
        ),
        "reason_codes": [],
        "identity_policy": {
            "symbol_only_join": False,
            "requires_exact_fast_strength_episode": True,
            "requires_existing_unified_opportunity": True,
            "request_identity": (
                "symbol+opportunity_id+fast_strength_episode_id+"
                "sonar_decision_id+sonar_action"
            ),
        },
        "creates_generation": False,
        "creates_ready": False,
        "creates_paper_signal": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _wait(row: dict[str, Any], state: str, *reasons: str) -> dict[str, Any]:
    if state not in ALLOWED_STATES:
        raise ValueError(f"SONAR_GENERATION_REQUEST_STATE_INVALID:{state}")
    row["state"] = state
    row["request_ready"] = False
    row["reason_codes"] = sorted({str(x) for x in reasons if str(x)})
    return row


def _classify(
    *,
    decision: Mapping[str, Any],
    strength: Mapping[str, Any] | None,
    opportunity_payload: Mapping[str, Any],
    now: datetime,
    decision_max_age_seconds: int,
    fast_strength_max_age_seconds: int,
    opportunity_max_age_seconds: int,
) -> dict[str, Any]:
    symbol = _symbol(decision.get("symbol"))
    row = _base_row(symbol=symbol, decision=decision, now=now)

    action = str(decision.get("action") or "")
    actionable = decision.get("actionable_entry_shadow") is True
    stage = str(decision.get("candidate_stage") or "")
    flow = _map(decision.get("flow"))
    episode_id = str(row.get("fast_strength_episode_id") or "")
    decision_id = str(row.get("sonar_decision_id") or "")

    decision_age = _age_seconds(decision.get("evaluated_at"), now=now)
    row["sonar_age_seconds"] = (
        round(float(decision_age), 3) if decision_age is not None else None
    )
    if decision_age is None:
        return _wait(row, WAIT_STALE, "SONAR_DECISION_TIMESTAMP_MISSING")
    if decision_age < -FUTURE_TOLERANCE_SECONDS:
        return _wait(row, WAIT_STALE, "SONAR_DECISION_FROM_FUTURE")
    if decision_age > float(decision_max_age_seconds):
        return _wait(row, WAIT_STALE, "SONAR_DECISION_STALE")

    if not decision_id:
        return _wait(row, WAIT_EPISODE_IDENTITY, "SONAR_DECISION_ID_MISSING")
    if action not in ACTIONABLE_ACTIONS or not actionable:
        return _wait(row, WAIT_NOT_ACTIONABLE, "SONAR_DECISION_NOT_ACTIONABLE")
    if stage in PROHIBITED_STAGES:
        return _wait(row, WAIT_NOT_ACTIONABLE, "SONAR_STAGE_NOT_ENTRYABLE")
    if flow.get("pass") is not True:
        return _wait(row, WAIT_NOT_ACTIONABLE, "SONAR_IMMEDIATE_FLOW_NOT_ACTIVE")
    if not episode_id:
        return _wait(row, WAIT_EPISODE_IDENTITY, "SONAR_FAST_STRENGTH_EPISODE_MISSING")

    current_strength = _map(strength)
    if not current_strength:
        return _wait(row, WAIT_EPISODE_IDENTITY, "FAST_STRENGTH_CURRENT_SYMBOL_MISSING")
    if current_strength.get("active") is not True:
        return _wait(row, WAIT_EPISODE_IDENTITY, "FAST_STRENGTH_CURRENT_EPISODE_INACTIVE")
    current_episode_id = str(current_strength.get("episode_id") or "")
    row["current_fast_strength_episode_id"] = current_episode_id or None
    if not current_episode_id:
        return _wait(row, WAIT_EPISODE_IDENTITY, "FAST_STRENGTH_CURRENT_EPISODE_ID_MISSING")
    if current_episode_id != episode_id:
        return _wait(row, WAIT_EPISODE_IDENTITY, "FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH")

    strength_age = _age_seconds(current_strength.get("observed_at"), now=now)
    row["fast_strength_age_seconds"] = (
        round(float(strength_age), 3) if strength_age is not None else None
    )
    if strength_age is None:
        return _wait(row, WAIT_STALE, "FAST_STRENGTH_TIMESTAMP_MISSING")
    if strength_age < -FUTURE_TOLERANCE_SECONDS:
        return _wait(row, WAIT_STALE, "FAST_STRENGTH_FROM_FUTURE")
    if strength_age > float(fast_strength_max_age_seconds):
        return _wait(row, WAIT_STALE, "FAST_STRENGTH_STALE")

    episode_started = _parse_ts(current_strength.get("episode_started_at"))
    decision_at = _parse_ts(decision.get("evaluated_at"))
    if episode_started is None:
        return _wait(row, WAIT_EPISODE_IDENTITY, "FAST_STRENGTH_EPISODE_STARTED_AT_MISSING")
    if decision_at is not None and episode_started > decision_at:
        return _wait(row, WAIT_EPISODE_IDENTITY, "SONAR_DECISION_PRECEDES_FAST_STRENGTH_EPISODE")

    opportunity_age = _age_seconds(opportunity_payload.get("evaluated_at"), now=now)
    row["opportunity_snapshot_age_seconds"] = (
        round(float(opportunity_age), 3) if opportunity_age is not None else None
    )
    if opportunity_age is None:
        return _wait(row, WAIT_STALE, "UNIFIED_OPPORTUNITY_TIMESTAMP_MISSING")
    if opportunity_age < -FUTURE_TOLERANCE_SECONDS:
        return _wait(row, WAIT_STALE, "UNIFIED_OPPORTUNITY_FROM_FUTURE")
    if opportunity_age > float(opportunity_max_age_seconds):
        return _wait(row, WAIT_STALE, "UNIFIED_OPPORTUNITY_STALE")

    matches = _matching_opportunities(
        symbol=symbol,
        episode_id=episode_id,
        opportunity_payload=opportunity_payload,
    )
    row["matching_opportunity_count"] = len(matches)
    if not matches:
        return _wait(
            row,
            WAIT_OPPORTUNITY_BINDING,
            "EXACT_FAST_STRENGTH_OPPORTUNITY_BINDING_NOT_YET_AVAILABLE",
        )
    if len(matches) != 1:
        return _wait(
            row,
            WAIT_EPISODE_IDENTITY,
            "FAST_STRENGTH_EPISODE_BINDS_MULTIPLE_OPPORTUNITIES",
        )

    opportunity = matches[0]
    opportunity_id = str(opportunity.get("opportunity_id") or "")
    if not opportunity_id:
        return _wait(row, WAIT_EPISODE_IDENTITY, "UNIFIED_OPPORTUNITY_ID_MISSING")

    request_id = _request_id(
        symbol=symbol,
        opportunity_id=opportunity_id,
        fast_strength_episode_id=episode_id,
        sonar_decision_id=decision_id,
        sonar_action=action,
    )
    row.update(
        {
            "state": GENERATION_REQUEST_READY,
            "request_ready": True,
            "request_id": request_id,
            "opportunity_id": opportunity_id,
            "opportunity_source_class": opportunity.get("source_class"),
            "reason_codes": ["EXACT_CAUSAL_SONAR_FAST_OPPORTUNITY_BINDING"],
            "generation_request": {
                "request_id": request_id,
                "symbol": symbol,
                "opportunity_id": opportunity_id,
                "fast_strength_episode_id": episode_id,
                "sonar_decision_id": decision_id,
                "sonar_decision_at": decision.get("decision_at"),
                "sonar_evaluated_at": decision.get("evaluated_at"),
                "sonar_action": action,
                "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
            },
        }
    )
    return row


def _signature(row: Mapping[str, Any]) -> tuple[Any, ...]:
    return (
        row.get("state"),
        row.get("request_id"),
        row.get("opportunity_id"),
        row.get("fast_strength_episode_id"),
        row.get("sonar_decision_id"),
        tuple(row.get("reason_codes") or []),
    )


def build_generation_request_registry(
    *,
    decision_payload: Mapping[str, Any],
    fast_strength_payload: Mapping[str, Any],
    opportunity_payload: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: datetime | None = None,
    decision_max_age_seconds: int = DEFAULT_DECISION_MAX_AGE_SECONDS,
    fast_strength_max_age_seconds: int = DEFAULT_FAST_STRENGTH_MAX_AGE_SECONDS,
    opportunity_max_age_seconds: int = DEFAULT_OPPORTUNITY_MAX_AGE_SECONDS,
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    now = now.astimezone(UTC)

    if str(decision_payload.get("model") or "") not in DECISION_MODELS:
        raise ValueError("SONAR_GENERATION_REQUEST_DECISION_MODEL_MISMATCH")
    if str(fast_strength_payload.get("model") or "") != FAST_STRENGTH_MODEL:
        raise ValueError("SONAR_GENERATION_REQUEST_FAST_STRENGTH_MODEL_MISMATCH")
    if str(opportunity_payload.get("model") or "") != OPPORTUNITY_MODEL:
        raise ValueError("SONAR_GENERATION_REQUEST_OPPORTUNITY_MODEL_MISMATCH")

    strength_by_symbol = _rows_by_symbol(fast_strength_payload)
    decisions = [
        row
        for row in (decision_payload.get("rows") or [])
        if isinstance(row, Mapping) and _symbol(row.get("symbol"))
    ]

    rows = [
        _classify(
            decision=decision,
            strength=strength_by_symbol.get(_symbol(decision.get("symbol"))),
            opportunity_payload=opportunity_payload,
            now=now,
            decision_max_age_seconds=decision_max_age_seconds,
            fast_strength_max_age_seconds=fast_strength_max_age_seconds,
            opportunity_max_age_seconds=opportunity_max_age_seconds,
        )
        for decision in decisions
    ]
    rows.sort(key=lambda row: (_symbol(row.get("symbol")), str(row.get("request_id") or "")))

    request_ids = [
        str(row.get("request_id") or "")
        for row in rows
        if row.get("request_ready") is True
    ]
    if len(request_ids) != len(set(request_ids)):
        raise ValueError("SONAR_GENERATION_REQUEST_DUPLICATE_REQUEST_ID")

    prior_rows = {
        _symbol(row.get("symbol")): row
        for row in (_map(prior_state).get("rows") or [])
        if isinstance(row, Mapping) and _symbol(row.get("symbol"))
    }
    events: list[dict[str, Any]] = []
    for row in rows:
        symbol = _symbol(row.get("symbol"))
        prior = prior_rows.get(symbol)
        if prior is not None and _signature(prior) == _signature(row):
            continue
        events.append(
            {
                "model": f"{MODEL}_EVENT",
                "schema_version": SCHEMA_VERSION,
                "event": (
                    "GENERATION_REQUEST_READY"
                    if row.get("request_ready") is True
                    else "GENERATION_REQUEST_STATE_CHANGED"
                    if prior is not None
                    else "GENERATION_REQUEST_OBSERVED"
                ),
                "observed_at": _iso(now),
                "symbol": symbol,
                "state": row.get("state"),
                "request_id": row.get("request_id"),
                "opportunity_id": row.get("opportunity_id"),
                "fast_strength_episode_id": row.get("fast_strength_episode_id"),
                "sonar_decision_id": row.get("sonar_decision_id"),
                "reason_codes": list(row.get("reason_codes") or []),
                "decision_authority": "REQUEST_ONLY",
                "execution_effect": "NONE",
            }
        )

    counts = Counter(str(row.get("state") or "UNKNOWN") for row in rows)
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "decision_authority": "REQUEST_ONLY",
        "execution_effect": "NONE",
        "allowed_states": sorted(ALLOWED_STATES),
        "counts": {
            "decisions_observed": len(rows),
            "generation_requests_ready": sum(
                row.get("request_ready") is True for row in rows
            ),
            "states": dict(sorted(counts.items())),
        },
        "freshness_policy": {
            "decision_max_age_seconds": int(decision_max_age_seconds),
            "fast_strength_max_age_seconds": int(fast_strength_max_age_seconds),
            "opportunity_max_age_seconds": int(opportunity_max_age_seconds),
            "future_tolerance_seconds": FUTURE_TOLERANCE_SECONDS,
        },
        "identity_policy": {
            "symbol_only_join": False,
            "exact_fast_strength_episode_binding_required": True,
            "existing_unified_opportunity_required": True,
            "request_id_deterministic": True,
        },
        "rows": rows,
        "creates_generation": False,
        "creates_ready": False,
        "creates_paper_signal": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    state = {
        "model": f"{MODEL}_STATE",
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "rows": rows,
    }
    return snapshot, state, events
