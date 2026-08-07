from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any, Optional

import pandas as pd

from .config import CONFIG

_MUTEX = threading.RLock()

ACTIVE_OUTCOMES = {"PENDING", "FILLED_NO_EVENT", "READY_SIGNAL"}
TERMINAL_OUTCOMES = {
    "TARGET_FIRST",
    "STOP_FIRST",
    "INVALID_BEFORE_READY",
    "SIGNAL_EXPIRED",
    "SIGNAL_INVALIDATED",
}


def _path() -> Optional[Path]:
    raw = os.environ.get("SCREENER_LIFECYCLE_STORE")
    return Path(raw) if raw else None


def load_store(path: Optional[Path] = None) -> dict[str, Any]:
    path = path or _path()
    if path is None or not path.exists():
        return {"schema_version": "1.1.0", "active_by_symbol": {}, "plans": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError
        data.setdefault("active_by_symbol", {})
        data.setdefault("plans", {})
        data["schema_version"] = "1.1.0"
        return data
    except (OSError, ValueError, json.JSONDecodeError):
        return {"schema_version": "1.1.0", "active_by_symbol": {}, "plans": {}}


def save_store(data: dict[str, Any], path: Optional[Path] = None) -> None:
    path = path or _path()
    if path is None:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False, sort_keys=True)
        os.replace(tmp, path)
    finally:
        try:
            os.unlink(tmp)
        except FileNotFoundError:
            pass


def _timestamp(value: Any) -> Optional[pd.Timestamp]:
    if value is None:
        return None
    try:
        stamp = pd.Timestamp(value)
        if stamp.tzinfo is None:
            stamp = stamp.tz_localize("UTC")
        else:
            stamp = stamp.tz_convert("UTC")
        return stamp
    except (TypeError, ValueError):
        return None


def active_plan_for(symbol: str, *, path: Optional[Path] = None) -> Optional[dict[str, Any]]:
    data = load_store(path)
    plan_id = data.get("active_by_symbol", {}).get(symbol)
    plan = data.get("plans", {}).get(plan_id) if plan_id else None
    if not isinstance(plan, dict):
        return None
    if str(plan.get("outcome", "PENDING")) not in ACTIVE_OUTCOMES:
        return None
    expires_at = _timestamp(plan.get("expires_at"))
    if expires_at is not None and pd.Timestamp.now(tz="UTC") >= expires_at:
        return None
    return plan


def latest_terminal_plan_for(
    symbol: str,
    *,
    path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    data = load_store(path)
    candidates = [
        plan
        for plan in data.get("plans", {}).values()
        if isinstance(plan, dict)
        and str(plan.get("symbol")) == symbol
        and str(plan.get("outcome")) in TERMINAL_OUTCOMES
    ]
    if not candidates:
        return None
    candidates.sort(
        key=lambda item: (
            _timestamp(item.get("event_time"))
            or _timestamp(item.get("ready_at"))
            or pd.Timestamp("1970-01-01", tz="UTC")
        ),
        reverse=True,
    )
    return dict(candidates[0])


def suppress_new_plan(symbol: str, plan_generation_id: str, *, path: Optional[Path] = None) -> dict[str, Any]:
    active = active_plan_for(symbol, path=path)
    if active is None:
        return {"suppressed": False, "reason": "NO_ACTIVE_PLAN"}
    if str(active.get("plan_generation_id")) == str(plan_generation_id):
        return {"suppressed": False, "reason": "SAME_PLAN_GENERATION", "active": active}
    return {
        "suppressed": True,
        "reason": "ACTIVE_SYMBOL_PLAN_EXISTS",
        "active_plan_generation_id": active.get("plan_generation_id"),
        "active_mode": active.get("mode"),
        "active_ready_at": active.get("ready_at"),
        "active_outcome": active.get("outcome"),
    }


def claim_ready_plan(
    record: dict[str, Any],
    ready_at: str,
    *,
    path: Optional[Path] = None,
) -> dict[str, Any]:
    path = path or _path()
    if path is None:
        record.setdefault("plan_generation_number", 1)
        return {"claimed": True, "reason": "LIFECYCLE_STORE_DISABLED"}
    plan_id = str(record.get("plan_generation_id") or "")
    symbol = str(record.get("symbol") or "")
    if not plan_id or not symbol:
        return {"claimed": False, "reason": "PLAN_ID_OR_SYMBOL_MISSING"}
    ready_stamp = _timestamp(ready_at) or pd.Timestamp.now(tz="UTC")
    with _MUTEX:
        data = load_store(path)
        existing_same = data.get("plans", {}).get(plan_id)
        if isinstance(existing_same, dict) and str(existing_same.get("outcome")) in TERMINAL_OUTCOMES:
            return {
                "claimed": False,
                "reason": "TERMINAL_PLAN_RESURRECTION_BLOCKED",
                "terminal_outcome": existing_same.get("outcome"),
                "terminal_event_time": existing_same.get("event_time"),
            }

        active_id = data.get("active_by_symbol", {}).get(symbol)
        active = data.get("plans", {}).get(active_id) if active_id else None
        active_unexpired = False
        if isinstance(active, dict) and str(active.get("outcome", "PENDING")) in ACTIVE_OUTCOMES:
            expiry = _timestamp(active.get("expires_at"))
            active_unexpired = expiry is not None and ready_stamp < expiry
        if active_unexpired and str(active_id) != plan_id:
            return {
                "claimed": False,
                "reason": "ACTIVE_SYMBOL_PLAN_EXISTS",
                "active_plan_generation_id": active_id,
                "active_mode": active.get("mode"),
                "active_ready_at": active.get("ready_at"),
                "active_outcome": active.get("outcome"),
            }

        prior = latest_terminal_plan_for(symbol, path=path)
        generation = int(record.get("plan_generation_number", 1) or 1)
        parent = record.get("parent_plan_generation_id")
        rearmed = False
        if prior and str(prior.get("plan_generation_id")) != plan_id:
            prior_generation = int(prior.get("plan_generation_number", 1) or 1)
            generation = prior_generation + 1
            max_generations = int(CONFIG.get("PRE_PUMP_REARM_MAX_GENERATIONS", 3))
            if generation > max_generations:
                return {
                    "claimed": False,
                    "reason": "REARM_GENERATION_LIMIT_REACHED",
                    "generation": generation,
                    "max_generations": max_generations,
                }
            terminal_at = _timestamp(prior.get("event_time")) or _timestamp(prior.get("ready_at"))
            cooldown = float(CONFIG.get("PRE_PUMP_REARM_COOLDOWN_MINUTES", 30))
            if terminal_at is not None:
                elapsed = (ready_stamp - terminal_at).total_seconds() / 60.0
                if elapsed < cooldown:
                    return {
                        "claimed": False,
                        "reason": "REARM_COOLDOWN_ACTIVE",
                        "elapsed_minutes": round(elapsed, 4),
                        "required_minutes": cooldown,
                        "parent_plan_generation_id": prior.get("plan_generation_id"),
                    }
            parent = prior.get("plan_generation_id")
            rearmed = True
            record["plan_generation_number"] = generation
            record["parent_plan_generation_id"] = parent
            record["rearmed_after_terminal"] = True
            record["rearm_terminal_outcome"] = prior.get("outcome")

        data["plans"][plan_id] = {
            "plan_generation_id": plan_id,
            "plan_generation_number": generation,
            "symbol": symbol,
            "mode": record.get("best_mode") or record.get("watch_lane"),
            "episode_id": record.get("episode_id"),
            "ready_at": ready_stamp.isoformat(),
            "expires_at": (
                ready_stamp + pd.to_timedelta(
                    float(CONFIG["LIFECYCLE_ACTIVE_TTL_HOURS"]), unit="h"
                )
            ).isoformat(),
            "outcome": "PENDING",
            "parent_plan_generation_id": parent,
            "rearmed_after_terminal": rearmed,
            "rearmed_after_invalid_before_fill": bool(record.get("rearmed_after_invalid_before_fill", False)),
        }
        data["active_by_symbol"][symbol] = plan_id
        save_store(data, path)
        return {
            "claimed": True,
            "reason": "REARM_PLAN_CLAIMED" if rearmed else "PLAN_CLAIMED",
            "plan_generation_id": plan_id,
            "plan_generation_number": generation,
            "parent_plan_generation_id": parent,
            "rearmed_after_terminal": rearmed,
        }


def register_ready(record: dict[str, Any], *, path: Optional[Path] = None) -> None:
    canonical = record.get("canonical_signal", {}) if isinstance(record.get("canonical_signal"), dict) else {}
    claim_ready_plan(
        record,
        str(canonical.get("ready_at") or pd.Timestamp.now(tz="UTC").isoformat()),
        path=path,
    )


def update_outcome(plan_generation_id: str, outcome: str, event_time: Optional[str] = None, *, path: Optional[Path] = None) -> None:
    path = path or _path()
    if path is None:
        return
    with _MUTEX:
        data = load_store(path)
        plan = data.get("plans", {}).get(plan_generation_id)
        if not isinstance(plan, dict):
            return
        plan["outcome"] = str(outcome)
        plan["event_time"] = event_time
        symbol = str(plan.get("symbol") or "")
        if outcome in TERMINAL_OUTCOMES and data.get("active_by_symbol", {}).get(symbol) == plan_generation_id:
            data["active_by_symbol"].pop(symbol, None)
        save_store(data, path)


__all__ = [
    "ACTIVE_OUTCOMES",
    "TERMINAL_OUTCOMES",
    "active_plan_for",
    "claim_ready_plan",
    "latest_terminal_plan_for",
    "load_store",
    "register_ready",
    "save_store",
    "suppress_new_plan",
    "update_outcome",
]
