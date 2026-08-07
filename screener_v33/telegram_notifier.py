from __future__ import annotations

"""Telegram event routing for Spot screening and shadow lifecycle events.

The router supports one private supergroup with separate forum topics, or
separate chat IDs per event family. Delivery is fail-soft and atomically
persisted. Existing delivery history is preserved during schema upgrades.
"""

import hashlib
import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Optional

import requests

from .config import CONFIG, LOGGER, VERSION

EVENT_FAMILIES = {"WATCH", "READY", "EXECUTION", "OUTCOME", "INVALID", "SYSTEM"}
LIFECYCLE_FAMILY = {
    "EXECUTED_READY": "EXECUTION",
    "ENTRY_FILLED": "EXECUTION",
    "POSITION_OPENED": "EXECUTION",
    "TP1_HIT": "OUTCOME",
    "TP2_HIT": "OUTCOME",
    "TP3_HIT": "OUTCOME",
    "TARGET_FIRST": "OUTCOME",
    "SL_HIT": "OUTCOME",
    "STOP_FIRST": "OUTCOME",
    "POSITION_CLOSED": "OUTCOME",
    "SIGNAL_INVALIDATED": "INVALID",
    "INVALID_BEFORE_READY": "INVALID",
    "SIGNAL_EXPIRED": "INVALID",
    "ORDER_CANCELLED": "INVALID",
}


def _truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on", "enabled"}




def _hm_topic_cutover_enabled() -> bool:
    """Disable broad scan/lifecycle topics after HM sidecar cutover.

    A filesystem flag is used so newly spawned scanner children observe the
    cutover without requiring the long-running shadow acceptance parent to be
    restarted. The parent will honor the same gate after its next normal start.
    """
    raw = os.environ.get(
        "SCREENER_HM_TOPIC_CUTOVER_FLAG",
        str(Path(".screener_state") / "hm_topics_cutover_v1.enabled"),
    )
    return _truthy("SCREENER_HM_TOPIC_CUTOVER_ENABLED", default=False) or Path(raw).exists()


def load_env_file(path: Optional[Path] = None) -> None:
    path = path or Path(os.environ.get("SCREENER_ENV_FILE", ".env"))
    if not path.exists():
        return
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.environ.get(key, "").strip():
            os.environ[key] = value


def _integer(raw: str) -> Optional[int]:
    try:
        return int(raw.strip()) if raw.strip() else None
    except ValueError:
        return None


def _credentials() -> tuple[str, str, Optional[int]]:
    """Backward-compatible generic route."""
    load_env_file()
    token = (
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    chat_id = (
        os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    return token, chat_id, _integer(os.environ.get("TELEGRAM_MESSAGE_THREAD_ID", ""))


def _route_for_family(family: str) -> tuple[str, str, Optional[int]]:
    load_env_file()
    family = family.upper()
    if family not in EVENT_FAMILIES:
        family = "SYSTEM"
    token, generic_chat, generic_thread = _credentials()
    chat = (
        os.environ.get(f"TELEGRAM_CHAT_{family}")
        or os.environ.get(f"TELEGRAM_{family}_CHAT_ID")
        or generic_chat
        or ""
    ).strip()
    thread = _integer(
        os.environ.get(f"TELEGRAM_THREAD_{family}", "")
        or os.environ.get(f"TELEGRAM_{family}_THREAD_ID", "")
    )
    return token, chat, thread if thread is not None else generic_thread


def _state_path() -> Path:
    return Path(
        os.environ.get(
            "SCREENER_TELEGRAM_DELIVERY_STORE",
            str(Path(".screener_state") / "telegram_delivery_v3335.json"),
        )
    )


def _load_state(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            delivered = payload.get("delivered")
            # Preserve old flat records. Invalid legacy shapes are retained in
            # an audit field instead of being deleted.
            if not isinstance(delivered, dict):
                payload["legacy_delivered_value"] = delivered
                payload["delivered"] = {}
            payload["schema_version"] = "1.2.0"
            return payload
    except (OSError, json.JSONDecodeError):
        pass
    return {"schema_version": "1.2.0", "delivered": {}}


def _save_state(path: Path, state: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    state["schema_version"] = "1.2.0"
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2, ensure_ascii=False, sort_keys=True)
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _number(value: Any, digits: int = 8) -> str:
    try:
        return f"{float(value):.{digits}g}"
    except (TypeError, ValueError):
        return "-"


def _smc_summary(record: dict[str, Any]) -> tuple[int, int, str]:
    smc = record.get("smc_confluence") or {}
    structure = int(smc.get("structure_score", 0) or 0)
    execution = int(smc.get("execution_readiness_score", smc.get("score", 0)) or 0)
    tags = list(smc.get("positives") or [])[:4]
    warnings = list(smc.get("warnings") or [])[:2]
    text = ", ".join(tags) if tags else "belum ada confluence"
    if warnings:
        text += " | warning: " + ", ".join(warnings)
    return structure, execution, text


def _material_state(record: dict[str, Any]) -> dict[str, Any]:
    smc = record.get("smc_confluence") or {}
    internal = (smc.get("internal_execution") or {}).get("last_event") or {}
    setup = (smc.get("setup_structure") or {}).get("last_event") or {}
    sr = record.get("support_resistance") or {}
    resistance = sr.get("nearest_resistance") or {}
    phase = record.get("recent_impulse_phase") or {}
    pre_pump = record.get("pre_pump_structure") or {}
    return {
        "status": record.get("status"),
        "smc_structure_score": smc.get("structure_score"),
        "execution_readiness_score": smc.get("execution_readiness_score"),
        "internal_event": {
            "direction": internal.get("direction"),
            "kind": internal.get("kind"),
            "level": internal.get("level"),
            "event_at": internal.get("event_at"),
        },
        "setup_event": {
            "direction": setup.get("direction"),
            "kind": setup.get("kind"),
            "level": setup.get("level"),
            "event_at": setup.get("event_at"),
        },
        "nearest_resistance_zone_id": resistance.get("zone_id"),
        "nearest_resistance_room_pct": sr.get("nearest_resistance_room_pct"),
        "room_gate_pass": sr.get("room_gate_pass"),
        "support_maturity_gate_pass": sr.get("support_maturity_gate_pass"),
        "phase": phase.get("phase"),
        "pre_pump_status": pre_pump.get("status"),
        "pre_pump_trigger_reference": pre_pump.get("trigger_reference"),
        "retest_required": pre_pump.get("retest_required"),
    }


def _scan_fingerprint(kind: str, record: dict[str, Any]) -> str:
    canonical = record.get("canonical_signal") or {}
    state = _material_state(record)
    # Plan generation is relevant for READY but deliberately ignored for WATCH.
    raw = json.dumps(
        {
            "kind": kind,
            "symbol": record.get("symbol"),
            "mode": record.get("best_mode") or record.get("watch_lane"),
            "plan_generation_id": record.get("plan_generation_id") if kind == "READY" else None,
            "ready_at": canonical.get("ready_at") if kind == "READY" else None,
            "state": state,
        },
        sort_keys=True,
        default=str,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _lifecycle_fingerprint(event: dict[str, Any]) -> str:
    event_type = str(event.get("event_type") or event.get("outcome") or "UNKNOWN").upper()
    identity = (
        event.get("position_id")
        or event.get("signal_id")
        or event.get("plan_generation_id")
        or event.get("state_key")
        or event.get("symbol")
    )
    target_index = event.get("target_index")
    raw = "|".join([event_type, str(identity), str(target_index or "")])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def format_ready_message(record: dict[str, Any]) -> str:
    signal = record.get("canonical_signal") or record
    mode = record.get("best_mode") or record.get("watch_lane") or signal.get("best_mode") or signal.get("lane")
    targets = signal.get("targets") or []
    tp1 = signal.get("tp1")
    if tp1 is None and targets and isinstance(targets[0], dict):
        tp1 = targets[0].get("price")
    zone = signal.get("entry_zone") or [None, None]
    structure_score, execution_score, smc_text = _smc_summary(record)
    return "\n".join([
        f"🟢 READY SIGNAL — v{VERSION}",
        f"Symbol: {record.get('symbol') or signal.get('symbol', '-')}",
        f"Mode: {mode}",
        f"Signal ID: {signal.get('signal_id', '-')}",
        f"Generation: {signal.get('signal_generation', 1)}",
        f"Entry: {_number(zone[0])} – {_number(zone[1])}",
        f"Invalid: {_number(signal.get('invalid_below'))}",
        f"TP1: {_number(tp1)}",
        f"R:R: 1:{float(signal.get('planned_rr', signal.get('rr', 0.0)) or 0.0):.2f}",
        f"Trigger: {signal.get('trigger_closed_at', '-')}",
        f"SMC structure: {structure_score}/{int(CONFIG.get('SMC_STRUCTURE_SCORE_MAX', 5))}",
        f"Execution readiness: {execution_score}/{int(CONFIG.get('SMC_EXECUTION_SCORE_MAX', 5))}",
        f"Evidence: {smc_text}",
        "Status: READY, belum berarti order terisi",
    ])


def format_smc_shadow_message(record: dict[str, Any]) -> str:
    smc = record.get("smc_confluence") or {}
    mode = record.get("best_mode") or record.get("watch_lane") or "UNKNOWN"
    structure_score, execution_score, smc_text = _smc_summary(record)
    sr = record.get("support_resistance") or {}
    pre_pump = record.get("pre_pump_structure") or {}
    room = sr.get("nearest_resistance_room_pct")
    room_text = "-" if room is None else f"{float(room):.2f}%"
    return "\n".join([
        f"🔎 SMC SHADOW WATCH / WATCH — v{VERSION}",
        f"Symbol: {record.get('symbol', '-')}",
        f"Mode: {mode}",
        f"Status: {record.get('status', '-')}",
        f"SMC: {structure_score}/{int(CONFIG.get('SMC_STRUCTURE_SCORE_MAX', 5))}",
        f"Execution readiness: {execution_score}/{int(CONFIG.get('SMC_EXECUTION_SCORE_MAX', 5))}",
        f"Room: {room_text}",
        f"Support mature: {sr.get('support_maturity_gate_pass', '-')}",
        f"Retest required: {pre_pump.get('retest_required', False)}",
        f"Trigger: {_number(pre_pump.get('trigger_reference'))}",
        f"Evidence: {smc_text}",
        "Status: observasi, bukan instruksi entry",
    ])


def format_lifecycle_message(event: dict[str, Any]) -> str:
    event_type = str(event.get("event_type") or event.get("outcome") or "UNKNOWN").upper()
    icons = {
        "EXECUTED_READY": "🔵", "ENTRY_FILLED": "🔵",
        "TP1_HIT": "✅", "TP2_HIT": "✅", "TP3_HIT": "✅", "TARGET_FIRST": "✅",
        "SL_HIT": "🔴", "STOP_FIRST": "🔴",
        "SIGNAL_INVALIDATED": "⚫", "INVALID_BEFORE_READY": "⚫", "SIGNAL_EXPIRED": "⚫",
    }
    lines = [
        f"{icons.get(event_type, 'ℹ️')} {event_type.replace('_', ' ')} — v{VERSION}",
        f"Symbol: {event.get('symbol', '-')}",
        f"Signal ID: {event.get('signal_id', '-')}",
        f"Position ID: {event.get('position_id', '-')}",
    ]
    for label, key in (
        ("Entry", "entry_price"), ("Invalid", "invalid_below"),
        ("Event price", "event_price"), ("Result", "result_pct"),
        ("Event time", "event_time"), ("Classification", "classification"),
    ):
        if event.get(key) is not None:
            value = event.get(key)
            if key == "result_pct":
                value = f"{float(value):+.2f}%"
            elif key in {"entry_price", "invalid_below", "event_price"}:
                value = _number(value)
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def _send_text(token: str, chat_id: str, text: str, thread_id: Optional[int]) -> tuple[bool, str]:
    payload: dict[str, Any] = {
        "chat_id": chat_id,
        "text": text[:4096],
        "disable_web_page_preview": True,
    }
    if thread_id is not None:
        payload["message_thread_id"] = thread_id
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json=payload,
            timeout=10,
        )
        response.raise_for_status()
        body = response.json()
        if not body.get("ok", False):
            return False, str(body.get("description", "TELEGRAM_NOT_OK"))
        return True, "DELIVERED"
    except (requests.RequestException, ValueError) as exc:
        return False, f"{type(exc).__name__}:{exc}"


def _shadow_candidates(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    eligible = []
    for record in records:
        smc = record.get("smc_confluence")
        if not isinstance(smc, dict) or not smc.get("production_confluence"):
            continue
        if record.get("status") == "READY_SIGNAL":
            continue
        eligible.append(record)
    eligible.sort(
        key=lambda item: (
            int((item.get("smc_confluence") or {}).get("execution_readiness_score", 0) or 0),
            float(item.get("score", 0.0) or 0.0),
        ),
        reverse=True,
    )
    return eligible[: int(CONFIG.get("SMC_TELEGRAM_SHADOW_TOP_N", 3))]


def _deliver_queue(queue: list[tuple[str, str, dict[str, Any], str, str]]) -> dict[str, Any]:
    state_path = _state_path()
    state = _load_state(state_path)
    delivered = state.setdefault("delivered", {})
    summary = {"attempted": len(queue), "delivered": 0, "deduplicated": 0, "errors": []}
    for family, kind, record, message, fingerprint in queue:
        if fingerprint in delivered:
            summary["deduplicated"] += 1
            continue
        token, chat_id, thread_id = _route_for_family(family)
        if not token or not chat_id:
            summary["errors"].append({"family": family, "kind": kind, "symbol": record.get("symbol"), "error": "ROUTE_NOT_CONFIGURED"})
            continue
        ok, detail = _send_text(token, chat_id, message, thread_id)
        if ok:
            delivered[fingerprint] = {
                "family": family,
                "kind": kind,
                "event_type": record.get("event_type") or record.get("outcome") or kind,
                "signal_id": record.get("signal_id") or (record.get("canonical_signal") or {}).get("signal_id"),
                "position_id": record.get("position_id"),
                "plan_generation_id": record.get("plan_generation_id"),
                "symbol": record.get("symbol"),
                "mode": record.get("best_mode") or record.get("watch_lane"),
                "status": record.get("status"),
                "detail": detail,
                "delivered_at": datetime.now(UTC).isoformat(),
                "chat_id_suffix": chat_id[-4:] if len(chat_id) >= 4 else chat_id,
                "message_thread_id": thread_id,
                "material_state": _material_state(record) if kind in {"READY", "SMC_SHADOW"} else None,
            }
            summary["delivered"] += 1
        else:
            summary["errors"].append({"family": family, "kind": kind, "symbol": record.get("symbol"), "error": detail})
            LOGGER.warning("Telegram delivery failed for %s: %s", record.get("symbol"), detail)
    _save_state(state_path, state)
    return summary


def notify_scan(
    main_results: list[dict[str, Any]],
    pump_results: list[dict[str, Any]],
    *,
    historical: bool,
    shadow_mode: bool,
) -> dict[str, Any]:
    token, chat_id, _ = _credentials()
    enabled = _truthy("SCREENER_TELEGRAM_ENABLED", default=bool(token and chat_id))
    summary: dict[str, Any] = {
        "enabled": enabled,
        "configured": bool(token and chat_id),
        "historical": historical,
        "shadow_mode": shadow_mode,
        "ready_attempted": 0,
        "shadow_attempted": 0,
        "delivered": 0,
        "deduplicated": 0,
        "errors": [],
    }
    if historical or not enabled:
        summary["reason"] = "HISTORICAL_NOTIFICATION_DISABLED" if historical else "TELEGRAM_DISABLED"
        return summary
    if _hm_topic_cutover_enabled():
        summary["reason"] = "HM_TOPIC_CUTOVER_BROAD_SCAN_DISABLED"
        summary["hm_topic_cutover"] = True
        return summary
    records = [*main_results, *pump_results]
    queue: list[tuple[str, str, dict[str, Any], str, str]] = []
    if _truthy("SCREENER_TELEGRAM_NOTIFY_READY", default=True):
        for record in records:
            if record.get("status") == "READY_SIGNAL" and record.get("canonical_signal"):
                queue.append(("READY", "READY", record, format_ready_message(record), _scan_fingerprint("READY", record)))
                summary["ready_attempted"] += 1
    notify_shadow = _truthy("SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW", default=False)
    allow_shadow = not shadow_mode or _truthy("SCREENER_TELEGRAM_NOTIFY_DURING_SHADOW", default=True)
    if notify_shadow and allow_shadow:
        for record in _shadow_candidates(records):
            queue.append(("WATCH", "SMC_SHADOW", record, format_smc_shadow_message(record), _scan_fingerprint("SMC_SHADOW", record)))
            summary["shadow_attempted"] += 1
    delivered_summary = _deliver_queue(queue)
    summary.update({key: delivered_summary[key] for key in ("delivered", "deduplicated", "errors")})
    return summary


def notify_lifecycle_events(events: Iterable[dict[str, Any]]) -> dict[str, Any]:
    """Route paper/shadow lifecycle events without implying live execution."""
    enabled = _truthy("SCREENER_TELEGRAM_ENABLED", default=False)
    if not enabled:
        return {"enabled": False, "attempted": 0, "delivered": 0, "deduplicated": 0, "errors": [], "reason": "TELEGRAM_DISABLED"}
    if _hm_topic_cutover_enabled():
        return {
            "enabled": False, "attempted": 0, "delivered": 0,
            "deduplicated": 0, "errors": [],
            "reason": "HM_TOPIC_CUTOVER_LEGACY_LIFECYCLE_DISABLED",
            "hm_topic_cutover": True,
        }
    queue: list[tuple[str, str, dict[str, Any], str, str]] = []
    for event in events:
        event_type = str(event.get("event_type") or event.get("outcome") or "UNKNOWN").upper()
        family = LIFECYCLE_FAMILY.get(event_type, "SYSTEM")
        queue.append((family, event_type, event, format_lifecycle_message(event), _lifecycle_fingerprint(event)))
    result = _deliver_queue(queue)
    result["enabled"] = True
    return result


def send_test_message() -> dict[str, Any]:
    token, chat_id, thread_id = _route_for_family("SYSTEM")
    if not token or not chat_id:
        return {"ok": False, "reason": "TELEGRAM_SYSTEM_ROUTE_MISSING"}
    ok, detail = _send_text(
        token,
        chat_id,
        "\n".join([
            f"✅ Coin Screener v{VERSION} Telegram aktif",
            "Router: WATCH / READY / EXECUTION / OUTCOME / INVALID / SYSTEM.",
            "Execution dan outcome tetap berlabel paper/shadow sampai executor diaktifkan.",
        ]),
        thread_id,
    )
    return {
        "ok": ok,
        "detail": detail,
        "chat_id_suffix": chat_id[-4:] if len(chat_id) >= 4 else chat_id,
        "message_thread_id": thread_id,
    }


__all__ = [
    "EVENT_FAMILIES",
    "format_lifecycle_message",
    "format_ready_message",
    "format_smc_shadow_message",
    "load_env_file",
    "notify_lifecycle_events",
    "notify_scan",
    "send_test_message",
]
