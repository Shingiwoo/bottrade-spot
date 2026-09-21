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
from screener_v33.spot_v4.telegram_presentation_v2 import (
    MODEL as PRESENTATION_REVISION,
    render_ready_lifecycle,
)
from screener_v33.spot_v4.telegram_public_signal_id_v1 import (
    PublicSignalIdStore,
    is_short_public_id,
)
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (
    TelegramSignalLifecycleStore,
    _edit,
    _int,
    _send,
)

MODEL = "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3_3"
SCHEMA_VERSION = "3.3.0"
CONTRACT = "ONE_PUBLIC_EPISODE_ONE_READY_MESSAGE_EDIT_IN_PLACE_BF_STYLE_V1"
_CLEAR_INLINE_KEYBOARD = {"inline_keyboard": []}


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


def _desired_public_signal_id(
    *,
    signal: Mapping[str, Any],
    mapping: Mapping[str, Any] | None,
    mapping_store: TelegramSignalLifecycleStore,
    supplied_public_signal_id: str | None,
) -> str:
    existing = str((mapping or {}).get("public_signal_id") or "")
    if is_short_public_id(existing):
        if supplied_public_signal_id and existing != str(supplied_public_signal_id):
            raise RuntimeError("TELEGRAM_PUBLIC_SIGNAL_ID_REGISTRY_DRIFT")
        return existing

    if supplied_public_signal_id:
        desired = str(supplied_public_signal_id)
        if not is_short_public_id(desired):
            raise ValueError("TELEGRAM_PUBLIC_SIGNAL_ID_FORMAT_INVALID")
        return desired

    store = PublicSignalIdStore(
        mapping_store.path.parent / "public_signal_ids_v1.json"
    )
    return store.ensure(
        str(signal.get("signal_id") or ""),
        assigned_at=signal.get("decision_at"),
        symbol=signal.get("symbol"),
        strategy_id=signal.get("strategy_id"),
    )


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
    canonical_public_signal_id: str | None = None,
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
    presentation_refresh = bool(
        isinstance(mapping, Mapping)
        and entry_id is not None
        and is_short_public_id(str(mapping.get("public_signal_id") or ""))
        and str(mapping.get("presentation_revision") or "")
        != PRESENTATION_REVISION
    )

    state = str(signal.get("state") or "").upper()
    lifecycle_material = False
    if previous_signal is not None:
        previous_highest = int(previous_signal.get("highest_tp_hit") or 0)
        highest = int(signal.get("highest_tp_hit") or 0)
        previous_invalid = previous_signal.get("invalid_at")
        invalid_at = signal.get("invalid_at")
        lifecycle_material = (
            highest > previous_highest
            or (state == "INVALID" and invalid_at and invalid_at != previous_invalid)
            or state in {"TARGETS_REACHED", "CLOSED"}
        )
        if not (lifecycle_material or presentation_refresh):
            return {
                "action": "NOOP_NON_MATERIAL_TRANSITION",
                "entry_message_id": entry_id,
                "update_message_id": None,
                "public_signal_id": _public_signal_id(signal, mapping),
            }

    public_signal_id = _desired_public_signal_id(
        signal=signal,
        mapping=mapping,
        mapping_store=mapping_store,
        supplied_public_signal_id=canonical_public_signal_id,
    )
    text = render_ready_lifecycle(
        decision_packet,
        update_packet,
        public_signal_id=public_signal_id,
    )
    if previous_signal is None:
        if entry_id is None:
            message_id = _send(
                token=token,
                chat_id=chat_id,
                thread_id=thread_id,
                text=text,
                post=post,
                parse_mode="HTML",
            )
            mapping_store.put_entry(
                signal_id=signal_id,
                chat_id=chat_id,
                message_id=message_id,
                thread_id=thread_id,
                public_signal_id=public_signal_id,
                origin=MODEL,
                entry_message_text=text,
            )
            return {
                "action": "SEND_ENTRY_ONCE",
                "entry_message_id": message_id,
                "update_message_id": None,
                "public_signal_id": public_signal_id,
                "presentation_model": MODEL,
                "copy_keyboard": False,
                "presentation_style": "BF_HTML_CODE_V1",
                "presentation_revision": PRESENTATION_REVISION,
            }

        edited = _edit(
            token=token,
            chat_id=_mapping_chat(mapping, chat_id),
            message_id=entry_id,
            text=text,
            post=post,
            reply_markup=_CLEAR_INLINE_KEYBOARD,
            parse_mode="HTML",
        )
        mapping_store.set_public_signal_id(
            signal_id=signal_id,
            public_signal_id=public_signal_id,
            origin=MODEL,
        )
        return {
            **edited,
            "action": "MIGRATE_EDIT_ENTRY",
            "entry_message_id": entry_id,
            "update_message_id": None,
            "public_signal_id": public_signal_id,
            "presentation_model": MODEL,
            "copy_keyboard": False,
            "presentation_style": "BF_HTML_CODE_V1",
            "presentation_revision": PRESENTATION_REVISION,
        }

    if entry_id is None:
        raise RuntimeError("ENTRY_MESSAGE_ID_MISSING_FOR_LIFECYCLE_EDIT")

    edited = _edit(
        token=token,
        chat_id=_mapping_chat(mapping, chat_id),
        message_id=entry_id,
        text=text,
        post=post,
        reply_markup=_CLEAR_INLINE_KEYBOARD,
        parse_mode="HTML",
    )
    mapping_store.set_public_signal_id(
        signal_id=signal_id,
        public_signal_id=public_signal_id,
        origin=MODEL,
    )
    return {
        **edited,
        "action": (
            "EDIT_ENTRY_PRESENTATION_REFRESH"
            if presentation_refresh and not lifecycle_material
            else "EDIT_ENTRY_LIFECYCLE"
        ),
        "entry_message_id": entry_id,
        "update_message_id": None,
        "public_signal_id": public_signal_id,
        "presentation_model": MODEL,
        "presentation_revision": PRESENTATION_REVISION,
        "copy_keyboard": False,
    }


__all__ = [
    "CONTRACT",
    "MODEL",
    "PRESENTATION_REVISION",
    "SCHEMA_VERSION",
    "TelegramSignalLifecycleStore",
    "dispatch_signal_lifecycle_v3",
]
