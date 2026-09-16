#!/usr/bin/env python3
from __future__ import annotations

"""Telegram Lifecycle V2 owner for Spot V4 Multi-Strategy Paper.

The base producer/settlement engine remains authoritative. This wrapper changes
only Telegram delivery semantics:
- Continuation V4 adopts the exact canonical SIAP ENTRY message already sent by
  the existing V4 Telegram presentation owner, preventing duplicate Entry;
- Macro Scalp and future admitted strategies reuse the canonical HM SMC
  CONFIRMED Telegram route when no explicit Multi-Strategy route is configured;
- TP1 creates Update Signal; TP2..TP10 edit only Update Signal;
- INVALID is the only lifecycle event allowed to edit Signal Entry;
- INVALID preserves the exact original Entry presentation;
- delivery acknowledgement is persisted so failed TP/INVALID delivery can be
  retried on a later cycle without changing paper settlement;
- all user-facing timestamps are rendered in WIB by presentation modules;
  internal logs/evidence retain their existing timestamp semantics.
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
RUNTIME_PATCH = "SPOT_V4_TELEGRAM_LIFECYCLE_V2_FINAL_V1"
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

from screener_v33 import high_mover_telegram as hm  # noqa: E402
from screener_v33.config import is_excluded_spot_symbol  # noqa: E402
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (  # noqa: E402
    CONTRACT,
    MODEL as TELEGRAM_MODEL,
    TelegramSignalLifecycleStore,
    dispatch_signal_lifecycle,
)


BASE.TelegramMessageStore = TelegramSignalLifecycleStore
ORIGINAL_RUN_CYCLE = BASE.run_cycle
ORIGINAL_PRINT_COMPACT = BASE.print_compact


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
    message_text = str(row.get("message_text") or "")
    public_id = _public_signal_id(message_text)
    if public_id is None:
        raise RuntimeError("CANONICAL_PUBLIC_SIGNAL_ID_MISSING")
    return {
        "chat_id": str(row.get("chat_id") or ""),
        "thread_id": int(row["thread_id"]) if row.get("thread_id") is not None else None,
        "message_id": int(row["message_id"]),
        "message_text": message_text,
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
        if not existing.get("entry_message_text_original") and canonical.get("message_text"):
            mapping.adopt_entry(
                signal_id=signal_id,
                chat_id=canonical["chat_id"],
                message_id=canonical["message_id"],
                thread_id=canonical["thread_id"],
                public_signal_id=canonical["public_signal_id"],
                origin=CANONICAL_ENTRY_ORIGIN,
                entry_message_text=canonical["message_text"],
            )
            existing = mapping.get(signal_id)
        return existing
    return mapping.adopt_entry(
        signal_id=signal_id,
        chat_id=canonical["chat_id"],
        message_id=canonical["message_id"],
        thread_id=canonical["thread_id"],
        public_signal_id=canonical["public_signal_id"],
        origin=CANONICAL_ENTRY_ORIGIN,
        entry_message_text=canonical["message_text"],
    )


def _telegram_route() -> tuple[bool, str, str, int | None, str]:
    enabled, token, chat, thread = BASE._telegram_route()
    if not enabled:
        return False, "", "", None, "DISABLED"
    if token and chat:
        return True, token, chat, thread, "MULTI_STRATEGY_EXPLICIT_OR_GENERIC"
    canonical_token, canonical_chat, canonical_thread = hm.route_for_family(READY_FAMILY)
    if canonical_token and canonical_chat:
        return True, canonical_token, canonical_chat, canonical_thread, "CANONICAL_HM_SMC_CONFIRMED"
    raise RuntimeError("TELEGRAM_ROUTE_NOT_CONFIGURED")


def _mapping_payload(mapping: TelegramSignalLifecycleStore) -> dict[str, Any]:
    raw = _json(Path(mapping.path), {})
    return dict(raw) if isinstance(raw, Mapping) else {}


def _mark_delivery_ack(
    mapping: TelegramSignalLifecycleStore,
    signal: Mapping[str, Any],
    *,
    result: Mapping[str, Any],
    now: datetime,
    route_source: str,
) -> None:
    signal_id = str(signal.get("signal_id") or "")
    if not signal_id:
        return
    payload = _mapping_payload(mapping)
    row = payload.get(signal_id)
    if not isinstance(row, Mapping):
        return
    updated = dict(row)
    updated.update({
        "last_delivered_state": str(signal.get("state") or ""),
        "last_delivered_highest_tp_hit": int(signal.get("highest_tp_hit") or 0),
        "last_delivered_invalid_at": signal.get("invalid_at"),
        "last_delivery_action": result.get("action"),
        "last_delivery_at": BASE.utc_iso(now),
        "route_source": route_source,
        "telegram_timezone": "Asia/Jakarta",
    })
    payload[signal_id] = updated
    BASE._atomic_json(Path(mapping.path), payload)


def _notify(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramSignalLifecycleStore,
    now: datetime,
) -> dict[str, Any]:
    symbol = str(signal.get("symbol") or "").upper()
    if is_excluded_spot_symbol(symbol):
        return {
            "status": "PASS",
            "action": "NOOP_EXCLUDED_ASSET",
            "symbol": symbol,
            "telegram_contract": CONTRACT,
        }
    enabled, token, chat, thread, route_source = _telegram_route()
    if not enabled:
        return {"status": "DISABLED", "telegram_contract": CONTRACT}

    cutover = _load_activation(mapping)
    strategy = str(signal.get("strategy_id") or "").upper()
    existing = _ensure_continuation_entry_mapping(signal, mapping=mapping)
    decision_at = BASE.parse_timestamp(signal.get("decision_at"))
    state = str(signal.get("state") or "").upper()
    highest = int(signal.get("highest_tp_hit") or 0)

    if strategy == "CONTINUATION_V4" and (
        existing is None or existing.get("entry_message_id") is None
    ):
        return {
            "status": "PASS",
            "action": "WAIT_CANONICAL_ENTRY_BINDING",
            "telegram_contract": CONTRACT,
            "route_source": route_source,
        }

    if existing is None:
        if decision_at is None or decision_at < cutover:
            return {
                "status": "PASS",
                "action": "NOOP_PRE_CUTOVER_UNMAPPED_SIGNAL",
                "telegram_contract": CONTRACT,
                "route_source": route_source,
            }
        if state == "INVALID":
            raise RuntimeError("UNMAPPED_TERMINAL_DELIVERY")
        previous_signal = None
    else:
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

    if result.get("action") == "SEND_ENTRY" and highest > 0:
        follow_up = dispatch_signal_lifecycle(
            signal=signal,
            previous_signal={"highest_tp_hit": max(0, highest - 1)},
            mapping_store=mapping,
            token=token,
            chat_id=chat,
            thread_id=thread,
            post=BASE.requests.post,
            rendered_at=now,
        )
        result = {
            "action": "SEND_ENTRY_AND_UPDATE",
            "entry_message_id": follow_up.get("entry_message_id") or result.get("entry_message_id"),
            "update_message_id": follow_up.get("update_message_id"),
            "entry_action": "SEND_ENTRY",
            "update_action": follow_up.get("action"),
            "public_signal_id": follow_up.get("public_signal_id") or result.get("public_signal_id"),
        }

    full = {
        "status": "PASS",
        "telegram_contract": CONTRACT,
        "telegram_model": TELEGRAM_MODEL,
        "runtime_patch": RUNTIME_PATCH,
        "route_source": route_source,
        "telegram_timezone": "Asia/Jakarta",
        **result,
    }
    _mark_delivery_ack(mapping, signal, result=full, now=now, route_source=route_source)
    return full


BASE._notify = _notify


def _delivery_needs_retry(signal: Mapping[str, Any], mapping: Mapping[str, Any] | None) -> bool:
    state = str(signal.get("state") or "").upper()
    highest = int(signal.get("highest_tp_hit") or 0)
    if mapping is None or mapping.get("entry_message_id") is None:
        return True
    delivered_highest = int(mapping.get("last_delivered_highest_tp_hit") or 0)
    delivered_invalid = mapping.get("last_delivered_invalid_at")
    if state == "INVALID":
        return bool(signal.get("invalid_at")) and str(delivered_invalid or "") != str(signal.get("invalid_at") or "")
    return highest > delivered_highest


def _terminal_continuation_reused_canonical_entry(
    signal: Mapping[str, Any],
    *,
    mapping: TelegramSignalLifecycleStore,
) -> dict[str, Any] | None:
    """Return collision evidence when a terminal Continuation canonical Entry was reused.

    Canonical V4 presentation is keyed by discovery episode, so a later
    generation can legitimately edit/reuse the same Telegram message_id. A
    terminal retry from an older generation must never edit that shared/reused
    message. Same-symbol reuse is therefore a safe observable NOOP; cross-symbol
    reuse remains a hard integrity error.
    """
    if str(signal.get("strategy_id") or "").upper() != "CONTINUATION_V4":
        return None
    if str(signal.get("state") or "").upper() != "INVALID":
        return None

    canonical = _canonical_entry_for_continuation(signal, mapping=mapping)
    if canonical is None or canonical.get("message_id") is None:
        return None

    signal_id = str(signal.get("signal_id") or "")
    symbol = str(signal.get("symbol") or "").upper()
    message_id = int(canonical["message_id"])
    payload = _mapping_payload(mapping)
    owners: list[str] = []
    owner_signals = {
        str(row.get("signal_id") or ""): dict(row)
        for row in BASE.SignalStore(Path(mapping.path).parent).all()
        if isinstance(row, Mapping) and str(row.get("signal_id") or "")
    }

    for other_signal_id, row in payload.items():
        if str(other_signal_id) == signal_id or not isinstance(row, Mapping):
            continue
        try:
            other_entry_id = int(row.get("entry_message_id")) if row.get("entry_message_id") is not None else None
        except (TypeError, ValueError):
            other_entry_id = None
        if other_entry_id != message_id:
            continue

        owner_signal = owner_signals.get(str(other_signal_id))
        other_symbol = str(
            row.get("symbol")
            or (owner_signal or {}).get("symbol")
            or ""
        ).upper()
        if not other_symbol:
            raise RuntimeError("CANONICAL_REUSED_ENTRY_OWNER_SYMBOL_MISSING")
        if other_symbol != symbol:
            raise RuntimeError("CANONICAL_ENTRY_MESSAGE_CROSS_SYMBOL_COLLISION")
        owners.append(str(other_signal_id))

    if not owners:
        return None
    return {
        "symbol": symbol,
        "message_id": message_id,
        "owner_signal_ids": sorted(set(owners)),
        "public_signal_id": canonical.get("public_signal_id"),
    }


def _retry_pending_delivery(*, state_root: Path, now: datetime) -> dict[str, Any]:
    mapping = TelegramSignalLifecycleStore(state_root / "telegram_messages.json")
    store = BASE.SignalStore(state_root)
    cutover = _load_activation(mapping)
    result = {
        "attempted": 0,
        "recovered": 0,
        "waiting_canonical": 0,
        "pre_cutover_skipped": 0,
        "unmapped_terminal": 0,
        "terminal_canonical_recovery_attempted": 0,
        "terminal_waiting_canonical": 0,
        "terminal_canonical_message_reused_noop": 0,
        "terminal_canonical_message_reused_samples": [],
        "errors": [],
    }
    for signal in store.all():
        signal_id = str(signal.get("signal_id") or "")
        symbol = str(signal.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            continue
        current_mapping = mapping.get(signal_id) if signal_id else None
        if not _delivery_needs_retry(signal, current_mapping):
            continue
        state = str(signal.get("state") or "").upper()
        strategy = str(signal.get("strategy_id") or "").upper()
        decision_at = BASE.parse_timestamp(signal.get("decision_at"))
        if current_mapping is None and (decision_at is None or decision_at < cutover):
            result["pre_cutover_skipped"] += 1
            continue
        if current_mapping is None and state == "INVALID":
            if strategy != "CONTINUATION_V4":
                result["unmapped_terminal"] += 1
                result["errors"].append({
                    "signal_id": signal_id,
                    "strategy_id": signal.get("strategy_id"),
                    "error": "UNMAPPED_TERMINAL_DELIVERY",
                })
                continue
            result["terminal_canonical_recovery_attempted"] += 1
        result["attempted"] += 1
        try:
            delivery = _notify(signal, mapping=mapping, now=now)
            action = str(delivery.get("action") or "")
            if action == "WAIT_CANONICAL_ENTRY_BINDING":
                result["waiting_canonical"] += 1
                if current_mapping is None and state == "INVALID" and strategy == "CONTINUATION_V4":
                    result["terminal_waiting_canonical"] += 1
            elif action == "NOOP_PRE_CUTOVER_UNMAPPED_SIGNAL":
                result["pre_cutover_skipped"] += 1
            else:
                result["recovered"] += 1
        except Exception as exc:
            if (
                current_mapping is None
                and state == "INVALID"
                and strategy == "CONTINUATION_V4"
                and isinstance(exc, RuntimeError)
                and str(exc) == "TELEGRAM_ENTRY_MESSAGE_ALREADY_BOUND_TO_OTHER_SIGNAL"
            ):
                try:
                    reuse = _terminal_continuation_reused_canonical_entry(signal, mapping=mapping)
                except Exception as reuse_exc:
                    result["errors"].append({
                        "signal_id": signal_id,
                        "strategy_id": signal.get("strategy_id"),
                        "error": f"{type(reuse_exc).__name__}:{reuse_exc}",
                    })
                    continue
                if reuse is not None:
                    result["terminal_canonical_message_reused_noop"] += 1
                    samples = result["terminal_canonical_message_reused_samples"]
                    if len(samples) < 10:
                        samples.append({"signal_id": signal_id, **reuse})
                    continue
            result["errors"].append({
                "signal_id": signal_id,
                "strategy_id": signal.get("strategy_id"),
                "error": f"{type(exc).__name__}:{exc}",
            })
    result["error_count"] = len(result["errors"])
    return result


def run_cycle_with_telegram_lifecycle_v2(**kwargs: Any) -> dict[str, Any]:
    summary = dict(ORIGINAL_RUN_CYCLE(**kwargs))
    state_root = Path(kwargs.get("state_root") or DEFAULT_STATE_ROOT)
    now = kwargs.get("observed_at") or datetime.now(UTC)
    retry = _retry_pending_delivery(state_root=state_root, now=now)
    summary["telegram_signal_lifecycle_v2"] = {
        "model": TELEGRAM_MODEL,
        "contract": CONTRACT,
        "runtime_patch": RUNTIME_PATCH,
        "telegram_timezone": "Asia/Jakarta",
        "log_timezone_changed": False,
        "entry_message_normal_tp_edit": False,
        "tp1_creates_update_message": True,
        "tp2_tp10_edit_update_only": True,
        "invalid_edits_entry": True,
        "invalid_before_tp1_creates_update": False,
        "continuation_adopts_canonical_entry": True,
        "canonical_route_fallback": READY_FAMILY,
        "delivery_retry": retry,
    }
    if retry["error_count"]:
        summary.setdefault("errors", [])
        summary["errors"].extend(retry["errors"])
        summary["errors"] = summary["errors"][:100]
        summary["error_count"] = int(summary.get("error_count") or 0) + retry["error_count"]
    summary["telegram_same_message_edit"] = False
    summary["telegram_two_message_lifecycle"] = True
    BASE._atomic_json(state_root / "latest_summary.json", summary)
    return summary


def print_compact_v2(summary: Mapping[str, Any]) -> None:
    ORIGINAL_PRINT_COMPACT(summary)
    lifecycle = summary.get("telegram_signal_lifecycle_v2")
    lifecycle = lifecycle if isinstance(lifecycle, Mapping) else {}
    retry = lifecycle.get("delivery_retry")
    retry = retry if isinstance(retry, Mapping) else {}
    print("TELEGRAM_EDIT_SAME_MESSAGE=NO")
    print("TELEGRAM_TWO_MESSAGE_LIFECYCLE=YES")
    print("TELEGRAM_TIMESTAMP_TIMEZONE=Asia/Jakarta")
    print("LOG_TIMEZONE_CHANGED=NO")
    print(f"TELEGRAM_DELIVERY_RETRY_ERROR_COUNT={retry.get('error_count', 0)}")


BASE.run_cycle = run_cycle_with_telegram_lifecycle_v2
BASE.print_compact = print_compact_v2


def main() -> int:
    return int(BASE.main())


if __name__ == "__main__":
    raise SystemExit(main())
