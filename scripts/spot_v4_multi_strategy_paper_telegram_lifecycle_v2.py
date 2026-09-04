#!/usr/bin/env python3
from __future__ import annotations

"""Presentation-only wrapper for Spot V4 Multi-Strategy Paper Lifecycle V1.

The base producer/settlement engine remains authoritative. This wrapper changes
only Telegram delivery semantics to the approved two-message contract:
Signal Entry + mutable Update Signal, with INVALID as the only event allowed to
edit Signal Entry.
"""

from datetime import UTC, datetime
import importlib.util
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
BASE_PATH = GIT_ROOT / "scripts" / "spot_v4_multi_strategy_paper_v1.py"
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1"
)
ACTIVATION_FILENAME = "telegram_lifecycle_v2_activation.json"
RUNTIME_PATCH = "SPOT_V4_TELEGRAM_INVALID_EDIT_ENTRY_V1"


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


_ORIGINAL_TELEGRAM_STORE = BASE.TelegramMessageStore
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
    signal_id = str(signal.get("signal_id") or "")
    existing = mapping.get(signal_id)
    decision_at = BASE.parse_timestamp(signal.get("decision_at"))
    if existing is None:
        # Never backfill Telegram notifications for signals admitted before this
        # presentation-only cutover. Existing exact mappings remain eligible for
        # future TP/INVALID edits.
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
            # Fill-only / non-TP transitions are silent; Entry stays immutable.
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
    # Base argparse/default state paths are preserved exactly.
    return int(BASE.main())


if __name__ == "__main__":
    raise SystemExit(main())
