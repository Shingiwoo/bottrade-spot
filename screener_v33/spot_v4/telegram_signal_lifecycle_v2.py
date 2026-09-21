from __future__ import annotations

"""Two-message Telegram lifecycle for admitted Spot V4 paper signals.

Contract:
- one Signal Entry message per exact signal identity;
- Signal Entry is immutable during normal fill/TP lifecycle;
- TP1 creates one Update Signal message;
- TP2..TP10 edit only that Update Signal message;
- INVALID is the sole lifecycle event allowed to edit Signal Entry;
- INVALID preserves the original Entry presentation and only terminalizes it;
- when Update Signal already exists, INVALID closes it too;
- exact message identity is mandatory; never guess by symbol/latest message.

This module is presentation/delivery only. It does not mutate strategy,
qualification, frozen targets, paper settlement, or live-order eligibility.
"""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
from typing import Any, Callable, Mapping

from screener_v33.config import is_excluded_spot_symbol

from screener_v33.spot_v4.multi_strategy_paper import MAX_TARGETS, parse_timestamp

MODEL = "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V2"
SCHEMA_VERSION = "2.0.0"
CONTRACT = "ENTRY_IMMUTABLE_TP_UPDATE_INVALID_MAY_EDIT_ENTRY_V1"


def _atomic_json(path: Path, payload: Any) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True, indent=2, default=str)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _load_json(path: Path, default: Any) -> Any:
    if not Path(path).is_file():
        return deepcopy(default)
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return deepcopy(default)


def _int(value: Any) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _wib(value: Any) -> datetime | None:
    parsed = parse_timestamp(value)
    return parsed + timedelta(hours=7) if parsed is not None else None


def _display_event_time(value: Any, *, include_date: bool) -> str:
    stamp = _wib(value)
    if stamp is None:
        return "-"
    return stamp.strftime("%d-%m-%Y %H:%M WIB" if include_date else "%H:%M WIB")


def _include_date(signal: Mapping[str, Any], rendered_at: Any) -> bool:
    fill_at = parse_timestamp(signal.get("fill_at"))
    now = parse_timestamp(rendered_at) or datetime.now(UTC)
    return bool(fill_at is not None and now - fill_at > timedelta(hours=24))


def _display_symbol(symbol: Any) -> str:
    value = str(symbol or "").upper()
    return value[:-4] if value.endswith("USDT") else value


def _signal_tick_size(signal: Mapping[str, Any]) -> str | None:
    provenance = signal.get("provenance")
    if isinstance(provenance, Mapping) and provenance.get("price_tick_size"):
        return str(provenance["price_tick_size"])
    return None


def _display_price(value: Any, *, tick_size: Any = None) -> str:
    if value in (None, ""):
        return "-"
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)
    if not number.is_finite():
        return str(value)
    if tick_size not in (None, ""):
        try:
            tick = Decimal(str(tick_size))
            places = max(0, -tick.normalize().as_tuple().exponent)
            return f"{number:.{places}f}"
        except (InvalidOperation, TypeError, ValueError):
            pass
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text or "0"


def _targets(signal: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    rows = signal.get("targets")
    if not isinstance(rows, list):
        return []
    return [row for row in rows[:MAX_TARGETS] if isinstance(row, Mapping)]


def _display_signal_id(signal: Mapping[str, Any]) -> str:
    return str(
        signal.get("telegram_display_signal_id")
        or signal.get("public_signal_id")
        or signal.get("signal_id")
        or "-"
    )


def _with_public_identity(
    signal: Mapping[str, Any], mapping: Mapping[str, Any] | None
) -> dict[str, Any]:
    row = dict(signal)
    if isinstance(mapping, Mapping) and mapping.get("public_signal_id"):
        row["telegram_display_signal_id"] = str(mapping["public_signal_id"])
    return row


def format_signal_entry(signal: Mapping[str, Any], *, rendered_at: Any) -> str:
    signal_id = _display_signal_id(signal)
    symbol = _display_symbol(signal.get("symbol"))
    strategy = str(signal.get("strategy_id") or "UNKNOWN")
    invalidated = str(signal.get("state") or "").upper() == "INVALID"
    include_date = _include_date(signal, rendered_at)
    tick_size = _signal_tick_size(signal)
    lines = [
        f"🔥 SIAP ENTRY #{signal_id}",
        "",
        f"${symbol}/USDT",
        "LONG — SPOT",
        "",
        f"Strategy: {strategy}",
        f"Entry: {_display_price(signal.get('entry_reference'), tick_size=tick_size)}",
        f"Invalid / SL: {_display_price(signal.get('invalid_below'), tick_size=tick_size)}",
    ]
    for item in _targets(signal):
        label = str(item.get("label") or f"TP{item.get('level')}")
        lines.append(f"{label}: {_display_price(item.get('price'), tick_size=tick_size)}")
    if invalidated:
        lines.extend(
            (
                "",
                "Status: ❌ INVALID / CLOSED",
                "Invalid at: "
                + _display_event_time(signal.get("invalid_at"), include_date=include_date),
            )
        )
    else:
        lines.extend(("", "Status: ✅ READY"))
    lines.append("Mode: PAPER TRADE")
    return "\n".join(lines)[:4096]


def format_invalid_entry_from_original(
    original_text: str,
    signal: Mapping[str, Any],
    *,
    rendered_at: Any,
) -> str:
    """Terminalize the exact original Entry presentation without rewriting it."""
    text = str(original_text or "").rstrip()
    if not text:
        return format_signal_entry(signal, rendered_at=rendered_at)
    include_date = _include_date(signal, rendered_at)
    terminal_line = "Status: ❌ INVALID / CLOSED"
    if "Status: ✅ READY" in text:
        text = text.replace("Status: ✅ READY", terminal_line, 1)
    elif terminal_line not in text:
        text += "\n\n" + terminal_line
    invalid_line = "Invalid at: " + _display_event_time(
        signal.get("invalid_at"), include_date=include_date
    )
    if invalid_line not in text:
        text += "\n" + invalid_line
    return text[:4096]


def format_signal_update(signal: Mapping[str, Any], *, rendered_at: Any) -> str:
    signal_id = _display_signal_id(signal)
    symbol = _display_symbol(signal.get("symbol"))
    strategy = str(signal.get("strategy_id") or "UNKNOWN")
    include_date = _include_date(signal, rendered_at)
    hits = signal.get("first_hit_at") if isinstance(signal.get("first_hit_at"), Mapping) else {}
    highest = int(signal.get("highest_tp_hit") or 0)
    invalidated = str(signal.get("state") or "").upper() == "INVALID"
    tick_size = _signal_tick_size(signal)
    lines = [
        f"🔥 UPDATE SIGNAL #{signal_id}",
        "",
        f"${symbol}/USDT",
        "LONG — SPOT",
        f"Strategy: {strategy}",
        "",
    ]
    for item in _targets(signal):
        label = str(item.get("label") or f"TP{item.get('level')}")
        hit_at = hits.get(label)
        suffix = (
            " ✅ — " + _display_event_time(hit_at, include_date=include_date)
            if hit_at
            else ""
        )
        lines.append(f"{label}: {_display_price(item.get('price'), tick_size=tick_size)}{suffix}")
    lines.extend(("", f"Highest TP: {'NONE' if highest <= 0 else f'TP{highest}'}"))
    if invalidated:
        lines.extend(
            (
                "❌ INVALID / CLOSED",
                "Invalid at: "
                + _display_event_time(signal.get("invalid_at"), include_date=include_date),
                "Status: CLOSED",
            )
        )
    elif str(signal.get("state") or "").upper() == "TARGETS_REACHED":
        lines.append("Status: ✅ TARGETS REACHED")
    else:
        lines.append("Status: RUNNER ACTIVE")
    return "\n".join(lines)[:4096]


class TelegramSignalLifecycleStore:
    """Stable internal signal_id -> Entry/Update Telegram message mapping."""

    def __init__(self, path: Path):
        self.path = Path(path)

    def _mapping(self) -> dict[str, dict[str, Any]]:
        raw = _load_json(self.path, {})
        if not isinstance(raw, Mapping):
            return {}
        result: dict[str, dict[str, Any]] = {}
        for signal_id, value in raw.items():
            if not isinstance(value, Mapping):
                continue
            item = dict(value)
            if item.get("entry_message_id") is None and item.get("message_id") is not None:
                item["entry_message_id"] = item.get("message_id")
                item["migration_source"] = "V1_MESSAGE_ID_AS_ENTRY_MESSAGE_ID"
            item.pop("message_id", None)
            result[str(signal_id)] = item
        return result

    def get(self, signal_id: str) -> dict[str, Any] | None:
        value = self._mapping().get(str(signal_id))
        return dict(value) if isinstance(value, Mapping) else None

    def _put_role(
        self,
        *,
        signal_id: str,
        role: str,
        chat_id: str,
        message_id: int,
        thread_id: int | None,
        public_signal_id: str | None = None,
        origin: str | None = None,
        entry_message_text: str | None = None,
    ) -> dict[str, Any]:
        if role not in {"entry", "update"}:
            raise ValueError("TELEGRAM_MESSAGE_ROLE_INVALID")
        parsed_message_id = _int(message_id)
        if not signal_id or parsed_message_id is None:
            raise ValueError("TELEGRAM_MESSAGE_IDENTITY_INVALID")
        mapping = self._mapping()
        value = dict(mapping.get(str(signal_id)) or {})
        role_key = f"{role}_message_id"
        existing_id = _int(value.get(role_key))
        if existing_id is not None and existing_id != parsed_message_id:
            raise RuntimeError(f"TELEGRAM_{role.upper()}_MESSAGE_ID_REPLACEMENT_FORBIDDEN")
        if role == "entry":
            for other_signal_id, other in mapping.items():
                if str(other_signal_id) == str(signal_id):
                    continue
                if _int(other.get("entry_message_id")) == parsed_message_id:
                    raise RuntimeError("TELEGRAM_ENTRY_MESSAGE_ALREADY_BOUND_TO_OTHER_SIGNAL")
        elif _int(value.get("entry_message_id")) == parsed_message_id:
            raise RuntimeError("TELEGRAM_UPDATE_MESSAGE_EQUALS_ENTRY_MESSAGE")
        existing_public = str(value.get("public_signal_id") or "")
        if public_signal_id and existing_public and existing_public != str(public_signal_id):
            raise RuntimeError("TELEGRAM_PUBLIC_SIGNAL_ID_REPLACEMENT_FORBIDDEN")
        value.update(
            {
                "schema_version": SCHEMA_VERSION,
                "model": MODEL,
                "contract": CONTRACT,
                "chat_id": str(value.get("chat_id") or chat_id),
                "thread_id": (
                    int(value.get("thread_id"))
                    if value.get("thread_id") is not None
                    else int(thread_id) if thread_id is not None else None
                ),
                role_key: parsed_message_id,
            }
        )
        if public_signal_id:
            value["public_signal_id"] = str(public_signal_id)
        if origin:
            value[f"{role}_origin"] = str(origin)
        if role == "entry" and entry_message_text:
            old_text = value.get("entry_message_text_original")
            if old_text and str(old_text) != str(entry_message_text):
                raise RuntimeError("TELEGRAM_ENTRY_ORIGINAL_TEXT_REPLACEMENT_FORBIDDEN")
            value["entry_message_text_original"] = str(entry_message_text)
        mapping[str(signal_id)] = value
        _atomic_json(self.path, mapping)
        return dict(value)

    def put_entry(self, **kwargs: Any) -> dict[str, Any]:
        return self._put_role(role="entry", **kwargs)

    def put_update(self, **kwargs: Any) -> dict[str, Any]:
        return self._put_role(role="update", **kwargs)

    def adopt_entry(
        self,
        *,
        signal_id: str,
        chat_id: str,
        message_id: int,
        thread_id: int | None,
        public_signal_id: str | None,
        origin: str,
        entry_message_text: str | None = None,
    ) -> dict[str, Any]:
        return self.put_entry(
            signal_id=signal_id,
            chat_id=chat_id,
            message_id=message_id,
            thread_id=thread_id,
            public_signal_id=public_signal_id,
            origin=origin,
            entry_message_text=entry_message_text,
        )


    def set_public_signal_id(
        self,
        *,
        signal_id: str,
        public_signal_id: str,
        origin: str,
    ) -> dict[str, Any]:
        canonical = str(signal_id or "")
        public_id = str(public_signal_id or "")
        if not canonical or not public_id:
            raise ValueError("TELEGRAM_PUBLIC_SIGNAL_ID_INVALID")
        mapping = self._mapping()
        value = dict(mapping.get(canonical) or {})
        existing = str(value.get("public_signal_id") or "")
        if existing == public_id:
            return value
        if existing.startswith("BS#"):
            raise RuntimeError("TELEGRAM_SHORT_PUBLIC_SIGNAL_ID_REPLACEMENT_FORBIDDEN")
        if existing:
            value["legacy_public_signal_id"] = existing
        value["public_signal_id"] = public_id
        value["public_signal_id_origin"] = str(origin)
        mapping[canonical] = value
        _atomic_json(self.path, mapping)
        return dict(value)


def _telegram_body(response: Any) -> dict[str, Any]:
    body = response.json() if getattr(response, "content", True) else {}
    return dict(body) if isinstance(body, Mapping) else {}


def _send(
    *, token: str, chat_id: str, thread_id: int | None, text: str,
    post: Callable[..., Any],
    reply_markup: Mapping[str, Any] | None = None,
    parse_mode: str | None = None,
) -> int:
    payload: dict[str, Any] = {
        "chat_id": str(chat_id),
        "text": text,
        "disable_web_page_preview": True,
    }
    if thread_id is not None:
        payload["message_thread_id"] = int(thread_id)
    if isinstance(reply_markup, Mapping):
        payload["reply_markup"] = dict(reply_markup)
    if parse_mode:
        payload["parse_mode"] = str(parse_mode)
    response = post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json=payload,
        timeout=10,
    )
    body = _telegram_body(response)
    if not getattr(response, "ok", False) or not bool(body.get("ok")):
        raise RuntimeError(str(body.get("description") or "TELEGRAM_SEND_FAILED"))
    result = body.get("result") if isinstance(body.get("result"), Mapping) else {}
    message_id = _int(result.get("message_id"))
    if message_id is None:
        raise RuntimeError("TELEGRAM_MESSAGE_ID_MISSING")
    return message_id


def _edit(
    *, token: str, chat_id: str, message_id: int, text: str,
    post: Callable[..., Any],
    reply_markup: Mapping[str, Any] | None = None,
    parse_mode: str | None = None,
) -> dict[str, Any]:
    payload = {
        "chat_id": str(chat_id),
        "message_id": int(message_id),
        "text": text,
        "disable_web_page_preview": True,
    }
    if isinstance(reply_markup, Mapping):
        payload["reply_markup"] = dict(reply_markup)
    if parse_mode:
        payload["parse_mode"] = str(parse_mode)
    response = post(
        f"https://api.telegram.org/bot{token}/editMessageText",
        json=payload,
        timeout=10,
    )
    body = _telegram_body(response)
    description = str(body.get("description") or "")
    not_modified = "message is not modified" in description.lower()
    if (
        not getattr(response, "ok", False) or not bool(body.get("ok"))
    ) and not not_modified:
        raise RuntimeError(description or "TELEGRAM_EDIT_FAILED")
    return {
        "action": "editMessageText",
        "message_id": int(message_id),
        "not_modified": not_modified,
    }


def dispatch_signal_lifecycle(
    *,
    signal: Mapping[str, Any],
    previous_signal: Mapping[str, Any] | None,
    mapping_store: TelegramSignalLifecycleStore,
    token: str,
    chat_id: str,
    thread_id: int | None,
    post: Callable[..., Any],
    rendered_at: Any,
) -> dict[str, Any]:
    signal_id = str(signal.get("signal_id") or "")
    if not signal_id:
        raise ValueError("TELEGRAM_SIGNAL_ID_MISSING")
    symbol = str(signal.get("symbol") or "").upper()
    if is_excluded_spot_symbol(symbol):
        return {
            "action": "NOOP_EXCLUDED_ASSET",
            "symbol": symbol,
            "public_signal_id": signal_id,
        }
    mapping = mapping_store.get(signal_id)
    display_signal = _with_public_identity(signal, mapping)

    if previous_signal is None:
        if mapping and _int(mapping.get("entry_message_id")) is not None:
            return {
                "action": "DEDUPLICATED_ENTRY",
                "entry_message_id": _int(mapping.get("entry_message_id")),
                "public_signal_id": mapping.get("public_signal_id"),
            }
        entry_text = format_signal_entry(display_signal, rendered_at=rendered_at)
        message_id = _send(
            token=token,
            chat_id=chat_id,
            thread_id=thread_id,
            text=entry_text,
            post=post,
        )
        mapping_store.put_entry(
            signal_id=signal_id,
            chat_id=chat_id,
            message_id=message_id,
            thread_id=thread_id,
            public_signal_id=_display_signal_id(display_signal),
            origin="MULTI_STRATEGY_LIFECYCLE_V2",
            entry_message_text=entry_text,
        )
        return {
            "action": "SEND_ENTRY",
            "entry_message_id": message_id,
            "public_signal_id": _display_signal_id(display_signal),
        }

    state = str(signal.get("state") or "").upper()
    previous_highest = int(previous_signal.get("highest_tp_hit") or 0)
    highest = int(signal.get("highest_tp_hit") or 0)
    mapping = mapping_store.get(signal_id)
    display_signal = _with_public_identity(signal, mapping)

    if state == "INVALID":
        if not mapping or _int(mapping.get("entry_message_id")) is None:
            raise RuntimeError("ENTRY_MESSAGE_ID_MISSING_FOR_INVALID")
        entry_text = format_invalid_entry_from_original(
            str(mapping.get("entry_message_text_original") or ""),
            display_signal,
            rendered_at=rendered_at,
        )
        actions: list[dict[str, Any]] = [
            {
                "role": "ENTRY",
                **_edit(
                    token=token,
                    chat_id=str(mapping.get("chat_id") or chat_id),
                    message_id=int(mapping["entry_message_id"]),
                    text=entry_text,
                    post=post,
                ),
            }
        ]
        update_id = _int(mapping.get("update_message_id"))
        if update_id is not None:
            actions.append(
                {
                    "role": "UPDATE",
                    **_edit(
                        token=token,
                        chat_id=str(mapping.get("chat_id") or chat_id),
                        message_id=update_id,
                        text=format_signal_update(display_signal, rendered_at=rendered_at),
                        post=post,
                    ),
                }
            )
        return {
            "action": "INVALID_EDIT_ENTRY",
            "entry_message_id": int(mapping["entry_message_id"]),
            "update_message_id": update_id,
            "public_signal_id": mapping.get("public_signal_id"),
            "actions": actions,
        }

    if highest <= previous_highest or highest <= 0:
        return {"action": "NOOP_NON_TP_TRANSITION"}

    if not mapping or _int(mapping.get("entry_message_id")) is None:
        raise RuntimeError("ENTRY_MESSAGE_ID_MISSING_FOR_TP_UPDATE")

    update_text = format_signal_update(display_signal, rendered_at=rendered_at)
    update_id = _int(mapping.get("update_message_id"))
    if update_id is None:
        update_id = _send(
            token=token,
            chat_id=str(mapping.get("chat_id") or chat_id),
            thread_id=(
                int(mapping["thread_id"])
                if mapping.get("thread_id") is not None
                else thread_id
            ),
            text=update_text,
            post=post,
        )
        mapping_store.put_update(
            signal_id=signal_id,
            chat_id=str(mapping.get("chat_id") or chat_id),
            message_id=update_id,
            thread_id=(
                int(mapping["thread_id"])
                if mapping.get("thread_id") is not None
                else thread_id
            ),
            public_signal_id=(
                str(mapping.get("public_signal_id"))
                if mapping.get("public_signal_id") else None
            ),
            origin="MULTI_STRATEGY_LIFECYCLE_V2",
        )
        return {
            "action": "SEND_UPDATE",
            "entry_message_id": int(mapping["entry_message_id"]),
            "update_message_id": update_id,
            "public_signal_id": mapping.get("public_signal_id"),
        }

    edited = _edit(
        token=token,
        chat_id=str(mapping.get("chat_id") or chat_id),
        message_id=update_id,
        text=update_text,
        post=post,
    )
    return {
        **edited,
        "transport_action": edited.get("action"),
        "action": "EDIT_UPDATE",
        "entry_message_id": int(mapping["entry_message_id"]),
        "update_message_id": update_id,
        "public_signal_id": mapping.get("public_signal_id"),
    }


__all__ = [
    "CONTRACT",
    "MODEL",
    "SCHEMA_VERSION",
    "TelegramSignalLifecycleStore",
    "dispatch_signal_lifecycle",
    "format_invalid_entry_from_original",
    "format_signal_entry",
    "format_signal_update",
]
