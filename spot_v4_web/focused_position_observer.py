from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Callable, Mapping

from .focused_position_adapter import (
    DEMAND_MODEL,
    FocusedPositionEvidenceAdapter,
    FocusedPositionEvidenceError,
    write_focused_demand,
)
from .focused_position_store import FocusedPositionStore

MODEL = "SPOT_V4_FOCUSED_POSITION_COMPACT_INTELLIGENCE_SHADOW_V1"
SCHEMA_VERSION = "1.3.0"

WATCH_UI_STATE_MAP = {
    "WATCHING": "WATCH",
    "SETUP_BUILDING": "BUILDING",
    "IGNITION_READY": "IGNITION READY",
    "IGNITION_ACTIVE": "IGNITION ACTIVE",
    "SETUP_DEGRADED": "DEGRADED",
    "DATA_STALE": "DATA STALE",
}

UI_STATE_MAP = {
    "HOLD_HEALTHY": "HOLD",
    "CONTINUATION_READY": "HOLD",
    "CONTINUATION_ACTIVE": "HOLD",
    "SECOND_IGNITION_READY": "WATCH",
    "SECOND_IGNITION_ACTIVE": "EXTEND",
    "HOLD_STALLED": "WATCH",
    "PROFIT_PROTECTION": "PROTECT",
    "HOLD_DEGRADED": "EXIT WARN",
    "EXIT_WARNING": "EXIT WARN",
    "INVALID": "EXIT",
    "DATA_STALE": "WATCH",
}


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


def _watch_intelligence_summary(state: str | None) -> str:
    state = str(state or "").upper()
    return {
        "WATCHING": "WATCHING",
        "SETUP_BUILDING": "SETUP BUILDING",
        "IGNITION_READY": "IGNITION READY",
        "IGNITION_ACTIVE": "IGNITION ACTIVE",
        "SETUP_DEGRADED": "SETUP DEGRADED",
        "DATA_STALE": "WATCH DATA STALE",
    }.get(state, "WATCH ONLY")


def _intelligence_summary(state: str | None, features: Mapping[str, Any]) -> str:
    state = str(state or "")
    pullback = features.get("pullback_15m_shadow_proxy")
    flow = features.get("immediate_flow_5m")
    sonar = features.get("internal_sonar")

    pullback_state = (
        str(pullback.get("state") or "")
        if isinstance(pullback, Mapping)
        else ""
    )
    flow_state = str(flow.get("state") or "") if isinstance(flow, Mapping) else ""
    sonar_state = (
        str(sonar.get("current_state") or "")
        if isinstance(sonar, Mapping) and sonar.get("available")
        else ""
    )

    if state == "SECOND_IGNITION_ACTIVE":
        return "2ND IGNITION" + (f" · {flow_state}" if flow_state else "")
    if state == "SECOND_IGNITION_READY":
        return "2ND IGNITION READY"
    if state == "PROFIT_PROTECTION":
        return "PROFIT PROTECTION"
    if state in {"EXIT_WARNING", "HOLD_DEGRADED"}:
        parts = [x for x in (pullback_state, flow_state) if x]
        return " · ".join(parts) or "DEGRADATION"
    if state in {"CONTINUATION_ACTIVE", "CONTINUATION_READY"}:
        return "CONTINUATION" + (f" · {sonar_state}" if sonar_state else "")
    if state == "HOLD_HEALTHY":
        parts = [x for x in (pullback_state, flow_state) if x]
        return " · ".join(parts) or "HEALTHY"
    if state == "HOLD_STALLED":
        return "STALLED" + (f" · {flow_state}" if flow_state else "")
    if state == "INVALID":
        return "THESIS INVALID"
    if state == "DATA_STALE":
        return "DATA STALE"
    return state.replace("_", " ") if state else "WARMING UP"


def project_shadow_packet(packet: Mapping[str, Any]) -> dict[str, Any]:
    state_shadow = packet.get("state_shadow")
    if not isinstance(state_shadow, Mapping):
        state_shadow = {}
    internal_state = state_shadow.get("state")
    features = state_shadow.get("features")
    if not isinstance(features, Mapping):
        features = {}
    sonar = features.get("internal_sonar")
    if not isinstance(sonar, Mapping):
        sonar = {}
    truth = packet.get("position_truth")
    if not isinstance(truth, Mapping):
        truth = {}

    position_type = str(packet.get("position_type") or "")
    watch_evidence = packet.get("watch_evidence")
    if not isinstance(watch_evidence, Mapping):
        watch_evidence = {}
    watch_market_price = watch_evidence.get("market_price")
    if not isinstance(watch_market_price, Mapping):
        watch_market_price = {}

    if position_type == "WATCH_ONLY":
        ui_state = WATCH_UI_STATE_MAP.get(str(internal_state or "").upper(), "WATCH")
        summary = _watch_intelligence_summary(str(internal_state or ""))
    else:
        ui_state = UI_STATE_MAP.get(str(internal_state or ""), "WATCH")
        summary = _intelligence_summary(
            str(internal_state or ""),
            features,
        )

    return {
        "focused_position_id": packet.get("focused_position_id"),
        "symbol": packet.get("symbol"),
        "position_type": position_type,
        "observed_at": packet.get("built_at"),
        "data_quality": packet.get("data_quality"),
        "internal_state": internal_state,
        "ui_state_shadow": ui_state,
        "intelligence_summary": summary,
        "confidence": state_shadow.get("confidence"),
        "reason_codes": list(state_shadow.get("reason_codes") or [])[:6],
        "sonar_state": sonar.get("current_state"),
        "sonar_supportive": bool(sonar.get("supportive")),
        "sonar_reacceleration": bool(sonar.get("reacceleration")),
        "continuation": (
            "ACTIVE" if internal_state == "CONTINUATION_ACTIVE"
            else "READY" if internal_state == "CONTINUATION_READY"
            else "SECOND_IGNITION_ACTIVE" if internal_state == "SECOND_IGNITION_ACTIVE"
            else "SECOND_IGNITION_READY" if internal_state == "SECOND_IGNITION_READY"
            else None
        ),
        "current_price": watch_market_price.get("price") if position_type == "WATCH_ONLY" else truth.get("current_price"),
        "price_status": watch_market_price.get("status") if position_type == "WATCH_ONLY" else None,
        "price_source": watch_market_price.get("source_id") if position_type == "WATCH_ONLY" else None,
        "price_observed_at": watch_market_price.get("observed_at") if position_type == "WATCH_ONLY" else None,
        "watch_evidence_status": watch_evidence.get("data_quality") if position_type == "WATCH_ONLY" else None,
        "watch_intelligence_state": internal_state if position_type == "WATCH_ONLY" else None,
        "watch_timeframes": deepcopy(watch_evidence.get("timeframes")) if position_type == "WATCH_ONLY" else None,
        "watch_bs_context": deepcopy(watch_evidence.get("bs_context")) if position_type == "WATCH_ONLY" else None,
        "watch_sonar": deepcopy(watch_evidence.get("sonar")) if position_type == "WATCH_ONLY" else None,
        "current_return_pct": truth.get("current_return_pct"),
        "mfe_pct": truth.get("mfe_pct"),
        "mae_pct": truth.get("mae_pct"),
        "profit_giveback_pp": truth.get("profit_giveback_pp"),
        "shadow_only": True,
        "automatic_promotion": False,
        "recommendation": None,
        "user_visible_action": None,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def observe_once(
    *,
    store: FocusedPositionStore,
    adapter: FocusedPositionEvidenceAdapter,
    output_path: Path,
    market_price_provider: Callable[[str], Mapping[str, Any] | None],
    demand_output_path: Path | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    rows = []
    errors = []
    active_positions = store.read_active()

    demand_payload = None
    demand_error = None
    if demand_output_path is not None:
        try:
            demand_payload = write_focused_demand(
                demand_output_path,
                active_positions,
                now=now,
            )
        except (FocusedPositionEvidenceError, OSError, TypeError, ValueError) as exc:
            demand_error = type(exc).__name__

    for position in active_positions:
        symbol = str(position.get("symbol") or "")
        try:
            price_snapshot = None
            raw = market_price_provider(symbol)
            if isinstance(raw, Mapping):
                price_snapshot = {
                    "symbol": symbol,
                    "price": raw.get("price"),
                    "source": raw.get("source"),
                    "observed_at": (
                        raw.get("observed_at")
                        or raw.get("observed_at_utc")
                        or raw.get("captured_at")
                        or raw.get("updated_at")
                    ),
                }
            packet = adapter.build(
                position,
                market_price_snapshot=price_snapshot,
                now=now,
                include_candles=True,
            )
            adapter.record_current_fuel(packet)
            rows.append(project_shadow_packet(packet))
        except (FocusedPositionEvidenceError, OSError, TypeError, ValueError) as exc:
            errors.append({
                "focused_position_id": position.get("focused_position_id"),
                "symbol": symbol,
                "error": type(exc).__name__,
            })

    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": (
            "EMPTY" if not rows and not errors
            else "PARTIAL" if errors
            else "FRESH"
        ),
        "observed_at": _iso(now),
        "active_count": len(rows),
        "error_count": len(errors),
        "rows": rows,
        "errors": errors,
        "cadence_target_seconds": 60,
        "shadow_only": True,
        "automatic_promotion": False,
        "decision_authority": "NONE_CANONICAL",
        "execution_effect": "NONE",
        "browser_binance_connections": 0,
        "new_market_collector": False,
        "focused_demand_continuity": {
            "model": DEMAND_MODEL,
            "status": (
                "FRESH"
                if demand_payload is not None
                else "DISABLED"
                if demand_output_path is None
                else "UNAVAILABLE"
            ),
            "symbol_count": len(demand_payload.get("symbols") or []) if demand_payload else 0,
            "symbols": list(demand_payload.get("symbols") or []) if demand_payload else [],
            "source_name": "SPOT_FOCUSED_POSITIONS",
            "priority_class": "CURRENT_MONITORED",
            "priority_hint": 20,
            "independent_of_discovery_ranking": True,
            "error": demand_error,
        },
        "ready_mutation": False,
        "paper_mutation": False,
        "canonical_telegram_signal_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    _atomic_write_json(output_path, payload)
    return deepcopy(payload)


def read_compact_snapshot(
    path: Path,
    *,
    now: datetime | None = None,
    max_age_seconds: float = 150.0,
) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict) or payload.get("model") != MODEL:
        return None
    if (
        payload.get("shadow_only") is not True
        or payload.get("automatic_promotion") is not False
        or payload.get("decision_authority") != "NONE_CANONICAL"
        or payload.get("execution_effect") != "NONE"
        or payload.get("ready_mutation") is not False
        or payload.get("paper_mutation") is not False
        or payload.get("be_mutation") is not False
        or payload.get("live_order_change") is not False
    ):
        return None
    for row in list(payload.get("rows") or []):
        if not isinstance(row, dict):
            return None
        if (
            row.get("shadow_only") is not True
            or row.get("automatic_promotion") is not False
            or row.get("recommendation") is not None
            or row.get("user_visible_action") is not None
            or row.get("decision_authority") != "NONE_CANONICAL"
            or row.get("execution_effect") != "NONE"
        ):
            return None
    observed_raw = str(payload.get("observed_at") or "").replace("Z", "+00:00")
    try:
        observed = datetime.fromisoformat(observed_raw).astimezone(timezone.utc)
    except ValueError:
        return None
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    age = max(0.0, (now - observed).total_seconds())
    payload["age_seconds"] = round(age, 3)
    payload["snapshot_fresh"] = age <= max_age_seconds
    return payload


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "UI_STATE_MAP",
    "observe_once",
    "project_shadow_packet",
    "read_compact_snapshot",
]
