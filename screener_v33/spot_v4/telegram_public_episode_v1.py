from __future__ import annotations

"""Public Telegram episode arbitration for Spot V4 multi-strategy paper.

Internal paper signals remain strategy-aware and independent. This module is
presentation-only: when multiple LONG strategies overlap on the same symbol,
they share one public Entry message and one public Update message.

Public ownership is chronological, not strategy-priority based:
- the first Telegram Entry actually published owns the public episode;
- later overlapping strategies become aliases while that owner remains alive;
- once the public owner is INVALID/CLOSED the episode is released;
- a fresh signal decided after that terminal time may open a new public episode.
"""

from datetime import datetime
from typing import Any, Mapping

MODEL = "SPOT_V4_TELEGRAM_PUBLIC_EPISODE_V1"
SCHEMA_VERSION = "1.1.0"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return datetime.fromisoformat(text)
    except ValueError:
        return None


def _entry_id(row: Mapping[str, Any] | None) -> int | None:
    if not isinstance(row, Mapping):
        return None
    value = row.get("entry_message_id")
    try:
        return int(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def episode_key(*, symbol: str, entry_message_id: int) -> str:
    return f"{str(symbol).upper()}|LONG|{int(entry_message_id)}"


def overlaps_at_decision(
    incoming: Mapping[str, Any],
    sibling: Mapping[str, Any],
) -> bool:
    """True only when sibling owner was alive at incoming decision time."""
    if str(incoming.get("symbol") or "").upper() != str(sibling.get("symbol") or "").upper():
        return False
    incoming_at = _ts(incoming.get("decision_at"))
    sibling_at = _ts(sibling.get("decision_at"))
    if incoming_at is None or sibling_at is None or sibling_at > incoming_at:
        return False
    invalid_at = _ts(sibling.get("invalid_at"))
    if invalid_at is not None and incoming_at > invalid_at:
        return False
    return True


def _public_entry_owner_id(signal_id: str, mapping: Mapping[str, Any]) -> str:
    return str(mapping.get("public_entry_owner_signal_id") or signal_id)


def select_entry_owner(
    *,
    incoming: Mapping[str, Any],
    signals_by_id: Mapping[str, Mapping[str, Any]],
    mapping_payload: Mapping[str, Mapping[str, Any]],
) -> tuple[str, dict[str, Any]] | None:
    """Choose the first-published overlapping public Entry.

    Telegram ``message_id`` is the authoritative publication order inside the
    same chat. Strategy family has no priority. Aliases are resolved back to
    their public Entry owner so a still-open alias cannot resurrect an episode
    whose owner has already become terminal.
    """
    incoming_id = str(incoming.get("signal_id") or "")
    matches: dict[str, tuple[int, datetime, str, dict[str, Any]]] = {}

    for signal_id, raw_mapping in mapping_payload.items():
        if str(signal_id) == incoming_id or not isinstance(raw_mapping, Mapping):
            continue

        owner_signal_id = _public_entry_owner_id(str(signal_id), raw_mapping)
        owner_mapping_raw = mapping_payload.get(owner_signal_id)
        owner_mapping = (
            dict(owner_mapping_raw)
            if isinstance(owner_mapping_raw, Mapping)
            else dict(raw_mapping)
        )
        owner_signal = signals_by_id.get(owner_signal_id)
        owner_entry_id = _entry_id(owner_mapping)
        if owner_entry_id is None or not isinstance(owner_signal, Mapping):
            continue
        if owner_mapping.get("public_episode_closed_at"):
            continue
        if not overlaps_at_decision(incoming, owner_signal):
            continue

        owner_at = _ts(owner_signal.get("decision_at"))
        if owner_at is None:
            continue
        key = str(
            owner_mapping.get("public_episode_key")
            or episode_key(
                symbol=str(owner_signal.get("symbol") or incoming.get("symbol") or ""),
                entry_message_id=owner_entry_id,
            )
        )
        candidate = (owner_entry_id, owner_at, owner_signal_id, owner_mapping)
        current = matches.get(key)
        if current is None or candidate[:2] < current[:2]:
            matches[key] = candidate

    if not matches:
        return None

    ordered = sorted(matches.values(), key=lambda item: (item[0], item[1], item[2]))
    _message_id, _at, signal_id, mapping = ordered[0]
    return signal_id, mapping


def bind_alias(
    *,
    incoming: Mapping[str, Any],
    owner_signal_id: str,
    owner_mapping: Mapping[str, Any],
    mapping_payload: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    signal_id = str(incoming.get("signal_id") or "")
    symbol = str(incoming.get("symbol") or "").upper()
    entry_id = _entry_id(owner_mapping)
    if not signal_id or not symbol or entry_id is None:
        raise ValueError("PUBLIC_EPISODE_ALIAS_IDENTITY_INCOMPLETE")

    payload = {str(k): dict(v) for k, v in mapping_payload.items() if isinstance(v, Mapping)}
    key = str(owner_mapping.get("public_episode_key") or episode_key(symbol=symbol, entry_message_id=entry_id))

    owner = dict(payload.get(str(owner_signal_id)) or owner_mapping)
    owner.update({
        "public_episode_model": MODEL,
        "public_episode_key": key,
        "public_entry_owner_signal_id": str(owner_signal_id),
        "symbol": symbol,
    })
    owner.pop("public_episode_closed_at", None)
    owner.pop("public_episode_close_reason", None)
    payload[str(owner_signal_id)] = owner

    alias = dict(payload.get(signal_id) or {})
    alias.update({
        "schema_version": owner_mapping.get("schema_version") or "2.0.0",
        "model": owner_mapping.get("model") or "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V2",
        "contract": owner_mapping.get("contract"),
        "chat_id": str(owner_mapping.get("chat_id") or ""),
        "thread_id": owner_mapping.get("thread_id"),
        "entry_message_id": entry_id,
        "entry_message_text_original": owner_mapping.get("entry_message_text_original"),
        "entry_origin": "PUBLIC_EPISODE_ALIAS_V1",
        # Keep the strategy's own public id for Update formatting. The Entry
        # text itself is immutable text from the first-published owner message.
        "public_signal_id": signal_id,
        "public_episode_model": MODEL,
        "public_episode_key": key,
        "public_entry_owner_signal_id": str(owner_signal_id),
        "symbol": symbol,
        "strategy_id": str(incoming.get("strategy_id") or ""),
    })
    alias.pop("public_episode_closed_at", None)
    alias.pop("public_episode_close_reason", None)
    if owner_mapping.get("update_message_id") is not None:
        alias["update_message_id"] = int(owner_mapping["update_message_id"])
        alias["public_update_owner_signal_id"] = str(
            owner_mapping.get("public_update_owner_signal_id") or owner_signal_id
        )
    payload[signal_id] = alias
    return payload


def episode_members(
    mapping_payload: Mapping[str, Mapping[str, Any]],
    public_episode_key: str,
) -> dict[str, dict[str, Any]]:
    return {
        str(signal_id): dict(row)
        for signal_id, row in mapping_payload.items()
        if isinstance(row, Mapping) and str(row.get("public_episode_key") or "") == str(public_episode_key)
    }


def entry_owner(
    mapping_payload: Mapping[str, Mapping[str, Any]],
    public_episode_key: str,
) -> str | None:
    owners = {
        str(row.get("public_entry_owner_signal_id"))
        for row in episode_members(mapping_payload, public_episode_key).values()
        if row.get("public_entry_owner_signal_id")
    }
    if len(owners) > 1:
        raise RuntimeError("PUBLIC_EPISODE_ENTRY_OWNER_AMBIGUOUS")
    return next(iter(owners)) if owners else None


def update_owner(
    mapping_payload: Mapping[str, Mapping[str, Any]],
    public_episode_key: str,
) -> str | None:
    owners = {
        str(row.get("public_update_owner_signal_id"))
        for row in episode_members(mapping_payload, public_episode_key).values()
        if row.get("public_update_owner_signal_id")
    }
    if len(owners) > 1:
        raise RuntimeError("PUBLIC_EPISODE_UPDATE_OWNER_AMBIGUOUS")
    return next(iter(owners)) if owners else None


def lifecycle_owner(
    mapping_payload: Mapping[str, Mapping[str, Any]],
    public_episode_key: str,
) -> str | None:
    """The first-published Entry owner owns public terminal lifecycle."""
    return entry_owner(mapping_payload, public_episode_key)


def propagate_update_owner(
    *,
    mapping_payload: Mapping[str, Mapping[str, Any]],
    public_episode_key: str,
    owner_signal_id: str,
    update_message_id: int,
) -> dict[str, Any]:
    payload = {str(k): dict(v) for k, v in mapping_payload.items() if isinstance(v, Mapping)}
    members = episode_members(payload, public_episode_key)
    for signal_id in members:
        row = dict(payload[signal_id])
        row["update_message_id"] = int(update_message_id)
        row["public_update_owner_signal_id"] = str(owner_signal_id)
        payload[signal_id] = row
    return payload


def close_public_episode(
    *,
    mapping_payload: Mapping[str, Mapping[str, Any]],
    public_episode_key: str,
    closed_at: Any,
    reason: str = "PUBLIC_ENTRY_OWNER_TERMINAL",
) -> dict[str, Any]:
    """Close only this public episode; internal paper signals stay untouched."""
    payload = {str(k): dict(v) for k, v in mapping_payload.items() if isinstance(v, Mapping)}
    for signal_id in episode_members(payload, public_episode_key):
        row = dict(payload[signal_id])
        row["public_episode_closed_at"] = str(closed_at or "")
        row["public_episode_close_reason"] = str(reason)
        payload[signal_id] = row
    return payload


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "bind_alias",
    "close_public_episode",
    "entry_owner",
    "episode_key",
    "episode_members",
    "lifecycle_owner",
    "overlaps_at_decision",
    "propagate_update_owner",
    "select_entry_owner",
    "update_owner",
]
