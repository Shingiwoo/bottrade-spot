#!/usr/bin/env python3
from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import UTC, datetime, timedelta
import html
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping
from urllib.parse import quote

import requests

MODEL = "SPOT_V4_CUSTOM_SIGNAL_TRACKER_V1"
SCHEMA_VERSION = "1.3.0"
TOPIC_NAME = "Custom Signal"
DEFAULT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_custom_signal_v1")
DEFAULT_UNIFIED_MARKET_CONTEXT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_market_context_v1/latest.json")
MACRO_ALERT_MODEL = "SPOT_V4_MACRO_ALERT_CONTEXT_V1"
MACRO_ALERT_SCHEMA_VERSION = "1.0.0"
LOCAL_API = os.environ.get("SPOT_V4_CUSTOM_SIGNAL_LOCAL_API", "http://127.0.0.1:8877").rstrip("/")
BINANCE_KLINES = "https://api.binance.com/api/v3/klines"
CUSTOM_ACTIVE = {"OPEN"} | {f"TP{i}_HIT" for i in range(1, 11)}
CUSTOM_POST_TP_INACTIVITY_HOURS = 24.0
CUSTOM_MAX_HOLD_HOURS = 72.0
CUSTOM_TIMEOUT_TERMINALS = {"TIMEOUT_AFTER_TP", "MAX_HOLD_REACHED"}
TELEGRAM_PRESENTATION_MODEL = "SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_SEMANTICS_V2"
TF_MAP = {"5M":"5m","15M":"15m","30M":"30m","1H":"1h","4H":"4h","1D":"1d"}
CUSTOM_PLAN_V2_SCHEMA = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V2"
CUSTOM_PLAN_V2_LANES = {"FAST":"5M","MEDIUM":"15M","SWING":"1H"}
CUSTOM_PLAN_V2_EXPIRY_MAX = {"FAST":12.0,"MEDIUM":24.0,"SWING":168.0}
CUSTOM_PLAN_V2_HOLD_HOURS = {"FAST":12.0,"MEDIUM":24.0,"SWING":168.0}
CUSTOM_PLAN_V2_STRUCTURE_TFS = {
    "FAST":{"5M"},
    "MEDIUM":{"5M","15M"},
    "SWING":{"15M","1H"},
}
CUSTOM_PLAN_V2_POST_TP_INACTIVITY = {"FAST":4.0,"MEDIUM":12.0,"SWING":48.0}
CUSTOM_PLAN_V2_STAGES = {
    "FRESH":"FIRST_IGNITION",
    "CONTINUATION":"SHALLOW_ACCEPTANCE",
    "SECOND_LEG":"REACCELERATION",
}


def _utc(value: datetime | None = None) -> datetime:
    return (value or datetime.now(UTC)).astimezone(UTC)


def _iso(value: datetime | None = None) -> str:
    return _utc(value).isoformat().replace("+00:00", "Z")


def _parse(value: Any) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(UTC)
    except ValueError:
        return None


def _json(path: Path, default: Any = None) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _macro_unavailable(now: datetime, reason: str, *, source_observed_at: Any = None) -> dict[str, Any]:
    return {
        "model": MACRO_ALERT_MODEL,
        "schema_version": MACRO_ALERT_SCHEMA_VERSION,
        "captured_at": _iso(now),
        "source_observed_at": source_observed_at,
        "source_macro_context_id": None,
        "macro_context_as_of": None,
        "macro_context_as_of_wib": None,
        "status": "UNAVAILABLE",
        "weekly_regime": None,
        "macro_alignment": "UNAVAILABLE",
        "event_risk": None,
        "next_event_name": None,
        "next_event_at_wib": None,
        "minutes_to_event": None,
        "pre_priced_state": "UNAVAILABLE",
        "reaction_timing": "UNAVAILABLE",
        "catalyst_state": "UNAVAILABLE",
        "btc_path_state": "UNAVAILABLE",
        "source_complete": False,
        "source_age_seconds": None,
        "degraded_sources": [reason],
        "decision_authority": "NONE",
        "ready_effect": "NONE",
        "execution_effect": "NONE",
        "trigger_authority": "NONE",
    }


def _macro_alert_context(
    *,
    now: datetime,
    source_path: Path = DEFAULT_UNIFIED_MARKET_CONTEXT,
) -> dict[str, Any]:
    """Capture M4 context for an already-triggered P7 event.

    This function never decides whether an alert triggers. It only binds the
    newest causal Current Macro Context to an alert after the existing tracker
    has incremented trigger_count.
    """
    value = _json(source_path, None)
    if not isinstance(value, Mapping):
        return _macro_unavailable(now, "UNIFIED_MARKET_CONTEXT_UNAVAILABLE")

    source_observed = _parse(value.get("observed_at"))
    if source_observed is None:
        return _macro_unavailable(
            now,
            "UNIFIED_MARKET_CONTEXT_OBSERVED_AT_INVALID",
            source_observed_at=value.get("observed_at"),
        )
    if source_observed > now:
        return _macro_unavailable(
            now,
            "UNIFIED_MARKET_CONTEXT_FROM_FUTURE",
            source_observed_at=value.get("observed_at"),
        )

    macro = value.get("current_macro_context")
    if not isinstance(macro, Mapping):
        return _macro_unavailable(
            now,
            "CURRENT_MACRO_CONTEXT_MISSING",
            source_observed_at=value.get("observed_at"),
        )

    if (
        macro.get("decision_authority") != "NONE"
        or macro.get("ready_effect") != "NONE"
        or macro.get("execution_effect") != "NONE"
    ):
        return _macro_unavailable(
            now,
            "CURRENT_MACRO_CONTEXT_AUTHORITY_INVALID",
            source_observed_at=value.get("observed_at"),
        )

    macro_as_of = _parse(macro.get("as_of_timestamp"))
    if macro_as_of is None:
        return _macro_unavailable(
            now,
            "CURRENT_MACRO_CONTEXT_AS_OF_INVALID",
            source_observed_at=value.get("observed_at"),
        )
    if macro_as_of > now or macro_as_of > source_observed:
        return _macro_unavailable(
            now,
            "CURRENT_MACRO_CONTEXT_FROM_FUTURE",
            source_observed_at=value.get("observed_at"),
        )

    status = str(macro.get("status") or "UNAVAILABLE").upper()
    if status not in {"AVAILABLE", "STALE", "UNAVAILABLE"}:
        status = "UNAVAILABLE"

    degraded = [
        str(item)
        for item in list(macro.get("degraded_sources") or [])[:8]
        if str(item).strip()
    ]
    if status == "UNAVAILABLE" and not degraded:
        degraded = ["CURRENT_MACRO_CONTEXT_UNAVAILABLE"]

    minutes = macro.get("minutes_to_event")
    if not isinstance(minutes, (int, float)) or isinstance(minutes, bool):
        minutes = None

    return {
        "model": MACRO_ALERT_MODEL,
        "schema_version": MACRO_ALERT_SCHEMA_VERSION,
        "captured_at": _iso(now),
        "source_observed_at": _iso(source_observed),
        "source_macro_context_id": macro.get("macro_context_id"),
        "macro_context_as_of": _iso(macro_as_of),
        "macro_context_as_of_wib": macro.get("as_of_wib"),
        "status": status,
        "weekly_regime": macro.get("weekly_regime"),
        "macro_alignment": macro.get("macro_alignment") or "UNAVAILABLE",
        "event_risk": macro.get("event_risk") or macro.get("macro_risk"),
        "next_event_name": macro.get("next_event_name"),
        "next_event_at_wib": macro.get("next_event_at_wib"),
        "minutes_to_event": minutes,
        "pre_priced_state": macro.get("pre_priced_state") or "UNAVAILABLE",
        "reaction_timing": macro.get("reaction_timing") or "UNAVAILABLE",
        "catalyst_state": macro.get("catalyst_state") or "UNAVAILABLE",
        "btc_path_state": macro.get("btc_path_state") or macro.get("path_status") or "UNAVAILABLE",
        "source_complete": bool(macro.get("source_complete")),
        "source_age_seconds": max(0.0, (now - source_observed).total_seconds()),
        "degraded_sources": degraded,
        "decision_authority": "NONE",
        "ready_effect": "NONE",
        "execution_effect": "NONE",
        "trigger_authority": "NONE",
    }


def _bind_macro_context_after_trigger(
    record: dict[str, Any],
    *,
    prior_trigger_count: int,
    now: datetime,
    source_path: Path = DEFAULT_UNIFIED_MARKET_CONTEXT,
) -> bool:
    current_count = int(record.get("trigger_count") or 0)
    if current_count <= int(prior_trigger_count):
        return False
    record["macro_context_at_trigger"] = _macro_alert_context(
        now=now,
        source_path=source_path,
    )
    return True


def _atomic(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as h:
        json.dump(payload, h, ensure_ascii=False, indent=2, sort_keys=True, default=str)
        h.write("\n")
        temp = Path(h.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as h:
        h.write(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, default=str) + "\n")


def _load_env(path: Path) -> None:
    try:
        rows = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in rows:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.environ.get(key, "").strip():
            os.environ[key] = value


def _token() -> str:
    for path in (
        Path("/home/coin_screener_v4_0_0_rc1_1/.env"),
        Path("/home/coin_screener_v4_0_0_rc1_1/app/.env"),
        Path("/etc/spot-v4-major-mover-telegram-v1.env"),
    ):
        _load_env(path)
    return (
        os.environ.get("FRESH_ROTATION_SIGNAL_DEV_BOT_TOKEN")
        or os.environ.get("SPOT_V4_MULTI_STRATEGY_TELEGRAM_BOT_TOKEN")
        or os.environ.get("SPOT_V4_REPORT_TELEGRAM_TOKEN")
        or os.environ.get("SPOT_V4_SHADOW_TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()


def _route(root: Path) -> dict[str, Any]:
    value = _json(root / "telegram" / "route.json", {})
    if not isinstance(value, Mapping):
        return {}
    if not value.get("chat_id") or value.get("message_thread_id") is None:
        return {}
    return dict(value)


def _signals(root: Path) -> list[dict[str, Any]]:
    rows = []
    directory = root / "signals"
    if not directory.is_dir():
        return rows
    for path in sorted(directory.glob("*.json")):
        value = _json(path, None)
        if isinstance(value, Mapping):
            rows.append(dict(value))
    return rows


def _signal_path(root: Path, alert_id: str) -> Path:
    return root / "signals" / f"{alert_id}.json"


def _immutable_identity(alert: Mapping[str, Any]) -> dict[str, Any]:
    identity = {
        "id": alert.get("id"),
        "symbol": alert.get("symbol"),
        "alert_type": alert.get("alert_type"),
        "condition": alert.get("condition"),
        "threshold": alert.get("threshold"),
        "custom_plan": alert.get("custom_plan"),
        "baseline_price": alert.get("baseline_price"),
    }
    if str(alert.get("alert_type") or "") == "BS_CONDITION":
        identity.update({
            "opportunity_id": alert.get("opportunity_id"),
            "expected_blocker_code": alert.get("expected_blocker_code"),
            "expected_next_condition": alert.get("expected_next_condition"),
            "preset": alert.get("preset"),
            "target_dispositions": deepcopy(alert.get("target_dispositions") or []),
        })
    else:
        identity["created_at"] = alert.get("created_at")
    return identity


def _public_id(root: Path, alert_id: str) -> str:
    path = root / "public_ids.json"
    state = _json(path, {})
    state = dict(state) if isinstance(state, Mapping) else {}
    assignments = dict(state.get("assignments") or {})
    if alert_id in assignments:
        return str(assignments[alert_id])
    seq = int(state.get("next_sequence") or 1)
    public_id = f"CS#{seq:06d}"
    assignments[alert_id] = public_id
    state.update({
        "model": "SPOT_V4_CUSTOM_SIGNAL_PUBLIC_ID_V1",
        "schema_version": "1.0.0",
        "next_sequence": seq + 1,
        "assignments": assignments,
        "updated_at": _iso(),
    })
    _atomic(path, state)
    return public_id


def _new_record(root: Path, alert: Mapping[str, Any], *, now: datetime) -> dict[str, Any]:
    plan = deepcopy(alert.get("custom_plan")) if isinstance(alert.get("custom_plan"), Mapping) else None
    targets = []
    first_hit: dict[str, Any] = {}
    if plan:
        for idx, price in enumerate(plan.get("targets") or [], start=1):
            targets.append({"level":idx, "label":f"TP{idx}", "price":float(price)})
            first_hit[f"TP{idx}"] = None
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "custom_signal_id": str(alert["id"]),
        "public_signal_id": _public_id(root, str(alert["id"])),
        "symbol": str(alert["symbol"]),
        "alert_type": str(alert["alert_type"]),
        "source": str(alert.get("source") or "CANDIDATE_WORKSPACE_MANUAL_ALERT"),
        "opportunity_id": alert.get("opportunity_id"),
        "expected_blocker_code": alert.get("expected_blocker_code"),
        "expected_next_condition": alert.get("expected_next_condition"),
        "preset": alert.get("preset"),
        "target_dispositions": deepcopy(alert.get("target_dispositions") or []),
        "decision_owner": "USER_MANUAL_ALERT",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "canonical_ready": False,
        "canonical_signal_dev": False,
        "signal_dev_mixed": False,
        "be_mutation": False,
        "live_order_change": False,
        "immutable_identity": _immutable_identity(alert),
        "condition": alert.get("condition"),
        "threshold": deepcopy(alert.get("threshold")),
        "repeat": bool(alert.get("repeat")),
        "baseline_price": alert.get("baseline_price"),
        "arm_price": alert.get("arm_price"),
        "created_at": alert.get("created_at"),
        "armed_at": alert.get("armed_at"),
        "expires_at": alert.get("expires_at"),
        "custom_plan": plan,
        "targets": targets,
        "first_hit_at": first_hit,
        "highest_tp_hit": 0,
        "trigger_count": 0,
        "latched": False,
        "triggered_at": None,
        "fill_price": None,
        "entry_filled_at": None,
        "invalid_at": None,
        "timeout_at": None,
        "timeout_reason": None,
        "post_tp_inactivity_hours": (
            CUSTOM_PLAN_V2_POST_TP_INACTIVITY.get(str(plan.get("trading_lane") or ""))
            if plan and plan.get("schema") == CUSTOM_PLAN_V2_SCHEMA
            else CUSTOM_POST_TP_INACTIVITY_HOURS
        ),
        "max_hold_hours": (
            CUSTOM_PLAN_V2_HOLD_HOURS.get(str(plan.get("trading_lane") or ""))
            if plan and plan.get("schema") == CUSTOM_PLAN_V2_SCHEMA
            else CUSTOM_MAX_HOLD_HOURS
        ),
        "state": "ARMED",
        "tracker_state": "WAIT_TRIGGER",
        "mfe_pct": 0.0,
        "mae_pct": 0.0,
        "current_price": None,
        "last_1m_open_time_ms": None,
        "last_condition_detail": [],
        "macro_context_at_trigger": None,
        "browser_trigger_observed_at": None,
        "cancelled_at": None,
        "expired_at": None,
        "superseded_at": None,
        "superseded_by_opportunity_id": None,
        "presentation_hidden": False,
        "deleted_from_workspace_at": None,
        "last_event_at": _iso(now),
        "updated_at": _iso(now),
    }


def _consume_intake(root: Path, *, now: datetime) -> list[dict[str, Any]]:
    intake = root / "intake"
    processed = root / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    events = []
    if not intake.is_dir():
        return events
    for path in sorted(intake.glob("*.json")):
        event = _json(path, None)
        if not isinstance(event, Mapping):
            path.replace(processed / path.name)
            continue
        action = str(event.get("action") or "")
        alert = event.get("alert") if isinstance(event.get("alert"), Mapping) else {}
        alert_id = str(alert.get("id") or "")
        if not alert_id:
            path.replace(processed / path.name)
            continue
        signal_path = _signal_path(root, alert_id)
        record = _json(signal_path, None)
        if action == "UPSERT":
            if isinstance(record, Mapping):
                if record.get("immutable_identity") != _immutable_identity(alert):
                    raise RuntimeError(f"CUSTOM_SIGNAL_IMMUTABLE_DRIFT:{alert_id}")
            else:
                record = _new_record(root, alert, now=now)
                _atomic(signal_path, record)
                events.append({"event":"CUSTOM_SIGNAL_ARMED","at":_iso(now),"id":alert_id,"symbol":alert.get("symbol")})
        elif action == "EDIT":
            if not isinstance(record, Mapping):
                events.append({"event":"CUSTOM_SIGNAL_EDIT_REJECTED","at":_iso(now),"id":alert_id,"symbol":alert.get("symbol"),"reason":"TARGET_NOT_FOUND"})
            elif (
                record.get("alert_type") != "CUSTOM_PLAN"
                or alert.get("alert_type") != "CUSTOM_PLAN"
                or str(record.get("state") or "") != "ARMED"
                or int(record.get("trigger_count") or 0) != 0
                or str(record.get("symbol") or "") != str(alert.get("symbol") or "")
            ):
                events.append({"event":"CUSTOM_SIGNAL_EDIT_REJECTED","at":_iso(now),"id":alert_id,"symbol":record.get("symbol"),"reason":"NOT_EDITABLE"})
            else:
                record = dict(record)
                plan = deepcopy(alert.get("custom_plan"))
                targets = []
                first_hit = {}
                for idx, price in enumerate((plan or {}).get("targets") or [], start=1):
                    targets.append({"level":idx,"label":f"TP{idx}","price":float(price)})
                    first_hit[f"TP{idx}"] = None
                record.update({
                    "immutable_identity": _immutable_identity(alert),
                    "custom_plan": plan,
                    "targets": targets,
                    "first_hit_at": first_hit,
                    "highest_tp_hit": 0,
                    "repeat": bool(alert.get("repeat")),
                    "baseline_price": alert.get("baseline_price"),
                    "arm_price": alert.get("arm_price"),
                    "armed_at": alert.get("armed_at"),
                    "expires_at": alert.get("expires_at"),
                    "trigger_count": 0,
                    "latched": False,
                    "triggered_at": None,
                    "fill_price": None,
                    "entry_filled_at": None,
                    "invalid_at": None,
                    "timeout_at": None,
                    "timeout_reason": None,
                    "mfe_pct": 0.0,
                    "mae_pct": 0.0,
                    "current_price": None,
                    "last_1m_open_time_ms": None,
                    "last_condition_detail": [],
                    "browser_trigger_observed_at": None,
                    "last_eval_result": "EDITED_WAITING",
                    "edit_revision": int(record.get("edit_revision") or 0) + 1,
                    "edited_at": _iso(now),
                    "last_event_at": _iso(now),
                    "updated_at": _iso(now),
                    "presentation_hidden": False,
                })
                _atomic(signal_path, record)
                events.append({"event":"CUSTOM_SIGNAL_EDITED","at":_iso(now),"id":alert_id,"symbol":record.get("symbol"),"edit_revision":record.get("edit_revision")})
        elif action == "BROWSER_TRIGGER" and isinstance(record, Mapping):
            record = dict(record)
            record["browser_trigger_observed_at"] = str(event.get("received_at") or _iso(now))
            record["updated_at"] = _iso(now)
            _atomic(signal_path, record)
        elif action == "CANCEL" and isinstance(record, Mapping):
            record = dict(record)
            if str(record.get("state") or "") == "ARMED":
                record["state"] = "CANCELLED"
                record["tracker_state"] = "CANCELLED"
                record["cancelled_at"] = _iso(now)
                record["last_event_at"] = _iso(now)
                record["updated_at"] = _iso(now)
                _atomic(signal_path, record)
                events.append({"event":"CUSTOM_SIGNAL_CANCELLED","at":_iso(now),"id":alert_id,"symbol":record.get("symbol")})
        elif action == "DELETE" and isinstance(record, Mapping):
            record = dict(record)
            record["presentation_hidden"] = True
            record["deleted_from_workspace_at"] = _iso(now)
            record["updated_at"] = _iso(now)
            _atomic(signal_path, record)
            events.append({"event":"CUSTOM_SIGNAL_WORKSPACE_DELETED","at":_iso(now),"id":alert_id,"symbol":record.get("symbol"),"state":record.get("state")})
        path.replace(processed / path.name)
    for event in events:
        _append(root / "events" / "intake.jsonl", event)
    return events


def _api_json(path: str, *, timeout: float = 15.0) -> dict[str, Any]:
    response = requests.get(LOCAL_API + path, timeout=timeout)
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, Mapping):
        raise RuntimeError("LOCAL_API_SCHEMA_INVALID")
    return dict(body)


def _reconciliation_snapshot(symbol: str, opportunity_id: str | None = None) -> dict[str, Any]:
    path = "/api/v2/candidate-alert-snapshot/" + quote(symbol, safe="")
    params = ["reconciliation_only=true"]
    if opportunity_id:
        params.insert(0, "opportunity_id=" + quote(str(opportunity_id), safe=""))
    return _api_json(path + "?" + "&".join(params), timeout=20)


def _snapshot(symbol: str, opportunity_id: str | None = None) -> dict[str, Any]:
    if opportunity_id:
        return _reconciliation_snapshot(symbol, opportunity_id)
    path = "/api/v2/candidate-alert-snapshot/" + quote(symbol, safe="")
    return _api_json(path, timeout=20)


def _chart(symbol: str, interval: str) -> dict[str, Any]:
    return _api_json(
        "/api/v2/candidate-chart/" + quote(symbol, safe="") + f"?interval={interval}&limit=180",
        timeout=20,
    )


def _latest_closed(chart: Mapping[str, Any], now_ms: int) -> Mapping[str, Any] | None:
    for candle in reversed(list(chart.get("candles") or [])):
        try:
            if int(candle.get("close_time_ms")) < now_ms:
                return candle
        except (TypeError, ValueError):
            continue
    return None


def _condition(
    condition: Mapping[str, Any],
    record: Mapping[str, Any],
    snapshot: Mapping[str, Any],
    chart_cache: dict[tuple[str,str], dict[str, Any]],
    *,
    now: datetime,
) -> tuple[bool, bool, str]:
    plan = record.get("custom_plan") if isinstance(record.get("custom_plan"), Mapping) else {}
    market = snapshot.get("market") if isinstance(snapshot.get("market"), Mapping) else {}
    bs = snapshot.get("bs") if isinstance(snapshot.get("bs"), Mapping) else {}
    ctype = str(condition.get("type") or "")
    price = float(market.get("price") or 0)
    if ctype != "BS_STATUS_IN" and (market.get("stale") is not False or price <= 0):
        return False, False, "STALE_OR_INVALID_MARKET"
    if ctype == "PRICE_IN_ZONE":
        entry = plan.get("entry") or {}
        return True, float(entry["low"]) <= price <= float(entry["high"]), "PRICE_IN_ZONE"
    if ctype == "PRICE_ABOVE":
        return True, price >= float(condition["price"]), "PRICE_ABOVE"
    if ctype == "PRICE_BELOW":
        return True, price <= float(condition["price"]), "PRICE_BELOW"
    if ctype in {"MOVE_UP_PCT","MOVE_DOWN_PCT"}:
        base = float(record.get("baseline_price") or 0)
        if base <= 0:
            return False, False, "BASELINE_UNAVAILABLE"
        move = 100.0 * (price / base - 1.0)
        value = move >= float(condition["pct"]) if ctype == "MOVE_UP_PCT" else move <= -float(condition["pct"])
        return True, value, f"MOVE={move:.4f}%"
    if ctype == "BS_STATUS_IN":
        if bs.get("stale") is not False:
            return False, False, "STALE_BS"
        state = str(bs.get("state") or "NONE")
        return True, state in list(condition.get("states") or []), f"BS={state}"

    tf = str(condition.get("timeframe") or plan.get("timeframe") or "").upper()
    interval = TF_MAP.get(tf)
    if not interval:
        return False, False, "TIMEFRAME_UNAVAILABLE"
    key = (str(record["symbol"]), interval)
    if key not in chart_cache:
        chart_cache[key] = _chart(key[0], interval)
    chart = chart_cache[key]
    if ctype in {"CANDLE_CLOSE_ABOVE","CANDLE_CLOSE_BELOW"}:
        candle = _latest_closed(chart, int(now.timestamp()*1000))
        close = float((candle or {}).get("close") or 0)
        if close <= 0:
            return False, False, "CLOSED_CANDLE_UNAVAILABLE"
        value = close >= float(condition["price"]) if ctype.endswith("ABOVE") else close <= float(condition["price"])
        return True, value, f"CLOSE={close}"
    if ctype.endswith("_CONFIRMED"):
        expected = ctype.replace("_CONFIRMED","")
        pivots = list((chart.get("presentation_overlays") or {}).get("pivots") or [])
        count = int(chart.get("candle_count") or 0)
        floor = max(0, count - int(condition.get("within_bars") or 6))
        value = any(
            str(p.get("label") or "") == expected
            and int(p.get("index") or -1) >= floor
            for p in pivots
            if isinstance(p, Mapping)
        )
        return True, value, expected
    return False, False, "UNSUPPORTED_CONDITION"


def _v2_plan_reject_reason(plan: Mapping[str, Any]) -> str | None:
    """Fail closed on V2 lane/stage mismatch, independent of UI validation.

    The underlying CUSTOM_PLAN V1 price/closed candle/pivot primitives remain
    unchanged. V2 is not a historical sequence detector or permission to BUY.
    """
    if str(plan.get("schema") or "") != CUSTOM_PLAN_V2_SCHEMA:
        return None
    lane = str(plan.get("trading_lane") or "").upper()
    stage = str(plan.get("movement_stage") or "").upper()
    mode = str(plan.get("entry_mode") or "").upper()
    timeframe = CUSTOM_PLAN_V2_LANES.get(lane)
    if timeframe is None:
        return "TRADING_LANE_INVALID"
    if stage == "CHASE":
        return "CHASE_IS_SKIP_NOT_ENTRY"
    if CUSTOM_PLAN_V2_STAGES.get(stage) != mode:
        return "ENTRY_MODE_STAGE_MISMATCH"
    if str(plan.get("timeframe") or "").upper() != timeframe:
        return "TRADING_LANE_TRIGGER_TIMEFRAME_MISMATCH"
    try:
        expires = float(plan["expires_in_hours"])
    except (KeyError, TypeError, ValueError):
        return "EXPIRES_IN_HOURS_OUT_OF_RANGE"
    if not (0.25 <= expires <= CUSTOM_PLAN_V2_EXPIRY_MAX[lane]):
        return "EXPIRES_IN_HOURS_OUT_OF_RANGE"
    side = str(plan.get("side") or "").upper()
    if side not in {"LONG","SHORT"}:
        return "SIDE_INVALID"
    entry = plan.get("entry") or {}
    if not isinstance(entry, Mapping):
        return "ENTRY_ZONE_INVALID"
    try:
        low, high = float(entry["low"]), float(entry["high"])
    except (KeyError, TypeError, ValueError):
        return "ENTRY_ZONE_INVALID"
    if not (0 < low < high):
        return "ENTRY_ZONE_INVALID"
    wrapper = plan.get("conditions") or {}
    conditions = wrapper.get("all") if isinstance(wrapper, Mapping) else None
    if not isinstance(conditions, list) or not all(isinstance(c, Mapping) for c in conditions):
        return "CONDITIONS_INVALID"
    if sum(str(c.get("type") or "") == "PRICE_IN_ZONE" for c in conditions) != 1:
        return "PRICE_IN_ZONE_REQUIRED_EXACTLY_ONCE"
    close_type = "CANDLE_CLOSE_ABOVE" if side == "LONG" else "CANDLE_CLOSE_BELOW"
    pivots = {"HL_CONFIRMED","HH_CONFIRMED"} if side == "LONG" else {"LH_CONFIRMED","LL_CONFIRMED"}
    close_conditions = [c for c in conditions if c.get("type") == close_type and str(c.get("timeframe") or "").upper() == timeframe]
    if not close_conditions:
        return "V2_LANE_CLOSE_TRIGGER_REQUIRED"
    refinement_tfs = CUSTOM_PLAN_V2_STRUCTURE_TFS[lane]
    if not any(c.get("type") in pivots and str(c.get("timeframe") or "").upper() in refinement_tfs for c in conditions):
        return "V2_LANE_STRUCTURE_REQUIRED"
    try:
        if any(float(c["price"]) > high if side == "LONG" else float(c["price"]) < low for c in close_conditions):
            return "V2_TRIGGER_OUTSIDE_ZONE"
    except (KeyError, TypeError, ValueError):
        return "V2_TRIGGER_PRICE_INVALID"
    return None


def _evaluate_pretrigger(
    record: dict[str, Any],
    snapshot: Mapping[str, Any],
    chart_cache: dict[tuple[str,str], dict[str, Any]],
    *,
    now: datetime,
) -> tuple[bool, list[dict[str, Any]], str]:
    if record["alert_type"] == "PRICE":
        market = snapshot.get("market") or {}
        if market.get("stale") is not False:
            return False, [], "STALE_MARKET"
        price = float(market.get("price") or 0)
        t = record.get("threshold") or {}
        c = record.get("condition")
        if c == "ABOVE":
            return price >= float(t["price"]), [], "PRICE_ABOVE"
        if c == "BELOW":
            return price <= float(t["price"]), [], "PRICE_BELOW"
        return float(t["zone_low"]) <= price <= float(t["zone_high"]), [], "PRICE_IN_ZONE"
    if record["alert_type"] == "MOVE":
        market = snapshot.get("market") or {}
        if market.get("stale") is not False:
            return False, [], "STALE_MARKET"
        price = float(market.get("price") or 0)
        base = float(record.get("baseline_price") or 0)
        if price <= 0 or base <= 0:
            return False, [], "INVALID_MOVE_SOURCE"
        move = 100.0*(price/base-1.0)
        pct = float((record.get("threshold") or {})["pct"])
        value = move >= pct if record.get("condition") == "UP_PCT" else move <= -pct
        return value, [{"move_pct":round(move,6)}], "MOVE"
    if record["alert_type"] == "BS_ENTRY":
        bs = snapshot.get("bs") or {}
        if bs.get("stale") is not False:
            return False, [], "STALE_BS"
        return str(bs.get("state") or "") == "READY", [{"bs_state":bs.get("state")}], "BS_READY"
    if record["alert_type"] == "BS_CONDITION":
        reconciliation = snapshot.get("reconciliation") if isinstance(snapshot.get("reconciliation"), Mapping) else {}
        if reconciliation.get("stale") is not False:
            return False, [], "STALE_RECONCILIATION"
        if reconciliation.get("exact_identity") is not True:
            return False, [], "OPPORTUNITY_IDENTITY_MISMATCH"
        expected_opportunity = str(record.get("opportunity_id") or "")
        current_opportunity = str(reconciliation.get("opportunity_id") or "")
        if not expected_opportunity or current_opportunity != expected_opportunity:
            return False, [], "OPPORTUNITY_IDENTITY_MISMATCH"
        explanation = reconciliation.get("operational_explanation") if isinstance(reconciliation.get("operational_explanation"), Mapping) else {}
        blocker = explanation.get("blocker") if isinstance(explanation.get("blocker"), Mapping) else {}
        nxt = explanation.get("next") if isinstance(explanation.get("next"), Mapping) else {}
        current_blocker = str(blocker.get("normalized_code") or "")
        current_next = str(nxt.get("condition") or "")
        disposition = str(reconciliation.get("current_disposition") or "")
        expected_blocker = str(record.get("expected_blocker_code") or "")
        target_dispositions = [str(value) for value in record.get("target_dispositions") or []]
        details = [{
            "opportunity_id": current_opportunity,
            "expected_blocker_code": expected_blocker,
            "current_blocker_code": current_blocker,
            "expected_next_condition": str(record.get("expected_next_condition") or ""),
            "current_next_condition": current_next,
            "current_disposition": disposition,
        }]
        if current_blocker == expected_blocker:
            return False, details, "WAIT_BLOCKER_CLEAR"
        if disposition not in target_dispositions:
            return False, details, "BLOCKER_CHANGED_NOT_REQUALIFIED"
        return True, details, "BLOCKER_CLEARED"
    plan = record.get("custom_plan") or {}
    if not isinstance(plan, Mapping):
        return False, [], "CUSTOM_PLAN_INVALID"
    rejection = _v2_plan_reject_reason(plan)
    if rejection:
        return False, [], rejection
    details = []
    for condition in (plan.get("conditions") or {}).get("all") or []:
        ok, value, note = _condition(condition, record, snapshot, chart_cache, now=now)
        if not ok:
            return False, details, note
        details.append({"type":condition.get("type"),"value":bool(value),"note":note})
        if not value:
            return False, details, "WAIT_CONDITIONS"
    return True, details, "CUSTOM_PLAN_TRIGGER"


def _fetch_1m(symbol: str, *, start_ms: int, end_ms: int, max_pages: int = 6) -> list[dict[str, Any]]:
    from scripts.spot_v4_g1b_custom_signal_sender_receipt_v1 import observed_klines_get

    rows: list[dict[str, Any]] = []
    cursor = int(start_ms)
    for _ in range(max_pages):
        response = observed_klines_get(
            BINANCE_KLINES,
            params={"symbol":symbol,"interval":"1m","startTime":cursor,"endTime":end_ms,"limit":1000},
            timeout=15,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list) or not payload:
            break
        for row in payload:
            if not isinstance(row, list) or len(row) < 7:
                continue
            rows.append({
                "open_time_ms":int(row[0]),
                "open":float(row[1]),
                "high":float(row[2]),
                "low":float(row[3]),
                "close":float(row[4]),
                "close_time_ms":int(row[6]),
            })
        last_open = int(payload[-1][0])
        next_cursor = last_open + 60_000
        if next_cursor <= cursor or next_cursor > end_ms or len(payload) < 1000:
            break
        cursor = next_cursor
    return rows


def _latest_tp_progress_at(record: Mapping[str, Any]) -> datetime | None:
    stamps = []
    for value in (record.get("first_hit_at") or {}).values():
        parsed = _parse(value)
        if parsed is not None:
            stamps.append(parsed)
    return max(stamps) if stamps else None


def _custom_timeout_deadline(record: Mapping[str, Any]) -> tuple[datetime, str, str] | None:
    if record.get("alert_type") != "CUSTOM_PLAN" or str(record.get("state") or "") not in CUSTOM_ACTIVE:
        return None
    triggered = _parse(record.get("triggered_at"))
    if triggered is None:
        return None

    try:
        max_hold_hours = float(record.get("max_hold_hours") or CUSTOM_MAX_HOLD_HOURS)
    except (TypeError, ValueError):
        max_hold_hours = CUSTOM_MAX_HOLD_HOURS
    candidates = [(
        triggered + timedelta(hours=max_hold_hours),
        "MAX_HOLD_REACHED",
        "CLOSED_MAX_HOLD_REACHED",
    )]

    latest_tp = _latest_tp_progress_at(record)
    if latest_tp is not None:
        try:
            inactivity_hours = float(record.get("post_tp_inactivity_hours") or CUSTOM_POST_TP_INACTIVITY_HOURS)
        except (TypeError, ValueError):
            inactivity_hours = CUSTOM_POST_TP_INACTIVITY_HOURS
        candidates.append((
            latest_tp + timedelta(hours=inactivity_hours),
            "TIMEOUT_AFTER_TP",
            "CLOSED_TIMEOUT_AFTER_TP",
        ))

    # Hard max-hold wins only when deadlines are exactly equal.
    return min(candidates, key=lambda item: (item[0], 0 if item[1] == "MAX_HOLD_REACHED" else 1))


def _close_custom_timeout(
    record: dict[str, Any],
    *,
    deadline: datetime,
    state: str,
    tracker_state: str,
    now: datetime,
) -> tuple[dict[str, Any], bool]:
    record["state"] = state
    record["tracker_state"] = tracker_state
    record["timeout_at"] = _iso(deadline)
    record["timeout_reason"] = state
    record["last_event_at"] = _iso(deadline)
    record["updated_at"] = _iso(now)
    return record, True


def _apply_custom_lifecycle(record: dict[str, Any], *, now: datetime) -> tuple[dict[str, Any], bool]:
    if record.get("alert_type") != "CUSTOM_PLAN" or str(record.get("state") or "") not in CUSTOM_ACTIVE:
        return record, False
    triggered = _parse(record.get("triggered_at"))
    fill = float(record.get("fill_price") or 0)
    if triggered is None or fill <= 0:
        return record, False

    last_open = record.get("last_1m_open_time_ms")
    start_ms = int(math.ceil(triggered.timestamp()/60.0)*60_000) if last_open is None else int(last_open)+60_000
    now_ms = int(now.timestamp()*1000)

    # Existing records may already have been tracked beyond a newly introduced
    # lifecycle deadline. When there is no unprocessed closed candle, close
    # directly at the causal policy deadline.
    if start_ms >= now_ms:
        timeout = _custom_timeout_deadline(record)
        if timeout is not None and now >= timeout[0]:
            return _close_custom_timeout(
                record,
                deadline=timeout[0],
                state=timeout[1],
                tracker_state=timeout[2],
                now=now,
            )
        return record, False

    rows = _fetch_1m(str(record["symbol"]), start_ms=start_ms, end_ms=now_ms)
    plan = record.get("custom_plan") or {}
    side = str(plan.get("side") or "LONG")
    invalid = float(plan["invalidation"])
    targets = list(record.get("targets") or [])
    first_hit = dict(record.get("first_hit_at") or {})
    changed = False

    for bar in rows:
        if int(bar["close_time_ms"]) > now_ms:
            continue
        stamp = datetime.fromtimestamp(bar["close_time_ms"]/1000, UTC)

        # Do not let a candle strictly after the lifecycle deadline create a
        # later TP/SL event. The signal was already terminal at the deadline.
        timeout_before = _custom_timeout_deadline(record)
        if timeout_before is not None and stamp > timeout_before[0]:
            record, _ = _close_custom_timeout(
                record,
                deadline=timeout_before[0],
                state=timeout_before[1],
                tracker_state=timeout_before[2],
                now=now,
            )
            changed = True
            break

        record["last_1m_open_time_ms"] = int(bar["open_time_ms"])
        high, low, close = float(bar["high"]), float(bar["low"]), float(bar["close"])
        record["current_price"] = close
        if side == "LONG":
            record["mfe_pct"] = max(float(record.get("mfe_pct") or 0), (high/fill-1)*100)
            record["mae_pct"] = min(float(record.get("mae_pct") or 0), (low/fill-1)*100)
            invalid_touched = low <= invalid
            hit = [t for t in targets if first_hit.get(t["label"]) is None and high >= float(t["price"])]
        else:
            record["mfe_pct"] = max(float(record.get("mfe_pct") or 0), (fill/low-1)*100)
            record["mae_pct"] = min(float(record.get("mae_pct") or 0), (fill/high-1)*100)
            invalid_touched = high >= invalid
            hit = [t for t in targets if first_hit.get(t["label"]) is None and low <= float(t["price"])]

        if invalid_touched:
            record["invalid_at"] = _iso(stamp)
            record["state"] = "INVALID"
            record["tracker_state"] = "CLOSED_SL"
            record["last_event_at"] = _iso(stamp)
            changed = True
            break

        for target in hit:
            first_hit[target["label"]] = _iso(stamp)
            record["highest_tp_hit"] = max(int(record.get("highest_tp_hit") or 0), int(target["level"]))
            changed = True
        record["first_hit_at"] = first_hit

        if int(record.get("highest_tp_hit") or 0) >= len(targets) and targets:
            record["state"] = "TARGETS_REACHED"
            record["tracker_state"] = "CLOSED_TARGETS_REACHED"
            record["last_event_at"] = _iso(stamp)
            changed = True
            break

        if hit:
            record["state"] = f"TP{int(record['highest_tp_hit'])}_HIT"
            record["tracker_state"] = "OPEN_AFTER_TP"
            record["last_event_at"] = _iso(stamp)

        # A TP on this exact candle resets the 24h inactivity clock. If no TP
        # occurred, timeout at the exact policy deadline once the candle closes.
        timeout_after = _custom_timeout_deadline(record)
        if timeout_after is not None and stamp >= timeout_after[0]:
            record, _ = _close_custom_timeout(
                record,
                deadline=timeout_after[0],
                state=timeout_after[1],
                tracker_state=timeout_after[2],
                now=now,
            )
            changed = True
            break

    if str(record.get("state") or "") in CUSTOM_ACTIVE:
        timeout = _custom_timeout_deadline(record)
        if timeout is not None and now >= timeout[0]:
            record, _ = _close_custom_timeout(
                record,
                deadline=timeout[0],
                state=timeout[1],
                tracker_state=timeout[2],
                now=now,
            )
            changed = True

    record["updated_at"] = _iso(now)
    return record, changed


def _rule(record: Mapping[str, Any]) -> str:
    if record["alert_type"] == "CUSTOM_PLAN":
        p = record.get("custom_plan") or {}
        e = p.get("entry") or {}
        return f"{p.get('side')} {p.get('timeframe')} · Entry {e.get('low')}–{e.get('high')}"
    if record["alert_type"] == "PRICE":
        t = record.get("threshold") or {}
        if record.get("condition") == "ENTER_ZONE":
            return f"PRICE ZONE {t.get('zone_low')}–{t.get('zone_high')}"
        return f"PRICE {record.get('condition')} {t.get('price')}"
    if record["alert_type"] == "MOVE":
        return f"MOVE {record.get('condition')} {(record.get('threshold') or {}).get('pct')}%"
    if record["alert_type"] == "BS_CONDITION":
        return (
            f"{record.get('preset') or 'BLOCKER CLEARED'} · "
            f"{record.get('expected_blocker_code')} -> re-evaluate"
        )
    return "Canonical BS state = READY"


def _telegram_event_started(record: Mapping[str, Any]) -> bool:
    return int(record.get("trigger_count") or 0) > 0 and bool(record.get("triggered_at"))


def _telegram_text(record: Mapping[str, Any]) -> str:
    esc = lambda x: html.escape(str(x if x is not None else "—"))
    state = str(record.get("state") or "ARMED")
    alert_type = str(record.get("alert_type") or "")
    display_state = state
    if alert_type != "CUSTOM_PLAN" and _telegram_event_started(record) and state == "ARMED":
        display_state = "TRIGGERED · REPEAT ARMED"
    public_id = esc(record.get("public_signal_id"))
    if alert_type == "CUSTOM_PLAN":
        highest = int(record.get("highest_tp_hit") or 0)
        if state == "INVALID":
            header = f"🛑 <b>CUSTOM PLAN INVALID · NON-CANONICAL {public_id}</b>"
        elif state in CUSTOM_TIMEOUT_TERMINALS:
            header = f"⏱️ <b>CUSTOM PLAN TIMEOUT · NON-CANONICAL {public_id}</b>"
        elif state == "TARGETS_REACHED":
            header = f"🏁 <b>CUSTOM PLAN SELESAI · NON-CANONICAL {public_id}</b>"
        elif highest > 0 or state.startswith("TP"):
            label = highest or str(state).replace("TP", "").replace("_HIT", "")
            header = f"✅ <b>CUSTOM PLAN UPDATE TP{label} · NON-CANONICAL {public_id}</b>"
        else:
            header = f"🧪 <b>CUSTOM PLAN · NON-CANONICAL {public_id}</b>"
    elif alert_type == "BS_ENTRY":
        header = f"🔔 <b>CUSTOM ALERT · BS READY · NON-CANONICAL {public_id}</b>"
    elif alert_type == "BS_CONDITION":
        header = f"🔔 <b>CUSTOM ALERT · REQUALIFICATION · NON-CANONICAL {public_id}</b>"
    else:
        header = f"🔔 <b>CUSTOM ALERT · NON-CANONICAL {public_id}</b>"
    lines = [
        header,
        "⚠️ <b>BUKAN CANONICAL SIGNAL · NO EXECUTION AUTHORITY</b>",
        f"<b>${esc(record.get('symbol'))}</b>",
        "",
        f"Type: <b>{esc(alert_type)}</b>",
        f"Status: <b>{esc(display_state)}</b>",
        f"Rule: <code>{esc(_rule(record))}</code>",
    ]
    if record.get("alert_type") == "BS_CONDITION":
        detail_rows = list(record.get("last_condition_detail") or [])
        detail = detail_rows[-1] if detail_rows and isinstance(detail_rows[-1], Mapping) else {}
        lines += [
            f"Previous Blocker: <code>{esc(record.get('expected_blocker_code'))}</code>",
            f"Trigger: <b>{esc(str(record.get('preset') or 'BLOCKER_CLEARED').replace('_', ' '))}</b>",
            f"Opportunity: <code>{esc(record.get('opportunity_id'))}</code>",
            f"Current Disposition: <b>{esc(detail.get('current_disposition'))}</b>",
            f"Current Blocker: <code>{esc(detail.get('current_blocker_code'))}</code>",
            f"Next: <code>{esc(detail.get('current_next_condition'))}</code>",
            f"Canonical READY: <b>{'YES' if str(detail.get('current_disposition') or '') == 'PRIORITY_NOW' else 'NO'}</b>",
        ]
        if record.get("state") == "SUPERSEDED":
            lines.append(f"Superseded By: <code>{esc(record.get('superseded_by_opportunity_id'))}</code>")
    if record.get("alert_type") == "CUSTOM_PLAN":
        plan = record.get("custom_plan") or {}
        entry = plan.get("entry") or {}
        lines += [
            f"Side: <b>{esc(plan.get('side'))}</b> · TF: <b>{esc(plan.get('timeframe'))}</b>",
            f"Entry Zone: <code>{esc(entry.get('low'))} – {esc(entry.get('high'))}</code>",
            f"Trigger/Fill: <code>{esc(record.get('fill_price'))}</code>",
            f"Invalid / SL: <code>{esc(plan.get('invalidation'))}</code>",
        ]
        for target in record.get("targets") or []:
            label = str(target.get("label"))
            hit_at = (record.get("first_hit_at") or {}).get(label)
            mark = "✅" if hit_at else "▫️"
            lines.append(f"{mark} {esc(label)}: <code>{esc(target.get('price'))}</code>")
        if record.get("invalid_at"):
            lines.append(f"SL Hit: <b>{esc(record.get('invalid_at'))}</b>")
        if state in CUSTOM_TIMEOUT_TERMINALS:
            lines.append(f"Lifecycle Close: <b>{esc(state.replace('_', ' '))}</b>")
            lines.append(f"Timeout At: <code>{esc(record.get('timeout_at'))}</code>")
        lines.append(f"MFE: <b>{float(record.get('mfe_pct') or 0):.2f}%</b> · MAE: <b>{float(record.get('mae_pct') or 0):.2f}%</b>")
    else:
        if record.get("trigger_count"):
            lines.append(f"Trigger count: <b>{int(record.get('trigger_count') or 0)}</b>")
        if record.get("current_price"):
            lines.append(f"Last price: <code>{esc(record.get('current_price'))}</code>")
    macro = record.get("macro_context_at_trigger")
    if _telegram_event_started(record) and isinstance(macro, Mapping):
        macro_status = str(macro.get("status") or "UNAVAILABLE")
        macro_regime = macro.get("weekly_regime")
        macro_label = macro_status if not macro_regime else f"{macro_status} · {macro_regime}"
        next_event = macro.get("next_event_name")
        minutes = macro.get("minutes_to_event")
        next_label = esc(next_event)
        if next_event and isinstance(minutes, (int, float)) and not isinstance(minutes, bool):
            next_label = f"{esc(next_event)} · {int(round(float(minutes)))}m"
        degraded = list(macro.get("degraded_sources") or [])
        lines += [
            "",
            f"Macro @ Trigger: <b>{esc(macro_label)}</b>",
            f"Event Risk: <b>{esc(macro.get('event_risk'))}</b>",
            f"Next Event: <b>{next_label}</b>",
            f"Macro As-Of WIB: <code>{esc(macro.get('macro_context_as_of_wib'))}</code>",
        ]
        if degraded:
            lines.append(f"Macro Source: <code>{esc(degraded[0])}</code>")

    source_label = (
        "Live Funnel · One-Click Blocker Alert"
        if alert_type == "BS_CONDITION"
        else "Candidate Workspace · Manual Alert"
    )
    lines += [
        "",
        f"Sumber: <b>{source_label}</b>",
        "Topic: <b>Custom Signal</b>",
        "Evaluasi: <b>TERPISAH dari Signal Dev</b>",
        "Decision Authority: <b>NONE</b>",
        "Execution Effect: <b>NONE</b>",
    ]
    return "\n".join(lines)[:4096]


def _telegram_signature(record: Mapping[str, Any]) -> list[Any]:
    return [
        record.get("state"),
        int(record.get("trigger_count") or 0),
        int(record.get("highest_tp_hit") or 0),
        record.get("invalid_at"),
        record.get("cancelled_at"),
        record.get("expired_at"),
        record.get("timeout_at"),
        record.get("fill_price"),
    ]


def _telegram_delivery(root: Path, record: Mapping[str, Any], *, enabled: bool) -> dict[str, Any]:
    if not enabled:
        return {"action":"TELEGRAM_DISABLED"}

    path = root / "telegram" / "messages.json"
    state = _json(path, {})
    state = dict(state) if isinstance(state, Mapping) else {}
    messages = dict(state.get("messages") or {})
    sid = str(record["custom_signal_id"])
    prior = dict(messages[sid]) if isinstance(messages.get(sid), Mapping) else None
    event_started = _telegram_event_started(record)

    # Telegram is an EVENT delivery channel. Merely creating/arming an alert
    # must never emit a message.
    if not event_started and prior is None:
        return {"action":"NOOP_WAIT_EVENT"}
    if str(record.get("state") or "").upper() == "SUPERSEDED" and prior is None:
        return {"action":"NOOP_SUPERSEDED_NO_PRIOR"}
    if str(record.get("state") or "").upper() in CUSTOM_TIMEOUT_TERMINALS and prior is None:
        return {"action":"NOOP_TIMEOUT_NO_PRIOR"}

    token = _token()
    if not token:
        return {"action":"TELEGRAM_BLOCKED","reason":"TOKEN_MISSING"}

    route = _route(root)
    if not route and prior is None:
        return {"action":"TELEGRAM_BLOCKED","reason":"CUSTOM_SIGNAL_ROUTE_MISSING"}

    # Repair legacy pre-trigger messages produced by the old ARMED-on-create
    # behavior. Audit/lifecycle state remains intact; only the wrong Telegram
    # presentation is removed.
    if not event_started and prior is not None:
        chat = str(prior.get("chat_id") or (route or {}).get("chat_id") or "")
        if not chat or prior.get("message_id") is None:
            return {"action":"LEGACY_PRETRIGGER_CLEANUP_BLOCKED","reason":"MESSAGE_ROUTE_MISSING"}
        response = requests.post(
            f"https://api.telegram.org/bot{token}/deleteMessage",
            json={"chat_id":chat,"message_id":int(prior["message_id"])},
            timeout=12,
        )
        body = response.json()
        if not response.ok or not body.get("ok"):
            return {
                "action":"LEGACY_PRETRIGGER_CLEANUP_BLOCKED",
                "reason":str(body.get("description") or response.status_code),
                "message_id":prior.get("message_id"),
            }
        messages.pop(sid, None)
        state.update({"model":"SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_MESSAGES_V1","schema_version":"1.1.0","messages":messages})
        _atomic(path, state)
        return {"action":"DELETE_LEGACY_PRETRIGGER_MESSAGE","message_id":prior["message_id"]}

    chat = str(route["chat_id"])
    thread = int(route["message_thread_id"])
    text = _telegram_text(record)
    signature = _telegram_signature(record)

    if prior is None:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id":chat,"message_thread_id":thread,"text":text,"parse_mode":"HTML","disable_web_page_preview":True},
            timeout=12,
        )
        body = response.json()
        if not response.ok or not body.get("ok"):
            raise RuntimeError("CUSTOM_SIGNAL_TELEGRAM_SEND_FAILED:" + str(body.get("description") or response.status_code))
        prior = {
            "message_id":int(body["result"]["message_id"]),
            "chat_id":chat,
            "message_thread_id":thread,
            "signature":signature,
            "presentation_model":TELEGRAM_PRESENTATION_MODEL,
            "event_started_at":record.get("triggered_at"),
            "created_at":_iso(),
        }
        messages[sid] = prior
        state.update({"model":"SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_MESSAGES_V1","schema_version":"1.1.0","messages":messages})
        _atomic(path, state)
        return {"action":"SEND_EVENT_NOTIFICATION","message_id":prior["message_id"]}

    presentation_refresh = bool(
        _live_feed_active(record)
        and prior.get("presentation_model") != TELEGRAM_PRESENTATION_MODEL
    )
    if prior.get("signature") == signature and not presentation_refresh:
        return {"action":"NOOP_NON_MATERIAL","message_id":prior.get("message_id")}

    response = requests.post(
        f"https://api.telegram.org/bot{token}/editMessageText",
        json={"chat_id":str(prior.get("chat_id") or chat),"message_id":int(prior["message_id"]),"text":text,"parse_mode":"HTML","disable_web_page_preview":True,"reply_markup":{"inline_keyboard":[]}},
        timeout=12,
    )
    body = response.json()
    desc = str(body.get("description") or "")
    if (not response.ok or not body.get("ok")) and "message is not modified" not in desc.lower():
        raise RuntimeError("CUSTOM_SIGNAL_TELEGRAM_EDIT_FAILED:" + (desc or str(response.status_code)))
    prior["signature"] = signature
    prior["presentation_model"] = TELEGRAM_PRESENTATION_MODEL
    prior["updated_at"] = _iso()
    messages[sid] = prior
    state.update({"model":"SPOT_V4_CUSTOM_SIGNAL_TELEGRAM_MESSAGES_V1","schema_version":"1.1.0","messages":messages})
    _atomic(path, state)
    return {"action":"EDIT_EVENT_NOTIFICATION","message_id":prior["message_id"]}


def _evaluate_record(
    record: dict[str, Any],
    *,
    now: datetime,
    snapshots: dict[str, dict[str, Any]],
    chart_cache: dict[tuple[str,str], dict[str, Any]],
) -> tuple[dict[str, Any], bool]:
    before = _telegram_signature(record)
    if str(record.get("state") or "") == "ARMED":
        expires = _parse(record.get("expires_at"))
        if expires and now >= expires:
            record["state"] = "EXPIRED"
            record["tracker_state"] = "EXPIRED_BEFORE_TRIGGER"
            record["expired_at"] = _iso(now)
            record["last_event_at"] = _iso(now)
        else:
            symbol = str(record["symbol"])
            opportunity_id = (
                str(record.get("opportunity_id") or "")
                if record.get("alert_type") == "BS_CONDITION"
                else ""
            )
            snapshot_key = symbol + "|" + opportunity_id
            if snapshot_key not in snapshots:
                snapshots[snapshot_key] = _snapshot(symbol, opportunity_id or None)
            snap = snapshots[snapshot_key]
            market = snap.get("market") or {}
            if market.get("price") is not None:
                record["current_price"] = market.get("price")
            condition, details, reason = _evaluate_pretrigger(record, snap, chart_cache, now=now)
            record["last_condition_detail"] = details
            record["last_eval_result"] = reason
            record["last_eval_at"] = _iso(now)

            if (
                record.get("alert_type") == "BS_CONDITION"
                and reason in {"STALE_RECONCILIATION", "OPPORTUNITY_IDENTITY_MISMATCH"}
            ):
                current_key = symbol + "|CURRENT_RECONCILIATION"
                if current_key not in snapshots:
                    snapshots[current_key] = _reconciliation_snapshot(symbol)
                current_snapshot = snapshots[current_key]
                current_reconciliation = (
                    current_snapshot.get("reconciliation")
                    if isinstance(current_snapshot.get("reconciliation"), Mapping)
                    else {}
                )
                expected_opportunity = str(record.get("opportunity_id") or "")
                current_opportunity = str(current_reconciliation.get("opportunity_id") or "")
                if (
                    current_reconciliation.get("available") is True
                    and current_reconciliation.get("stale") is False
                    and expected_opportunity
                    and current_opportunity
                    and current_opportunity != expected_opportunity
                ):
                    record["state"] = "SUPERSEDED"
                    record["tracker_state"] = "OPPORTUNITY_IDENTITY_SUPERSEDED"
                    record["last_eval_result"] = "OPPORTUNITY_IDENTITY_SUPERSEDED"
                    record["superseded_at"] = _iso(now)
                    record["superseded_by_opportunity_id"] = current_opportunity
                    record["last_event_at"] = _iso(now)
                    record["latched"] = False
                    record["last_condition_detail"] = [{
                        "expected_opportunity_id": expected_opportunity,
                        "current_opportunity_id": current_opportunity,
                        "current_disposition": current_reconciliation.get("current_disposition"),
                    }]
                    condition = False

            if record.get("state") == "SUPERSEDED":
                pass
            elif condition and not record.get("latched"):
                record["trigger_count"] = int(record.get("trigger_count") or 0) + 1
                record["triggered_at"] = _iso(now)
                record["last_event_at"] = _iso(now)
                record["latched"] = True
                if record["alert_type"] == "CUSTOM_PLAN":
                    price = float((snap.get("market") or {}).get("price") or 0)
                    if price <= 0:
                        raise RuntimeError("CUSTOM_TRIGGER_PRICE_INVALID")
                    record["fill_price"] = price
                    record["entry_filled_at"] = _iso(now)
                    record["state"] = "OPEN"
                    record["tracker_state"] = "OPEN_TRACKING_TP_SL"
                elif record.get("repeat"):
                    record["tracker_state"] = "REPEAT_TRIGGERED_WAIT_RECROSS"
                else:
                    record["state"] = "TRIGGERED"
                    record["tracker_state"] = "NOTIFICATION_ONLY_TERMINAL"
            elif not condition and record.get("latched") and record.get("repeat"):
                record["latched"] = False
                record["tracker_state"] = "WAIT_TRIGGER"
                record["last_eval_result"] = "REARMED_AFTER_RECROSS"
    if str(record.get("state") or "") in CUSTOM_ACTIVE:
        record, _ = _apply_custom_lifecycle(record, now=now)
    record["updated_at"] = _iso(now)
    return record, before != _telegram_signature(record)


def _live_feed_active(row: Mapping[str, Any]) -> bool:
    if bool(row.get("presentation_hidden")):
        return False
    state = str(row.get("state") or "").upper()
    alert_type = str(row.get("alert_type") or "").upper()
    if alert_type == "CUSTOM_PLAN":
        return state in CUSTOM_ACTIVE
    # K6 truthfulness: server-armed notification alerts remain visible before
    # their first trigger so the UI can show evaluator and delivery state.
    return state == "ARMED" or (
        int(row.get("trigger_count") or 0) > 0 and state == "TRIGGERED"
    )


def _feed(root: Path, rows: list[dict[str, Any]], *, now: datetime) -> dict[str, Any]:
    ordered = sorted(rows,key=lambda x:str(x.get("last_event_at") or x.get("updated_at") or ""),reverse=True)
    active_rows = [row for row in ordered if _live_feed_active(row)]
    counts: dict[str,int] = {}
    for row in rows:
        counts[str(row.get("state") or "UNKNOWN")] = counts.get(str(row.get("state") or "UNKNOWN"),0)+1
    evaluation = {
        "model":"SPOT_V4_CUSTOM_SIGNAL_EVALUATION_V1",
        "schema_version":"1.0.0",
        "evaluated_at":_iso(now),
        "sample_count":len(rows),
        "active_notification_count":len(active_rows),
        "custom_plan_count":sum(1 for x in rows if x.get("alert_type")=="CUSTOM_PLAN"),
        "notification_alert_count":sum(1 for x in rows if x.get("alert_type")!="CUSTOM_PLAN"),
        "tp_progress_count":sum(1 for x in rows if int(x.get("highest_tp_hit") or 0)>0),
        "sl_invalid_count":sum(1 for x in rows if x.get("state")=="INVALID"),
        "targets_reached_count":sum(1 for x in rows if x.get("state")=="TARGETS_REACHED"),
        "timeout_after_tp_count":sum(1 for x in rows if x.get("state")=="TIMEOUT_AFTER_TP"),
        "max_hold_reached_count":sum(1 for x in rows if x.get("state")=="MAX_HOLD_REACHED"),
        "by_state":dict(sorted(counts.items())),
        "signal_dev_mixed":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }
    _atomic(root / "evaluation" / "latest.json", evaluation)
    feed_rows = [{
        "public_signal_id":x.get("public_signal_id"),
        "custom_signal_id":x.get("custom_signal_id"),
        "symbol":x.get("symbol"),
        "alert_type":x.get("alert_type"),
        "state":x.get("state"),
        "tracker_state":x.get("tracker_state"),
        "last_eval_result":x.get("last_eval_result"),
        "last_eval_at":x.get("last_eval_at"),
        "telegram":deepcopy(x.get("telegram") or {}),
        "source":x.get("source"),
        "rule":_rule(x),
        "condition":x.get("condition"),
        "threshold":deepcopy(x.get("threshold")),
        "opportunity_id":x.get("opportunity_id"),
        "expected_blocker_code":x.get("expected_blocker_code"),
        "expected_next_condition":x.get("expected_next_condition"),
        "preset":x.get("preset"),
        "target_dispositions":deepcopy(x.get("target_dispositions") or []),
        "repeat":bool(x.get("repeat")),
        "baseline_price":x.get("baseline_price"),
        "arm_price":x.get("arm_price"),
        "fill_price":x.get("fill_price"),
        "current_price":x.get("current_price"),
        "trigger_count":int(x.get("trigger_count") or 0),
        "highest_tp_hit":int(x.get("highest_tp_hit") or 0),
        "triggered_at":x.get("triggered_at"),
        "entry_filled_at":x.get("entry_filled_at"),
        "expires_at":x.get("expires_at"),
        "last_event_at":x.get("last_event_at"),
        "updated_at":x.get("updated_at"),
        "mfe_pct":x.get("mfe_pct"),
        "mae_pct":x.get("mae_pct"),
        "last_condition_detail":deepcopy(x.get("last_condition_detail") or []),
        "macro_context_at_trigger":deepcopy(x.get("macro_context_at_trigger")),
        "custom_plan":deepcopy(x.get("custom_plan")),
        "targets":deepcopy(x.get("targets") or []),
        "first_hit_at":deepcopy(x.get("first_hit_at") or {}),
    } for x in active_rows[:50]]
    payload = {
        "model":"SPOT_V4_CUSTOM_SIGNAL_FEED_V1",
        "schema_version":"1.2.0",
        "status":"ACTIVE" if active_rows else "EMPTY",
        "updated_at":_iso(now),
        "topic_name":TOPIC_NAME,
        "rows":feed_rows,
        "evaluation":evaluation,
        "delivery_contract":{
            "server_evaluated":True,
            "web_feed_delivery":True,
            "telegram_event_only":True,
            "armed_telegram_send":False,
        },
        "decision_authority":"NONE",
        "execution_effect":"NONE",
        "signal_dev_mixed":False,
    }
    _atomic(root / "latest_feed.json", payload)
    return payload

def run_cycle(root: Path, *, now: datetime, telegram_enabled: bool) -> dict[str, Any]:
    root.mkdir(parents=True, exist_ok=True)
    intake_events = _consume_intake(root, now=now)
    rows = _signals(root)
    snapshots: dict[str,dict[str,Any]] = {}
    charts: dict[tuple[str,str],dict[str,Any]] = {}
    lifecycle_events = []
    errors = []
    for row in rows:
        try:
            prior_trigger_count = int(row.get("trigger_count") or 0)
            current, material = _evaluate_record(row, now=now, snapshots=snapshots, chart_cache=charts)
            macro_bound = _bind_macro_context_after_trigger(
                current,
                prior_trigger_count=prior_trigger_count,
                now=now,
            )
            delivery = _telegram_delivery(root, current, enabled=telegram_enabled)
            current["telegram"] = delivery
            _atomic(_signal_path(root, str(current["custom_signal_id"])), current)
            if material:
                event = {
                    "event":"CUSTOM_SIGNAL_LIFECYCLE",
                    "at":_iso(now),
                    "custom_signal_id":current.get("custom_signal_id"),
                    "public_signal_id":current.get("public_signal_id"),
                    "symbol":current.get("symbol"),
                    "alert_type":current.get("alert_type"),
                    "state":current.get("state"),
                    "highest_tp_hit":current.get("highest_tp_hit"),
                    "invalid_at":current.get("invalid_at"),
                    "macro_context_at_trigger":deepcopy(current.get("macro_context_at_trigger")) if macro_bound else None,
                    "telegram":delivery,
                }
                lifecycle_events.append(event)
                _append(root / "events" / "lifecycle.jsonl", event)
        except Exception as exc:
            errors.append({"custom_signal_id":row.get("custom_signal_id"),"symbol":row.get("symbol"),"error":f"{type(exc).__name__}:{exc}"})
    rows = _signals(root)
    feed = _feed(root, rows, now=now)
    result = {
        "model":MODEL,
        "schema_version":SCHEMA_VERSION,
        "status":"PASS" if not errors else "PASS_WITH_ERRORS",
        "evaluated_at":_iso(now),
        "intake_event_count":len(intake_events),
        "signal_count":len(rows),
        "lifecycle_event_count":len(lifecycle_events),
        "error_count":len(errors),
        "errors":errors,
        "topic_name":TOPIC_NAME,
        "evaluation_model":"SPOT_V4_CUSTOM_SIGNAL_EVALUATION_V1",
        "signal_dev_mixed":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
        "canonical_bs_mutation":False,
        "canonical_signal_dev_mutation":False,
        "be_mutation":False,
        "live_order_change":False,
        "feed_status":feed["status"],
    }
    _atomic(root / "latest_summary.json", result)
    return result


def main() -> int:
    parser=argparse.ArgumentParser()
    parser.add_argument("--state-root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--telegram-mode", choices=["live","disabled"], default="live")
    args=parser.parse_args()
    result=run_cycle(args.state_root, now=datetime.now(UTC), telegram_enabled=args.telegram_mode=="live")
    print("FINAL_STATUS="+str(result["status"]))
    print("SIGNAL_COUNT="+str(result["signal_count"]))
    print("LIFECYCLE_EVENT_COUNT="+str(result["lifecycle_event_count"]))
    print("ERROR_COUNT="+str(result["error_count"]))
    print("CUSTOM_SIGNAL_TOPIC="+TOPIC_NAME)
    print("SIGNAL_DEV_MIXED=NO")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
