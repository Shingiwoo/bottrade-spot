from __future__ import annotations

"""Single-message Telegram lifecycle V3 for Spot V4 paper signals.

Presentation/delivery only:
- one public SIAP ENTRY message per exact/public episode identity;
- READY creates/adopts that message once;
- TP1..TP10, RUNNER and INVALID/CLOSED edit the same entry_message_id;
- no update_message_id is ever created by V3;
- formatting is delegated to TELEGRAM_PRESENTATION_V2;
- Decision/Update packet construction remains read-only.

This module has no strategy, READY, entry, target, exit or execution authority.
"""

from typing import Any, Callable, Mapping

from screener_v33.config import is_excluded_spot_symbol
from screener_v33.spot_v4.telegram_presentation_v2 import render_ready_lifecycle
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (
    TelegramSignalLifecycleStore,
    _edit,
    _int,
    _send,
)

MODEL = "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3"
SCHEMA_VERSION = "3.0.0"
CONTRACT = "ONE_PUBLIC_EPISODE_ONE_READY_MESSAGE_EDIT_IN_PLACE_V1"


def _public_signal_id(
    signal: Mapping[str, Any],
    mapping: Mapping[str, Any] | None,
) -> str:
    if isinstance(mapping, Mapping) and mapping.get("public_signal_id"):
        return str(mapping["public_signal_id"])
    return str(signal.get("signal_id") or "-")


def _mapping_chat(
    mapping: Mapping[str, Any] | None,
    fallback: str,
) -> str:
    if isinstance(mapping, Mapping) and mapping.get("chat_id"):
        return str(mapping["chat_id"])
    return str(fallback)


def _mapping_thread(
    mapping: Mapping[str, Any] | None,
    fallback: int | None,
) -> int | None:
    if isinstance(mapping, Mapping) and mapping.get("thread_id") is not None:
        return int(mapping["thread_id"])
    return fallback


def dispatch_signal_lifecycle_v3(
    *,
    signal: Mapping[str, Any],
    previous_signal: Mapping[str, Any] | None,
    decision_packet: Mapping[str, Any],
    update_packet: Mapping[str, Any] | None,
    mapping_store: TelegramSignalLifecycleStore,
    token: str,
    chat_id: str,
    thread_id: int | None,
    post: Callable[..., Any],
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
    entry_id = _int(mapping.get("entry_message_id")) if mapping else None
    text = render_ready_lifecycle(decision_packet, update_packet)

    # First processing of the public episode.
    if previous_signal is None:
        if entry_id is None:
            message_id = _send(
                token=token,
                chat_id=chat_id,
                thread_id=thread_id,
                text=text,
                post=post,
            )
            mapping_store.put_entry(
                signal_id=signal_id,
                chat_id=chat_id,
                message_id=message_id,
                thread_id=thread_id,
                public_signal_id=signal_id,
                origin=MODEL,
                entry_message_text=text,
            )
            return {
                "action": "SEND_ENTRY_ONCE",
                "entry_message_id": message_id,
                "update_message_id": None,
                "public_signal_id": signal_id,
                "presentation_model": MODEL,
            }

        # Continuation can adopt a canonical READY message that was emitted by
        # the existing canonical presentation path. Migrate that exact message
        # in-place; never create a second card.
        edited = _edit(
            token=token,
            chat_id=_mapping_chat(mapping, chat_id),
            message_id=entry_id,
            text=text,
            post=post,
        )
        return {
            **edited,
            "action": "MIGRATE_EDIT_ENTRY",
            "entry_message_id": entry_id,
            "update_message_id": None,
            "public_signal_id": _public_signal_id(signal, mapping),
            "presentation_model": MODEL,
        }

    state = str(signal.get("state") or "").upper()
    previous_highest = int(previous_signal.get("highest_tp_hit") or 0)
    highest = int(signal.get("highest_tp_hit") or 0)
    previous_invalid = previous_signal.get("invalid_at")
    invalid_at = signal.get("invalid_at")

    material = (
        highest > previous_highest
        or (state == "INVALID" and invalid_at and invalid_at != previous_invalid)
        or state in {"TARGETS_REACHED", "CLOSED"}
    )
    if not material:
        return {
            "action": "NOOP_NON_MATERIAL_TRANSITION",
            "entry_message_id": entry_id,
            "update_message_id": None,
            "public_signal_id": _public_signal_id(signal, mapping),
        }
    if entry_id is None:
        raise RuntimeError("ENTRY_MESSAGE_ID_MISSING_FOR_LIFECYCLE_EDIT")

    edited = _edit(
        token=token,
        chat_id=_mapping_chat(mapping, chat_id),
        message_id=entry_id,
        text=text,
        post=post,
    )
    return {
        **edited,
        "action": "EDIT_ENTRY_LIFECYCLE",
        "entry_message_id": entry_id,
        "update_message_id": None,
        "public_signal_id": _public_signal_id(signal, mapping),
        "presentation_model": MODEL,
    }


__all__ = [
    "CONTRACT",
    "MODEL",
    "SCHEMA_VERSION",
    "TelegramSignalLifecycleStore",
    "dispatch_signal_lifecycle_v3",
]
