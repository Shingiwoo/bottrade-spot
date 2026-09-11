from __future__ import annotations

"""One-shot initial-detection Telegram observability for Spot V4.

This module is deliberately separate from the canonical PEMANTAUAN AWAL and
SIAP ENTRY delivery paths. It polls the existing forward high-mover tracker,
publishes immutable first-detection facts once per opportunity episode, and
never creates READY or changes discovery/strategy/lifecycle state.
"""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import json
import math
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping, Optional
from zoneinfo import ZoneInfo

import requests

from screener_v33 import high_mover_telegram as hm

MODEL = "SPOT_V4_TELEGRAM_INITIAL_DETECTION_V1"
SCHEMA_VERSION = "1.1.0"
TOPIC_NAME = "🔎 DETEKSI AWAL"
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
    """Render a finite price as plain decimal text, never scientific notation."""
    if value in (None, ""):
        return "-"
    try:
        number = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        return "-"
    if not number.is_finite():
        return "-"
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in {"", "-0"}:
        return "0"
    return text


def _pct(value: Any) -> str:
    number = _fnum(value)
    return f"{number:+.2f}%" if number is not None else "-"


def _display_symbol(value: Any) -> str:
    symbol = str(value or "-").upper()
    base = symbol[:-4] if symbol.endswith("USDT") else symbol
    return f"${base}/USDT"


def _state_path(runtime_root: Path) -> Path:
    return runtime_root / "paper" / "telegram_initial_detection_v1.json"


def _tracker_path(runtime_root: Path) -> Path:
    return runtime_root / "state" / "forward_high_mover_v4.json"


def _read_state(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        value = {}
    state = dict(value) if isinstance(value, Mapping) else {}
    state.setdefault("schema_version", SCHEMA_VERSION)
    state.setdefault("model", MODEL)
    state.setdefault("sent", {})
    state.setdefault("attempted", {})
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


def load_observations(runtime_root: Path) -> dict[str, dict[str, Any]]:
    tracker = _tracker_path(runtime_root)
    if not tracker.is_file():
        return {}
    return hm.canonical_observations(hm.read_forward_rows(tracker))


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
        "⚠️ Belum signal entry.",
    ])


def _eligible(observation: Mapping[str, Any], cutover: datetime) -> bool:
    symbol = str(observation.get("symbol") or "").upper()
    detected = _timestamp(observation.get("first_discovered_at"))
    price = _fnum(observation.get("checkpoint_price"))
    return bool(symbol and detected is not None and detected > cutover and price is not None and price > 0)


def deliver_from_tracker(*, runtime_root: Path, now: Optional[datetime] = None) -> dict[str, Any]:
    """Poll the immutable discovery tracker and send only post-cutover episodes.

    First activation is NO-BACKFILL: the current UTC time becomes the cutover and
    no existing tracker rows are sent. Each post-cutover symbol+episode is
    attempted at most once. This intentionally favors no-spam over automatic
    retries after an ambiguous provider failure.
    """

    clock = now or datetime.now(UTC)
    if clock.tzinfo is None:
        clock = clock.replace(tzinfo=UTC)
    else:
        clock = clock.astimezone(UTC)
    enabled = _truthy("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED", True)
    state_path = _state_path(runtime_root)
    state_exists = state_path.is_file()
    state = _read_state(state_path)
    result: dict[str, Any] = {
        "enabled": enabled,
        "model": MODEL,
        "topic": TOPIC_NAME,
        "initialized": state_exists,
        "no_backfill": True,
        "candidates": 0,
        "sent": 0,
        "deduplicated": 0,
        "suppressed_pre_cutover": 0,
        "failed": 0,
        "errors": [],
        "route_source": None,
    }
    if not enabled:
        result["reason"] = "INITIAL_DETECTION_TELEGRAM_DISABLED"
        return result

    observations = load_observations(runtime_root)
    if not state_exists or not state.get("cutover_at"):
        state["cutover_at"] = clock.isoformat()
        state["initialized_at"] = clock.isoformat()
        state["bootstrap_observation_count"] = len(observations)
        result["initialized"] = True
        result["reason"] = "BOOTSTRAP_NO_BACKFILL"
        _write_state(state_path, state)
        return result

    cutover = _timestamp(state.get("cutover_at")) or clock
    sent_state = state.setdefault("sent", {})
    attempted_state = state.setdefault("attempted", {})
    pending: list[tuple[str, str, dict[str, Any]]] = []

    for symbol, raw in observations.items():
        observation = dict(raw) if isinstance(raw, Mapping) else {}
        observation["symbol"] = str(symbol).upper()
        detected = _timestamp(observation.get("first_discovered_at"))
        if detected is None:
            continue
        if detected <= cutover:
            result["suppressed_pre_cutover"] += 1
            continue
        episode_id = hm._episode_id(str(symbol).upper(), observation)
        key = f"{str(symbol).upper()}|{episode_id}"
        result["candidates"] += 1
        if key in sent_state or key in attempted_state:
            result["deduplicated"] += 1
            continue
        if _eligible(observation, cutover):
            pending.append((key, episode_id, observation))

    if not pending:
        state["last_cycle_at"] = clock.isoformat()
        state["last_cycle_summary"] = dict(result)
        _write_state(state_path, state)
        return result

    token, chat, thread_id, route_source = _resolve_route(state)
    result["route_source"] = route_source
    if not token or not chat or thread_id is None:
        result["failed"] = len(pending)
        result["errors"].append({"error": route_source, "retryable": True})
        state["last_cycle_at"] = clock.isoformat()
        state["last_cycle_summary"] = dict(result)
        _write_state(state_path, state)
        return result

    max_sends = max(1, int(os.environ.get("SPOT_V4_INITIAL_DETECTION_MAX_SENDS_PER_CYCLE", "5")))
    for key, episode_id, observation in pending[:max_sends]:
        attempt_at = datetime.now(UTC).isoformat()
        attempted_state[key] = {
            "symbol": str(observation.get("symbol") or "").upper(),
            "episode_id": episode_id,
            "attempted_at": attempt_at,
            "detected_at": observation.get("first_discovered_at"),
            "detected_price": observation.get("checkpoint_price"),
        }
        # Persist before the provider call. If the process dies after Telegram
        # accepted the message, the episode remains attempted and cannot spam.
        _write_state(state_path, state)

        message = format_initial_detection(observation)
        ok, detail, message_id = hm.send_message(token, chat, message, thread_id)
        if not ok or message_id is None:
            attempted_state[key]["delivery_status"] = "FAILED_NO_AUTO_RETRY"
            attempted_state[key]["detail"] = detail
            result["failed"] += 1
            result["errors"].append({
                "symbol": str(observation.get("symbol") or "").upper(),
                "episode_id": episode_id,
                "error": detail,
                "retryable": False,
                "anti_spam_policy": "AT_MOST_ONE_PROVIDER_ATTEMPT_PER_EPISODE",
            })
            continue

        now_sent = datetime.now(UTC).isoformat()
        attempted_state[key]["delivery_status"] = "SENT"
        attempted_state[key]["message_id"] = message_id
        sent_state[key] = {
            "symbol": str(observation.get("symbol") or "").upper(),
            "episode_id": episode_id,
            "detected_at": observation.get("first_discovered_at"),
            "detected_price": observation.get("checkpoint_price"),
            "message_id": message_id,
            "message_thread_id": thread_id,
            "sent_at": now_sent,
        }
        result["sent"] += 1

    state["last_cycle_at"] = clock.isoformat()
    state["last_cycle_summary"] = dict(result)
    _write_state(state_path, state)
    return result


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "TOPIC_NAME",
    "deliver_from_tracker",
    "format_initial_detection",
    "load_observations",
]
