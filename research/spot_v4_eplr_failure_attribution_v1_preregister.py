#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_EPLR_FAILURE_ATTRIBUTION_V1_PREREGISTER"
SCHEMA_VERSION = "1.0.0"

EXPECTED_TRACK_C_PREREG_FILE_SHA = "b88e2924c48dbe71ff49c79f7aec805fec1faf6ce2c3b73ba1fb8223f9c8c1e9"
EXPECTED_TRACK_C_PREREG_DATASET_SHA = "dea3dcf10b56c6e3c8b4bfa596a9844c961a3b3fb9529514dd497a9fe982e0f8"
EXPECTED_V31_FILE_SHA = "064c3f6b8e0d6292a2392988424eb828401fb5f1a9a693b4440ddc6437f631b8"
EXPECTED_V31_DATASET_SHA = "21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee"

POLICY = {
    "post_stop_lookahead_hours": 48.0,
    "direction_recovery_floor_pct": 2.0,
    "winner_class": "KEEP_RC1_WINNER_PATH",
    "stop_then_original_tp1_class": "REPAIR_LATE_OR_TIGHT_EXECUTION",
    "stop_incomplete_window_class": "UNRESOLVED_DIRECTION_OR_EXECUTION",
    "stop_complete_weak_recovery_class": "DIRECTION_FAILURE_CANDIDATE",
    "ambiguous_class": "AMBIGUOUS_NO_DECISION",
    "original_tp1_authority": "FROZEN_EPLR_TP1",
    "post_stop_mfe_reference": "FROZEN_EPLR_ENTRY_REFERENCE",
    "early_setup_v1_1_historical_backfill_allowed": False,
    "classifier_promotion_allowed": False,
    "production_repair_allowed": False,
}

FORBIDDEN_OUTCOME_KEYS = {
    "state",
    "exact_plan_outcome",
    "detection_movement_outcome",
    "mfe_pct",
    "mae_pct",
    "event_at",
    "fill_at",
    "fill_price",
    "terminal_at",
    "highest_tp_hit",
    "first_hit_at",
}


def canonical_json(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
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


def forbidden_outcome_key(value: Any) -> str | None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if str(key).lower() in FORBIDDEN_OUTCOME_KEYS:
                return str(key)
            nested = forbidden_outcome_key(child)
            if nested:
                return nested
    elif isinstance(value, list):
        for child in value:
            nested = forbidden_outcome_key(child)
            if nested:
                return nested
    return None


def build(
    track_c_prereg_path: Path,
    v31_path: Path,
    observed_at: str | None = None,
) -> dict[str, Any]:
    if file_sha(track_c_prereg_path) != EXPECTED_TRACK_C_PREREG_FILE_SHA:
        raise ValueError("TRACK_C_PREREG_SHA_DRIFT")
    if file_sha(v31_path) != EXPECTED_V31_FILE_SHA:
        raise ValueError("V31_SHA_DRIFT")

    track_c = load_json(track_c_prereg_path)
    v31 = load_json(v31_path)
    if track_c.get("dataset_sha256") != EXPECTED_TRACK_C_PREREG_DATASET_SHA:
        raise ValueError("TRACK_C_DATASET_DRIFT")
    if v31.get("dataset_sha256") != EXPECTED_V31_DATASET_SHA:
        raise ValueError("V31_DATASET_DRIFT")
    if track_c.get("outcome_source_read") is not False:
        raise ValueError("TRACK_C_PREREG_OUTCOME_BOUNDARY_INVALID")

    causal_by_detection = {
        str(row.get("detection_id")): row
        for row in v31.get("rows") or []
        if isinstance(row, Mapping)
    }

    rows: list[dict[str, Any]] = []
    for plan in track_c.get("rows") or []:
        if not isinstance(plan, Mapping) or not plan.get("planner_admissible"):
            continue

        detection_id = str(plan.get("detection_id") or "")
        source = causal_by_detection.get(detection_id)
        if source is None:
            raise ValueError(f"V31_CAUSAL_ROW_MISSING:{detection_id}")

        early = source.get("early_entry")
        early = early if isinstance(early, Mapping) else {}
        features = early.get("features")
        features = features if isinstance(features, Mapping) else {}
        matrix = source.get("matrix")
        matrix = matrix if isinstance(matrix, Mapping) else {}

        targets = plan.get("targets") or []
        if not targets or not isinstance(targets[0], Mapping):
            raise ValueError(f"FROZEN_TP1_MISSING:{detection_id}")

        row = {
            "entry_plan_id": plan.get("entry_plan_id"),
            "detection_id": detection_id,
            "signal_id": plan.get("signal_id"),
            "symbol": plan.get("symbol"),
            "lane": plan.get("lane"),
            "matrix_cell": plan.get("matrix_cell"),
            "strategy_family": plan.get("strategy_family"),
            "entry_type": plan.get("entry_type"),
            "entry_reference": plan.get("entry_reference"),
            "invalidation_price": plan.get("invalidation_price"),
            "tp1_price": targets[0].get("price"),
            "risk_pct": plan.get("risk_pct"),
            "rr_to_tp1": plan.get("rr_to_tp1"),
            "plan_frozen_at": plan.get("plan_frozen_at"),
            "plan_sha256": plan.get("plan_sha256"),
            "planner_file_sha256": plan.get("planner_file_sha256"),
            "causal_features": {
                "checkpoint_price": early.get("checkpoint_price"),
                "detection_executable_fill_price": early.get(
                    "detection_executable_fill_price"
                ),
                "cp_dist_ema13_5m_pct": features.get("cp_dist_ema13_5m_pct"),
                "cp_vs_prev1h_high_pct": features.get("cp_vs_prev1h_high_pct"),
                "cp_vs_prev4h_high_pct": features.get("cp_vs_prev4h_high_pct"),
                "ema13_hold_15m_closed": features.get("ema13_hold_15m_closed"),
                "ema13_hold_5m_closed": features.get("ema13_hold_5m_closed"),
                "fill_move_from_checkpoint_pct": features.get(
                    "fill_move_from_checkpoint_pct"
                ),
                "higher_low_5m_proxy": features.get("higher_low_5m_proxy"),
                "latest_closed_5m_above_ema13": features.get(
                    "latest_closed_5m_above_ema13"
                ),
                "observer_detection_age_min": features.get(
                    "observer_detection_age_min"
                ),
                "matrix_match_count": matrix.get("match_count"),
                "matrix_matched_cells": matrix.get("matched_cells"),
            },
            "selection_uses_outcome": False,
        }
        bad_key = forbidden_outcome_key(row)
        if bad_key:
            raise ValueError(f"FORBIDDEN_OUTCOME_KEY:{bad_key}")
        rows.append(row)

    rows.sort(
        key=lambda row: (str(row.get("plan_frozen_at")), str(row.get("entry_plan_id")))
    )
    if len(rows) != 10:
        raise ValueError(f"ADMISSIBLE_COUNT_CHANGED:{len(rows)}")
    if len({str(row["entry_plan_id"]) for row in rows}) != 10:
        raise ValueError("EPLR_ID_DUPLICATE")

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at
        or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_track_c_preregister": {
            "file_sha256": EXPECTED_TRACK_C_PREREG_FILE_SHA,
            "dataset_sha256": EXPECTED_TRACK_C_PREREG_DATASET_SHA,
        },
        "source_v31": {
            "file_sha256": EXPECTED_V31_FILE_SHA,
            "dataset_sha256": EXPECTED_V31_DATASET_SHA,
        },
        "policy": POLICY,
        "row_count": len(rows),
        "rows": rows,
        "authority": "RETROSPECTIVE_RESEARCH_ONLY",
        "outcome_source_read": False,
        "market_outcome_read": False,
        "selection_uses_outcome": False,
        "runtime_mutation": False,
        "new_shadow": False,
        "production_mutation": False,
        "ready_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    result["dataset_sha256"] = semantic_sha(
        {key: value for key, value in result.items() if key != "dataset_sha256"}
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--track-c-preregister", type=Path, required=True)
    parser.add_argument("--v31", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at")
    args = parser.parse_args()
    result = build(
        args.track_c_preregister,
        args.v31,
        observed_at=args.observed_at,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "dataset_sha256": result["dataset_sha256"],
                "row_count": result["row_count"],
                "policy": result["policy"],
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
