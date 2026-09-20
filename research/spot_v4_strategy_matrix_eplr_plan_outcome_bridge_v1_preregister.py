#!/usr/bin/env python3
from __future__ import annotations

"""Pre-outcome freeze for Strategy Matrix EPLR exact-plan lifecycle bridge.

This stage reads only the frozen V3.1 causal/plan dataset plus the exact
persisted EPLR planner artifacts already named by V3.1.  It does not read
market outcomes, detection movement outcomes, or any legacy EPL-* outcome
namespace.
"""

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_STRATEGY_MATRIX_EPLR_PLAN_OUTCOME_BRIDGE_V1_PREREGISTER"
SCHEMA_VERSION = "1.0.0"
PLAN_NAMESPACE = "STRATEGY_MATRIX_P3P4_PLANNER"

EXPECTED_V31_DATASET_SHA = (
    "21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee"
)
EXPECTED_V31_FIXTURE_SHA = (
    "064c3f6b8e0d6292a2392988424eb828401fb5f1a9a693b4440ddc6437f631b8"
)

SETTLEMENT_POLICY = {
    "model": "EXACT_EPLR_FROZEN_PLAN_24H_5M_LIFECYCLE_V1",
    "market_source": "BINANCE_SPOT_PUBLIC_KLINES",
    "interval": "5m",
    "horizon_hours": 24,
    "bar_selection": "CLOSED_5M_WITH_OPEN_TIME_STRICTLY_AFTER_PLAN_FROZEN_AT",
    "entry_activation": {
        "CURRENT_PRICE": "FIRST_POST_PLAN_OBSERVATION_AT_OR_BELOW_FROZEN_CEILING",
        "PENDING_PULLBACK": "FIRST_POST_PLAN_TOUCH_OF_FROZEN_ENTRY_REFERENCE",
        "PENDING_RETEST": "FIRST_POST_PLAN_TOUCH_OF_FROZEN_ENTRY_REFERENCE",
    },
    "entry_zone_authority": "FROZEN_EPLR_ENTRY_ZONE",
    "invalidation_authority": "FROZEN_EPLR_INVALIDATION",
    "target_authority": "FROZEN_EPLR_TARGET_LADDER",
    "target_recompute_from_fill": False,
    "prefill_invalidation": "INVALIDATED_UNFILLED",
    "entry_and_invalidation_same_bar": "AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR",
    "fill_bar_terminal_evidence": "EXCLUDED",
    "tp1_and_stop_same_bar_after_fill": "AMBIGUOUS_TP1_STOP_SAME_BAR",
    "ordered_terminal": "FIRST_TOUCH_AFTER_FILL",
    "horizon_open_is_failure": False,
    "no_fill_horizon_is_trade_loss": False,
    "swing_24h_nonterminal_is_failure": False,
    "execution_effect": "NONE",
}

FORBIDDEN_OUTCOME_KEYS = {
    "exact_plan_outcome",
    "detection_movement_outcome",
    "mfe_pct",
    "mae_pct",
    "highest_tp_hit",
    "first_hit_at",
    "up_hits",
    "down_hits",
    "horizon_returns_pct",
    "current_return_pct",
    "terminal_at",
}

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "outcome_source_read": False,
    "market_outcome_read": False,
    "selection_uses_outcome": False,
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "runtime_mutation": False,
    "new_shadow": False,
}


def canonical_json(value: Any) -> str:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    )


def semantic_sha(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def contains_forbidden_outcome_key(value: Any) -> str | None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if str(key).lower() in FORBIDDEN_OUTCOME_KEYS:
                return str(key)
            nested = contains_forbidden_outcome_key(child)
            if nested:
                return nested
    elif isinstance(value, list):
        for child in value:
            nested = contains_forbidden_outcome_key(child)
            if nested:
                return nested
    return None


def _single_plan(row: Mapping[str, Any]) -> Mapping[str, Any] | None:
    candidates = [
        plan
        for plan in row.get("owner_plans") or []
        if isinstance(plan, Mapping) and plan.get("plan_namespace") == PLAN_NAMESPACE
    ]
    if not candidates:
        return None
    if len(candidates) != 1:
        raise ValueError(f"PLANNER_CARDINALITY_INVALID:{row.get('cluster_id')}")
    return candidates[0]


def _persisted_plan(payload: Mapping[str, Any]) -> Mapping[str, Any]:
    nested = payload.get("plan")
    return nested if isinstance(nested, Mapping) else payload


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number


def _freeze_target(item: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "level": item.get("level"),
        "label": item.get("label"),
        "price": _float(item.get("price")),
        "source": item.get("source"),
        "kind": item.get("kind"),
    }


def build_preregistration(
    v31_path: Path, *, observed_at: str | None = None
) -> dict[str, Any]:
    if file_sha(v31_path) != EXPECTED_V31_FIXTURE_SHA:
        raise ValueError("V31_FIXTURE_SHA_DRIFT")
    v31 = load_json(v31_path)
    if v31.get("dataset_sha256") != EXPECTED_V31_DATASET_SHA:
        raise ValueError("V31_DATASET_SHA_DRIFT")
    if v31.get("outcome_source_read") is not False:
        raise ValueError("V31_OUTCOME_BOUNDARY_INVALID")

    frozen_rows: list[dict[str, Any]] = []
    entry_types = Counter()
    plan_states = Counter()
    lanes = Counter()
    route_states = Counter()
    plan_ids: set[str] = set()

    for row in v31.get("rows") or []:
        if not isinstance(row, Mapping):
            continue
        summary = _single_plan(row)
        if summary is None:
            continue

        planner_path = Path(str(summary.get("planner_path") or ""))
        if not planner_path.is_file():
            raise ValueError(
                f"PLANNER_ARTIFACT_MISSING:{row.get('detection_id')}:{planner_path}"
            )
        actual_file_sha = file_sha(planner_path)
        if actual_file_sha != str(summary.get("planner_file_sha256") or ""):
            raise ValueError(f"PLANNER_FILE_SHA_DRIFT:{row.get('detection_id')}")

        payload = load_json(planner_path)
        plan = dict(_persisted_plan(payload))
        if str(plan.get("plan_sha256") or "") != str(summary.get("plan_sha256") or ""):
            raise ValueError(f"PLAN_SHA_DRIFT:{row.get('detection_id')}")

        plan_id = str(plan.get("entry_plan_id") or "")
        if not plan_id.startswith("EPLR-"):
            raise ValueError(f"EPLR_ID_REQUIRED:{row.get('detection_id')}")
        if plan_id in plan_ids:
            raise ValueError(f"EPLR_ID_DUPLICATE:{plan_id}")
        plan_ids.add(plan_id)

        detection_id = str(row.get("detection_id") or "")
        if str(plan.get("current_generation_id") or "") != detection_id:
            raise ValueError(f"DETECTION_ID_MISMATCH:{detection_id}")
        signal_id = str(summary.get("signal_id") or "")
        if str(plan.get("source_signal_id") or "") != signal_id:
            raise ValueError(f"SIGNAL_ID_MISMATCH:{detection_id}")

        targets = [
            _freeze_target(item)
            for item in plan.get("targets") or []
            if isinstance(item, Mapping)
        ]
        if not targets or any(item["price"] is None for item in targets):
            raise ValueError(f"TARGET_LADDER_INVALID:{detection_id}")

        lower = _float(plan.get("entry_zone_low"))
        upper = _float(plan.get("entry_zone_high"))
        entry = _float(
            plan.get("entry_reference")
            if plan.get("entry_reference") is not None
            else plan.get("entry_reference_price")
        )
        invalid = _float(plan.get("invalidation_price"))
        if (
            entry is None
            or lower is None
            or upper is None
            or invalid is None
            or lower > upper
            or invalid >= entry
        ):
            raise ValueError(f"PLAN_GEOMETRY_INVALID:{detection_id}")

        geometry = summary.get("plan_geometry")
        if not isinstance(geometry, Mapping) or not bool(
            geometry.get("full_plan_integrity_pass")
        ):
            raise ValueError(f"V31_FULL_PLAN_INTEGRITY_REQUIRED:{detection_id}")

        state = str(plan.get("entry_plan_state") or plan.get("status") or "")
        evidence_missing = [str(item) for item in plan.get("evidence_missing") or []]
        p4_reviewable = bool(summary.get("p4_reviewable"))
        route_state = str(summary.get("route_state") or "")
        admissible = (
            state == "WAITING_FOR_FILL"
            and not evidence_missing
            and p4_reviewable
            and route_state == "P4_SHADOW_INTAKE_REVIEWABLE"
        )

        frozen = {
            "entry_plan_id": plan_id,
            "plan_sha256": plan.get("plan_sha256"),
            "planner_file_sha256": actual_file_sha,
            "detection_id": detection_id,
            "signal_id": signal_id,
            "symbol": row.get("symbol"),
            "lane": plan.get("lane"),
            "matrix_cell": plan.get("matrix_cell"),
            "strategy_family": plan.get("strategy_family"),
            "owner_strategy_id": summary.get("owner_strategy_id"),
            "owner_strategy_version": summary.get("owner_strategy_version"),
            "entry_plan_state": state,
            "evidence_missing": evidence_missing,
            "p4_reviewable": p4_reviewable,
            "route_state": route_state,
            "planner_admissible": admissible,
            "plan_frozen_at": plan.get("plan_frozen_at"),
            "entry_wait_started_at": plan.get("entry_wait_started_at"),
            "entry_type": plan.get("entry_type"),
            "entry_condition": plan.get("entry_condition"),
            "entry_reference": entry,
            "entry_zone_low": lower,
            "entry_zone_high": upper,
            "max_entry_ceiling": _float(plan.get("max_entry_ceiling")),
            "invalidation_price": invalid,
            "invalidation_source": plan.get("invalidation_source"),
            "targets": targets,
            "risk_pct": _float(
                plan.get("risk_pct")
                if plan.get("risk_pct") is not None
                else summary.get("risk_pct_declared")
            ),
            "rr_to_tp1": _float(
                plan.get("rr_to_tp1")
                if plan.get("rr_to_tp1") is not None
                else summary.get("rr_to_tp1_declared")
            ),
            "room_state": plan.get("room_state"),
            "full_plan_integrity_pass": True,
            "selection_uses_outcome": False,
            "historical_structure_reconstruction": bool(
                plan.get("historical_structure_reconstruction", False)
            ),
        }
        forbidden = contains_forbidden_outcome_key(frozen)
        if forbidden:
            raise ValueError(f"OUTCOME_KEY_FORBIDDEN:{detection_id}:{forbidden}")
        if frozen["historical_structure_reconstruction"]:
            raise ValueError(f"HISTORICAL_STRUCTURE_RECONSTRUCTION:{detection_id}")
        if plan.get("selection_uses_outcome") is not False:
            raise ValueError(f"SELECTION_USES_OUTCOME:{detection_id}")

        frozen_rows.append(frozen)
        entry_types[str(frozen["entry_type"])] += 1
        plan_states[state] += 1
        lanes[str(frozen["lane"])] += 1
        route_states[route_state] += 1

    frozen_rows.sort(
        key=lambda item: (str(item["plan_frozen_at"]), str(item["entry_plan_id"]))
    )
    if len(frozen_rows) != 37:
        raise ValueError(f"PLANNER_ROW_COUNT_CHANGED:{len(frozen_rows)}")
    if len(plan_ids) != 37:
        raise ValueError("EPLR_UNIQUENESS_FAILED")
    if dict(entry_types) != {
        "CURRENT_PRICE": 19,
        "PENDING_PULLBACK": 8,
        "PENDING_RETEST": 10,
    }:
        raise ValueError(f"ENTRY_TYPE_COUNTS_CHANGED:{dict(entry_types)}")
    if sum(row["planner_admissible"] for row in frozen_rows) != 10:
        raise ValueError("PLANNER_ADMISSIBLE_COUNT_CHANGED")

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at
        or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_v31": {
            "path": str(v31_path),
            "dataset_sha256": EXPECTED_V31_DATASET_SHA,
            "file_sha256": EXPECTED_V31_FIXTURE_SHA,
        },
        "settlement_policy": SETTLEMENT_POLICY,
        "summary": {
            "planner_row_count": len(frozen_rows),
            "unique_eplr_count": len(plan_ids),
            "planner_admissible_count": sum(
                row["planner_admissible"] for row in frozen_rows
            ),
            "diagnostic_only_count": sum(
                not row["planner_admissible"] for row in frozen_rows
            ),
            "entry_type_counts": dict(sorted(entry_types.items())),
            "plan_state_counts": dict(sorted(plan_states.items())),
            "lane_counts": dict(sorted(lanes.items())),
            "route_state_counts": dict(sorted(route_states.items())),
        },
        "rows": frozen_rows,
        **SAFETY,
    }
    result["dataset_sha256"] = semantic_sha(
        {key: value for key, value in result.items() if key != "dataset_sha256"}
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--v31", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at")
    args = parser.parse_args()
    result = build_preregistration(args.v31, observed_at=args.observed_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "dataset_sha256": result["dataset_sha256"],
                "summary": result["summary"],
                "settlement_policy": result["settlement_policy"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
