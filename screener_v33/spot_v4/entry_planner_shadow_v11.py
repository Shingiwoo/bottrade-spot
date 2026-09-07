from __future__ import annotations

"""Additive Entry Planner Shadow V1.1 for four previously under-specified cells."""

from copy import deepcopy
from typing import Any, Mapping

from screener_v33.spot_v4 import entry_planner_shadow as v1
from screener_v33.spot_v4.persistent_setup_episode import (
    matrix_cell_parts,
    normalized_setup_family,
)
from screener_v33.spot_v4.strategy_matrix_shadow import extract_facts

MODEL = "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_1"
SCHEMA_VERSION = "1.1.0"
ENTRY_PLAN_VERSION = "SPOT_V4_ENTRY_PLANNER_CONTRACT_V1_1"
EXECUTION_EFFECT = "NONE"

V11_ENTRY_TYPE_BY_CELL = {
    "MEDIUM_MOMENTUM": "PENDING_RETEST",
    "SWING_MOMENTUM": "PENDING_RETEST",
    "MEDIUM_TREND_FOLLOWING": "PENDING_PULLBACK",
    "SWING_TREND_FOLLOWING": "PENDING_PULLBACK",
}


def entry_type_for_cell(cell: str) -> str:
    value = str(cell or "").upper()
    return V11_ENTRY_TYPE_BY_CELL.get(value, v1.entry_type_for_cell(value))


def _float(value: Any) -> float | None:
    return v1._float(value)


def _v11_plan(
    *,
    early_registration: Mapping[str, Any],
    macro_registration: Mapping[str, Any] | None,
    matrix_cell: str,
    decision_at: Any,
    causal_geometry: Mapping[str, Any] | None,
) -> dict[str, Any]:
    cell = str(matrix_cell or "").upper()
    geometry = dict(causal_geometry or {})
    entry_reference = _float(geometry.get("entry_reference"))
    if entry_reference is None or entry_reference <= 0:
        surrogate_early = dict(early_registration)
        surrogate_early.pop("observer_market_price", None)
        plan = v1.build_entry_plan(
            early_registration=surrogate_early,
            macro_registration=macro_registration,
            matrix_cell="FAST_MOMENTUM",
            decision_at=decision_at,
            causal_geometry=geometry,
        )
        plan["model"] = MODEL
        plan["schema_version"] = SCHEMA_VERSION
        plan["entry_plan_version"] = ENTRY_PLAN_VERSION
        plan["matrix_cell"] = cell
        lane, family = matrix_cell_parts(cell)
        plan["mode"] = lane
        plan["lane"] = lane
        plan["strategy_family"] = normalized_setup_family(family)
        plan["strategy_subtype"] = cell
        plan["strategy_id"] = f"STRATEGY_MATRIX_V1_{cell}"
        plan["entry_type"] = V11_ENTRY_TYPE_BY_CELL[cell]
        plan["entry_plan_state"] = "EVIDENCE_MISSING"
        plan["status"] = "EVIDENCE_MISSING"
        reasons = list(plan.get("evidence_missing") or [])
        reasons.append("V11_LANE_ENTRY_REFERENCE_MISSING")
        plan["evidence_missing"] = sorted(set(str(x) for x in reasons))
        plan["terminal_reason"] = plan["evidence_missing"][0]
        plan["plan_sha256"] = None
        plan["plan_sha256"] = v1.sha256_json(
            {key: value for key, value in plan.items() if key != "plan_sha256"}
        )
        return plan

    surrogate_early = deepcopy(dict(early_registration))
    surrogate_early["observer_market_price"] = entry_reference
    plan = v1.build_entry_plan(
        early_registration=surrogate_early,
        macro_registration=macro_registration,
        matrix_cell="FAST_MOMENTUM",
        decision_at=decision_at,
        causal_geometry=geometry,
    )

    lane, family = matrix_cell_parts(cell)
    family = normalized_setup_family(family)
    entry_type = V11_ENTRY_TYPE_BY_CELL[cell]
    facts = extract_facts(early_registration, macro_registration or {})
    decision = v1._ts(decision_at)
    if decision is None:
        raise ValueError("PLANNER_DECISION_TIMESTAMP_INVALID")

    snapshot = {
        "detection_id": early_registration.get("detection_id"),
        "matrix_cell": cell,
        "decision_at": v1.utc_iso(decision),
        "early": v1._snapshot_without_outcome(early_registration),
        "macro": v1._snapshot_without_outcome(macro_registration or {}),
        "causal_geometry": v1._snapshot_without_outcome(geometry),
    }
    snapshot_hash = v1.sha256_json(snapshot)
    strategy_candidate_id = f"{early_registration.get('detection_id')}::{cell}"
    entry_plan_id = "EPL-" + v1.sha256_json(
        {
            "strategy_candidate_id": strategy_candidate_id,
            "matrix_cell": cell,
            "snapshot_hash": snapshot_hash,
            "entry_type": entry_type,
        }
    )[:24]

    plan.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "entry_plan_version": ENTRY_PLAN_VERSION,
            "entry_plan_id": entry_plan_id,
            "strategy_candidate_id": strategy_candidate_id,
            "strategy_id": f"STRATEGY_MATRIX_V1_{cell}",
            "strategy_version": "SPOT_V4_STRATEGY_MATRIX_SHADOW_V1",
            "mode": lane,
            "lane": lane,
            "strategy_family": family,
            "strategy_subtype": cell,
            "matrix_cell": cell,
            "entry_type": entry_type,
            "entry_zone_low": entry_reference,
            "entry_zone_high": entry_reference,
            "max_entry_ceiling": entry_reference,
            "entry_reference_price": entry_reference,
            "entry_reference": entry_reference,
            "entry_reference_source": geometry.get("entry_reference_source"),
            "entry_condition": geometry.get("entry_condition"),
            "snapshot_hash": snapshot_hash,
            "distance_from_breakout_pct": (
                facts.get("vs_prev1h_high_pct")
                if lane == "FAST"
                else facts.get("vs_prev4h_high_pct")
            ),
            "momentum_freshness": (
                early_registration.get("observer_detection_age_min")
                if family == "MOMENTUM"
                else None
            ),
        }
    )
    plan["plan_sha256"] = None
    plan["plan_sha256"] = v1.sha256_json(
        {key: value for key, value in plan.items() if key != "plan_sha256"}
    )
    return plan


def build_entry_plan(
    *,
    early_registration: Mapping[str, Any],
    macro_registration: Mapping[str, Any] | None,
    matrix_cell: str,
    decision_at: Any,
    causal_geometry: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    cell = str(matrix_cell or "").upper()
    if cell not in V11_ENTRY_TYPE_BY_CELL:
        return v1.build_entry_plan(
            early_registration=early_registration,
            macro_registration=macro_registration,
            matrix_cell=cell,
            decision_at=decision_at,
            causal_geometry=causal_geometry,
        )
    return _v11_plan(
        early_registration=early_registration,
        macro_registration=macro_registration,
        matrix_cell=cell,
        decision_at=decision_at,
        causal_geometry=causal_geometry,
    )


def bind_episode(plan: Mapping[str, Any], episode: Mapping[str, Any]) -> dict[str, Any]:
    return v1.bind_episode(plan, episode)


def planner_contract() -> dict[str, Any]:
    contract = dict(v1.planner_contract())
    contract.update(
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "entry_plan_version": ENTRY_PLAN_VERSION,
            "baseline_v1_mutation": False,
            "v11_policy_mapping": dict(V11_ENTRY_TYPE_BY_CELL),
            "v11_targeted_cells": sorted(V11_ENTRY_TYPE_BY_CELL),
        }
    )
    under = set(contract.get("under_specified_entry_cells") or [])
    under.difference_update(V11_ENTRY_TYPE_BY_CELL)
    contract["under_specified_entry_cells"] = sorted(under)
    mapping = dict(contract.get("policy_mapping") or {})
    mapping.update(V11_ENTRY_TYPE_BY_CELL)
    contract["policy_mapping"] = mapping
    return contract


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "ENTRY_PLAN_VERSION",
    "EXECUTION_EFFECT",
    "V11_ENTRY_TYPE_BY_CELL",
    "entry_type_for_cell",
    "build_entry_plan",
    "bind_episode",
    "planner_contract",
]
