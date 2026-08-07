from __future__ import annotations

from typing import Any, Iterable, Optional

import pandas as pd

from .trade_plan import (
    blocked_trade_plan_invariant,
    trade_plan_evidence,
)


PROGRESS_RANK = {
    "READY_SIGNAL": 700,
    "WAIT_TRIGGER": 600,
    "WAIT_RETEST": 500,
    "PRE_PUMP_WATCH": 450,
    "BLOCKED_TRADE_PLAN": 400,
    "BLOCKED_RR": 390,
    "LANE_ELIGIBLE": 300,
    "LANE_REJECT": 200,
    "UNIVERSE_REJECT": 100,
    "UNKNOWN": 0,
}


def progress_stage(record: dict[str, Any]) -> str:
    if record.get("ready_signal_produced") is True:
        return "READY_SIGNAL"
    status = str(record.get("status", "UNKNOWN"))
    if status == "READY_CANDIDATE":
        return "WAIT_TRIGGER"
    if status in PROGRESS_RANK:
        return status

    lane_results = record.get("lane_results", {})
    if isinstance(lane_results, dict) and any(
        isinstance(result, dict) and result.get("eligible") is True
        for result in lane_results.values()
    ):
        return "LANE_ELIGIBLE"

    failed_stage = str(record.get("failed_stage", ""))
    if failed_stage in {"UNIVERSE_GATE", "CLOSED_VOLUME_GATE"}:
        return "UNIVERSE_REJECT"
    if failed_stage:
        return "LANE_REJECT"
    return "UNKNOWN"


def _timestamp(record: dict[str, Any]) -> pd.Timestamp:
    raw = record.get("checkpoint") or record.get("snapshot_as_of")
    try:
        value = pd.Timestamp(raw)
        if value.tzinfo is None:
            return value.tz_localize("UTC")
        return value.tz_convert("UTC")
    except Exception:
        return pd.Timestamp("2262-04-11T00:00:00Z")


def _lane_match(record: dict[str, Any], required_lane: Optional[str]) -> int:
    if not required_lane:
        return 1
    signal_lane = str(record.get("signal", {}).get("lane", ""))
    best_mode = str(record.get("best_mode", ""))
    if required_lane in {signal_lane, best_mode}:
        return 1
    lane_results = record.get("lane_results", {})
    return int(
        isinstance(lane_results, dict)
        and required_lane in lane_results
    )


def select_highest_progress_record(
    records: Iterable[dict[str, Any]],
    required_lane: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    candidates = list(records)
    if not candidates:
        return None
    return sorted(
        candidates,
        key=lambda item: (
            -PROGRESS_RANK[progress_stage(item)],
            -_lane_match(item, required_lane),
            -float(item.get("score", 0.0) or 0.0),
            _timestamp(item),
        ),
    )[0]


def acceptance_evidence(record: dict[str, Any]) -> dict[str, Any]:
    evidence = trade_plan_evidence(record)
    invariant = blocked_trade_plan_invariant(record)
    return {
        **evidence,
        "progress_stage": progress_stage(record),
        "blocked_trade_plan_invariant": invariant,
    }
