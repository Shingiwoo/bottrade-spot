#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL_PREREG = "SPOT_V4_SKL_FAST_MOMENTUM_ENTRY_INVALIDATION_REPAIR_V1_PREREGISTER"
MODEL_SCORE = "SPOT_V4_SKL_FAST_MOMENTUM_ENTRY_INVALIDATION_REPAIR_V1_SCORE"
SCHEMA_VERSION = "1.0.0"
RISK_CAP_PCT = 3.0
HORIZON_HOURS = 24.0


def _ts(value: Any) -> datetime:
    if isinstance(value, datetime):
        stamp = value
    else:
        stamp = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.astimezone(timezone.utc)


def _iso(value: Any) -> str:
    return _ts(value).isoformat().replace("+00:00", "Z")


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def semantic_sha(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(value)


def risk_pct(entry: float, stop: float) -> float:
    return round((entry - stop) / entry * 100.0, 6)


def rr_to_tp1(entry: float, stop: float, tp1: float) -> float:
    return round((tp1 - entry) / (entry - stop), 6)


def normalize_bars(rows: Iterable[Mapping[str, Any]]) -> list[dict[str, Any]]:
    result = []
    for raw in rows:
        result.append({
            "open_time": _iso(raw["open_time"]),
            "high": float(raw["high"]),
            "low": float(raw["low"]),
            "close": float(raw["close"]),
        })
    result.sort(key=lambda row: row["open_time"])
    return result


def settle_waiting_plan(
    bars: Iterable[Mapping[str, Any]],
    *,
    available_at: Any,
    entry: float,
    stop: float,
    tp1: float,
    horizon_hours: float = HORIZON_HOURS,
) -> dict[str, Any]:
    rows = normalize_bars(bars)
    available = _ts(available_at)
    horizon_end = available.timestamp() + horizon_hours * 3600.0
    fill_index = None
    fill_at = None
    for idx, row in enumerate(rows):
        open_at = _ts(row["open_time"])
        if open_at.timestamp() < available.timestamp():
            continue
        if open_at.timestamp() > horizon_end:
            break
        if row["low"] <= stop and not (row["low"] <= entry <= row["high"]):
            return {
                "state": "INVALIDATED_BEFORE_FILL",
                "fill_at": None,
                "terminal_at": row["open_time"],
            }
        if row["low"] <= entry <= row["high"]:
            fill_index = idx
            fill_at = row["open_time"]
            break
    if fill_index is None:
        return {"state": "NO_FILL", "fill_at": None, "terminal_at": None}

    fill_stamp = _ts(fill_at)
    horizon_end = fill_stamp.timestamp() + horizon_hours * 3600.0
    for idx in range(fill_index + 1, len(rows)):
        row = rows[idx]
        open_at = _ts(row["open_time"])
        if open_at.timestamp() > horizon_end:
            break
        hit_stop = row["low"] <= stop
        hit_tp1 = row["high"] >= tp1
        if hit_stop and hit_tp1:
            return {
                "state": "AMBIGUOUS_TP1_STOP_SAME_BAR",
                "fill_at": fill_at,
                "terminal_at": row["open_time"],
            }
        if hit_stop:
            return {"state": "STOP_FIRST", "fill_at": fill_at, "terminal_at": row["open_time"]}
        if hit_tp1:
            return {"state": "TP1_FIRST", "fill_at": fill_at, "terminal_at": row["open_time"]}
    return {"state": "OPEN_24H", "fill_at": fill_at, "terminal_at": None}


def score(prereg: Mapping[str, Any], bars: Iterable[Mapping[str, Any]], observed_at: Any) -> dict[str, Any]:
    if prereg.get("model") != MODEL_PREREG:
        raise ValueError("PREREG_MODEL_MISMATCH")
    candidates = {str(row["candidate_id"]): dict(row) for row in prereg.get("candidates") or []}
    early = candidates["EARLY_CAUSAL_GEOMETRY_MATERIALIZATION"]
    late = candidates["LATE_EPLR_CONTROL"]
    widen = candidates["LATE_ENTRY_WITH_EARLY_STRUCTURAL_STOP"]

    if early.get("selection_uses_post_repair_market_outcome") is not False:
        raise ValueError("EARLY_CANDIDATE_OUTCOME_LEAK")
    if late.get("selection_uses_post_repair_market_outcome") is not False:
        raise ValueError("LATE_CONTROL_OUTCOME_LEAK")
    if float(widen["risk_pct"]) <= RISK_CAP_PCT:
        raise ValueError("WIDENED_STOP_MUST_BE_EX_ANTE_REJECTED")

    early_result = settle_waiting_plan(
        bars,
        available_at=early["counterfactual_available_at"],
        entry=float(early["entry_reference"]),
        stop=float(early["invalidation_price"]),
        tp1=float(early["tp1_price"]),
    )
    late_result = settle_waiting_plan(
        bars,
        available_at=late["available_at"],
        entry=float(late["entry_reference"]),
        stop=float(late["invalidation_price"]),
        tp1=float(late["tp1_price"]),
    )

    materialization_delay_min = round(
        (_ts(early["actual_plan_created_at"]) - _ts(early["causal_market_cutoff_at"])).total_seconds() / 60.0,
        6,
    )
    signal_delay_min = round(
        (_ts(late["available_at"]) - _ts(prereg["detection_at"])).total_seconds() / 60.0,
        6,
    )

    diagnostic_support = (
        early_result["state"] == "TP1_FIRST"
        and late_result["state"] == "STOP_FIRST"
        and float(early["risk_pct"]) <= RISK_CAP_PCT
    )

    result = {
        "model": MODEL_SCORE,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(observed_at),
        "source_preregister_sha256": semantic_sha(prereg),
        "symbol": prereg["symbol"],
        "matrix_cell": prereg["matrix_cell"],
        "early_candidate_result": early_result,
        "late_control_result": late_result,
        "late_entry_early_stop_result": {
            "state": "REJECTED_EX_ANTE_RISK_CAP",
            "risk_pct": widen["risk_pct"],
            "risk_cap_pct": RISK_CAP_PCT,
        },
        "timing_diagnostics": {
            "causal_geometry_materialization_delay_min": materialization_delay_min,
            "detection_to_late_eplr_signal_min": signal_delay_min,
        },
        "diagnostic_support_early_materialization_repair": diagnostic_support,
        "interpretation": (
            "SUPPORT_EARLY_CAUSAL_GEOMETRY_MATERIALIZATION_RESEARCH"
            if diagnostic_support
            else "NO_DIAGNOSTIC_SUPPORT"
        ),
        "production_promotion_authorized": False,
        "entry_policy_change_authorized": False,
        "invalidation_policy_change_authorized": False,
        "new_shadow_authorized": False,
        "reason_no_promotion": "SINGLE_OUTCOME_SELECTED_REPAIR_CASE_RETROSPECTIVE_COUNTERFACTUAL",
    }
    result["dataset_sha256"] = semantic_sha({k: v for k, v in result.items() if k != "dataset_sha256"})
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preregister", type=Path, required=True)
    parser.add_argument("--bars", type=Path, required=True)
    parser.add_argument("--observed-at", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prereg = load_json(args.preregister)
    bars_doc = load_json(args.bars)
    bars = bars_doc.get("bars") or []
    result = score(prereg, bars, args.observed_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
