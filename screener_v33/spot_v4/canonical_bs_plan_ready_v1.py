from __future__ import annotations

"""Phase 8 canonical BS plan assembler in CANONICAL_PENDING mode.

Consumes exact-generation Phase-6 qualification and Phase-7 target/exit
candidate plus causal Phase-1 opportunity and Phase-2 market context.
This version has no READY authority and never mutates Paper, Telegram,
BE, or live orders.
"""

from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Mapping

from .ready_authority_cutover_v1 import (
    LEGACY_READY_OWNER,
    NEW_READY_OWNER,
    authority_active_for,
    authority_status,
    validate_authority_state,
)

MODEL = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
SCHEMA_VERSION = "2.0.0"

TARGET_EXIT_MODEL = "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1"
QUALIFICATION_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
MARKET_CONTEXT_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
OPPORTUNITY_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"

AUTHORITY_MODE_PENDING = "CANONICAL_PENDING"
AUTHORITY_MODE_ACTIVE = "CANONICAL_ACTIVE"
DECISION_AUTHORITY_PENDING = "NONE"
DECISION_AUTHORITY_ACTIVE = NEW_READY_OWNER
EXECUTION_EFFECT = "NONE"

OPPORTUNITY_MUTATION = False
MARKET_CONTEXT_MUTATION = False
STRATEGY_MUTATION = False
ENTRY_MUTATION = False
INVALIDATION_MUTATION = False
TARGET_MUTATION = False
READY_MUTATION = False  # capability becomes true only after shared authority activation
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


def _canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _hash(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _key(opportunity_id: Any, generation_id: Any) -> str:
    return f"{str(opportunity_id or '')}|{str(generation_id or '')}"


def _signal_id(opportunity_id: str, generation_id: str) -> str:
    raw = f"{MODEL}|SIGNAL|{opportunity_id}|{generation_id}"
    return "BSP-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _candidate_id(opportunity_id: str, generation_id: str) -> str:
    raw = f"{MODEL}|PLAN|{opportunity_id}|{generation_id}"
    return "BP-" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _rows(state: Mapping[str, Any], field: str) -> list[Mapping[str, Any]]:
    return [row for row in state.get(field) or [] if isinstance(row, Mapping)]


def _exact_index(
    rows: list[Mapping[str, Any]],
    *,
    key_fields: tuple[str, ...],
    error_prefix: str,
    skip_incomplete: bool = False,
) -> dict[tuple[str, ...], dict[str, Any]]:
    result: dict[tuple[str, ...], dict[str, Any]] = {}
    for row in rows:
        key = tuple(str(row.get(field) or "") for field in key_fields)
        if any(not value for value in key):
            if skip_incomplete:
                continue
            raise ValueError(f"{error_prefix}_IDENTITY_MISSING")
        if key in result:
            raise ValueError(f"{error_prefix}_IDENTITY_DUPLICATE")
        result[key] = dict(row)
    return result


def _invalidation_price(payload: Any) -> float | None:
    if not isinstance(payload, Mapping):
        return None
    anchor = payload.get("anchor")
    if not isinstance(anchor, Mapping):
        return None
    return _float(anchor.get("price"))


def _safe_market_context(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "market_context_id": row.get("market_context_id"),
        "market_data_as_of": row.get("market_data_as_of"),
        "observed_at": row.get("observed_at"),
        "macro_regime": row.get("macro_regime"),
        "btc": deepcopy(row.get("btc") or {}),
        "usdt_d": deepcopy(row.get("usdt_d") or {}),
        "relative_strength": deepcopy(row.get("relative_strength") or {}),
        "coin_context": deepcopy(row.get("coin_context") or {}),
        "source_cutoffs": deepcopy(row.get("source_cutoffs") or {}),
        "causal_boundary_verified": row.get("causal_boundary_verified"),
        "context_complete": row.get("context_complete"),
    }


def _safe_opportunity_provenance(row: Mapping[str, Any]) -> dict[str, Any]:
    # Do not copy raw source payloads: they can contain post-discovery movement
    # telemetry such as peak_move_pct. Only identity / first-seen facts belong
    # in a point-in-time decision plan.
    return {
        "opportunity_id": row.get("opportunity_id"),
        "first_seen_at": row.get("first_seen_at"),
        "source_class": row.get("source_class"),
        "sources": list(row.get("sources") or []),
        "source_count": row.get("source_count"),
    }


def _contract_tuple(
    *,
    opportunity_state: Mapping[str, Any],
    market_context_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    target_exit_state: Mapping[str, Any],
    canonical_active: bool,
) -> dict[str, Any]:
    return {
        "universe_contract": "V4_EXACT_CRYPTO_MEMBERSHIP_GATE_CANONICAL_ACTIVE",
        "discovery_contract": "V4_NATIVE_DISCOVERY_PLUS_REGISTERED_SOURCE_PROVENANCE",
        "opportunity_contract": f"{opportunity_state.get('model')}@{opportunity_state.get('schema_version')}",
        "market_context_contract": f"{market_context_state.get('model')}@{market_context_state.get('schema_version')}",
        "lane_strategy_contract": "RESEARCH_ANNOTATION_NOT_DECISION_DEPENDENCY_V1",
        "profile_contract": "RESEARCH_ANNOTATION_NOT_DECISION_DEPENDENCY_V1",
        "entry_contract": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.0.0",
        "qualification_contract": f"{qualification_state.get('model')}@{qualification_state.get('schema_version')}",
        "target_exit_contract": f"{target_exit_state.get('model')}@{target_exit_state.get('schema_version')}",
        "ready_plan_contract": (
            f"{MODEL}@{SCHEMA_VERSION}:CANONICAL_ACTIVE"
            if canonical_active
            else f"{MODEL}@{SCHEMA_VERSION}:CANONICAL_PENDING"
        ),
    }


def _wait(base: dict[str, Any], status: str, reason: str) -> dict[str, Any]:
    base.update({
        "plan_status": status,
        "plan_complete": False,
        "canonical_ready": False,
        "immutable": False,
        "reason_codes": [reason],
    })
    return base


def _validate_target_exit(
    *,
    target_row: Mapping[str, Any],
    qualification_row: Mapping[str, Any],
) -> tuple[bool, str | None]:
    target_plan = target_row.get("target_plan")
    exit_plan = target_row.get("exit_plan")
    if not isinstance(target_plan, Mapping) or not isinstance(exit_plan, Mapping):
        return False, "TARGET_OR_EXIT_PLAN_MISSING"

    entry = _float(target_plan.get("entry_reference"))
    invalid = _float(target_plan.get("structural_invalidation"))
    q_entry = _float(qualification_row.get("candidate_entry_reference"))
    q_invalid = _invalidation_price(qualification_row.get("candidate_invalidation"))
    if entry is None or invalid is None or q_entry is None or q_invalid is None:
        return False, "ENTRY_INVALIDATION_GEOMETRY_MISSING"
    if abs(entry - q_entry) > 1e-12 or abs(invalid - q_invalid) > 1e-12:
        return False, "ENTRY_INVALIDATION_GEOMETRY_MISMATCH"

    targets = [x for x in target_plan.get("targets") or [] if isinstance(x, Mapping)]
    if not targets:
        return False, "TARGET_LADDER_EMPTY"

    last_price = entry
    expected_level = 1
    for target in targets:
        price = _float(target.get("price"))
        level = target.get("level")
        if price is None or price <= last_price:
            return False, "TARGET_LADDER_NOT_STRICTLY_ASCENDING"
        if int(level or 0) != expected_level:
            return False, "TARGET_LEVEL_SEQUENCE_INVALID"
        last_price = price
        expected_level += 1

    allocation_sum = _float(exit_plan.get("allocation_sum"))
    if allocation_sum is None or abs(allocation_sum - 1.0) > 1e-9:
        return False, "EXIT_ALLOCATION_SUM_INVALID"
    return True, None


def _classify(
    target_row: Mapping[str, Any],
    *,
    qualification_row: Mapping[str, Any] | None,
    market_row: Mapping[str, Any] | None,
    opportunity_row: Mapping[str, Any] | None,
    now: datetime,
    pre_activation_complete_keys: set[str],
    prior_row: Mapping[str, Any] | None,
    contract_versions: Mapping[str, Any],
) -> dict[str, Any]:
    oid = str(target_row.get("opportunity_id") or "")
    gid = str(target_row.get("generation_id") or "")
    identity_key = _key(oid, gid)
    base: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "plan_candidate_id": _candidate_id(oid, gid or "WAIT"),
        "signal_id": _signal_id(oid, gid or "WAIT"),
        "opportunity_id": oid,
        "generation_id": gid or None,
        "generation_seq": target_row.get("generation_seq"),
        "qualification_id": target_row.get("qualification_id"),
        "target_exit_plan_id": target_row.get("target_exit_plan_id"),
        "symbol": target_row.get("symbol"),
        "side": target_row.get("side"),
        "lane": target_row.get("lane"),
        "strategy": target_row.get("strategy_id"),
        "profile": target_row.get("profile_id"),
        "evaluated_at": _iso(now),
        "authority_mode": AUTHORITY_MODE,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": True,
        "future_source_read": False,
        "outcome_source_read": False,
        "retrospective_join": False,
        "symbol_only_join": False,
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
        "canonical_ready": False,
        "immutable": False,
        "contract_versions": dict(contract_versions),
        "decision_at": None,
        "plan_hash": None,
        "plan": None,
    }

    if str(target_row.get("target_exit_status") or "") != "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE":
        return _wait(base, "WAIT_TARGET_EXIT_PLAN", "PHASE7_NOT_COMPLETE")

    if identity_key in pre_activation_complete_keys:
        return _wait(
            base,
            "OBSERVE_PRE_ACTIVATION_COMPLETE_PLAN",
            "PRE_PHASE8_COMPLETE_PLAN_NO_RETROACTIVE_CANONICALIZATION",
        )

    # Preserve the first complete post-activation candidate exactly while the
    # same generation remains Phase-7 complete. This models immutable READY
    # semantics without granting READY authority.
    if (
        isinstance(prior_row, Mapping)
        and prior_row.get("plan_status") == "CANONICAL_PLAN_CANDIDATE"
        and str(prior_row.get("generation_id") or "") == gid
        and prior_row.get("plan_hash")
        and isinstance(prior_row.get("plan"), Mapping)
    ):
        frozen = deepcopy(dict(prior_row))
        frozen["evaluated_at"] = _iso(now)
        frozen["last_observed_at"] = _iso(now)
        return frozen

    if not isinstance(qualification_row, Mapping):
        return _wait(base, "WAIT_PLAN_INTEGRITY", "EXACT_PHASE6_QUALIFICATION_MISSING")
    if str(qualification_row.get("qualification_status") or "") != "QUALIFIED_RESEARCH_CANDIDATE":
        return _wait(base, "WAIT_PLAN_INTEGRITY", "PHASE6_NOT_QUALIFIED")
    if str(qualification_row.get("qualification_id") or "") != str(target_row.get("qualification_id") or ""):
        return _wait(base, "WAIT_PLAN_INTEGRITY", "QUALIFICATION_ID_MISMATCH")

    for field, left, right in (
        ("symbol", target_row.get("symbol"), qualification_row.get("symbol")),
        ("side", target_row.get("side"), qualification_row.get("side")),
        ("lane", target_row.get("lane"), qualification_row.get("lane")),
        ("strategy", target_row.get("strategy_id"), qualification_row.get("strategy_id")),
        ("profile", target_row.get("profile_id"), qualification_row.get("profile_id")),
    ):
        if str(left or "") != str(right or ""):
            return _wait(base, "WAIT_PLAN_INTEGRITY", f"{field.upper()}_IDENTITY_MISMATCH")

    if not isinstance(opportunity_row, Mapping):
        return _wait(base, "WAIT_PLAN_INTEGRITY", "EXACT_OPPORTUNITY_PROVENANCE_MISSING")
    if str(opportunity_row.get("symbol") or "") != str(target_row.get("symbol") or ""):
        return _wait(base, "WAIT_PLAN_INTEGRITY", "OPPORTUNITY_SYMBOL_MISMATCH")
    if str(opportunity_row.get("side") or "") != str(target_row.get("side") or ""):
        return _wait(base, "WAIT_PLAN_INTEGRITY", "OPPORTUNITY_SIDE_MISMATCH")

    if not isinstance(market_row, Mapping):
        return _wait(base, "WAIT_PLAN_INTEGRITY", "EXACT_MARKET_CONTEXT_MISSING")
    if str(market_row.get("market_context_id") or "") != str(qualification_row.get("market_context_id") or ""):
        return _wait(base, "WAIT_PLAN_INTEGRITY", "MARKET_CONTEXT_ID_MISMATCH")
    if market_row.get("context_complete") is not True or market_row.get("causal_boundary_verified") is not True:
        return _wait(base, "WAIT_PLAN_INTEGRITY", "MARKET_CONTEXT_NOT_CAUSAL_COMPLETE")

    valid, error = _validate_target_exit(
        target_row=target_row,
        qualification_row=qualification_row,
    )
    if not valid:
        return _wait(base, "WAIT_PLAN_INTEGRITY", str(error))

    entry_reference = float(target_row["target_plan"]["entry_reference"])
    structural_invalidation = float(target_row["target_plan"]["structural_invalidation"])
    targets = deepcopy(list(target_row["target_plan"]["targets"]))
    exit_plan = deepcopy(dict(target_row["exit_plan"]))

    decision_at = _iso(now)
    plan = {
        "signal_id": base["signal_id"],
        "plan_candidate_id": base["plan_candidate_id"],
        "opportunity_id": oid,
        "generation_id": gid,
        "generation_seq": target_row.get("generation_seq"),
        "symbol": target_row.get("symbol"),
        "side": target_row.get("side"),
        "lane": target_row.get("lane"),
        "strategy": target_row.get("strategy_id"),
        "profile": target_row.get("profile_id"),
        "source_provenance": _safe_opportunity_provenance(opportunity_row),
        "entry_plan": {
            "entry_policy_id": qualification_row.get("entry_policy_id"),
            "entry_reference": entry_reference,
            "generation_risk_pct": qualification_row.get("generation_risk_pct"),
            "anti_chase": deepcopy(qualification_row.get("anti_chase") or {}),
        },
        "invalidation": {
            "generation": deepcopy(qualification_row.get("candidate_invalidation") or {}),
            "structural_price": structural_invalidation,
            "stop_widening": "FORBIDDEN",
        },
        "targets": targets,
        "exit_profile": exit_plan.get("exit_policy_id"),
        "exit_plan": exit_plan,
        "qualification": {
            "qualification_id": qualification_row.get("qualification_id"),
            "qualification_status": qualification_row.get("qualification_status"),
            "reason_codes": list(qualification_row.get("reason_codes") or []),
            "room_evidence": deepcopy(qualification_row.get("room_evidence") or {}),
            "risk_policy": deepcopy(qualification_row.get("risk_policy") or {}),
            "owner_conflict": deepcopy(qualification_row.get("owner_conflict") or {}),
            "liquidity": deepcopy(qualification_row.get("liquidity") or {}),
        },
        "market_context": _safe_market_context(market_row),
        "contract_versions": dict(contract_versions),
        "decision_at": decision_at,
        "immutable": False,
        "canonical_ready": False,
        "authority_mode": AUTHORITY_MODE,
    }
    plan_hash = _hash(plan)

    base.update({
        "plan_status": "CANONICAL_PLAN_CANDIDATE",
        "plan_complete": True,
        "decision_at": decision_at,
        "last_observed_at": decision_at,
        "plan_hash": plan_hash,
        "plan": plan,
        "reason_codes": [
            "PHASE7_TARGET_EXIT_COMPLETE",
            "EXACT_PHASE6_QUALIFICATION_JOIN",
            "EXACT_PHASE2_MARKET_CONTEXT_JOIN",
            "EXACT_PHASE1_OPPORTUNITY_PROVENANCE_JOIN",
            "PLAN_ASSEMBLED_CANONICAL_PENDING",
            "READY_AUTHORITY_NOT_GRANTED",
        ],
    })
    return base


def build_canonical_plan_registry(
    *,
    target_exit_state: Mapping[str, Any],
    qualification_state: Mapping[str, Any],
    market_context_state: Mapping[str, Any],
    opportunity_state: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    activation_watermark: Any = None,
    upstream_max_age_minutes: float = 15.0,
) -> dict[str, Any]:
    if str(target_exit_state.get("model") or "") != TARGET_EXIT_MODEL:
        raise ValueError("PHASE8_TARGET_EXIT_MODEL_MISMATCH")
    if str(qualification_state.get("model") or "") != QUALIFICATION_MODEL:
        raise ValueError("PHASE8_QUALIFICATION_MODEL_MISMATCH")
    if str(market_context_state.get("model") or "") != MARKET_CONTEXT_MODEL:
        raise ValueError("PHASE8_MARKET_CONTEXT_MODEL_MISMATCH")
    if str(opportunity_state.get("model") or "") != OPPORTUNITY_MODEL:
        raise ValueError("PHASE8_OPPORTUNITY_MODEL_MISMATCH")

    source_time = _parse_dt(target_exit_state.get("evaluated_at"))
    if source_time is None:
        raise ValueError("PHASE8_UPSTREAM_TIME_INVALID")
    now = _parse_dt(evaluated_at) or datetime.now(UTC)
    age = (now - source_time).total_seconds()
    if age < -1.0:
        raise ValueError("PHASE8_UPSTREAM_FROM_FUTURE")
    if age > float(upstream_max_age_minutes) * 60.0:
        raise ValueError("PHASE8_UPSTREAM_STALE")

    inherited = _parse_dt((prior_state or {}).get("activation_watermark"))
    activation = _parse_dt(activation_watermark) or inherited or now

    target_rows = _rows(target_exit_state, "contexts")
    qualification_index = _exact_index(
        _rows(qualification_state, "contexts"),
        key_fields=("opportunity_id", "generation_id"),
        error_prefix="PHASE8_QUALIFICATION",
        skip_incomplete=True,
    )
    market_index = _exact_index(
        _rows(market_context_state, "contexts"),
        key_fields=("opportunity_id",),
        error_prefix="PHASE8_MARKET_CONTEXT",
    )
    opportunity_index = _exact_index(
        _rows(opportunity_state, "opportunities"),
        key_fields=("opportunity_id",),
        error_prefix="PHASE8_OPPORTUNITY",
    )

    target_keys: list[str] = []
    for row in target_rows:
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        if not oid:
            raise ValueError("PHASE8_TARGET_OPPORTUNITY_ID_MISSING")
        if str(row.get("target_exit_status") or "") == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE" and not gid:
            raise ValueError("PHASE8_TARGET_GENERATION_ID_MISSING")
        target_keys.append(_key(oid, gid))
    if len(target_keys) != len(set(target_keys)):
        raise ValueError("PHASE8_TARGET_IDENTITY_DUPLICATE")

    inherited_pre_activation = {
        str(value)
        for value in (prior_state or {}).get("pre_activation_complete_keys") or []
        if value
    }
    if prior_state is None:
        inherited_pre_activation = {
            _key(row.get("opportunity_id"), row.get("generation_id"))
            for row in target_rows
            if str(row.get("target_exit_status") or "") == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
        }

    prior_index = {
        _key(row.get("opportunity_id"), row.get("generation_id")): row
        for row in _rows(prior_state or {}, "contexts")
        if row.get("opportunity_id")
    }

    contracts = _contract_tuple(
        opportunity_state=opportunity_state,
        market_context_state=market_context_state,
        qualification_state=qualification_state,
        target_exit_state=target_exit_state,
    )

    contexts: list[dict[str, Any]] = []
    for row in target_rows:
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        contexts.append(_classify(
            row,
            qualification_row=qualification_index.get((oid, gid)),
            market_row=market_index.get((oid,)),
            opportunity_row=opportunity_index.get((oid,)),
            now=now,
            pre_activation_complete_keys=inherited_pre_activation,
            prior_row=prior_index.get(_key(oid, gid)),
            contract_versions=contracts,
        ))

    contexts.sort(
        key=lambda row: (
            str(row.get("symbol") or ""),
            str(row.get("opportunity_id") or ""),
            str(row.get("generation_id") or ""),
        )
    )
    statuses = Counter(str(row.get("plan_status") or "UNKNOWN") for row in contexts)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "pre_activation_complete_keys": sorted(inherited_pre_activation),
        "authority_mode": AUTHORITY_MODE,
        "active_ready_owner": "LEGACY_V4_CANONICAL_READY_UNCHANGED",
        "promotion_state": "CANONICAL_PENDING",
        "upstream": {
            "target_exit_model": target_exit_state.get("model"),
            "target_exit_schema_version": target_exit_state.get("schema_version"),
            "target_exit_evaluated_at": _iso(source_time),
            "target_exit_age_seconds": age,
            "qualification_model": qualification_state.get("model"),
            "market_context_model": market_context_state.get("model"),
            "opportunity_model": opportunity_state.get("model"),
        },
        "counts": {
            "opportunities": len(contexts),
            "canonical_plan_candidates": sum(
                row.get("plan_status") == "CANONICAL_PLAN_CANDIDATE"
                for row in contexts
            ),
            "plan_statuses": dict(sorted(statuses.items())),
        },
        "contract_versions": contracts,
        "opportunity_identity_preserved": True,
        "generation_identity_preserved": True,
        "symbol_only_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "retrospective_join": False,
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
        row.get("plan_status"),
        row.get("generation_id"),
        row.get("plan_hash"),
        tuple(row.get("reason_codes") or []),
    )


def classify_canonical_plan_changes(
    prior_state: Mapping[str, Any] | None,
    current_state: Mapping[str, Any],
) -> list[dict[str, Any]]:
    prior = {
        _key(row.get("opportunity_id"), row.get("generation_id")): row
        for row in _rows(prior_state or {}, "contexts")
        if row.get("opportunity_id")
    }
    events: list[dict[str, Any]] = []
    for row in _rows(current_state, "contexts"):
        identity_key = _key(row.get("opportunity_id"), row.get("generation_id"))
        before = prior.get(identity_key)
        if before is None:
            event_type = "CANONICAL_PLAN_PENDING_INITIALIZED"
        elif _signature(before) != _signature(row):
            event_type = "CANONICAL_PLAN_PENDING_STATE_CHANGED"
        else:
            continue
        events.append({
            "event_type": event_type,
            "observed_at": current_state.get("evaluated_at"),
            "plan_candidate_id": row.get("plan_candidate_id"),
            "signal_id": row.get("signal_id"),
            "opportunity_id": row.get("opportunity_id"),
            "generation_id": row.get("generation_id"),
            "symbol": row.get("symbol"),
            "plan_status": row.get("plan_status"),
            "plan_hash": row.get("plan_hash"),
            "authority_mode": AUTHORITY_MODE,
            "execution_effect": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })
    return events


__all__ = [
    "AUTHORITY_MODE",
    "MODEL",
    "SCHEMA_VERSION",
    "build_canonical_plan_registry",
    "classify_canonical_plan_changes",
]
