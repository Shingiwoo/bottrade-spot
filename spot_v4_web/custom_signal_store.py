from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import re
import tempfile
import uuid
from typing import Any, Mapping

MODEL = "SPOT_V4_CUSTOM_SIGNAL_INTAKE_V1"
SCHEMA_VERSION = "1.1.0"
ALERT_TYPES = {"PRICE", "MOVE", "BS_ENTRY", "BS_CONDITION", "CUSTOM_PLAN"}
ACTIONS = {"UPSERT", "EDIT", "BROWSER_TRIGGER", "CANCEL", "DELETE"}
STATUSES = {"ARMED", "TRIGGERED", "CANCELLED", "EXPIRED"}
CUSTOM_PLAN_SCHEMA = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1"
CUSTOM_TF = {"5M", "15M", "30M", "1H", "4H", "1D"}
CUSTOM_CONDITIONS = {
    "PRICE_IN_ZONE", "PRICE_ABOVE", "PRICE_BELOW",
    "CANDLE_CLOSE_ABOVE", "CANDLE_CLOSE_BELOW",
    "MOVE_UP_PCT", "MOVE_DOWN_PCT",
    "HH_CONFIRMED", "HL_CONFIRMED", "LH_CONFIRMED", "LL_CONFIRMED",
    "BS_STATUS_IN",
}
BS_STATES = {"NONE", "CANDIDATE", "READY", "OPEN"}
BS_CONDITION_TYPES = {"BLOCKER_CLEARED"}
BS_CONDITION_DISPOSITIONS = {"PRIORITY_NOW", "NEAR_ENTRY", "REENTRY_WATCH", "WATCH_BUILDING"}
_ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
_SYMBOL_RE = re.compile(r"^[A-Z0-9\u0080-\uffff]{2,32}USDT$")


class CustomSignalValidationError(ValueError):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _float(value: Any, *, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise CustomSignalValidationError(f"{name}_INVALID") from None
    if not math.isfinite(number) or number <= 0:
        raise CustomSignalValidationError(f"{name}_INVALID")
    return number


def _symbol(value: Any) -> str:
    symbol = str(value or "").strip().upper()
    if not _SYMBOL_RE.fullmatch(symbol):
        raise CustomSignalValidationError("SYMBOL_INVALID")
    return symbol


def _id(value: Any) -> str:
    value = str(value or "").strip()
    if not _ID_RE.fullmatch(value):
        raise CustomSignalValidationError("ALERT_ID_INVALID")
    return value


def _iso(value: Any, *, name: str, optional: bool = False) -> str | None:
    if value in (None, "") and optional:
        return None
    raw = str(value or "").strip()
    if not raw:
        raise CustomSignalValidationError(f"{name}_INVALID")
    try:
        datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        raise CustomSignalValidationError(f"{name}_INVALID") from None
    return raw


def _custom_condition(raw: Any, plan_tf: str) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise CustomSignalValidationError("CUSTOM_CONDITION_INVALID")
    ctype = str(raw.get("type") or "").strip().upper()
    if ctype not in CUSTOM_CONDITIONS:
        raise CustomSignalValidationError("CUSTOM_CONDITION_UNSUPPORTED")
    out: dict[str, Any] = {"type": ctype}
    if ctype in {"PRICE_ABOVE", "PRICE_BELOW", "CANDLE_CLOSE_ABOVE", "CANDLE_CLOSE_BELOW"}:
        out["price"] = _float(raw.get("price"), name=f"{ctype}_PRICE")
    if ctype in {"CANDLE_CLOSE_ABOVE", "CANDLE_CLOSE_BELOW", "HH_CONFIRMED", "HL_CONFIRMED", "LH_CONFIRMED", "LL_CONFIRMED"}:
        tf = str(raw.get("timeframe") or plan_tf).strip().upper()
        if tf not in CUSTOM_TF:
            raise CustomSignalValidationError(f"{ctype}_TIMEFRAME_INVALID")
        out["timeframe"] = tf
    if ctype in {"HH_CONFIRMED", "HL_CONFIRMED", "LH_CONFIRMED", "LL_CONFIRMED"}:
        within = int(raw.get("within_bars") or 6)
        if not 1 <= within <= 20:
            raise CustomSignalValidationError(f"{ctype}_WITHIN_BARS_INVALID")
        out["within_bars"] = within
    if ctype in {"MOVE_UP_PCT", "MOVE_DOWN_PCT"}:
        pct = _float(raw.get("pct"), name=f"{ctype}_PCT")
        if pct > 1000:
            raise CustomSignalValidationError(f"{ctype}_PCT_INVALID")
        out["pct"] = pct
    if ctype == "BS_STATUS_IN":
        states = raw.get("states")
        if not isinstance(states, list) or not states:
            raise CustomSignalValidationError("BS_STATUS_IN_STATES_INVALID")
        normalized = sorted({str(x or "").strip().upper() for x in states})
        if any(x not in BS_STATES for x in normalized):
            raise CustomSignalValidationError("BS_STATUS_IN_STATES_INVALID")
        out["states"] = normalized
    return out


def _custom_plan(raw: Any, symbol: str) -> dict[str, Any]:
    if not isinstance(raw, Mapping) or raw.get("schema") != CUSTOM_PLAN_SCHEMA:
        raise CustomSignalValidationError("CUSTOM_PLAN_SCHEMA_INVALID")
    if _symbol(raw.get("symbol")) != symbol:
        raise CustomSignalValidationError("CUSTOM_PLAN_SYMBOL_MISMATCH")
    side = str(raw.get("side") or "").strip().upper()
    if side not in {"LONG", "SHORT"}:
        raise CustomSignalValidationError("CUSTOM_PLAN_SIDE_INVALID")
    tf = str(raw.get("timeframe") or "").strip().upper()
    if tf not in CUSTOM_TF:
        raise CustomSignalValidationError("CUSTOM_PLAN_TIMEFRAME_INVALID")
    entry = raw.get("entry")
    if not isinstance(entry, Mapping) or str(entry.get("type") or "").upper() != "ZONE":
        raise CustomSignalValidationError("CUSTOM_PLAN_ENTRY_INVALID")
    low = _float(entry.get("low"), name="ENTRY_LOW")
    high = _float(entry.get("high"), name="ENTRY_HIGH")
    if not high > low:
        raise CustomSignalValidationError("CUSTOM_PLAN_ENTRY_GEOMETRY_INVALID")
    invalid = _float(raw.get("invalidation"), name="INVALIDATION")
    if side == "LONG" and not invalid < low:
        raise CustomSignalValidationError("LONG_INVALIDATION_GEOMETRY_INVALID")
    if side == "SHORT" and not invalid > high:
        raise CustomSignalValidationError("SHORT_INVALIDATION_GEOMETRY_INVALID")
    targets = raw.get("targets")
    if not isinstance(targets, list) or not 1 <= len(targets) <= 10:
        raise CustomSignalValidationError("CUSTOM_PLAN_TARGET_COUNT_INVALID")
    normalized_targets = [_float(x, name="TARGET") for x in targets]
    if side == "LONG":
        if any(x <= high for x in normalized_targets) or normalized_targets != sorted(normalized_targets):
            raise CustomSignalValidationError("LONG_TARGET_GEOMETRY_INVALID")
    else:
        if any(x >= low for x in normalized_targets) or normalized_targets != sorted(normalized_targets, reverse=True):
            raise CustomSignalValidationError("SHORT_TARGET_GEOMETRY_INVALID")
    conditions_raw = (raw.get("conditions") or {}).get("all") if isinstance(raw.get("conditions"), Mapping) else None
    if not isinstance(conditions_raw, list) or not 1 <= len(conditions_raw) <= 8:
        raise CustomSignalValidationError("CUSTOM_PLAN_CONDITIONS_INVALID")
    conditions = [_custom_condition(x, tf) for x in conditions_raw]
    if sum(1 for x in conditions if x["type"] == "PRICE_IN_ZONE") != 1:
        raise CustomSignalValidationError("PRICE_IN_ZONE_REQUIRED_EXACTLY_ONCE")
    expires_h = float(raw.get("expires_in_hours") or 0)
    if not math.isfinite(expires_h) or not 0.25 <= expires_h <= 72:
        raise CustomSignalValidationError("CUSTOM_PLAN_EXPIRY_INVALID")
    note = str(raw.get("note") or "")
    if len(note) > 500:
        raise CustomSignalValidationError("CUSTOM_PLAN_NOTE_TOO_LONG")
    return {
        "schema": CUSTOM_PLAN_SCHEMA,
        "symbol": symbol,
        "side": side,
        "timeframe": tf,
        "entry": {"type": "ZONE", "low": low, "high": high},
        "conditions": {"all": conditions},
        "invalidation": invalid,
        "targets": normalized_targets,
        "expires_in_hours": expires_h,
        "repeat": bool(raw.get("repeat")),
        "note": note,
        "authority": "USER_MANUAL_ALERT",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "canonical_ready": False,
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def normalize_alert(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise CustomSignalValidationError("ALERT_MUST_BE_OBJECT")
    alert_type = str(raw.get("alert_type") or "").strip().upper()
    if alert_type not in ALERT_TYPES:
        raise CustomSignalValidationError("ALERT_TYPE_INVALID")
    symbol = _symbol(raw.get("symbol"))
    alert_id = _id(raw.get("id"))
    status = str(raw.get("status") or "ARMED").strip().upper()
    if status not in STATUSES:
        raise CustomSignalValidationError("ALERT_STATUS_INVALID")
    out: dict[str, Any] = {
        "id": alert_id,
        "symbol": symbol,
        "alert_type": alert_type,
        "status": status,
        "created_at": _iso(raw.get("created_at"), name="CREATED_AT"),
        "armed_at": _iso(raw.get("armed_at"), name="ARMED_AT"),
        "expires_at": _iso(raw.get("expires_at"), name="EXPIRES_AT"),
        "repeat": bool(raw.get("repeat")),
        "baseline_price": None,
        "arm_price": None,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "source": "CANDIDATE_WORKSPACE_MANUAL_ALERT",
    }
    for key in ("baseline_price", "arm_price"):
        if raw.get(key) not in (None, ""):
            out[key] = _float(raw.get(key), name=key.upper())
    if alert_type == "PRICE":
        condition = str(raw.get("condition") or "").strip().upper()
        if condition not in {"ABOVE", "BELOW", "ENTER_ZONE"}:
            raise CustomSignalValidationError("PRICE_CONDITION_INVALID")
        threshold = raw.get("threshold") if isinstance(raw.get("threshold"), Mapping) else {}
        if condition == "ENTER_ZONE":
            low = _float(threshold.get("zone_low"), name="ZONE_LOW")
            high = _float(threshold.get("zone_high"), name="ZONE_HIGH")
            if not high > low:
                raise CustomSignalValidationError("PRICE_ZONE_INVALID")
            out["threshold"] = {"zone_low": low, "zone_high": high}
        else:
            out["threshold"] = {"price": _float(threshold.get("price"), name="PRICE_TARGET")}
        out["condition"] = condition
    elif alert_type == "MOVE":
        condition = str(raw.get("condition") or "").strip().upper()
        if condition not in {"UP_PCT", "DOWN_PCT"}:
            raise CustomSignalValidationError("MOVE_CONDITION_INVALID")
        threshold = raw.get("threshold") if isinstance(raw.get("threshold"), Mapping) else {}
        pct = _float(threshold.get("pct"), name="MOVE_PCT")
        if pct > 1000:
            raise CustomSignalValidationError("MOVE_PCT_INVALID")
        if not out["baseline_price"]:
            raise CustomSignalValidationError("MOVE_BASELINE_MISSING")
        out["condition"] = condition
        out["threshold"] = {"pct": pct}
    elif alert_type == "BS_ENTRY":
        if str(raw.get("condition") or "").strip().upper() != "READY":
            raise CustomSignalValidationError("BS_ENTRY_CONDITION_INVALID")
        out["condition"] = "READY"
        out["target_bs_state"] = "READY"
    elif alert_type == "BS_CONDITION":
        condition = str(raw.get("condition") or "").strip().upper()
        if condition not in BS_CONDITION_TYPES:
            raise CustomSignalValidationError("BS_CONDITION_INVALID")
        opportunity_id = _id(raw.get("opportunity_id"))
        expected_blocker_code = _id(raw.get("expected_blocker_code"))
        expected_next_condition = _id(raw.get("expected_next_condition"))
        preset = _id(raw.get("preset"))
        dispositions = raw.get("target_dispositions")
        if not isinstance(dispositions, list) or not dispositions:
            raise CustomSignalValidationError("BS_CONDITION_TARGET_DISPOSITIONS_INVALID")
        normalized_dispositions = sorted({
            str(value or "").strip().upper()
            for value in dispositions
        })
        if (
            not normalized_dispositions
            or len(normalized_dispositions) > 4
            or any(value not in BS_CONDITION_DISPOSITIONS for value in normalized_dispositions)
        ):
            raise CustomSignalValidationError("BS_CONDITION_TARGET_DISPOSITIONS_INVALID")
        out.update({
            "condition": condition,
            "opportunity_id": opportunity_id,
            "expected_blocker_code": expected_blocker_code,
            "expected_next_condition": expected_next_condition,
            "preset": preset,
            "target_dispositions": normalized_dispositions,
            "authority": "USER_MANUAL_ALERT",
            "source": "LIVE_FUNNEL_ONE_CLICK_ALERT",
        })
    else:
        out["custom_plan"] = _custom_plan(raw.get("custom_plan"), symbol)
        out["authority"] = "USER_MANUAL_ALERT"
    return out


def _signal_record(root: Path, alert_id: str) -> dict[str, Any] | None:
    path = root / "signals" / f"{alert_id}.json"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(value) if isinstance(value, Mapping) else None


def _editable_alert_rows(root: Path, *, limit: int = 50) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    directory = root / "signals"
    if not directory.is_dir():
        return rows
    for path in directory.glob("*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(record, Mapping):
            continue
        if str(record.get("state") or "") != "ARMED":
            continue
        if bool(record.get("presentation_hidden")):
            continue
        alert_type = str(record.get("alert_type") or "")
        if alert_type not in {"PRICE", "MOVE", "BS_ENTRY", "CUSTOM_PLAN"}:
            continue
        expires_at = record.get("expires_at")
        expires_at_ms = None
        try:
            if expires_at:
                expires_at_ms = int(datetime.fromisoformat(str(expires_at).replace("Z", "+00:00")).timestamp() * 1000)
        except ValueError:
            expires_at_ms = None
        rows.append({
            "schema_version": "1.0.0",
            "model": "SPOT_V4_SERVER_REHYDRATED_ALERT_V1",
            "id": record.get("custom_signal_id"),
            "public_signal_id": record.get("public_signal_id"),
            "symbol": record.get("symbol"),
            "alert_type": alert_type,
            "source": record.get("source"),
            "authority": "USER_MANUAL_ALERT",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "condition": record.get("condition"),
            "threshold": deepcopy(record.get("threshold")),
            "custom_plan": deepcopy(record.get("custom_plan")),
            "repeat": bool(record.get("repeat")),
            "baseline_price": record.get("baseline_price"),
            "arm_price": record.get("arm_price"),
            "status": "ARMED",
            "created_at": record.get("created_at"),
            "armed_at": record.get("armed_at"),
            "expires_at": expires_at,
            "expires_at_ms": expires_at_ms,
            "trigger_count": int(record.get("trigger_count") or 0),
            "latched": bool(record.get("latched")),
            "last_eval_at": record.get("last_eval_at"),
            "last_eval_result": record.get("last_eval_result"),
            "last_condition_detail": deepcopy(record.get("last_condition_detail") or []),
            "server_sync_state": "SERVER_DURABLE",
            "notification_permission": "SERVER_REHYDRATED",
            "editable": alert_type == "CUSTOM_PLAN" and int(record.get("trigger_count") or 0) == 0,
            "edit_revision": int(record.get("edit_revision") or 0),
            "edited_at": record.get("edited_at"),
        })
    rows.sort(key=lambda row: str(row.get("created_at") or ""), reverse=True)
    return rows[:max(1, min(int(limit), 100))]


def _manual_alert_states(root: Path, *, limit: int = 200) -> dict[str, dict[str, Any]]:
    rows: list[tuple[str, dict[str, Any]]] = []
    directory = root / "signals"
    if not directory.is_dir():
        return {}
    for path in directory.glob("*.json"):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(record, Mapping):
            continue
        alert_type = str(record.get("alert_type") or "")
        if alert_type not in {"PRICE", "MOVE", "BS_ENTRY", "CUSTOM_PLAN"}:
            continue
        alert_id = str(record.get("custom_signal_id") or "")
        if not alert_id:
            continue
        rows.append((str(record.get("created_at") or ""), {
            "id": alert_id,
            "state": str(record.get("state") or ""),
            "trigger_count": int(record.get("trigger_count") or 0),
            "presentation_hidden": bool(record.get("presentation_hidden")),
            "updated_at": record.get("updated_at"),
        }))
    rows.sort(key=lambda item: item[0], reverse=True)
    return {row["id"]: row for _, row in rows[:max(1, min(int(limit), 500))]}


def enqueue(root: Path, *, action: str, raw_alert: Any) -> dict[str, Any]:
    action = str(action or "").strip().upper()
    if action not in ACTIONS:
        raise CustomSignalValidationError("ACTION_INVALID")
    alert = normalize_alert(raw_alert)
    if action == "EDIT":
        if alert.get("alert_type") != "CUSTOM_PLAN":
            raise CustomSignalValidationError("EDIT_CUSTOM_PLAN_ONLY")
        record = _signal_record(root, str(alert["id"]))
        if record is None:
            raise CustomSignalValidationError("EDIT_TARGET_NOT_FOUND")
        if record.get("alert_type") != "CUSTOM_PLAN":
            raise CustomSignalValidationError("EDIT_CUSTOM_PLAN_ONLY")
        if str(record.get("symbol") or "") != str(alert.get("symbol") or ""):
            raise CustomSignalValidationError("EDIT_SYMBOL_IMMUTABLE")
        if str(record.get("state") or "") != "ARMED" or int(record.get("trigger_count") or 0) != 0:
            raise CustomSignalValidationError("EDIT_NOT_ALLOWED_AFTER_TRIGGER")
        if bool(record.get("presentation_hidden")):
            raise CustomSignalValidationError("EDIT_HIDDEN_ALERT")
    event = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "event_id": str(uuid.uuid4()),
        "action": action,
        "received_at": _now_iso(),
        "alert": alert,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "canonical_bs_mutation": False,
        "canonical_signal_dev_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    intake = root / "intake"
    intake.mkdir(parents=True, exist_ok=True)
    target = intake / f"{event['received_at'].replace(':','').replace('-','')}_{event['event_id']}.json"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=intake, delete=False) as h:
        json.dump(event, h, ensure_ascii=False, sort_keys=True, indent=2)
        h.write("\n")
        temp = Path(h.name)
    os.replace(temp, target)
    return deepcopy(event)


def feed(root: Path, *, limit: int = 20) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    path = root / "latest_feed.json"
    active_alerts = _editable_alert_rows(root, limit=100)
    alert_states = _manual_alert_states(root, limit=500)
    if not path.exists():
        return {
            "model": "SPOT_V4_CUSTOM_SIGNAL_FEED_V1",
            "schema_version": "1.0.0",
            "status": "EMPTY",
            "updated_at": None,
            "rows": [],
            "active_alerts": active_alerts,
            "active_alert_count": len(active_alerts),
            "alert_states": alert_states,
            "evaluation": {},
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "signal_dev_mixed": False,
        }
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        raise CustomSignalValidationError("CUSTOM_SIGNAL_FEED_UNAVAILABLE") from None
    if payload.get("decision_authority") != "NONE" or payload.get("signal_dev_mixed") is not False:
        raise CustomSignalValidationError("CUSTOM_SIGNAL_FEED_AUTHORITY_INVALID")
    payload = deepcopy(payload)
    payload["rows"] = list(payload.get("rows") or [])[:limit]
    payload["active_alerts"] = active_alerts
    payload["active_alert_count"] = len(active_alerts)
    payload["alert_states"] = alert_states
    return payload
