from __future__ import annotations

"""Phase 8 canonical BS plan assembler and Phase-8D READY authority owner.

Without a valid shared authority activation this module behaves exactly as the
Phase-8B CANONICAL_PENDING assembler. A valid Phase-8D authority file promotes
only genuinely post-cutover complete plans. Pre-cutover candidates are never
retroactively promoted.

Canonical READY is a decision artifact only. Paper, Telegram, BE and live-order
consumers remain disconnected until their separately reviewed cutovers.
"""

from collections import Counter
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Mapping

from .canonical_medium_swing_admission_v1 import (
    evaluate_admission,
    prepare_admission_dependencies,
)
from .ready_authority_cutover_v1 import (
    LEGACY_READY_OWNER,
    NEW_READY_OWNER,
    authority_active_for,
    authority_status,
    validate_authority_state,
)

MODEL = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
SCHEMA_VERSION = "3.1.0"

TARGET_EXIT_MODEL = "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1"
QUALIFICATION_MODEL = "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1"
MARKET_CONTEXT_MODEL = "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1"
OPPORTUNITY_MODEL = "SPOT_V4_UNIFIED_OPPORTUNITY_V1"

AUTHORITY_MODE_PENDING = "CANONICAL_PENDING"
AUTHORITY_MODE_ACTIVE = "CANONICAL_ACTIVE"
AUTHORITY_MODE = AUTHORITY_MODE_PENDING  # compatibility for Phase-8B tests/importers

DECISION_AUTHORITY_PENDING = "NONE"
DECISION_AUTHORITY_ACTIVE = NEW_READY_OWNER
DECISION_AUTHORITY = DECISION_AUTHORITY_PENDING  # compatibility alias
EXECUTION_EFFECT = "NONE"

OPPORTUNITY_MUTATION = False
MARKET_CONTEXT_MUTATION = False
STRATEGY_MUTATION = False
ENTRY_MUTATION = False
INVALIDATION_MUTATION = False
TARGET_MUTATION = False
READY_MUTATION = False  # becomes row/top-level true only after authority activation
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


def _ready_registry_index(
    prior_state: Mapping[str, Any] | None,
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for raw in _rows(prior_state or {}, "ready_registry"):
        oid = str(raw.get("opportunity_id") or "")
        gid = str(raw.get("generation_id") or "")
        if not oid or not gid:
            raise ValueError("PHASE8_READY_REGISTRY_IDENTITY_MISSING")
        if raw.get("plan_status") != "CANONICAL_READY":
            raise ValueError("PHASE8_READY_REGISTRY_STATUS_INVALID")
        if raw.get("canonical_ready") is not True or raw.get("immutable") is not True:
            raise ValueError("PHASE8_READY_REGISTRY_IMMUTABILITY_INVALID")
        if not raw.get("plan_hash") or not isinstance(raw.get("plan"), Mapping):
            raise ValueError("PHASE8_READY_REGISTRY_PLAN_INVALID")
        key = _key(oid, gid)
        if key in result:
            raise ValueError("PHASE8_READY_REGISTRY_IDENTITY_DUPLICATE")
        result[key] = deepcopy(dict(raw))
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
        "market_pressure_resilience": deepcopy(row.get("market_pressure_resilience") or {}),
        "coin_context": deepcopy(row.get("coin_context") or {}),
        "source_cutoffs": deepcopy(row.get("source_cutoffs") or {}),
        "causal_boundary_verified": row.get("causal_boundary_verified"),
        "context_complete": row.get("context_complete"),
    }


def _safe_opportunity_provenance(row: Mapping[str, Any]) -> dict[str, Any]:
    # Raw source payloads can contain post-discovery telemetry such as
    # peak_move_pct. Only point-in-time source identity is carried.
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
        "lane_strategy_contract": "UNIFIED_BS_CANONICAL_LANE_V1_STRATEGY_UNPROMOTED",
        "profile_contract": "UNPROMOTED_EXPLICIT_NULL_V1",
        "entry_contract": "UNIFIED_BS_ADOPTED_PHASE5_ENTRY_V1",
        "qualification_contract": "UNIFIED_BS_ADOPTED_PHASE6_CORE_QUALIFICATION_V1",
        "target_exit_contract": "UNIFIED_BS_ADOPTED_PHASE7_CORE_TARGET_EXIT_V1",
        "ready_plan_contract": (
            f"{MODEL}@{SCHEMA_VERSION}:CANONICAL_ACTIVE"
            if canonical_active
            else f"{MODEL}@{SCHEMA_VERSION}:CANONICAL_PENDING"
        ),
        "upstream_entry_evidence": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.5.0",
        "upstream_qualification_evidence": (
            f"{qualification_state.get('model')}@{qualification_state.get('schema_version')}"
        ),
        "upstream_target_exit_evidence": (
            f"{target_exit_state.get('model')}@{target_exit_state.get('schema_version')}"
        ),
    }


def _sector_authority() -> dict[str, Any]:
    return {
        "lane": {
            "authority": "CANONICAL_ACTIVE",
            "owner": NEW_READY_OWNER,
            "adopted_from": "PHASE6_EXACT_GENERATION_LANE_EVIDENCE",
        },
        "strategy": {
            "authority": "UNPROMOTED",
            "value": None,
            "research_fill_forbidden": True,
        },
        "profile": {
            "authority": "UNPROMOTED",
            "value": None,
            "research_fill_forbidden": True,
        },
        "entry": {
            "authority": "CANONICAL_ACTIVE",
            "owner": NEW_READY_OWNER,
            "adopted_from": "PHASE5_EXACT_GENERATION_EVIDENCE",
        },
        "qualification": {
            "authority": "CANONICAL_ACTIVE",
            "owner": NEW_READY_OWNER,
            "adopted_from": "PHASE6_CORE_QUALIFICATION",
        },
        "target_exit": {
            "authority": "CANONICAL_ACTIVE",
            "owner": NEW_READY_OWNER,
            "adopted_from": "PHASE7_CORE_TARGET_EXIT",
        },
        "ready_plan": {
            "authority": "CANONICAL_ACTIVE",
            "owner": NEW_READY_OWNER,
        },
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
    if not (0 < invalid < entry):
        return False, "ENTRY_INVALIDATION_GEOMETRY_INVALID"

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

    policy = str(exit_plan.get("exit_policy_id") or "")
    allocations = [
        dict(x) for x in (exit_plan.get("allocations") or [])
        if isinstance(x, Mapping)
    ]
    if policy == "STANDARD_60_20_20_REFERENCE_V1":
        if len(targets) < 2:
            return False, "STANDARD_EXIT_TP2_MISSING"
        if allocations != [
            {"target_level": 1, "fraction": 0.60},
            {"target_level": 2, "fraction": 0.20},
        ]:
            return False, "STANDARD_EXIT_ALLOCATION_INVALID"
        if abs((_float(exit_plan.get("runner_fraction")) or 0.0) - 0.20) > 1e-12:
            return False, "STANDARD_RUNNER_FRACTION_INVALID"
        if exit_plan.get("runner_allowed") is not True:
            return False, "STANDARD_RUNNER_NOT_ENABLED"
        if int(exit_plan.get("runner_activation_after_target_level") or 0) != 2:
            return False, "STANDARD_RUNNER_ACTIVATION_INVALID"
        runner_exit_policy = str(exit_plan.get("runner_exit_policy_id") or "")
        if runner_exit_policy not in {
            "STRUCTURAL_INVALIDATION_ONLY_V1",
            "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2",
        }:
            return False, "STANDARD_RUNNER_EXIT_POLICY_INVALID"
        if runner_exit_policy == "FRESH_STRUCTURE_RATCHET_MAX_HOLD_V2":
            lane = str(target_row.get("lane") or "").upper()
            expected = {
                "FAST": ("5m", None, "ELAPSED", 4 * 60 * 60),
                "MEDIUM": ("1h", None, "SAME_WIB_DAY", None),
                "SWING": ("4h", "1d", "ELAPSED", 30 * 24 * 60 * 60),
            }.get(lane)
            if expected is None:
                return False, "STANDARD_RUNNER_LANE_INVALID"
            tf, guard, hold_mode, hold_seconds = expected
            if str(exit_plan.get("runner_structure_timeframe") or "") != tf:
                return False, "STANDARD_RUNNER_STRUCTURE_TIMEFRAME_INVALID"
            if exit_plan.get("runner_higher_timeframe_guard") != guard:
                return False, "STANDARD_RUNNER_HTF_GUARD_INVALID"
            if int(exit_plan.get("runner_invalidation_floor_target_level") or 0) != 2:
                return False, "STANDARD_RUNNER_FLOOR_INVALID"
            if exit_plan.get("runner_invalidation_fresh_after_activation") is not True:
                return False, "STANDARD_RUNNER_FRESHNESS_GUARD_MISSING"
            if str(exit_plan.get("runner_invalidation_ratchet") or "") != "NON_DECREASING_LONG":
                return False, "STANDARD_RUNNER_RATCHET_INVALID"
            if str(exit_plan.get("runner_close_confirmation") or "") != "CLOSED_RUNNER_TIMEFRAME_BAR":
                return False, "STANDARD_RUNNER_CLOSE_CONFIRMATION_INVALID"
            if str(exit_plan.get("runner_max_hold_mode") or "") != hold_mode:
                return False, "STANDARD_RUNNER_MAX_HOLD_MODE_INVALID"
            if exit_plan.get("runner_max_hold_seconds") != hold_seconds:
                return False, "STANDARD_RUNNER_MAX_HOLD_INVALID"
            if str(exit_plan.get("runner_timezone") or "") != "Asia/Jakarta":
                return False, "STANDARD_RUNNER_TIMEZONE_INVALID"
        if exit_plan.get("trailing_allowed") is not False:
            return False, "STANDARD_TRAILING_MUST_REMAIN_DISABLED"
        if exit_plan.get("break_even_auto_move_allowed") is not False:
            return False, "STANDARD_BREAK_EVEN_AUTO_MOVE_FORBIDDEN"
    elif policy == "FULL_TP1_V1":
        if allocations != [{"target_level": 1, "fraction": 1.0}]:
            return False, "FULL_TP1_ALLOCATION_INVALID"
        if exit_plan.get("runner_allowed") is not False:
            return False, "FULL_TP1_RUNNER_INVALID"
    else:
        return False, "EXIT_POLICY_UNSUPPORTED"

    if exit_plan.get("forbidden_auto_stop_widening") is not True:
        return False, "STOP_WIDENING_GUARD_MISSING"
    return True, None


def _pending_plan(
    *,
    base: Mapping[str, Any],
    target_row: Mapping[str, Any],
    qualification_row: Mapping[str, Any],
    market_row: Mapping[str, Any],
    opportunity_row: Mapping[str, Any],
    contract_versions: Mapping[str, Any],
    decision_at: str,
) -> dict[str, Any]:
    entry_reference = float(target_row["target_plan"]["entry_reference"])
    structural_invalidation = float(target_row["target_plan"]["structural_invalidation"])
    exit_plan = deepcopy(dict(target_row["exit_plan"]))

    plan = {
        "signal_id": base["signal_id"],
        "plan_candidate_id": base["plan_candidate_id"],
        "opportunity_id": base["opportunity_id"],
        "generation_id": base["generation_id"],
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
            "execution_mode": (
                (qualification_row.get("execution_readiness_gate") or {}).get("mode")
                if isinstance(qualification_row.get("execution_readiness_gate"), Mapping)
                else None
            ),
        },
        "invalidation": {
            "generation": deepcopy(qualification_row.get("candidate_invalidation") or {}),
            "selected": deepcopy(qualification_row.get("candidate_invalidation") or {}),
            "selection": deepcopy(qualification_row.get("invalidation_selection") or {}),
            "generation_candidate": deepcopy(
                qualification_row.get("phase5_generation_invalidation") or {}
            ),
            "thesis_candidate": deepcopy(
                qualification_row.get("phase5_thesis_invalidation_reference") or {}
            ),
            "structural_price": structural_invalidation,
            "structural_risk_pct": qualification_row.get("selected_structural_risk_pct"),
            "stop_widening": "FORBIDDEN",
        },
        "targets": deepcopy(list(target_row["target_plan"]["targets"])),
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
            "active_resistance_gate": deepcopy(
                qualification_row.get("active_resistance_gate") or {}
            ),
            "execution_readiness_gate": deepcopy(
                qualification_row.get("execution_readiness_gate") or {}
            ),
            "momentum_flow_gate": deepcopy(
                qualification_row.get("momentum_flow_gate") or {}
            ),
        },
        "research_annotations": deepcopy(qualification_row.get("research_annotations") or {}),
        "market_context": _safe_market_context(market_row),
        "contract_versions": dict(contract_versions),
        "decision_at": decision_at,
        "immutable": False,
        "canonical_ready": False,
        "authority_mode": AUTHORITY_MODE_PENDING,
    }
    if str(target_row.get("lane") or "").upper() in {"MEDIUM", "SWING"}:
        plan["canonical_admission"] = deepcopy(
            dict(target_row.get("canonical_admission") or {})
        )

    if str(qualification_row.get("generation_source") or "") == "SONAR_ACTIONABLE_CANONICAL_BRIDGE":
        plan["sonar_lineage"] = {
            "generation_source": "SONAR_ACTIONABLE_CANONICAL_BRIDGE",
            "opportunity_id": base["opportunity_id"],
            "generation_id": base["generation_id"],
            "sonar_request_id": qualification_row.get("sonar_request_id"),
            "sonar_decision_id": qualification_row.get("sonar_decision_id"),
            "fast_strength_episode_id": qualification_row.get("fast_strength_episode_id"),
            "sonar_action": qualification_row.get("sonar_action"),
            "sonar_decision_at": qualification_row.get("sonar_decision_at"),
            "sonar_evaluated_at": qualification_row.get("sonar_evaluated_at"),
            "decision_authority": "NONE",
            "used_for_ready_decision": False,
            "ready_binding_policy": "EXACT_OPPORTUNITY_GENERATION_FAST_EPISODE_SONAR_DECISION_V1",
        }
    return plan


def _promote_plan(
    pending_plan: Mapping[str, Any],
    *,
    authority_state: Mapping[str, Any],
    canonical_contract_versions: Mapping[str, Any],
) -> dict[str, Any]:
    authority = validate_authority_state(authority_state)
    if authority is None:
        raise ValueError("PHASE8_READY_AUTHORITY_INVALID")

    plan = deepcopy(dict(pending_plan))

    # Lane is canonical after its dedicated promotion. Strategy/Profile
    # remain explicitly unavailable and cannot be filled from research.
    lane = str(plan.get("lane") or "").upper()
    if lane not in {"FAST", "MEDIUM", "SWING"}:
        raise ValueError("PHASE8_CANONICAL_LANE_INVALID")
    plan["lane"] = lane
    plan["strategy"] = None
    plan["profile"] = None
    plan["sector_authority"] = _sector_authority()
    plan["contract_versions"] = dict(canonical_contract_versions)
    plan["canonical_ready"] = True
    plan["immutable"] = True
    plan["authority_mode"] = AUTHORITY_MODE_ACTIVE
    plan["ready_owner"] = NEW_READY_OWNER
    plan["ready_cutover_at"] = authority["cutover_at"]
    plan["retroactive_ready"] = False

    invalidation = deepcopy(dict(plan.get("invalidation") or {}))
    invalidation["canonical_invalidation"] = True
    invalidation["authority"] = NEW_READY_OWNER
    invalidation["stop_widening"] = "FORBIDDEN"
    plan["invalidation"] = invalidation

    qualification = deepcopy(dict(plan.get("qualification") or {}))
    qualification["canonical_qualification"] = "QUALIFIED"
    qualification["authority"] = NEW_READY_OWNER
    qualification["research_dependency_used_for_decision"] = False
    plan["qualification"] = qualification

    return plan


def _classify(
    target_row: Mapping[str, Any],
    *,
    qualification_row: Mapping[str, Any] | None,
    market_row: Mapping[str, Any] | None,
    opportunity_row: Mapping[str, Any] | None,
    now: datetime,
    pre_activation_complete_keys: set[str],
    prior_row: Mapping[str, Any] | None,
    prior_ready_row: Mapping[str, Any] | None,
    pending_contract_versions: Mapping[str, Any],
    active_contract_versions: Mapping[str, Any],
    authority_state: Mapping[str, Any] | None,
    admission_dependencies: Mapping[str, Any],
) -> dict[str, Any]:
    oid = str(target_row.get("opportunity_id") or "")
    gid = str(target_row.get("generation_id") or "")
    identity_key = _key(oid, gid)
    active_now = authority_active_for(authority_state, now)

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
        "authority_mode": AUTHORITY_MODE_ACTIVE if active_now else AUTHORITY_MODE_PENDING,
        "decision_authority": (
            DECISION_AUTHORITY_ACTIVE if active_now else DECISION_AUTHORITY_PENDING
        ),
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": not active_now,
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
        "canonical_admission": None,
        "contract_versions": (
            dict(active_contract_versions) if active_now else dict(pending_contract_versions)
        ),
        "decision_at": None,
        "ready_at": None,
        "candidate_plan_hash": None,
        "plan_hash": None,
        "plan": None,
    }

    # An already-emitted canonical READY is immutable even when upstream
    # evidence later waits, disappears or the opportunity advances.
    if isinstance(prior_ready_row, Mapping):
        frozen = deepcopy(dict(prior_ready_row))
        frozen["evaluated_at"] = _iso(now)
        frozen["last_observed_at"] = _iso(now)
        return frozen

    if str(target_row.get("target_exit_status") or "") != "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE":
        return _wait(base, "WAIT_TARGET_EXIT_PLAN", "PHASE7_NOT_COMPLETE")

    if identity_key in pre_activation_complete_keys:
        return _wait(
            base,
            "OBSERVE_PRE_ACTIVATION_COMPLETE_PLAN",
            "PRE_PHASE8_COMPLETE_PLAN_NO_RETROACTIVE_CANONICALIZATION",
        )

    # A candidate assembled before the authority cutover can never be
    # retroactively promoted. It stays frozen as CANONICAL_PLAN_CANDIDATE.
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

    # READY identity is restricted to promoted canonical/core fields.
    # Strategy/Profile remain unpromoted research annotations and must not
    # become a hard Phase-7 -> Phase-8 continuity dependency.
    for field, left, right in (
        ("symbol", target_row.get("symbol"), qualification_row.get("symbol")),
        ("side", target_row.get("side"), qualification_row.get("side")),
        ("lane", target_row.get("lane"), qualification_row.get("lane")),
    ):
        if str(left or "") != str(right or ""):
            return _wait(base, "WAIT_PLAN_INTEGRITY", f"{field.upper()}_IDENTITY_MISMATCH")

    if str(target_row.get("lane") or "").upper() not in {"FAST", "MEDIUM", "SWING"}:
        return _wait(base, "WAIT_PLAN_INTEGRITY", "CANONICAL_LANE_MISSING_OR_INVALID")

    admission = evaluate_admission(qualification_row, admission_dependencies)
    base["canonical_admission"] = admission
    if admission.get("eligible") is not True:
        return _wait(
            base,
            "WAIT_CANONICAL_ADMISSION_DEPENDENCY",
            str(admission.get("reason_code") or "CANONICAL_ADMISSION_NOT_ELIGIBLE"),
        )

    if admission.get("required") is True:
        current_identity = (
            admission.get("identity")
            if isinstance(admission.get("identity"), Mapping)
            else {}
        )
        phase7_admission = (
            target_row.get("canonical_admission")
            if isinstance(target_row.get("canonical_admission"), Mapping)
            else {}
        )
        phase7_identity = (
            phase7_admission.get("identity")
            if isinstance(phase7_admission.get("identity"), Mapping)
            else {}
        )
        if (
            phase7_admission.get("eligible") is not True
            or str(target_row.get("canonical_parent_thesis_id") or "")
            != str(current_identity.get("parent_thesis_id") or "")
            or str(target_row.get("canonical_lane_entry_timing_id") or "")
            != str(current_identity.get("lane_entry_timing_id") or "")
            or phase7_identity != current_identity
        ):
            return _wait(
                base,
                "WAIT_CANONICAL_ADMISSION_DEPENDENCY",
                "PHASE7_CURRENT_ADMISSION_IDENTITY_MISMATCH",
            )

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

    decision_at = _iso(now)
    pending_plan = _pending_plan(
        base=base,
        target_row=target_row,
        qualification_row=qualification_row,
        market_row=market_row,
        opportunity_row=opportunity_row,
        contract_versions=pending_contract_versions,
        decision_at=decision_at,
    )
    candidate_hash = _hash(pending_plan)

    # Only a plan first assembled at/after the shared cutover can become READY.
    if authority_active_for(authority_state, decision_at):
        canonical_plan = _promote_plan(
            pending_plan,
            authority_state=validate_authority_state(authority_state) or {},
            canonical_contract_versions=active_contract_versions,
        )
        canonical_hash = _hash(canonical_plan)
        base.update({
            "lane": canonical_plan.get("lane"),
            "strategy": None,
            "profile": None,
            "plan_status": "CANONICAL_READY",
            "plan_complete": True,
            "canonical_ready": True,
            "immutable": True,
            "authority_mode": AUTHORITY_MODE_ACTIVE,
            "decision_authority": DECISION_AUTHORITY_ACTIVE,
            "shadow_only": False,
            "ready_mutation": True,
            "decision_at": decision_at,
            "ready_at": decision_at,
            "last_observed_at": decision_at,
            "candidate_plan_hash": candidate_hash,
            "plan_hash": canonical_hash,
            "plan": canonical_plan,
            "contract_versions": dict(active_contract_versions),
            "reason_codes": [
                "PHASE7_TARGET_EXIT_COMPLETE",
                "EXACT_PHASE6_QUALIFICATION_JOIN",
                "EXACT_PHASE2_MARKET_CONTEXT_JOIN",
                "EXACT_PHASE1_OPPORTUNITY_PROVENANCE_JOIN",
                "PHASE8D_READY_AUTHORITY_ACTIVE",
                "POST_CUTOVER_FIRST_ASSEMBLY",
                "CANONICAL_READY_IMMUTABLE",
                "CANONICAL_LANE_PROMOTED_EXACT_GENERATION",
                str(admission.get("reason_code") or "FAST_PARENT_TIMING_BYPASS"),
                "STRATEGY_PROFILE_RESEARCH_SECTORS_EXPLICIT_NULL",
                "PAPER_TELEGRAM_BE_NOT_CONNECTED",
            ],
        })
        return base

    base.update({
        "plan_status": "CANONICAL_PLAN_CANDIDATE",
        "plan_complete": True,
        "decision_at": decision_at,
        "last_observed_at": decision_at,
        "candidate_plan_hash": candidate_hash,
        "plan_hash": candidate_hash,
        "plan": pending_plan,
        "reason_codes": [
            "PHASE7_TARGET_EXIT_COMPLETE",
            "EXACT_PHASE6_QUALIFICATION_JOIN",
            "EXACT_PHASE2_MARKET_CONTEXT_JOIN",
            "EXACT_PHASE1_OPPORTUNITY_PROVENANCE_JOIN",
            str(admission.get("reason_code") or "FAST_PARENT_TIMING_BYPASS"),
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
    parent_thesis_state: Mapping[str, Any] | None = None,
    lane_entry_timing_state: Mapping[str, Any] | None = None,
    prior_state: Mapping[str, Any] | None = None,
    authority_state: Mapping[str, Any] | None = None,
    evaluated_at: Any = None,
    activation_watermark: Any = None,
    upstream_max_age_minutes: float = 15.0,
    dependency_max_age_minutes: float = 15.0,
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

    admission_dependencies = prepare_admission_dependencies(
        parent_thesis_state=parent_thesis_state,
        lane_entry_timing_state=lane_entry_timing_state,
        evaluated_at=now,
        max_age_minutes=dependency_max_age_minutes,
    )

    authority = validate_authority_state(authority_state)
    if authority_state is not None and authority is None:
        raise ValueError("PHASE8_READY_AUTHORITY_STATE_INVALID")
    authority_snapshot = authority_status(authority, at=now)
    canonical_active = authority_snapshot["status"] == "UNIFIED_OWNER_ACTIVE"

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
    ready_registry = _ready_registry_index(prior_state)

    pending_contracts = _contract_tuple(
        opportunity_state=opportunity_state,
        market_context_state=market_context_state,
        qualification_state=qualification_state,
        target_exit_state=target_exit_state,
        canonical_active=False,
    )
    active_contracts = _contract_tuple(
        opportunity_state=opportunity_state,
        market_context_state=market_context_state,
        qualification_state=qualification_state,
        target_exit_state=target_exit_state,
        canonical_active=True,
    )

    contexts: list[dict[str, Any]] = []
    for row in target_rows:
        oid = str(row.get("opportunity_id") or "")
        gid = str(row.get("generation_id") or "")
        key = _key(oid, gid)
        context = _classify(
            row,
            qualification_row=qualification_index.get((oid, gid)),
            market_row=market_index.get((oid,)),
            opportunity_row=opportunity_index.get((oid,)),
            now=now,
            pre_activation_complete_keys=inherited_pre_activation,
            prior_row=prior_index.get(key),
            prior_ready_row=ready_registry.get(key),
            pending_contract_versions=pending_contracts,
            active_contract_versions=active_contracts,
            authority_state=authority,
            admission_dependencies=admission_dependencies,
        )
        contexts.append(context)

        if context.get("plan_status") == "CANONICAL_READY":
            existing = ready_registry.get(key)
            if existing is not None:
                if str(existing.get("plan_hash") or "") != str(context.get("plan_hash") or ""):
                    raise ValueError("PHASE8_CANONICAL_READY_HASH_DRIFT")
            else:
                ready_registry[key] = deepcopy(context)

    contexts.sort(
        key=lambda row: (
            str(row.get("symbol") or ""),
            str(row.get("opportunity_id") or ""),
            str(row.get("generation_id") or ""),
        )
    )
    registry_rows = sorted(
        ready_registry.values(),
        key=lambda row: (
            str(row.get("decision_at") or ""),
            str(row.get("signal_id") or ""),
        ),
    )
    statuses = Counter(str(row.get("plan_status") or "UNKNOWN") for row in contexts)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": _iso(now),
        "activation_watermark": _iso(activation),
        "pre_activation_complete_keys": sorted(inherited_pre_activation),
        "authority_mode": AUTHORITY_MODE_ACTIVE if canonical_active else AUTHORITY_MODE_PENDING,
        "ready_authority": authority_snapshot,
        "active_ready_owner": authority_snapshot["active_ready_owner"],
        "superseded_ready_owner": authority_snapshot.get("superseded_ready_owner"),
        "promotion_state": "CANONICAL_ACTIVE" if canonical_active else "CANONICAL_PENDING",
        "upstream": {
            "target_exit_model": target_exit_state.get("model"),
            "target_exit_schema_version": target_exit_state.get("schema_version"),
            "target_exit_evaluated_at": _iso(source_time),
            "target_exit_age_seconds": age,
            "qualification_model": qualification_state.get("model"),
            "market_context_model": market_context_state.get("model"),
            "opportunity_model": opportunity_state.get("model"),
            "parent_thesis_model": (
                parent_thesis_state.get("model")
                if isinstance(parent_thesis_state, Mapping)
                else None
            ),
            "parent_thesis_status": admission_dependencies.get("parent_status"),
            "lane_entry_timing_model": (
                lane_entry_timing_state.get("model")
                if isinstance(lane_entry_timing_state, Mapping)
                else None
            ),
            "lane_entry_timing_status": admission_dependencies.get("timing_status"),
        },
        "counts": {
            "opportunities": len(contexts),
            "canonical_plan_candidates": sum(
                row.get("plan_status") == "CANONICAL_PLAN_CANDIDATE"
                for row in contexts
            ),
            "canonical_ready_current": sum(
                row.get("plan_status") == "CANONICAL_READY"
                for row in contexts
            ),
            "canonical_ready_registry": len(registry_rows),
            "canonical_admission_wait": sum(
                row.get("plan_status") == "WAIT_CANONICAL_ADMISSION_DEPENDENCY"
                for row in contexts
            ),
            "plan_statuses": dict(sorted(statuses.items())),
        },
        "contract_versions": active_contracts if canonical_active else pending_contracts,
        "opportunity_identity_preserved": True,
        "generation_identity_preserved": True,
        "symbol_only_join": False,
        "future_source_read": False,
        "outcome_source_read": False,
        "retrospective_join": False,
        "retroactive_ready": False,
        "duplicate_ready_owner": False,
        "opportunity_mutation": OPPORTUNITY_MUTATION,
        "market_context_mutation": MARKET_CONTEXT_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "entry_mutation": ENTRY_MUTATION,
        "invalidation_mutation": INVALIDATION_MUTATION,
        "target_mutation": TARGET_MUTATION,
        "ready_mutation": canonical_active,
        "paper_mutation": PAPER_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "be_mutation": BE_MUTATION,
        "live_order_change": LIVE_ORDER_CHANGE,
        "decision_authority": (
            DECISION_AUTHORITY_ACTIVE if canonical_active else DECISION_AUTHORITY_PENDING
        ),
        "execution_effect": EXECUTION_EFFECT,
        "shadow_only": not canonical_active,
        "ready_registry": registry_rows,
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
    # Immutable READY registry participates in deduplication even if the exact
    # generation is no longer present in current upstream contexts.
    for row in _rows(prior_state or {}, "ready_registry"):
        key = _key(row.get("opportunity_id"), row.get("generation_id"))
        prior.setdefault(key, row)

    events: list[dict[str, Any]] = []
    for row in _rows(current_state, "contexts"):
        key = _key(row.get("opportunity_id"), row.get("generation_id"))
        before = prior.get(key)

        if row.get("plan_status") == "CANONICAL_READY":
            if (
                isinstance(before, Mapping)
                and before.get("plan_status") == "CANONICAL_READY"
                and str(before.get("plan_hash") or "") == str(row.get("plan_hash") or "")
            ):
                continue
            event_type = "CANONICAL_READY_EMITTED"
        elif before is None:
            event_type = "CANONICAL_PLAN_PENDING_INITIALIZED"
        elif _signature(before) != _signature(row):
            event_type = "CANONICAL_PLAN_PENDING_STATE_CHANGED"
        else:
            continue

        is_ready = event_type == "CANONICAL_READY_EMITTED"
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
            "authority_mode": row.get("authority_mode"),
            "ready_owner": (
                NEW_READY_OWNER if is_ready else current_state.get("active_ready_owner")
            ),
            "execution_effect": "NONE",
            "ready_mutation": is_ready,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        })
    return events


def build_ready_feed(
    state: Mapping[str, Any],
    *,
    consumer_state: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    signals = []
    for row in _rows(state, "ready_registry"):
        if row.get("plan_status") != "CANONICAL_READY":
            continue
        if row.get("canonical_ready") is not True or row.get("immutable") is not True:
            raise ValueError("PHASE8_READY_FEED_NONCANONICAL_ROW")
        plan = row.get("plan")
        if not isinstance(plan, Mapping):
            raise ValueError("PHASE8_READY_FEED_PLAN_MISSING")
        signals.append({
            "signal_id": row.get("signal_id"),
            "opportunity_id": row.get("opportunity_id"),
            "generation_id": row.get("generation_id"),
            "symbol": row.get("symbol"),
            "side": row.get("side"),
            "decision_at": row.get("decision_at"),
            "ready_at": row.get("ready_at"),
            "plan_hash": row.get("plan_hash"),
            "canonical_ready": True,
            "immutable": True,
            "ready_owner": NEW_READY_OWNER,
            "plan": deepcopy(dict(plan)),
        })
    consumer = (
        dict(consumer_state)
        if isinstance(consumer_state, Mapping)
        and str(consumer_state.get("model") or "")
        == "SPOT_V4_PHASE9_CONSUMER_CUTOVER_V1"
        and str(consumer_state.get("ready_owner") or "") == NEW_READY_OWNER
        else {}
    )
    return {
        "model": "SPOT_V4_CANONICAL_READY_FEED_V1",
        "schema_version": "1.1.0",
        "evaluated_at": state.get("evaluated_at"),
        "ready_owner": state.get("active_ready_owner"),
        "authority_mode": state.get("authority_mode"),
        "cutover_at": (state.get("ready_authority") or {}).get("cutover_at"),
        "paper_consumer_connected": bool(
            consumer.get("paper_consumer_connected") is True
        ),
        "paper_consumer_owner": consumer.get("paper_consumer_owner"),
        "telegram_consumer_connected": bool(
            consumer.get("telegram_consumer_connected") is True
        ),
        "telegram_consumer_owner": consumer.get("telegram_consumer_owner"),
        "be_consumer_connected": bool(
            consumer.get("be_consumer_connected") is True
        ),
        "be_consumer_owner": consumer.get("be_consumer_owner"),
        "consumer_cutover_at": consumer.get("cutover_at"),
        "live_order_change": False,
        "signal_count": len(signals),
        "signals": signals,
    }


__all__ = [
    "AUTHORITY_MODE",
    "AUTHORITY_MODE_ACTIVE",
    "AUTHORITY_MODE_PENDING",
    "MODEL",
    "SCHEMA_VERSION",
    "build_canonical_plan_registry",
    "build_ready_feed",
    "classify_canonical_plan_changes",
]
