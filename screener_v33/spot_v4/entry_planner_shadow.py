from __future__ import annotations

"""Research-only Strategy Matrix execution-policy planner.

The planner separates strategy/thesis detection from entry execution.  It
consumes only point-in-time fields whose timestamps are not after the planner
decision.  It never mutates Strategy Matrix V1, READY, Telegram, paper owner
state, or live orders.
"""

from datetime import UTC, datetime
import hashlib
import json
import math
from typing import Any, Mapping

from .strategy_matrix_shadow import extract_facts
from .persistent_setup_episode import matrix_cell_parts, normalized_setup_family

MODEL = "SPOT_V4_ENTRY_PLANNER_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
LIVE_ORDER_CHANGE = False
PRODUCTION_MUTATION = False
STRATEGY_MUTATION = False
READY_MUTATION = False
TELEGRAM_MUTATION = False
MARKET_FETCH = False

ENTRY_PLAN_VERSION = "SPOT_V4_ENTRY_PLANNER_CONTRACT_V1"
SIDE = "LONG"

ENTRY_TYPES = frozenset(
    {
        "CURRENT_PRICE",
        "PENDING_PULLBACK",
        "PENDING_RETEST",
        "RECLAIM",
        "EVIDENCE_MISSING",
    }
)

# Only mappings directly supported by the V1 handoff are enabled.  Other cells
# fail closed rather than receiving an invented execution policy.
ENTRY_TYPE_BY_CELL = {
    "FAST_MOMENTUM": "CURRENT_PRICE",
    "FAST_BREAKOUT": "PENDING_RETEST",
    "MEDIUM_BREAKOUT": "PENDING_RETEST",
    "SWING_BREAKOUT": "PENDING_RETEST",
    "MEDIUM_PULLBACK": "PENDING_PULLBACK",
    "SWING_PULLBACK": "PENDING_PULLBACK",
    "SWING_REVERSAL_RECLAIM": "RECLAIM",
}
UNDER_SPECIFIED_ENTRY_CELLS = frozenset(
    {
        "FAST_PULLBACK",
        "FAST_REVERSAL_EXHAUSTION",
        "MEDIUM_MOMENTUM",
        "MEDIUM_TREND_FOLLOWING",
        "MEDIUM_REVERSAL_EXHAUSTION",
        "SWING_MOMENTUM",
        "SWING_TREND_FOLLOWING",
    }
)

PLAN_STATES = frozenset(
    {
        "PLANNED",
        "WAITING_FOR_FILL",
        "FILLED",
        "INVALIDATED_UNFILLED",
        "EXPIRED_UNFILLED",
        "CANCELLED_SHADOW",
        "EVIDENCE_MISSING",
    }
)

OUTCOME_FORBIDDEN_FIELDS = frozenset(
    {
        "mfe_pct",
        "mae_pct",
        "max_price",
        "min_price",
        "current_return_pct",
        "up_hits",
        "down_hits",
        "horizon_returns_pct",
        "highest_tp_hit",
        "first_hit_at",
    }
)


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def utc_iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def sha256_json(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def entry_type_for_cell(cell: str) -> str:
    value = str(cell or "").upper()
    if value in ENTRY_TYPE_BY_CELL:
        return ENTRY_TYPE_BY_CELL[value]
    return "EVIDENCE_MISSING"


def reconstruct_level(reference_price: Any, reference_vs_level_pct: Any) -> float | None:
    """Invert pct(reference_price, level) = (reference/level - 1) * 100."""
    reference = _float(reference_price)
    pct = _float(reference_vs_level_pct)
    if reference is None or reference <= 0 or pct is None:
        return None
    denominator = 1.0 + pct / 100.0
    if denominator <= 0:
        return None
    return reference / denominator


def _causal_timestamp_check(
    *,
    source_name: str,
    source_at: Any,
    decision_at: datetime,
    reasons: list[str],
) -> None:
    if source_at in (None, ""):
        return
    stamp = _ts(source_at)
    if stamp is None:
        reasons.append(f"TIMESTAMP_INVALID:{source_name}")
    elif stamp > decision_at:
        reasons.append(f"LOOKAHEAD_BLOCKED:{source_name}")


def _snapshot_without_outcome(value: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: item
        for key, item in value.items()
        if str(key).lower() not in OUTCOME_FORBIDDEN_FIELDS
    }


def _geometry_mapping(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _structural_invalid(geometry: Mapping[str, Any]) -> tuple[float | None, str | None]:
    for key in ("execution_invalid", "invalid_below", "invalidation_price"):
        price = _float(geometry.get(key))
        if price is not None and price > 0:
            return price, str(geometry.get("invalidation_source") or key).upper()
    sr = geometry.get("support_resistance")
    sr = sr if isinstance(sr, Mapping) else {}
    for key in ("structural_invalid", "invalid_below"):
        price = _float(sr.get(key))
        if price is not None and price > 0:
            return price, f"SUPPORT_RESISTANCE:{key.upper()}"
    return None, None


def _thesis_invalid(geometry: Mapping[str, Any]) -> tuple[float | None, str | None]:
    for key in ("thesis_invalid", "thesis_invalidation", "structural_thesis_invalid"):
        price = _float(geometry.get(key))
        if price is not None and price > 0:
            return price, str(geometry.get("thesis_invalidation_source") or key).upper()
    return None, None


def _normalized_targets(
    geometry: Mapping[str, Any], *, entry: float
) -> tuple[list[dict[str, Any]], list[str]]:
    raw = geometry.get("targets")
    if not isinstance(raw, list):
        return [], []
    targets: list[dict[str, Any]] = []
    sources: list[str] = []
    prior = entry
    for item in raw[:10]:
        if isinstance(item, Mapping):
            price = _float(item.get("price"))
            source = str(item.get("source") or "EXISTING_TARGET_PROVIDER")
            kind = str(item.get("kind") or "TARGET")
        else:
            price = _float(item)
            source = "EXISTING_TARGET_PROVIDER"
            kind = "TARGET"
        if price is None or price <= prior:
            continue
        targets.append(
            {
                "level": len(targets) + 1,
                "label": f"TP{len(targets) + 1}",
                "price": round(price, 12),
                "source": source,
                "kind": kind,
            }
        )
        sources.append(source)
        prior = price
    return targets, sources


def _entry_reference(
    *,
    cell: str,
    entry_type: str,
    early: Mapping[str, Any],
    facts: Mapping[str, Any],
) -> tuple[float | None, str | None, dict[str, Any], list[str]]:
    reasons: list[str] = []
    checkpoint = _float(early.get("checkpoint_price"))
    detected = _float(early.get("detection_executable_fill_price"))
    observer = _float(early.get("observer_market_price"))
    reference: float | None = None
    source: str | None = None
    metadata: dict[str, Any] = {}

    if entry_type == "CURRENT_PRICE":
        reference = observer or detected
        source = "FROZEN_OBSERVER_PRICE" if observer is not None else "DETECTION_EXECUTABLE_FILL_PRICE"
        if reference is None:
            reasons.append("CURRENT_PRICE_REFERENCE_MISSING")
        metadata["max_entry_ceiling"] = reference
        metadata["entry_condition"] = "FIRST_POST_PLAN_OBSERVATION_AT_OR_BELOW_CEILING"
    elif entry_type == "PENDING_PULLBACK":
        reference = reconstruct_level(checkpoint, facts.get("dist_ema13_5m_pct"))
        source = "RECONSTRUCTED_CAUSAL_EMA13_5M"
        if reference is None:
            reasons.append("EMA13_5M_REFERENCE_MISSING")
        metadata["max_entry_ceiling"] = reference
        metadata["entry_condition"] = "FIRST_POST_PLAN_TOUCH_OF_FROZEN_EMA13_5M_REFERENCE"
    elif entry_type == "PENDING_RETEST":
        lane, _ = matrix_cell_parts(cell)
        pct_key = "vs_prev1h_high_pct" if lane == "FAST" else "vs_prev4h_high_pct"
        reference = reconstruct_level(checkpoint, facts.get(pct_key))
        source = (
            "RECONSTRUCTED_CAUSAL_PREV_1H_HIGH"
            if lane == "FAST"
            else "RECONSTRUCTED_CAUSAL_PREV_4H_HIGH"
        )
        if reference is None:
            reasons.append("BREAKOUT_REFERENCE_MISSING")
        metadata["max_entry_ceiling"] = reference
        metadata["entry_condition"] = "BREAK_ABOVE_FROZEN_REFERENCE_THEN_FIRST_RETEST"
        metadata["breakout_reference_pct_key"] = pct_key
    elif entry_type == "RECLAIM":
        geometry = _geometry_mapping(early.get("reclaim_geometry"))
        reference = _float(
            geometry.get("reclaim_level")
            or geometry.get("entry_reference")
        )
        source = "EXPLICIT_CAUSAL_RECLAIM_GEOMETRY"
        if reference is None:
            reasons.append("EXPLICIT_RECLAIM_EVIDENCE_MISSING")
        metadata["max_entry_ceiling"] = reference
        metadata["entry_condition"] = "RECLAIM_ACCEPTANCE_THEN_FIRST_RETEST"
    else:
        reasons.append("ENTRY_POLICY_UNDER_SPECIFIED")

    return reference, source, metadata, reasons


def build_entry_plan(
    *,
    early_registration: Mapping[str, Any],
    macro_registration: Mapping[str, Any] | None,
    matrix_cell: str,
    decision_at: Any,
    causal_geometry: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    decision = _ts(decision_at)
    if decision is None:
        raise ValueError("PLANNER_DECISION_TIMESTAMP_INVALID")

    early = _snapshot_without_outcome(early_registration)
    macro = _snapshot_without_outcome(macro_registration or {})
    geometry = _snapshot_without_outcome(_geometry_mapping(causal_geometry))
    cell = str(matrix_cell).upper()
    lane, family = matrix_cell_parts(cell)
    family = normalized_setup_family(family)
    entry_type = entry_type_for_cell(cell)
    facts = extract_facts(early, macro)

    reasons: list[str] = []
    _causal_timestamp_check(
        source_name="detection_executable_fill_at",
        source_at=early.get("detection_executable_fill_at"),
        decision_at=decision,
        reasons=reasons,
    )
    _causal_timestamp_check(
        source_name="features_closed_bar_cutoff_at",
        source_at=(early.get("features_at_detection") or {}).get("closed_bar_cutoff_at")
        if isinstance(early.get("features_at_detection"), Mapping)
        else None,
        decision_at=decision,
        reasons=reasons,
    )
    _causal_timestamp_check(
        source_name="observer_registered_at",
        source_at=early.get("observer_registered_at"),
        decision_at=decision,
        reasons=reasons,
    )
    _causal_timestamp_check(
        source_name="geometry_observed_at",
        source_at=geometry.get("observed_at") or geometry.get("snapshot_as_of"),
        decision_at=decision,
        reasons=reasons,
    )

    entry_reference, entry_source, metadata, entry_reasons = _entry_reference(
        cell=cell, entry_type=entry_type, early=early, facts=facts
    )
    reasons.extend(entry_reasons)

    invalid, invalid_source = _structural_invalid(geometry)
    thesis_invalid, thesis_invalid_source = _thesis_invalid(geometry)
    if invalid is None:
        reasons.append("EXECUTION_INVALIDATION_EVIDENCE_MISSING")
    if entry_reference is not None and invalid is not None and invalid >= entry_reference:
        reasons.append("EXECUTION_INVALIDATION_GEOMETRY_INVALID")

    targets, target_sources = (
        _normalized_targets(geometry, entry=entry_reference)
        if entry_reference is not None
        else ([], [])
    )
    if not targets:
        reasons.append("TARGET_PROVIDER_EVIDENCE_MISSING")

    risk_pct = None
    rr_to_tp1 = None
    if (
        entry_reference is not None
        and invalid is not None
        and 0 < invalid < entry_reference
    ):
        risk_pct = (entry_reference - invalid) / entry_reference * 100.0
        if targets:
            rr_to_tp1 = (targets[0]["price"] - entry_reference) / (
                entry_reference - invalid
            )

    room_state = geometry.get("room_state")
    if room_state is None and isinstance(geometry.get("support_resistance"), Mapping):
        room_state = geometry["support_resistance"].get("room_state")

    detected_at = early.get("detection_executable_fill_at")
    detected_price = _float(early.get("detection_executable_fill_price"))
    first_discovered_at = early.get("first_discovered_at")
    first_discovery_price = _float(early.get("checkpoint_price"))
    prior_move = _float(early.get("detection_fill_move_from_checkpoint_pct"))

    snapshot = {
        "detection_id": early.get("detection_id"),
        "matrix_cell": cell,
        "decision_at": utc_iso(decision),
        "early": early,
        "macro": macro,
        "causal_geometry": geometry,
    }
    snapshot_hash = sha256_json(snapshot)

    complete_geometry = not reasons
    state = "WAITING_FOR_FILL" if complete_geometry else "EVIDENCE_MISSING"
    strategy_candidate_id = f"{early.get('detection_id')}::{cell}"
    plan_seed = {
        "strategy_candidate_id": strategy_candidate_id,
        "matrix_cell": cell,
        "snapshot_hash": snapshot_hash,
        "entry_type": entry_type,
    }
    entry_plan_id = "EPL-" + sha256_json(plan_seed)[:24]

    plan: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "live_order_change": LIVE_ORDER_CHANGE,
        "production_mutation": PRODUCTION_MUTATION,
        "strategy_mutation": STRATEGY_MUTATION,
        "ready_mutation": READY_MUTATION,
        "telegram_mutation": TELEGRAM_MUTATION,
        "market_fetch": MARKET_FETCH,
        "selection_uses_outcome": False,
        "outcome_selection_feedback": "FORBIDDEN",
        "entry_plan_version": ENTRY_PLAN_VERSION,
        "entry_plan_id": entry_plan_id,
        "setup_episode_id": None,
        "strategy_candidate_id": strategy_candidate_id,
        "strategy_id": f"STRATEGY_MATRIX_V1_{cell}",
        "strategy_version": "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1",
        "mode": lane,
        "lane": lane,
        "strategy_family": family,
        "strategy_subtype": cell,
        "matrix_cell": cell,
        "symbol": str(early.get("symbol") or "").upper(),
        "side": SIDE,
        "setup_detected_at": detected_at,
        "setup_detected_price": detected_price,
        "entry_plan_created_at": utc_iso(decision),
        "plan_frozen_at": utc_iso(decision),
        "entry_type": entry_type,
        "entry_zone_low": entry_reference,
        "entry_zone_high": entry_reference,
        "entry_zone_model": "FROZEN_POINT_REFERENCE_V1",
        "max_entry_ceiling": metadata.get("max_entry_ceiling"),
        "entry_reference_price": entry_reference,
        "entry_reference": entry_reference,
        "entry_reference_source": entry_source,
        "entry_condition": metadata.get("entry_condition"),
        "entry_wait_started_at": utc_iso(decision),
        "first_entry_touch_at": None,
        "fill_at": None,
        "fill_price": None,
        "fill_model": "POINT_SNAPSHOT_PROXY",
        "early_failure_invalid": None,
        "execution_invalid": invalid,
        "invalidation_price": invalid,
        "invalidation_source": invalid_source,
        "thesis_invalid": thesis_invalid,
        "thesis_invalidation_source": thesis_invalid_source,
        "targets": targets,
        "target_sources": target_sources,
        "risk_pct": round(risk_pct, 6) if risk_pct is not None else None,
        "rr_to_tp1": round(rr_to_tp1, 6) if rr_to_tp1 is not None else None,
        "room_state": room_state,
        "episode_started_at": None,
        "episode_age_minutes": 0.0,
        "current_generation_id": early.get("detection_id"),
        "generation_count": 1,
        "first_discovered_at": first_discovered_at,
        "first_discovery_price": first_discovery_price,
        "first_valid_structure_at": None,
        "first_valid_structure_price": None,
        "local_chase_pct": prior_move,
        "move_from_first_discovery_pct": prior_move,
        "move_from_episode_origin_pct": None,
        "move_from_first_structure_pct": None,
        "prior_move_consumed_pct": prior_move,
        "distance_from_base_pct": None,
        "distance_from_breakout_pct": (
            facts.get("vs_prev1h_high_pct")
            if lane == "FAST"
            else facts.get("vs_prev4h_high_pct")
        ),
        "breakout_age_minutes": None,
        "momentum_freshness": (
            early.get("observer_detection_age_min")
            if cell == "FAST_MOMENTUM"
            else None
        ),
        "remaining_room_pct": geometry.get("remaining_room_pct"),
        "status": state,
        "entry_plan_state": state,
        "terminal_reason": reasons[0] if reasons else None,
        "evidence_missing": reasons,
        "snapshot_hash": snapshot_hash,
        "plan_sha256": None,
    }
    plan["plan_sha256"] = sha256_json(
        {key: value for key, value in plan.items() if key != "plan_sha256"}
    )
    return plan


def bind_episode(plan: Mapping[str, Any], episode: Mapping[str, Any]) -> dict[str, Any]:
    updated = json.loads(json.dumps(dict(plan)))
    updated["setup_episode_id"] = episode.get("episode_id")
    updated["episode_started_at"] = episode.get("opened_at")
    updated["generation_count"] = int(episode.get("generation_count") or 1)
    detected = _ts(updated.get("setup_detected_at"))
    opened = _ts(episode.get("opened_at"))
    if detected is not None and opened is not None:
        updated["episode_age_minutes"] = round(
            max(0.0, (detected - opened).total_seconds() / 60.0), 6
        )
    updated["plan_sha256"] = sha256_json(
        {key: value for key, value in updated.items() if key != "plan_sha256"}
    )
    return updated


def planner_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "live_order_change": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "market_fetch": False,
        "selection_uses_outcome": False,
        "entry_types": sorted(ENTRY_TYPES),
        "policy_mapping": dict(ENTRY_TYPE_BY_CELL),
        "under_specified_entry_cells": sorted(UNDER_SPECIFIED_ENTRY_CELLS),
        "outcome_fields_forbidden_from_selection": sorted(OUTCOME_FORBIDDEN_FIELDS),
        "point_in_time_only": True,
        "symbol_only_dedup": False,
        "target_engine_reimplementation": False,
        "support_resistance_engine_reimplementation": False,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "EXECUTION_EFFECT",
    "ENTRY_TYPES",
    "ENTRY_TYPE_BY_CELL",
    "UNDER_SPECIFIED_ENTRY_CELLS",
    "PLAN_STATES",
    "entry_type_for_cell",
    "reconstruct_level",
    "build_entry_plan",
    "bind_episode",
    "planner_contract",
]
