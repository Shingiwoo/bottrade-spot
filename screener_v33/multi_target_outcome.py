from __future__ import annotations

"""Incremental multi-target paper outcome state machine.

The tracker is intentionally paper/research only.  It never places orders and
never changes core READY state.  Pending targets are not counted as failures;
remaining defined targets become INVALIDATED or UNREACHED_AT_CLOSE only after
a terminal condition.
"""

import copy
import math
from typing import Any, Iterable, Mapping

import pandas as pd

MODEL = "SPOT_MULTI_TARGET_OUTCOME_TRACKER_V1"
TARGET_STATES = {"PENDING", "HIT", "INVALIDATED", "UNREACHED_AT_CLOSE"}
EPSILON = 1e-12


def _float(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _utc(value: Any) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def new_outcome_state(signal: Mapping[str, Any]) -> dict[str, Any]:
    targets = signal.get("extended_targets") or signal.get("targets") or []
    normalized: list[dict[str, Any]] = []
    for index, target in enumerate(targets, start=1):
        if not isinstance(target, Mapping):
            continue
        price = _float(target.get("price"))
        if price <= 0:
            continue
        normalized.append(
            {
                "level": int(target.get("level") or index),
                "price": round(price, 10),
                "source": str(target.get("source") or "UNKNOWN"),
                "kind": str(target.get("kind") or "UNKNOWN"),
                "state": "PENDING",
                "hit_at": None,
                "hit_price": None,
            }
        )
    ready_at = signal.get("ready_at")
    return {
        "model": MODEL,
        "status": "ACTIVE",
        "terminal_reason": None,
        "ready_at": ready_at,
        "entry_filled": True,
        "entry_filled_at": ready_at,
        "entry_fill_price": signal.get("entry_reference"),
        "fill_policy": "READY_REFERENCE_PAPER_FILL",
        "last_checked_at": ready_at,
        "last_agg_id": None,
        "target_count": len(normalized),
        "targets": normalized,
        "highest_tp_hit": 0,
        "tp_hit_count": 0,
        "first_unreached_tp": None,
        "mfe_pct": 0.0,
        "mae_pct": 0.0,
        "window_high": signal.get("entry_reference"),
        "window_low": signal.get("entry_reference"),
        "terminal_at": None,
        "terminal_price": None,
    }


def _mark_remaining(targets: list[dict[str, Any]], state: str) -> None:
    assert state in {"INVALIDATED", "UNREACHED_AT_CLOSE"}
    for target in targets:
        if target.get("state") == "PENDING":
            target["state"] = state


def _refresh_summary(outcome: dict[str, Any]) -> None:
    targets = outcome.get("targets") or []
    hit_levels = [int(item.get("level", 0)) for item in targets if item.get("state") == "HIT"]
    highest = max(hit_levels, default=0)
    outcome["highest_tp_hit"] = highest
    outcome["tp_hit_count"] = len(hit_levels)
    if outcome.get("status") == "ACTIVE":
        outcome["first_unreached_tp"] = None
    elif highest < int(outcome.get("target_count", 0) or 0):
        outcome["first_unreached_tp"] = highest + 1
    else:
        outcome["first_unreached_tp"] = None


def apply_ordered_trades(
    signal: Mapping[str, Any],
    outcome: Mapping[str, Any],
    trades: pd.DataFrame,
    *,
    now: Any,
    max_hold_hours: float = 168.0,
) -> dict[str, Any]:
    updated = copy.deepcopy(dict(outcome))
    if updated.get("status") != "ACTIVE":
        return updated

    entry = _float(signal.get("entry_reference"))
    stop = _float(signal.get("invalid_below"))
    if entry <= 0 or stop <= 0 or stop >= entry:
        updated.update({"status": "UNRESOLVED", "terminal_reason": "INVALID_SIGNAL_GEOMETRY"})
        return updated

    ready_at = _utc(signal.get("ready_at"))
    now_ts = _utc(now)
    ordered = trades.copy() if isinstance(trades, pd.DataFrame) else pd.DataFrame()
    if not ordered.empty:
        if "time" not in ordered.columns or "price" not in ordered.columns:
            updated.update({"status": "UNRESOLVED", "terminal_reason": "TRADE_COLUMNS_MISSING"})
            return updated
        ordered = ordered.copy()
        ordered["time"] = pd.to_datetime(ordered["time"], utc=True)
        ordered["price"] = pd.to_numeric(ordered["price"], errors="coerce")
        ordered = ordered.dropna(subset=["time", "price"])
        if "agg_id" not in ordered.columns:
            ordered["agg_id"] = range(len(ordered))
        ordered = ordered.sort_values(["time", "agg_id"])
        last_agg_id = updated.get("last_agg_id")
        if last_agg_id is not None:
            ordered = ordered[ordered["agg_id"] > int(last_agg_id)]

    targets: list[dict[str, Any]] = updated.get("targets") or []
    for row in ordered.itertuples(index=False):
        price = _float(getattr(row, "price"))
        event_time = _utc(getattr(row, "time"))
        agg_id = int(getattr(row, "agg_id"))
        updated["last_agg_id"] = agg_id
        updated["last_checked_at"] = event_time.isoformat()
        old_high = _float(updated.get("window_high"), entry)
        old_low = _float(updated.get("window_low"), entry)
        updated["window_high"] = round(max(old_high, price), 12)
        updated["window_low"] = round(min(old_low, price), 12)
        updated["mfe_pct"] = round((updated["window_high"] / entry - 1.0) * 100.0, 6)
        updated["mae_pct"] = round((updated["window_low"] / entry - 1.0) * 100.0, 6)

        if price <= stop + EPSILON:
            _mark_remaining(targets, "INVALIDATED")
            updated.update(
                {
                    "status": "TERMINAL",
                    "terminal_reason": "STOP_INVALIDATION",
                    "terminal_at": event_time.isoformat(),
                    "terminal_price": round(price, 12),
                }
            )
            break

        for target in targets:
            if target.get("state") != "PENDING":
                continue
            target_price = _float(target.get("price"))
            if price + EPSILON >= target_price:
                target["state"] = "HIT"
                target["hit_at"] = event_time.isoformat()
                target["hit_price"] = round(price, 12)
            else:
                # Targets are strictly ascending; no higher target can hit.
                break

        if targets and all(item.get("state") == "HIT" for item in targets):
            updated.update(
                {
                    "status": "TERMINAL",
                    "terminal_reason": "ALL_DEFINED_TARGETS_HIT",
                    "terminal_at": event_time.isoformat(),
                    "terminal_price": round(price, 12),
                }
            )
            break

    if updated.get("status") == "ACTIVE":
        updated["last_checked_at"] = now_ts.isoformat()
        elapsed_hours = max(0.0, (now_ts - ready_at).total_seconds() / 3600.0)
        if elapsed_hours + EPSILON >= max_hold_hours:
            _mark_remaining(targets, "UNREACHED_AT_CLOSE")
            updated.update(
                {
                    "status": "TERMINAL",
                    "terminal_reason": "MAX_HOLD_EXPIRED",
                    "terminal_at": now_ts.isoformat(),
                    "terminal_price": None,
                }
            )

    updated["targets"] = targets
    _refresh_summary(updated)
    return updated


def target_state_map(outcome: Mapping[str, Any], *, max_targets: int = 10) -> dict[str, str]:
    result = {f"tp{level}": "NOT_DEFINED" for level in range(1, max_targets + 1)}
    for target in outcome.get("targets") or []:
        if not isinstance(target, Mapping):
            continue
        level = int(target.get("level") or 0)
        if 1 <= level <= max_targets:
            state = str(target.get("state") or "PENDING")
            result[f"tp{level}"] = state if state in TARGET_STATES else "PENDING"
    return result
