from __future__ import annotations

"""Forward high-mover denominator and missed-opportunity tracker.

The tracker is research-only.  It never changes strategy decisions and never
creates orders.  Every active Binance Spot symbol receives periodic checkpoint
observations; candidate states are then compared with sampled forward returns.
This answers whether a mover was discovered before its first +4% expansion.
"""

import json
import os
import tempfile
import threading
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

import pandas as pd

from .config import CONFIG

_LOCK = threading.RLock()
_THRESHOLDS = (4.0, 8.0, 12.0, 20.0)


def _state_path() -> Path:
    return Path(
        os.environ.get(
            "SCREENER_FORWARD_TRACKER_STORE",
            str(Path(".screener_state") / "forward_high_mover_v3335.json"),
        )
    )


def _journal_path(state_path: Path) -> Path:
    configured = os.environ.get("SCREENER_FORWARD_TRACKER_JOURNAL")
    return Path(configured) if configured else state_path.with_suffix(".jsonl")


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _timestamp(value: Any) -> Optional[pd.Timestamp]:
    if value in (None, ""):
        return None
    try:
        ts = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None
    if ts.tzinfo is None:
        return ts.tz_localize("UTC")
    return ts.tz_convert("UTC")


def _load(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            payload.setdefault("active", {})
            payload.setdefault("summary", {})
            return payload
    except (OSError, json.JSONDecodeError):
        pass
    return {
        "schema_version": "1.0.0",
        "model": "FORWARD_HIGH_MOVER_AUDIT_V3335",
        "active": {},
        "summary": {
            "registered": 0,
            "resolved": 0,
            "threshold_hits": {str(int(item)): 0 for item in _THRESHOLDS},
            "classifications": {},
        },
    }


def _atomic_save(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, separators=(",", ":"))
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _append(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")


def _status_stage(status: str) -> tuple[str, int]:
    text = str(status or "UNKNOWN").upper()
    if text == "READY_SIGNAL":
        return "READY", 5
    if text in {"ARMED", "PRE_PUMP_ARMED"}:
        return "ARMED", 4
    if text in {
        "WAIT_TRIGGER", "WAIT_RETEST", "WAIT_RESISTANCE_BREAK_RETEST",
        "WAIT_ROOM_REVALIDATION", "WAIT_REARM_STRUCTURE", "WAIT_REARM_COOLDOWN",
        "PRE_PUMP_WATCH", "WATCH_SETUP", "READY_CANDIDATE",
    }:
        return "WATCH", 3
    if text in {
        "BLOCKED_RR", "BLOCKED_TRADE_PLAN", "INVALID_TRADE_PLAN",
        "WAIT_FRESH_BULLISH_STRUCTURE", "AVOID_CHASE", "POST_PUMP_RETRACE",
        "SHADOW_QUARANTINE", "NON_EXECUTABLE_MARKET", "STALE_MARKET_DATA",
        "FINAL_READY_INVARIANT_FAILED",
    }:
        return "BLOCKED", 2
    return "DISCOVERY", 1


def _candidate_map(
    main_results: Iterable[dict[str, Any]],
    pump_results: Iterable[dict[str, Any]],
) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for lane, rows in (("MAIN", main_results), ("PUMP", pump_results)):
        for row in rows:
            if not isinstance(row, dict):
                continue
            symbol = str(row.get("symbol", "")).upper()
            if not symbol:
                continue
            stage, rank = _status_stage(str(row.get("status", "UNKNOWN")))
            prior = result.get(symbol)
            payload = {
                "stage": stage,
                "rank": rank,
                "status": str(row.get("status", "UNKNOWN")),
                "lane": lane,
                "mode": row.get("best_mode") or row.get("watch_lane"),
                "score": row.get("score", row.get("core_score")),
                "primary_blocker": (
                    (row.get("plan_blockers") or row.get("blockers") or row.get("risk_flags") or [None])[0]
                    if isinstance(row.get("plan_blockers") or row.get("blockers") or row.get("risk_flags") or [None], list)
                    else None
                ),
                "leader_rotation": row.get("leader_rotation"),
                "gainer_diagnostic_member": bool(row.get("gainer_diagnostic_member", False)),
                "signal_id": row.get("signal_id"),
                "plan_generation_id": row.get("plan_generation_id"),
            }
            if prior is None or rank > int(prior.get("rank", 0)):
                result[symbol] = payload
    return result


def _checkpoint_bucket(now: pd.Timestamp) -> pd.Timestamp:
    minutes = max(15, int(CONFIG.get("FORWARD_AUDIT_CHECKPOINT_MINUTES", 120)))
    epoch_minute = int(now.timestamp() // 60)
    bucket_minute = epoch_minute - (epoch_minute % minutes)
    return pd.Timestamp(bucket_minute * 60, unit="s", tz="UTC")


def _checkpoint_id(symbol: str, bucket: pd.Timestamp) -> str:
    return f"{symbol}:{bucket.strftime('%Y%m%dT%H%MZ')}"


def _mark_stage(
    observation: dict[str, Any],
    candidate: Optional[dict[str, Any]],
    now: pd.Timestamp,
    *,
    market_price: Optional[float] = None,
    market_change_24h_pct: Optional[float] = None,
) -> None:
    if not candidate:
        return
    stage = str(candidate.get("stage", "DISCOVERY"))
    observation["latest_stage"] = stage
    observation["latest_status"] = candidate.get("status")
    observation["latest_mode"] = candidate.get("mode")
    observation["latest_score"] = candidate.get("score")
    observation["latest_primary_blocker"] = candidate.get("primary_blocker")
    observation["leader_rotation"] = candidate.get("leader_rotation")
    observation["gainer_diagnostic_member"] = bool(candidate.get("gainer_diagnostic_member", False))
    stage_fields = {
        "DISCOVERY": "first_discovered_at",
        "BLOCKED": "first_discovered_at",
        "WATCH": "first_watch_at",
        "ARMED": "first_armed_at",
        "READY": "first_ready_at",
    }
    discovered = observation.get("first_discovered_at")
    if not discovered:
        # Freeze the market facts from the exact cycle that first discovers the
        # symbol. checkpoint_price belongs to the checkpoint registration and
        # can predate discovery by minutes, so it must never be paired with
        # first_discovered_at as detection price.
        observation["first_discovered_at"] = now.isoformat()
        detection_price = _float(market_price)
        if detection_price > 0:
            observation["first_discovered_price"] = round(detection_price, 12)
        if market_change_24h_pct is not None:
            observation["first_discovered_change_24h_pct"] = round(_float(market_change_24h_pct), 6)
    field = stage_fields.get(stage)
    if field and not observation.get(field):
        observation[field] = now.isoformat()
    if stage in {"WATCH", "ARMED", "READY"} and not observation.get("first_watch_at"):
        observation["first_watch_at"] = now.isoformat()
    if stage in {"ARMED", "READY"} and not observation.get("first_armed_at"):
        observation["first_armed_at"] = now.isoformat()
    if stage == "READY":
        observation["ready_signal_id"] = candidate.get("signal_id")
        observation["ready_plan_generation_id"] = candidate.get("plan_generation_id")


def _before_or_equal(left: Any, right: Any) -> bool:
    left_ts = _timestamp(left)
    right_ts = _timestamp(right)
    return bool(left_ts is not None and right_ts is not None and left_ts <= right_ts)


def _classify(observation: Mapping[str, Any]) -> str:
    max_return = _float(observation.get("max_forward_return_pct"))
    if max_return < 4.0:
        return "NO_HIGH_MOVER"
    first4 = observation.get("first_4pct_at")
    if _before_or_equal(observation.get("first_ready_at"), first4):
        return "READY_BEFORE_4PCT"
    if _before_or_equal(observation.get("first_armed_at"), first4):
        return "ARMED_BEFORE_4PCT"
    if _before_or_equal(observation.get("first_watch_at"), first4):
        return "WATCH_BEFORE_4PCT"
    if _before_or_equal(observation.get("first_discovered_at"), first4):
        return "DISCOVERED_BEFORE_4PCT"
    if max_return >= 8.0:
        return "MISSED_HIGH_MOVER"
    return "LATE_OR_UNDISCOVERED_4PCT_MOVER"


def update_forward_high_mover_tracker(
    tickers: list[dict[str, Any]],
    main_results: list[dict[str, Any]],
    pump_results: list[dict[str, Any]],
    *,
    observed_at: Optional[pd.Timestamp] = None,
    path: Optional[Path] = None,
) -> dict[str, Any]:
    """Update sampled forward outcomes for all active Spot symbols."""

    if not bool(CONFIG.get("FORWARD_HIGH_MOVER_AUDIT_ENABLED", True)):
        return {"enabled": False}
    now = observed_at or pd.Timestamp.now(tz="UTC")
    if now.tzinfo is None:
        now = now.tz_localize("UTC")
    else:
        now = now.tz_convert("UTC")
    state_path = path or _state_path()
    journal_path = _journal_path(state_path)
    horizon_hours = float(CONFIG.get("FORWARD_AUDIT_HORIZON_HOURS", 24.0))
    ticker_map = {
        str(row.get("symbol", "")).upper(): row
        for row in tickers
        if isinstance(row, dict) and str(row.get("symbol", ""))
    }
    candidates = _candidate_map(main_results, pump_results)
    bucket = _checkpoint_bucket(now)

    with _LOCK:
        state = _load(state_path)
        active = state.setdefault("active", {})
        summary = state.setdefault("summary", {})
        summary.setdefault("registered", 0)
        summary.setdefault("resolved", 0)
        summary.setdefault("threshold_hits", {str(int(item)): 0 for item in _THRESHOLDS})
        summary.setdefault("classifications", {})
        resolved_rows: list[dict[str, Any]] = []

        for key, observation in list(active.items()):
            symbol = str(observation.get("symbol", "")).upper()
            ticker = ticker_map.get(symbol)
            if ticker is None:
                continue
            price = _float(ticker.get("lastPrice"))
            entry = _float(observation.get("checkpoint_price"))
            if price <= 0 or entry <= 0:
                continue
            forward_return = (price / entry - 1.0) * 100.0
            observation["last_observed_at"] = now.isoformat()
            observation["last_price"] = round(price, 12)
            observation["last_forward_return_pct"] = round(forward_return, 6)
            observation["max_forward_return_pct"] = round(
                max(_float(observation.get("max_forward_return_pct")), forward_return), 6
            )
            observation["min_forward_return_pct"] = round(
                min(_float(observation.get("min_forward_return_pct")), forward_return), 6
            )
            _mark_stage(
                observation, candidates.get(symbol), now,
                market_price=price,
                market_change_24h_pct=ticker.get("priceChangePercent"),
            )
            for threshold in _THRESHOLDS:
                field = f"first_{int(threshold)}pct_at"
                if forward_return >= threshold and not observation.get(field):
                    observation[field] = now.isoformat()
                    observation[f"first_{int(threshold)}pct_price"] = round(price, 12)
                    hits = summary["threshold_hits"]
                    hits[str(int(threshold))] = int(hits.get(str(int(threshold)), 0) or 0) + 1

            checkpoint_at = _timestamp(observation.get("checkpoint_at"))
            if checkpoint_at is None:
                observation["status"] = "INVALID_EVIDENCE"
                resolved = True
            else:
                age_hours = (now - checkpoint_at).total_seconds() / 3600.0
                observation["age_hours"] = round(max(0.0, age_hours), 6)
                resolved = age_hours >= horizon_hours
            if resolved:
                observation["classification"] = _classify(observation)
                observation["status"] = "RESOLVED"
                observation["resolved_at"] = now.isoformat()
                resolved_rows.append(dict(observation))
                del active[key]

        for observation in resolved_rows:
            _append(journal_path, observation)
            summary["resolved"] = int(summary.get("resolved", 0) or 0) + 1
            classifications = summary.setdefault("classifications", {})
            name = str(observation.get("classification", "UNKNOWN"))
            classifications[name] = int(classifications.get(name, 0) or 0) + 1

        for symbol, ticker in ticker_map.items():
            key = _checkpoint_id(symbol, bucket)
            if key in active:
                continue
            price = _float(ticker.get("lastPrice"))
            if price <= 0:
                continue
            candidate = candidates.get(symbol)
            stage = str((candidate or {}).get("stage", "NOT_DISCOVERED"))
            observation = {
                "schema_version": "1.0.0",
                "model": "FORWARD_HIGH_MOVER_AUDIT_V3335",
                "observation_id": key,
                "symbol": symbol,
                "checkpoint_at": bucket.isoformat(),
                "checkpoint_price": round(price, 12),
                "checkpoint_change_24h_pct": round(_float(ticker.get("priceChangePercent")), 6),
                "checkpoint_quote_volume_usdt": round(_float(ticker.get("quoteVolume")), 6),
                "checkpoint_stage": stage,
                "latest_stage": stage,
                "latest_status": (candidate or {}).get("status"),
                "latest_mode": (candidate or {}).get("mode"),
                "latest_score": (candidate or {}).get("score"),
                "latest_primary_blocker": (candidate or {}).get("primary_blocker"),
                "first_discovered_at": None,
                "first_discovered_price": None,
                "first_discovered_change_24h_pct": None,
                "first_watch_at": None,
                "first_armed_at": None,
                "first_ready_at": None,
                "max_forward_return_pct": 0.0,
                "min_forward_return_pct": 0.0,
                "status": "ACTIVE",
                "sampling_resolution_minutes": int(
                    CONFIG.get("SHADOW_ACCEPTANCE_DEFAULT_INTERVAL_MINUTES", 15)
                ),
            }
            _mark_stage(
                observation, candidate, now,
                market_price=price,
                market_change_24h_pct=ticker.get("priceChangePercent"),
            )
            active[key] = observation
            summary["registered"] = int(summary.get("registered", 0) or 0) + 1

        state["schema_version"] = "1.0.0"
        state["model"] = "FORWARD_HIGH_MOVER_AUDIT_V3335"
        state["updated_at"] = now.isoformat()
        state["active_count"] = len(active)
        state["journal_path"] = str(journal_path)
        _atomic_save(state_path, state)

    return {
        "enabled": True,
        "state_path": str(state_path),
        "journal_path": str(journal_path),
        "active_count": len(state.get("active", {})),
        "registered_total": int(state.get("summary", {}).get("registered", 0) or 0),
        "resolved_total": int(state.get("summary", {}).get("resolved", 0) or 0),
        "resolved_this_scan": len(resolved_rows),
    }


def read_forward_rows(
    *,
    state_path: Optional[Path] = None,
    include_active: bool = True,
) -> list[dict[str, Any]]:
    path = state_path or _state_path()
    rows: list[dict[str, Any]] = []
    journal = _journal_path(path)
    if journal.exists():
        with journal.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    item = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if isinstance(item, dict):
                    rows.append(item)
    if include_active:
        state = _load(path)
        rows.extend(
            dict(item) for item in (state.get("active") or {}).values()
            if isinstance(item, dict)
        )
    return rows


def summarize_forward_rows(rows: Iterable[dict[str, Any]]) -> dict[str, Any]:
    rows_list = [dict(row) for row in rows]
    high8 = [row for row in rows_list if _float(row.get("max_forward_return_pct")) >= 8.0]
    high4 = [row for row in rows_list if _float(row.get("max_forward_return_pct")) >= 4.0]
    classes = Counter(str(row.get("classification") or _classify(row)) for row in rows_list)

    def rate(numerator: int, denominator: int) -> Optional[float]:
        return round(numerator / denominator * 100.0, 4) if denominator else None

    discovered_before4 = sum(
        1 for row in high8
        if _before_or_equal(row.get("first_discovered_at"), row.get("first_4pct_at"))
    )
    watch_before4 = sum(
        1 for row in high8
        if _before_or_equal(row.get("first_watch_at"), row.get("first_4pct_at"))
    )
    ready_before4 = sum(
        1 for row in high8
        if _before_or_equal(row.get("first_ready_at"), row.get("first_4pct_at"))
    )
    return {
        "model": "FORWARD_HIGH_MOVER_AUDIT_V3335",
        "row_count": len(rows_list),
        "mover_4pct_count": len(high4),
        "high_mover_8pct_count": len(high8),
        "discovered_before_4pct_count": discovered_before4,
        "watch_before_4pct_count": watch_before4,
        "ready_before_4pct_count": ready_before4,
        "high_mover_discovery_recall_pct": rate(discovered_before4, len(high8)),
        "high_mover_watch_recall_pct": rate(watch_before4, len(high8)),
        "high_mover_ready_recall_pct": rate(ready_before4, len(high8)),
        "classification_counts": dict(classes),
        "sampling_note": "Forward return uses scan-time Spot lastPrice samples; exact intrainterval highs require separate 1m replay.",
    }


__all__ = [
    "read_forward_rows",
    "summarize_forward_rows",
    "update_forward_high_mover_tracker",
]
