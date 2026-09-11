from __future__ import annotations

"""One-shot initial-detection Telegram observability for Spot V4.

This module is deliberately separate from the canonical PEMANTAUAN AWAL and
SIAP ENTRY delivery paths.  It publishes the immutable first detection facts
already owned by the forward high-mover observation, once per opportunity
episode.  It never creates READY, changes discovery/strategy/lifecycle state,
or consumes the canonical Telegram stage queue.
"""

from datetime import UTC, datetime
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Iterable, Mapping, Optional
from zoneinfo import ZoneInfo

import requests

from screener_v33 import high_mover_telegram as hm

MODEL = "SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1"
SCHEMA_VERSION = "1.0.0"
TOPIC_NAME = "🔎 DETEKSI AWAL"
EARLY_STATES = frozenset({"V4_WATCH", "V4_ARMED"})
TIMEZONE = ZoneInfo("Asia/Jakarta")


def _truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on", "enabled"}


def _integer(value: Any) -> Optional[int]:
    try:
        text = str(value).strip()
        return int(text) if text else None
    except (TypeError, ValueError):
        return None


def _fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _timestamp(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _display_time(value: Any) -> str:
    stamp = _timestamp(value)
    if stamp is None:
        return "BELUM TERSEDIA"
    return stamp.astimezone(TIMEZONE).strftime("%d-%m-%Y %H:%M:%S WIB")


def _number(value: Any) -> str:
    number = _fnum(value)
    return f"{number:.8g}" if number is not None else "-"


def _pct(value: Any) -> str:
    number = _fnum(value)
    return f"{number:+.2f}%" if number is not None else "-"


def _display_symbol(value: Any) -> str:
    symbol = str(value or "-").upper()
    base = symbol[:-4] if symbol.endswith("USDT") else symbol
    return f"${base}/USDT"


def _state_path(runtime_root: Path) -> Path:
    return runtime_root / "paper" / "telegram_initial_detection_v1.json"


def _read_state(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        value = {}
    state = dict(value) if isinstance(value, Mapping) else {}
    state.setdefault("schema_version", SCHEMA_VERSION)
    state.setdefault("model", MODEL)
    state.setdefault("sent", {})
    return state


def _write_state(path: Path, state: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(state)
    payload["schema_version"] = SCHEMA_VERSION
    payload["model"] = MODEL
    payload["updated_at"] = datetime.now(UTC).isoformat()
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2, sort_keys=True, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def _route_from_env() -> tuple[str, str, Optional[int]]:
    hm.load_env_file()
    token = (
        os.environ.get("TELEGRAM_BOT_TOKEN")
        or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
        or os.environ.get("TELEGRAM_TOKEN")
        or ""
    ).strip()
    chat = (
        os.environ.get("TELEGRAM_CHAT_HM_INITIAL_DETECTION")
        or os.environ.get("TELEGRAM_HM_INITIAL_DETECTION_CHAT_ID")
        or os.environ.get("TELEGRAM_CHAT_ID")
        or os.environ.get("TELEGRAM_SPOT_CHAT_ID")
        or ""
    ).strip()
    thread = _integer(
        os.environ.get("TELEGRAM_THREAD_HM_INITIAL_DETECTION", "")
        or os.environ.get("TELEGRAM_HM_INITIAL_DETECTION_THREAD_ID", "")
    )
    return token, chat, thread


def _create_topic(token: str, chat_id: str) -> tuple[bool, str, Optional[int]]:
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/createForumTopic",
            json={"chat_id": chat_id, "name": TOPIC_NAME},
            timeout=10,
        )
        try:
            body = response.json()
        except ValueError:
            body = {}
        if not response.ok or not body.get("ok", False):
            return False, str(body.get("description") or f"HTTP_{response.status_code}"), None
        result = body.get("result") if isinstance(body.get("result"), Mapping) else {}
        thread_id = _integer(result.get("message_thread_id"))
        if thread_id is None:
            return False, "TELEGRAM_TOPIC_THREAD_ID_MISSING", None
        return True, "CREATED", thread_id
    except requests.RequestException as exc:
        return False, f"{type(exc).__name__}:{exc}", None


def _resolve_route(state: dict[str, Any]) -> tuple[str, str, Optional[int], str]:
    token, chat, configured_thread = _route_from_env()
    if not token or not chat:
        return token, chat, None, "TOKEN_OR_CHAT_NOT_CONFIGURED"
    if configured_thread is not None:
        return token, chat, configured_thread, "CONFIGURED_THREAD"

    persisted_thread = _integer(state.get("message_thread_id"))
    persisted_chat = str(state.get("chat_id") or "")
    if persisted_thread is not None and (not persisted_chat or persisted_chat == chat):
        return token, chat, persisted_thread, "PERSISTED_THREAD"

    if not _truthy("SPOT_V4_INITIAL_DETECTION_AUTO_CREATE_TOPIC", True):
        return token, chat, None, "DETECTION_THREAD_NOT_CONFIGURED"

    ok, detail, thread_id = _create_topic(token, chat)
    if not ok or thread_id is None:
        return token, chat, None, f"TOPIC_CREATE_FAILED:{detail}"
    state["message_thread_id"] = thread_id
    state["chat_id"] = chat
    state["topic_name"] = TOPIC_NAME
    state["topic_created_at"] = datetime.now(UTC).isoformat()
    return token, chat, thread_id, "AUTO_CREATED_THREAD"


def format_initial_detection(observation: Mapping[str, Any]) -> str:
    detected_at = observation.get("first_discovered_at") or observation.get("checkpoint_at")
    return "\n".join([
        TOPIC_NAME,
        "",
        _display_symbol(observation.get("symbol")),
        "",
        f"Harga : {_number(observation.get('checkpoint_price'))}",
        f"Waktu : {_display_time(detected_at)}",
        "",
        f"Perubahan 24H : {_pct(observation.get('checkpoint_change_24h_pct'))}",
        "Status        : PEMANTAUAN",
        "",
        "Belum signal entry.",
        "Opportunity baru masuk PEMANTAUAN AWAL.",
    ])


def _episode_key(symbol: str, observation: Mapping[str, Any]) -> str:
    return hm._episode_id(symbol, observation)


def _eligible_observation(event: Mapping[str, Any], observation: Mapping[str, Any]) -> bool:
    if str(event.get("state") or "") not in EARLY_STATES:
        return False
    if not str(event.get("symbol") or "").upper():
        return False
    detected_at = observation.get("first_discovered_at") or observation.get("checkpoint_at")
    price = _fnum(observation.get("checkpoint_price"))
    return detected_at not in (None, "") and price is not None and price > 0


def deliver_initial_detections(
    events: Iterable[Mapping[str, Any]],
    *,
    observations: Mapping[str, Mapping[str, Any]],
    runtime_root: Path,
) -> dict[str, Any]:
    """Send one immutable DETEKSI AWAL notification per monitoring episode.

    Failures are retained as retryable observability state and deliberately do
    not raise into the canonical PEMANTAUAN AWAL queue.
    """

    enabled = _truthy("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED", True)
    state_path = _state_path(runtime_root)
    state = _read_state(state_path)
    sent_state = state.setdefault("sent", {})
    result: dict[str, Any] = {
        "enabled": enabled,
        "model": MODEL,
        "topic": TOPIC_NAME,
        "candidates": 0,
        "sent": 0,
        "deduplicated": 0,
        "failed": 0,
        "errors": [],
        "route_source": None,
    }
    if not enabled:
        result["reason"] = "INITIAL_DETECTION_TELEGRAM_DISABLED"
        return result

    candidates: list[tuple[str, str, dict[str, Any]]] = []
    seen: set[str] = set()
    for raw in events:
        if not isinstance(raw, Mapping):
            continue
        event = dict(raw)
        symbol = str(event.get("symbol") or "").upper()
        observation_raw = observations.get(symbol)
        observation = dict(observation_raw) if isinstance(observation_raw, Mapping) else {}
        observation["symbol"] = symbol
        if not _eligible_observation(event, observation):
            continue
        episode_id = _episode_key(symbol, observation)
        key = f"{symbol}|{episode_id}"
        if key in seen:
            continue
        seen.add(key)
        candidates.append((key, episode_id, observation))

    result["candidates"] = len(candidates)
    pending = [item for item in candidates if item[0] not in sent_state]
    result["deduplicated"] = len(candidates) - len(pending)
    if not pending:
        return result

    token, chat, thread_id, route_source = _resolve_route(state)
    result["route_source"] = route_source
    if not token or not chat or thread_id is None:
        result["failed"] = len(pending)
        result["errors"].append({"error": route_source, "retryable": True})
        _write_state(state_path, state)
        return result

    max_sends = max(1, int(os.environ.get("SPOT_V4_INITIAL_DETECTION_MAX_SENDS_PER_CYCLE", "10")))
    for key, episode_id, observation in pending[:max_sends]:
        message = format_initial_detection(observation)
        ok, detail, message_id = hm.send_message(token, chat, message, thread_id)
        if not ok or message_id is None:
            result["failed"] += 1
            result["errors"].append({
                "symbol": str(observation.get("symbol") or "").upper(),
                "episode_id": episode_id,
                "error": detail,
                "retryable": True,
            })
            continue
        now = datetime.now(UTC).isoformat()
        sent_state[key] = {
            "symbol": str(observation.get("symbol") or "").upper(),
            "episode_id": episode_id,
            "detected_at": observation.get("first_discovered_at") or observation.get("checkpoint_at"),
            "detected_price": observation.get("checkpoint_price"),
            "message_id": message_id,
            "message_thread_id": thread_id,
            "sent_at": now,
        }
        result["sent"] += 1

    state["last_cycle_at"] = datetime.now(UTC).isoformat()
    state["last_cycle_summary"] = dict(result)
    _write_state(state_path, state)
    return result


__all__ = [
    "EARLY_STATES",
    "MODEL",
    "SCHEMA_VERSION",
    "TOPIC_NAME",
    "deliver_initial_detections",
    "format_initial_detection",
]
