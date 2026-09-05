#!/usr/bin/env python3
from __future__ import annotations

"""Public-episode Telegram owner for Spot V4 Multi-Strategy Paper.

This wrapper sits above Telegram Lifecycle V2.  Internal paper signals remain
strategy-aware.  Public Telegram delivery becomes episode-aware so overlapping
LONG strategies on one symbol produce exactly one Entry and one Update message.
"""

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
V2_PATH = GIT_ROOT / "scripts" / "spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py"
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1"
)
ACTIVATION_FILENAME = "telegram_public_episode_v1_activation.json"
RUNTIME_PATCH = "SPOT_V4_TELEGRAM_PUBLIC_EPISODE_DEDUP_V1"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


V2 = _load(V2_PATH, "spot_v4_multi_strategy_paper_telegram_lifecycle_v2_for_public_episode")
BASE = V2.BASE
ORIGINAL_V2_NOTIFY = V2._notify
ORIGINAL_V2_RUN_CYCLE = BASE.run_cycle
ORIGINAL_V2_PRINT_COMPACT = BASE.print_compact

from screener_v33.spot_v4.telegram_public_episode_v1 import (  # noqa: E402
    MODEL as PUBLIC_EPISODE_MODEL,
    bind_alias,
    lifecycle_owner,
    propagate_update_owner,
    select_entry_owner,
    update_owner,
)

_METRICS: dict[str, int] = {}


def _reset_metrics() -> None:
    _METRICS.clear()
    _METRICS.update({
        "entry_alias_bound": 0,
        "update_owner_claimed": 0,
        "suppressed_secondary_update": 0,
        "suppressed_secondary_terminal": 0,
        "legacy_terminal_skipped": 0,
    })


_reset_metrics()


def _activation_path(state_root: Path) -> Path:
    return Path(state_root) / ACTIVATION_FILENAME


def _activation_cutover(state_root: Path) -> datetime:
    path = _activation_path(state_root)
    if not path.is_file():
        raise RuntimeError("PUBLIC_EPISODE_ACTIVATION_MISSING")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("PUBLIC_EPISODE_ACTIVATION_INVALID") from exc
    parsed = BASE.parse_timestamp(payload.get("cutover_at") if isinstance(payload, Mapping) else None)
    if parsed is None:
        raise RuntimeError("PUBLIC_EPISODE_CUTOVER_INVALID")
    return parsed


def _signals_by_id(mapping: V2.TelegramSignalLifecycleStore) -> dict[str, dict[str, Any]]:
    store = BASE.SignalStore(Path(mapping.path).parent)
    result: dict[str, dict[str, Any]] = {}
    for row in store.all():
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        if signal_id:
            result[signal_id] = dict(row)
    return result


def _write_mapping(mapping: V2.TelegramSignalLifecycleStore, payload: Mapping[str, Any]) -> None:
    BASE._atomic_json(Path(mapping.path), dict(payload))


def _ensure_public_alias(
    signal: Mapping[str, Any],
    *,
    mapping: V2.TelegramSignalLifecycleStore,
) -> dict[str, Any] | None:
    signal_id = str(signal.get("signal_id") or "")
    existing = mapping.get(signal_id) if signal_id else None
    if existing and existing.get("entry_message_id") is not None:
        return existing

    # Continuation has an exact canonical-generation adopter in Lifecycle V2.
    # Never replace that binding with symbol-level inference.
    if str(signal.get("strategy_id") or "").upper() == "CONTINUATION_V4":
        return existing

    payload = V2._mapping_payload(mapping)
    selected = select_entry_owner(
        incoming=signal,
        signals_by_id=_signals_by_id(mapping),
        mapping_payload=payload,
    )
    if selected is None:
        return existing
    owner_signal_id, owner_mapping = selected
    payload = bind_alias(
        incoming=signal,
        owner_signal_id=owner_signal_id,
        owner_mapping=owner_mapping,
        mapping_payload=payload,
    )
    _write_mapping(mapping, payload)
    _METRICS["entry_alias_bound"] += 1
    return mapping.get(signal_id)


def _ack_suppressed(
    *,
    signal: Mapping[str, Any],
    mapping: V2.TelegramSignalLifecycleStore,
    now: datetime,
    action: str,
) -> dict[str, Any]:
    result = {
        "status": "PASS",
        "action": action,
        "telegram_contract": V2.CONTRACT,
        "telegram_model": V2.TELEGRAM_MODEL,
        "runtime_patch": RUNTIME_PATCH,
        "route_source": "PUBLIC_EPISODE_DEDUP_V1",
        "telegram_timezone": "Asia/Jakarta",
    }
    V2._mark_delivery_ack(
        mapping,
        signal,
        result=result,
        now=now,
        route_source="PUBLIC_EPISODE_DEDUP_V1",
    )
    return result


def _notify(
    signal: Mapping[str, Any],
    *,
    mapping: V2.TelegramSignalLifecycleStore,
    now: datetime,
) -> dict[str, Any]:
    signal_id = str(signal.get("signal_id") or "")
    existing = _ensure_public_alias(signal, mapping=mapping)
    existing = mapping.get(signal_id) if signal_id else existing
    key = str(existing.get("public_episode_key") or "") if isinstance(existing, Mapping) else ""
    state = str(signal.get("state") or "").upper()
    highest = int(signal.get("highest_tp_hit") or 0)

    if key:
        payload = V2._mapping_payload(mapping)
        current_update_owner = update_owner(payload, key)
        if state == "INVALID":
            owner = lifecycle_owner(payload, key)
            if owner and owner != signal_id:
                _METRICS["suppressed_secondary_terminal"] += 1
                return _ack_suppressed(
                    signal=signal,
                    mapping=mapping,
                    now=now,
                    action="NOOP_PUBLIC_EPISODE_TERMINAL_OWNED",
                )
        elif highest > 0 and current_update_owner and current_update_owner != signal_id:
            _METRICS["suppressed_secondary_update"] += 1
            return _ack_suppressed(
                signal=signal,
                mapping=mapping,
                now=now,
                action="NOOP_PUBLIC_EPISODE_UPDATE_OWNED",
            )

    result = ORIGINAL_V2_NOTIFY(signal, mapping=mapping, now=now)

    # First strategy to publish an Update owns the single public Update for
    # this episode.  Share that message id with all sibling mappings so no
    # second strategy can create a duplicate Update.
    refreshed = mapping.get(signal_id) if signal_id else None
    key = str(refreshed.get("public_episode_key") or "") if isinstance(refreshed, Mapping) else ""
    update_id = result.get("update_message_id")
    if key and update_id is not None and result.get("action") in {
        "SEND_UPDATE", "SEND_ENTRY_AND_UPDATE", "EDIT_UPDATE", "INVALID_EDIT_ENTRY"
    }:
        payload = V2._mapping_payload(mapping)
        owner = update_owner(payload, key)
        if owner is None:
            payload = propagate_update_owner(
                mapping_payload=payload,
                public_episode_key=key,
                owner_signal_id=signal_id,
                update_message_id=int(update_id),
            )
            _write_mapping(mapping, payload)
            _METRICS["update_owner_claimed"] += 1
    return result


# Base settlement producer calls BASE._notify.  Replace delivery only.
BASE._notify = _notify
V2._notify = _notify


def _strip_pre_cutover_terminal_delivery_errors(
    summary: dict[str, Any],
    *,
    state_root: Path,
) -> dict[str, Any]:
    """Downgrade only legacy terminal delivery gaps that predate this patch.

    New post-cutover missing public mappings remain hard errors.
    """
    cutover = _activation_cutover(state_root)
    signals = _signals_by_id(V2.TelegramSignalLifecycleStore(state_root / "telegram_messages.json"))
    legacy_ids: set[str] = set()
    lifecycle = summary.get("telegram_signal_lifecycle_v2")
    lifecycle = lifecycle if isinstance(lifecycle, Mapping) else {}
    retry = lifecycle.get("delivery_retry")
    retry = dict(retry) if isinstance(retry, Mapping) else {}
    kept_retry_errors: list[dict[str, Any]] = []
    for error in retry.get("errors") or []:
        if not isinstance(error, Mapping) or error.get("error") != "UNMAPPED_TERMINAL_DELIVERY":
            kept_retry_errors.append(dict(error) if isinstance(error, Mapping) else {"error": str(error)})
            continue
        signal_id = str(error.get("signal_id") or "")
        row = signals.get(signal_id)
        decision_at = BASE.parse_timestamp(row.get("decision_at")) if isinstance(row, Mapping) else None
        if decision_at is not None and decision_at < cutover:
            legacy_ids.add(signal_id)
            _METRICS["legacy_terminal_skipped"] += 1
            continue
        kept_retry_errors.append(dict(error))
    retry["errors"] = kept_retry_errors
    retry["error_count"] = len(kept_retry_errors)
    retry["pre_public_episode_terminal_skipped"] = len(legacy_ids)
    lifecycle = dict(lifecycle)
    lifecycle["delivery_retry"] = retry
    summary["telegram_signal_lifecycle_v2"] = lifecycle

    if legacy_ids:
        kept_top: list[dict[str, Any]] = []
        removed = 0
        for error in summary.get("errors") or []:
            if (
                isinstance(error, Mapping)
                and error.get("error") == "UNMAPPED_TERMINAL_DELIVERY"
                and str(error.get("signal_id") or "") in legacy_ids
            ):
                removed += 1
                continue
            kept_top.append(dict(error) if isinstance(error, Mapping) else {"error": str(error)})
        summary["errors"] = kept_top
        summary["error_count"] = max(0, int(summary.get("error_count") or 0) - removed)
    return summary


def run_cycle_with_public_episode(**kwargs: Any) -> dict[str, Any]:
    _reset_metrics()
    summary = dict(ORIGINAL_V2_RUN_CYCLE(**kwargs))
    state_root = Path(kwargs.get("state_root") or DEFAULT_STATE_ROOT)
    summary = _strip_pre_cutover_terminal_delivery_errors(summary, state_root=state_root)
    summary["telegram_public_episode_v1"] = {
        "model": PUBLIC_EPISODE_MODEL,
        "runtime_patch": RUNTIME_PATCH,
        "dedup_key": "SYMBOL_SIDE_OVERLAPPING_ACTIVE_EPISODE",
        "internal_strategy_signal_dedup_changed": False,
        "paper_signal_mutation": False,
        "one_public_entry_per_episode": True,
        "one_public_update_per_episode": True,
        "canonical_entry_preferred_when_already_published": True,
        "first_update_strategy_owns_public_update": True,
        "secondary_update_is_noop": True,
        "secondary_terminal_is_noop": True,
        "metrics": dict(_METRICS),
    }
    BASE._atomic_json(state_root / "latest_summary.json", summary)
    return summary


def print_compact_public_episode(summary: Mapping[str, Any]) -> None:
    ORIGINAL_V2_PRINT_COMPACT(summary)
    public = summary.get("telegram_public_episode_v1")
    public = public if isinstance(public, Mapping) else {}
    metrics = public.get("metrics")
    metrics = metrics if isinstance(metrics, Mapping) else {}
    print("TELEGRAM_PUBLIC_EPISODE_DEDUP=YES")
    print("TELEGRAM_ONE_ENTRY_PER_EPISODE=YES")
    print("TELEGRAM_ONE_UPDATE_PER_EPISODE=YES")
    print(f"PUBLIC_EPISODE_ENTRY_ALIAS_BOUND={metrics.get('entry_alias_bound', 0)}")
    print(f"PUBLIC_EPISODE_SECONDARY_UPDATE_SUPPRESSED={metrics.get('suppressed_secondary_update', 0)}")
    print(f"PUBLIC_EPISODE_SECONDARY_TERMINAL_SUPPRESSED={metrics.get('suppressed_secondary_terminal', 0)}")
    print(f"LEGACY_TERMINAL_DELIVERY_SKIPPED={metrics.get('legacy_terminal_skipped', 0)}")


BASE.run_cycle = run_cycle_with_public_episode
BASE.print_compact = print_compact_public_episode


def main() -> int:
    return int(BASE.main())


if __name__ == "__main__":
    raise SystemExit(main())
