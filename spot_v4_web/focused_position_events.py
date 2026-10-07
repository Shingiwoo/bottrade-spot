from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

from .focused_position_observer import read_compact_snapshot


MODEL = "SPOT_V4_FOCUSED_POSITION_EVENT_PROJECTION_SHADOW_V1"
EVENT_MODEL = "SPOT_V4_FOCUSED_POSITION_EVENT_SHADOW_V1"
FEED_MODEL = "SPOT_V4_FOCUSED_POSITION_LIVE_ALERT_FEED_SHADOW_V1"
SCHEMA_VERSION = "1.1.0"
MAX_EVENTS = 100

HOLDER_EVENT_LABELS = {
    "FOCUSED_SECOND_IGNITION": "SECOND IGNITION",
    "FOCUSED_PROTECT": "PROTECT",
    "FOCUSED_EXIT_WARNING": "EXIT WARN",
    "FOCUSED_EXIT_RECOMMENDED": "EXIT",
    "FOCUSED_DATA_STALE": "DATA STALE",
}

WATCH_EVENT_LABELS = {
    "FOCUSED_WATCH_IGNITION_READY": "IGNITION READY",
    "FOCUSED_WATCH_IGNITION_ACTIVE": "IGNITION ACTIVE",
    "FOCUSED_WATCH_SETUP_DEGRADED": "SETUP DEGRADED",
    "FOCUSED_WATCH_DATA_STALE": "WATCH DATA STALE",
}

EVENT_LABELS = {**HOLDER_EVENT_LABELS, **WATCH_EVENT_LABELS}


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, raw = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    temp = Path(raw)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        temp = None
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _material_event_type(row: Mapping[str, Any]) -> str | None:
    position_type = str(row.get("position_type") or "").upper()
    internal = str(row.get("internal_state") or "").upper()
    data_quality = str(row.get("data_quality") or "").upper()

    if position_type == "WATCH_ONLY":
        if internal == "IGNITION_READY":
            return "FOCUSED_WATCH_IGNITION_READY"
        if internal == "IGNITION_ACTIVE":
            return "FOCUSED_WATCH_IGNITION_ACTIVE"
        if internal == "SETUP_DEGRADED":
            return "FOCUSED_WATCH_SETUP_DEGRADED"
        if internal == "DATA_STALE":
            return "FOCUSED_WATCH_DATA_STALE"
        return None

    if internal == "DATA_STALE" or data_quality == "DATA_STALE":
        return "FOCUSED_DATA_STALE"
    if internal == "SECOND_IGNITION_ACTIVE":
        return "FOCUSED_SECOND_IGNITION"
    if internal == "PROFIT_PROTECTION":
        return "FOCUSED_PROTECT"
    if internal in {"HOLD_DEGRADED", "EXIT_WARNING"}:
        return "FOCUSED_EXIT_WARNING"
    if internal == "INVALID":
        return "FOCUSED_EXIT_RECOMMENDED"
    return None


def _event_id(
    focused_position_id: str,
    event_type: str,
    observed_at: str,
    *,
    synthetic: bool = False,
) -> str:
    token = f"{focused_position_id}|{event_type}|{observed_at}|{int(synthetic)}"
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()[:16].upper()
    return f"FPIE-{digest}"


def _event_row(
    row: Mapping[str, Any],
    *,
    event_type: str,
    previous: Mapping[str, Any] | None,
    observed_at: str,
    synthetic: bool = False,
) -> dict[str, Any]:
    focused_position_id = str(row.get("focused_position_id") or "")
    symbol = str(row.get("symbol") or "").upper()
    label = EVENT_LABELS[event_type]
    event_id = _event_id(
        focused_position_id,
        event_type,
        observed_at,
        synthetic=synthetic,
    )
    previous = previous if isinstance(previous, Mapping) else {}
    reason_codes = [str(value) for value in list(row.get("reason_codes") or [])[:6]]
    summary = str(row.get("intelligence_summary") or label)
    return {
        "model": EVENT_MODEL,
        "schema_version": SCHEMA_VERSION,
        "event_id": event_id,
        "public_signal_id": event_id,
        "focused_position_id": focused_position_id,
        "symbol": symbol,
        "position_type": row.get("position_type"),
        "alert_type": "FOCUSED_POSITION_EVENT",
        "source": "FOCUSED_POSITION_MANUAL_EVENT",
        "badge": "FOCUSED POSITION · MANUAL",
        "event_type": event_type,
        "event_label": label,
        "state": "EVENT",
        "rule": event_type,
        "last_eval_result": label,
        "previous_internal_state": previous.get("internal_state"),
        "internal_state": row.get("internal_state"),
        "previous_ui_state": previous.get("ui_state_shadow"),
        "ui_state_shadow": row.get("ui_state_shadow"),
        "data_quality": row.get("data_quality"),
        "confidence": row.get("confidence"),
        "intelligence_summary": summary,
        "reason_codes": reason_codes,
        "sonar_state": row.get("sonar_state"),
        "continuation": row.get("continuation"),
        "current_return_pct": row.get("current_return_pct"),
        "mfe_pct": row.get("mfe_pct"),
        "mae_pct": row.get("mae_pct"),
        "profit_giveback_pp": row.get("profit_giveback_pp"),
        "observed_at": observed_at,
        "created_at": observed_at,
        "updated_at": observed_at,
        "last_event_at": observed_at,
        "synthetic_stale_projection": bool(synthetic),
        "telegram": {
            "action": "DISABLED",
            "reason": "FPI_V1_UI_ONLY",
        },
        "shadow_only": True,
        "automatic_promotion": False,
        "recommendation": None,
        "user_visible_action": None,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "canonical_signal": False,
        "signal_dev_signal": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "browser_binance_connections": 0,
    }


def _cursor_row(row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "focused_position_id": row.get("focused_position_id"),
        "symbol": row.get("symbol"),
        "position_type": row.get("position_type"),
        "internal_state": row.get("internal_state"),
        "ui_state_shadow": row.get("ui_state_shadow"),
        "data_quality": row.get("data_quality"),
        "material_event_type": _material_event_type(row),
        "observed_at": row.get("observed_at"),
    }


def _empty_store() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "EMPTY",
        "updated_at": None,
        "rows": [],
        "cursor": {},
        "shadow_only": True,
        "automatic_promotion": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "telegram_delivery": False,
        "browser_binance_connections": 0,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def _valid_store(payload: Any) -> bool:
    if not isinstance(payload, Mapping):
        return False
    return (
        payload.get("model") == MODEL
        and payload.get("shadow_only") is True
        and payload.get("automatic_promotion") is False
        and payload.get("decision_authority") == "NONE_CANONICAL"
        and payload.get("execution_effect") == "NONE"
        and payload.get("telegram_delivery") is False
        and payload.get("ready_mutation") is False
        and payload.get("paper_mutation") is False
        and payload.get("canonical_telegram_signal_mutation") is False
        and payload.get("be_mutation") is False
        and payload.get("live_order_change") is False
    )


def read_event_projection(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return _empty_store()
    if not _valid_store(payload):
        return _empty_store()
    payload = deepcopy(payload)
    payload["rows"] = [
        dict(row)
        for row in list(payload.get("rows") or [])
        if isinstance(row, Mapping)
        and row.get("alert_type") == "FOCUSED_POSITION_EVENT"
        and row.get("decision_authority") == "NONE_CANONICAL"
        and row.get("execution_effect") == "NONE"
        and row.get("canonical_signal") is False
        and row.get("signal_dev_signal") is False
    ][:MAX_EVENTS]
    cursor = payload.get("cursor")
    payload["cursor"] = dict(cursor) if isinstance(cursor, Mapping) else {}
    return payload


def record_material_events(
    path: Path,
    snapshot: Mapping[str, Any],
    *,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    if (
        snapshot.get("shadow_only") is not True
        or snapshot.get("automatic_promotion") is not False
        or snapshot.get("decision_authority") != "NONE_CANONICAL"
        or snapshot.get("execution_effect") != "NONE"
        or snapshot.get("ready_mutation") is not False
        or snapshot.get("paper_mutation") is not False
        or snapshot.get("be_mutation") is not False
        or snapshot.get("live_order_change") is not False
    ):
        raise ValueError("FOCUSED_EVENT_SOURCE_AUTHORITY_INVALID")

    store = read_event_projection(path)
    previous_cursor = dict(store.get("cursor") or {})
    current_cursor: dict[str, dict[str, Any]] = {}
    new_events: list[dict[str, Any]] = []

    observed_at = str(snapshot.get("observed_at") or _iso(now))
    for raw in list(snapshot.get("rows") or []):
        if not isinstance(raw, Mapping):
            continue
        focused_position_id = str(raw.get("focused_position_id") or "")
        if not focused_position_id:
            continue
        current = dict(raw)
        current_cursor[focused_position_id] = _cursor_row(current)
        previous = previous_cursor.get(focused_position_id)
        if not isinstance(previous, Mapping):
            # First observation is a baseline, not a transition.
            continue
        current_event = _material_event_type(current)
        previous_event = previous.get("material_event_type")
        if current_event is None or current_event == previous_event:
            continue
        new_events.append(
            _event_row(
                current,
                event_type=current_event,
                previous=previous,
                observed_at=str(current.get("observed_at") or observed_at),
            )
        )

    dedup: dict[str, dict[str, Any]] = {}
    for event in [*new_events, *list(store.get("rows") or [])]:
        event_id = str(event.get("event_id") or "")
        if event_id and event_id not in dedup:
            dedup[event_id] = dict(event)
    rows = sorted(
        dedup.values(),
        key=lambda item: str(item.get("last_event_at") or ""),
        reverse=True,
    )[:MAX_EVENTS]

    payload = _empty_store()
    payload.update({
        "status": "FRESH",
        "updated_at": observed_at,
        "new_event_count": len(new_events),
        "event_count": len(rows),
        "rows": rows,
        "cursor": current_cursor,
    })
    _atomic_write_json(path, payload)
    return deepcopy(payload)


def focused_live_alert_feed(
    *,
    event_path: Path,
    compact_snapshot_path: Path,
    limit: int = 20,
    now: datetime | None = None,
    active_position_ids: set[str] | frozenset[str] | None = None,
    active_position_filter_status: str = "NOT_APPLIED",
) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    limit = max(1, min(int(limit), 100))
    store = read_event_projection(event_path)
    rows = [dict(row) for row in list(store.get("rows") or [])]
    stored_event_count = len(rows)
    active_ids = (
        {str(value) for value in active_position_ids if str(value)}
        if active_position_ids is not None
        else None
    )
    if active_ids is not None:
        rows = [
            row for row in rows
            if str(row.get("focused_position_id") or "") in active_ids
        ]
    inactive_event_suppressed_count = stored_event_count - len(rows)

    snapshot = read_compact_snapshot(compact_snapshot_path, now=now)
    snapshot_status = "UNAVAILABLE"
    snapshot_age_seconds = None
    synthetic_rows: list[dict[str, Any]] = []
    if snapshot is not None:
        snapshot_age_seconds = snapshot.get("age_seconds")
        snapshot_status = "FRESH" if snapshot.get("snapshot_fresh") else "STALE"
        if not snapshot.get("snapshot_fresh"):
            stale_at = str(snapshot.get("observed_at") or _iso(now))
            for raw in list(snapshot.get("rows") or []):
                if not isinstance(raw, Mapping):
                    continue
                # WATCH_ONLY stale transport must not be promoted into a
                # synthetic holder-style DATA STALE event. WATCH_ONLY gets
                # FOCUSED_WATCH_DATA_STALE only from its WOF-3 evidence state.
                if str(raw.get("position_type") or "").upper() == "WATCH_ONLY":
                    continue
                if (
                    active_ids is not None
                    and str(raw.get("focused_position_id") or "") not in active_ids
                ):
                    continue
                previous = (store.get("cursor") or {}).get(
                    str(raw.get("focused_position_id") or "")
                )
                projected = dict(raw)
                projected["internal_state"] = "DATA_STALE"
                projected["data_quality"] = "DATA_STALE"
                projected["ui_state_shadow"] = "WATCH"
                projected["intelligence_summary"] = "DATA STALE"
                projected["reason_codes"] = ["FOCUSED_OBSERVER_SNAPSHOT_STALE"]
                synthetic_rows.append(
                    _event_row(
                        projected,
                        event_type="FOCUSED_DATA_STALE",
                        previous=previous if isinstance(previous, Mapping) else None,
                        observed_at=stale_at,
                        synthetic=True,
                    )
                )

    dedup: dict[str, dict[str, Any]] = {}
    for event in [*synthetic_rows, *rows]:
        event_id = str(event.get("event_id") or "")
        if event_id and event_id not in dedup:
            dedup[event_id] = event
    rows = sorted(
        dedup.values(),
        key=lambda item: str(item.get("last_event_at") or ""),
        reverse=True,
    )[:limit]

    return {
        "model": FEED_MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "STALE" if snapshot_status == "STALE" else ("EMPTY" if not rows else "FRESH"),
        "updated_at": store.get("updated_at"),
        "rows": rows,
        "event_count": len(rows),
        "stored_event_count": stored_event_count,
        "inactive_event_suppressed_count": inactive_event_suppressed_count,
        "active_position_count": len(active_ids) if active_ids is not None else None,
        "active_position_filter_status": active_position_filter_status,
        "snapshot_status": snapshot_status,
        "snapshot_age_seconds": snapshot_age_seconds,
        "material_event_types": list(EVENT_LABELS),
        "holder_material_event_types": list(HOLDER_EVENT_LABELS),
        "watch_material_event_types": list(WATCH_EVENT_LABELS),
        "badge": "FOCUSED POSITION · MANUAL",
        "shadow_only": True,
        "automatic_promotion": False,
        "telegram_delivery": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "canonical_signal_mixed": False,
        "signal_dev_mixed": False,
        "browser_binance_connections": 0,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def merge_live_alert_rows(
    custom_payload: Mapping[str, Any],
    focused_payload: Mapping[str, Any],
    *,
    limit: int,
) -> dict[str, Any]:
    if custom_payload.get("decision_authority") != "NONE":
        raise ValueError("CUSTOM_SIGNAL_FEED_AUTHORITY_INVALID")
    if custom_payload.get("signal_dev_mixed") is not False:
        raise ValueError("CUSTOM_SIGNAL_FEED_SIGNAL_DEV_MIX_INVALID")
    if (
        focused_payload.get("shadow_only") is not True
        or focused_payload.get("automatic_promotion") is not False
        or focused_payload.get("telegram_delivery") is not False
        or focused_payload.get("decision_authority") != "NONE_CANONICAL"
        or focused_payload.get("execution_effect") != "NONE"
        or focused_payload.get("canonical_signal_mixed") is not False
        or focused_payload.get("signal_dev_mixed") is not False
    ):
        raise ValueError("FOCUSED_EVENT_FEED_AUTHORITY_INVALID")

    out = deepcopy(dict(custom_payload))
    combined = [
        *[dict(row) for row in list(custom_payload.get("rows") or []) if isinstance(row, Mapping)],
        *[dict(row) for row in list(focused_payload.get("rows") or []) if isinstance(row, Mapping)],
    ]
    combined.sort(
        key=lambda item: str(
            item.get("last_event_at")
            or item.get("updated_at")
            or item.get("triggered_at")
            or item.get("created_at")
            or ""
        ),
        reverse=True,
    )
    out["rows"] = combined[:max(1, min(int(limit), 100))]
    out["focused_events_included"] = True
    out["focused_event_count"] = len(list(focused_payload.get("rows") or []))
    out["focused_event_stored_count"] = focused_payload.get("stored_event_count")
    out["focused_event_inactive_suppressed_count"] = focused_payload.get("inactive_event_suppressed_count")
    out["focused_active_position_count"] = focused_payload.get("active_position_count")
    out["focused_active_position_filter_status"] = focused_payload.get("active_position_filter_status")
    out["focused_event_status"] = focused_payload.get("status")
    out["focused_event_snapshot_status"] = focused_payload.get("snapshot_status")
    out["focused_event_badge"] = "FOCUSED POSITION · MANUAL"
    out["focused_event_telegram_delivery"] = False
    out["focused_event_decision_authority"] = "NONE_CANONICAL"
    out["focused_event_execution_effect"] = "NONE"
    out["focused_event_canonical_signal_mixed"] = False
    out["focused_event_signal_dev_mixed"] = False
    return out


__all__ = [
    "EVENT_LABELS",
    "HOLDER_EVENT_LABELS",
    "WATCH_EVENT_LABELS",
    "EVENT_MODEL",
    "FEED_MODEL",
    "MAX_EVENTS",
    "MODEL",
    "SCHEMA_VERSION",
    "focused_live_alert_feed",
    "merge_live_alert_rows",
    "read_event_projection",
    "record_material_events",
]
