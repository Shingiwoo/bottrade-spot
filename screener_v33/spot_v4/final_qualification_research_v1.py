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

MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
SCHEMA_VERSION = "1.0.0"
UPSTREAM_MODEL = "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1"
MARKET_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
EVIDENCE_MODEL = "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1"

EXECUTION_EFFECT = "NONE"
DECISION_AUTHORITY = "RESEARCH_ONLY"
MIN_ROOM_PCT = 4.0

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
    if not isinstance(state, Mapping):
        return {}
    if state.get("model") not in (None, EVIDENCE_MODEL):
        raise ValueError("PHASE6_EVIDENCE_MODEL_MISMATCH")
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
    phase5: Mapping[str, Any],
    market: Mapping[str, Any],
    evidence: Mapping[str, Any],
) -> dict[str, Any]:
    explicit = _float(evidence.get("room_pct"))
    source = "IDENTITY_EVIDENCE" if explicit is not None else None

    # Descriptive causal proxies are recorded, but they cannot replace an
    # identity-scoped room decision when Phase 7 target geometry is not built.
    coin = market.get("coin_context") if isinstance(market.get("coin_context"), Mapping) else {}
    room_1h = None
    room_4h = None
    f1 = _float(coin.get("from_1h_high_pct"))
    f4 = _float(coin.get("from_4h_high_pct"))
    if f1 is not None:
        room_1h = max(0.0, -f1)
    if f4 is not None:
        room_4h = max(0.0, -f4)

    fresh_room = _float((phase5.get("source_telemetry") or {}).get("fresh_rotation_room_to_30d_high_pct"))

    return {
        "room_pct": explicit,
        "room_source": source,
        "minimum_room_pct": MIN_ROOM_PCT,
        "causal_proxy_to_1h_high_pct": room_1h,
        "causal_proxy_to_4h_high_pct": room_4h,
        "fresh_rotation_room_to_30d_high_pct": fresh_room,
        "phase7_target_geometry_deferred": True,
    }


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
        "symbol": row.get("symbol"),
        "side": row.get("side"),
        "evaluated_at": _iso(now),
        "upstream_evaluated_at": row.get("evaluated_at"),
        "entry_policy_status": row.get("entry_policy_status"),
        "candidate_entry_reference": row.get("candidate_entry_reference"),
        "candidate_invalidation": row.get("candidate_invalidation"),
        "generation_risk_pct": row.get("generation_risk_pct"),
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

    anti_state = str((row.get("anti_chase") or {}).get("state") or "NOT_EVALUATED")
    if anti_state == "CHASE_PREMIUM_WITHOUT_REBASE":
        return _wait(base, "WAIT_ANTI_CHASE", "ANTI_CHASE_REBASE_REQUIRED")

    if not isinstance(evidence, Mapping):
        return _wait(
            base,
            "WAIT_STRATEGY_PROFILE_EVIDENCE",
            "IDENTITY_SCOPED_STRATEGY_PROFILE_EVIDENCE_MISSING",
        )

    ev_time = _parse_dt(evidence.get("evidence_as_of"))
    if ev_time is None:
        return _wait(base, "WAIT_FRESHNESS", "QUALIFICATION_EVIDENCE_TIME_MISSING")
    ev_age = (now - ev_time).total_seconds()
    if ev_age < -1.0:
        return _wait(base, "WAIT_INTEGRITY", "QUALIFICATION_EVIDENCE_FROM_FUTURE")
    if ev_age > float(evidence_max_age_minutes) * 60.0:
        return _wait(base, "WAIT_FRESHNESS", "QUALIFICATION_EVIDENCE_STALE")
    if not bool(evidence.get("causal_identity_verified")):
        return _wait(base, "WAIT_STRATEGY_PROFILE_EVIDENCE", "IDENTITY_EVIDENCE_NOT_VERIFIED")
    if str(evidence.get("opportunity_id") or "") != oid or str(evidence.get("generation_id") or "") != gid:
        return _wait(base, "WAIT_STRATEGY_PROFILE_EVIDENCE", "IDENTITY_EVIDENCE_MISMATCH")

    lane = str(evidence.get("lane") or "")
    strategy = str(evidence.get("strategy_id") or "")
    profile = str(evidence.get("profile_id") or "")
    if not lane or not strategy or not profile:
        return _wait(base, "WAIT_STRATEGY_PROFILE_EVIDENCE", "LANE_STRATEGY_PROFILE_INCOMPLETE")

    base["lane"] = lane
    base["strategy_id"] = strategy
    base["profile_id"] = profile
    base["market_context_compatible"] = evidence.get("market_context_compatible")
    if evidence.get("market_context_compatible") is not True:
        return _wait(base, "WAIT_MARKET_CONTEXT", "STRATEGY_PROFILE_CONTEXT_NOT_CONFIRMED")

    room = _room_snapshot(row, market, evidence)
    base["room_evidence"] = room
    room_pct = _float(room.get("room_pct"))
    if room_pct is None:
        return _wait(base, "WAIT_ROOM", "IDENTITY_SCOPED_ROOM_EVIDENCE_MISSING")
    if room_pct < MIN_ROOM_PCT:
        return _wait(base, "WAIT_ROOM", "MINIMUM_TRADABLE_ROOM_NOT_MET")

    risk = _float(row.get("generation_risk_pct"))
    risk_max = _float(evidence.get("risk_max_pct"))
    base["risk_policy"] = {
        "generation_risk_pct": risk,
        "risk_max_pct": risk_max,
        "policy_source": "IDENTITY_EVIDENCE",
    }
    if risk is None or risk <= 0:
        return _wait(base, "WAIT_RISK_POLICY", "GENERATION_RISK_INVALID")
    if risk_max is None or risk_max <= 0:
        return _wait(base, "WAIT_RISK_POLICY", "STRATEGY_PROFILE_RISK_POLICY_MISSING")
    if risk > risk_max:
        return _wait(base, "WAIT_RISK_POLICY", "GENERATION_RISK_EXCEEDS_POLICY")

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
            "IDENTITY_SCOPED_LANE_STRATEGY_PROFILE_VERIFIED",
            "MARKET_CONTEXT_COMPATIBLE",
            "MINIMUM_ROOM_MET",
            "RISK_POLICY_MET",
            "ANTI_CHASE_CLEAR_OR_NOT_APPLICABLE",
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
            "minimum_room_pct": MIN_ROOM_PCT,
            "strategy_profile_join": "EXACT_OPPORTUNITY_ID_PLUS_GENERATION_ID_ONLY",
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
    return (
        row.get("qualification_status"),
        row.get("generation_id"),
        row.get("lane"),
        row.get("strategy_id"),
        row.get("profile_id"),
        tuple(row.get("reason_codes") or []),
    )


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
