#!/usr/bin/env python3
from __future__ import annotations

"""Presentation-only wrapper for Spot V4 Multi-Strategy Paper Lifecycle V1.

The base producer/settlement engine remains authoritative. This wrapper changes
only Telegram delivery semantics to the approved two-message contract:
- Continuation V4 adopts the exact canonical SIAP ENTRY message already sent by
  the existing V4 Telegram presentation owner, preventing duplicate Entry;
- TP1 creates Update Signal; TP2..TP10 edit only Update Signal;
- INVALID is the only lifecycle event allowed to edit Signal Entry;
- Macro Scalp may send its own Entry when admitted because it has no separate
  canonical READY Telegram owner.
"""

from datetime import UTC, datetime
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
BASE_PATH = GIT_ROOT / "scripts" / "spot_v4_multi_strategy_paper_v1.py"
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1"
)
ACTIVATION_FILENAME = "telegram_lifecycle_v2_activation.json"
RUNTIME_PATCH = "SPOT_V4_TELEGRAM_INVALID_EDIT_ENTRY_V1"
CANONICAL_ENTRY_ORIGIN = "SPOT_V4_CANONICAL_TELEGRAM_PRESENTATION"
READY_FAMILY = "HM_SMC_CONFIRMED"
_SIGNAL_ID_RE = re.compile(r"(?:SIAP ENTRY|SPOT READY)\s+#([^\s]+)", re.IGNORECASE)


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


BASE = _load(BASE_PATH, "spot_v4_multi_strategy_paper_v1_base_for_telegram_v2")

from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (  # noqa: E402
    CONTRACT,
    MODEL as TELEGRAM_MODEL,
    TelegramSignalLifecycleStore,
    dispatch_signal_lifecycle,
)


BASE.TelegramMessageStore = TelegramSignalLifecycleStore


def _activation_path(mapping: TelegramSignalLifecycleStore) -> Path:
    return Path(mapping.path).parent / ACTIVATION_FILENAME


def _load_activation(mapping: TelegramSignalLifecycleStore) -> datetime:
    path = _activation_path(mapping)
    if not path.is_file():
        raise RuntimeError("TELEGRAM_LIFECYCLE_V2_ACTIVATION_MISSING")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("TELEGRAM_LIFECYCLE_V2_ACTIVATION_INVALID") from exc
    parsed = BASE.parse_timestamp(payload.get("cutover_at") if isinstance(payload, Mapping) else None)
    if parsed is None:
        raise RuntimeError("TELEGRAM_LIFECYCLE_V2_CUTOVER_INVALID")
    return parsed


def _canonical_state_path(mapping: TelegramSignalLifecycleStore) -> Path:
    explicit = str(os.environ.get("SPOT_V4_CANONICAL_TELEGRAM_STATE") or "").strip()
    if explicit:
        return Path(explicit)
    # state_root/telegram_messages.json -> runtime/research/state_root -> runtime
    try:
        runtime_root = Path(mapping.path).parents[2]
    except IndexError as exc:
        raise RuntimeError("CANONICAL_TELEGRAM_RUNTIME_ROOT_UNRESOLVED") from exc
    return runtime_root / "paper" / "telegram_delivery_v4.json"


def _json(path: Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _public_signal_id(message_text: Any) -> str | None:
    match = _SIGNAL_ID_RE.search(str(message_text or ""))
    return match.group(1).strip() if match else None


def _canonical_entry_for_continuation(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramSignalLifecycleStore,
) -> dict[str, Any] | None:
    if str(signal.get("strategy_id") or "").upper() != "CONTINUATION_V4":
        return None
    generation_id = str(signal.get("generation_id") or signal.get("source_identity") or "")
    symbol = str(signal.get("symbol") or "").upper()
    if not generation_id or not symbol:
        raise RuntimeError("CONTINUATION_CANONICAL_ENTRY_IDENTITY_INCOMPLETE")

    state = _json(_canonical_state_path(mapping), {})
    active = state.get("active_messages") if isinstance(state, Mapping) else None
    if not isinstance(active, Mapping):
        return None

    matches: list[dict[str, Any]] = []
    for value in active.values():
        if not isinstance(value, Mapping):
            continue
        family = str(value.get("family") or "").upper()
        row_symbol = str(value.get("symbol") or "").upper()
        material = value.get("material") if isinstance(value.get("material"), Mapping) else {}
        material_generation = str(material.get("v4_generation_id") or "")
        message_id = value.get("message_id")
        if (
            family == READY_FAMILY
            and row_symbol == symbol
            and material_generation == generation_id
            and message_id is not None
        ):
            matches.append(dict(value))

    if len(matches) > 1:
        raise RuntimeError("CANONICAL_ENTRY_MAPPING_AMBIGUOUS")
    if not matches:
        return None
    row = matches[0]
    public_id = _public_signal_id(row.get("message_text"))
    if public_id is None:
        raise RuntimeError("CANONICAL_PUBLIC_SIGNAL_ID_MISSING")
    return {
        "chat_id": str(row.get("chat_id") or ""),
        "thread_id": int(row["thread_id"]) if row.get("thread_id") is not None else None,
        "message_id": int(row["message_id"]),
        "public_signal_id": public_id,
        "generation_id": generation_id,
        "symbol": symbol,
    }


def _ensure_continuation_entry_mapping(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramSignalLifecycleStore,
) -> dict[str, Any] | None:
    if str(signal.get("strategy_id") or "").upper() != "CONTINUATION_V4":
        return mapping.get(str(signal.get("signal_id") or ""))
    signal_id = str(signal.get("signal_id") or "")
    existing = mapping.get(signal_id)
    canonical = _canonical_entry_for_continuation(signal, mapping=mapping)
    if canonical is None:
        return existing
    if existing and existing.get("entry_message_id") is not None:
        if int(existing["entry_message_id"]) != int(canonical["message_id"]):
            raise RuntimeError("CANONICAL_ENTRY_BINDING_DRIFT")
        if (
            existing.get("public_signal_id")
            and str(existing["public_signal_id"]) != str(canonical["public_signal_id"])
        ):
            raise RuntimeError("CANONICAL_PUBLIC_SIGNAL_ID_DRIFT")
        return existing
    return mapping.adopt_entry(
        signal_id=signal_id,
        chat_id=canonical["chat_id"],
        message_id=canonical["message_id"],
        thread_id=canonical["thread_id"],
        public_signal_id=canonical["public_signal_id"],
        origin=CANONICAL_ENTRY_ORIGIN,
    )


def _notify(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramSignalLifecycleStore,
    now: datetime,
) -> dict[str, Any]:
    enabled, token, chat, thread = BASE._telegram_route()
    if not enabled:
        return {"status": "DISABLED", "telegram_contract": CONTRACT}
    if not token or not chat:
        return {"status": "ROUTE_NOT_CONFIGURED", "telegram_contract": CONTRACT}

    cutover = _load_activation(mapping)
    strategy = str(signal.get("strategy_id") or "").upper()
    signal_id = str(signal.get("signal_id") or "")
    existing = _ensure_continuation_entry_mapping(signal, mapping=mapping)
    decision_at = BASE.parse_timestamp(signal.get("decision_at"))

    if strategy == "CONTINUATION_V4" and (
        existing is None or existing.get("entry_message_id") is None
    ):
        # Canonical V4 is the sole Entry sender for Continuation. Never send a
        # duplicate from this lifecycle if its exact canonical message has not
        # appeared yet; future lifecycle transitions retry exact adoption.
        return {
            "status": "PASS",
            "action": "WAIT_CANONICAL_ENTRY_BINDING",
            "telegram_contract": CONTRACT,
        }

    if existing is None:
        # Macro Scalp (or another future admitted strategy without a separate
        # canonical Entry owner) may send Entry only for post-cutover signals.
        if decision_at is None or decision_at < cutover:
            return {
                "status": "PASS",
                "action": "NOOP_PRE_CUTOVER_UNMAPPED_SIGNAL",
                "telegram_contract": CONTRACT,
            }
        previous_signal = None
    else:
        state = str(signal.get("state") or "").upper()
        highest = int(signal.get("highest_tp_hit") or 0)
        if state == "INVALID":
            previous_signal = {"highest_tp_hit": highest}
        elif state == "TARGETS_REACHED" or (state.startswith("TP") and state.endswith("_HIT")):
            previous_signal = {"highest_tp_hit": max(0, highest - 1)}
        else:
            previous_signal = {"highest_tp_hit": highest}

    result = dispatch_signal_lifecycle(
        signal=signal,
        previous_signal=previous_signal,
        mapping_store=mapping,
        token=token,
        chat_id=chat,
        thread_id=thread,
        post=BASE.requests.post,
        rendered_at=now,
    )
    return {
        "status": "PASS",
        "telegram_contract": CONTRACT,
        "telegram_model": TELEGRAM_MODEL,
        "runtime_patch": RUNTIME_PATCH,
        **result,
    }


BASE._notify = _notify


def main() -> int:
    return int(BASE.main())


if __name__ == "__main__":
    raise SystemExit(main())
