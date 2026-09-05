#!/usr/bin/env python3
from __future__ import annotations

"""Chronological public-episode owner for Spot V4 Multi-Strategy Paper.

V1 introduced one public Entry/Update across overlapping internal strategies.
V2 tightens ownership semantics:
- FIRST PUBLICATION WINS; no strategy family has priority;
- sibling strategies remain internal aliases while the public owner is alive;
- the public Entry owner owns terminal lifecycle;
- when the public owner becomes INVALID/CLOSED, that public episode closes even
  if an internal sibling remains alive;
- old suppressed siblings never reopen retroactively; only a fresh signal with
  decision_at after the terminal time may start a new public episode.

This remains presentation/delivery only. Paper signal attribution, targets,
strategy state, READY, and live-order eligibility are unchanged.
"""

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
V1_PATH = GIT_ROOT / "scripts" / "spot_v4_multi_strategy_paper_telegram_public_episode_v1.py"
DEFAULT_STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1"
)
ACTIVATION_FILENAME = "telegram_public_episode_v2_activation.json"
RUNTIME_PATCH = "SPOT_V4_TELEGRAM_PUBLIC_EPISODE_FIRST_PUBLICATION_V2"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


V1 = _load(V1_PATH, "spot_v4_public_episode_v1_for_v2")
BASE = V1.BASE
V2 = V1.V2
ORIGINAL_V2_NOTIFY = V1.ORIGINAL_V2_NOTIFY
ORIGINAL_V1_RUN_CYCLE = V1.run_cycle_with_public_episode
ORIGINAL_V1_PRINT = V1.print_compact_public_episode

from screener_v33.spot_v4.telegram_public_episode_v1 import (  # noqa: E402
    bind_alias,
    close_public_episode,
    lifecycle_owner,
    propagate_update_owner,
    select_entry_owner,
    update_owner,
)

_METRICS: dict[str, int] = {}


def _reset_metrics() -> None:
    _METRICS.clear()
    _METRICS.update({
        "first_publication_alias_bound": 0,
        "closed_episode_old_signal_suppressed": 0,
        "secondary_update_suppressed": 0,
        "secondary_terminal_suppressed": 0,
        "public_owner_terminal": 0,
        "terminal_delegated_to_update_owner": 0,
    })


_reset_metrics()


def _activation_path(state_root: Path) -> Path:
    return Path(state_root) / ACTIVATION_FILENAME


def _write_mapping(mapping: V2.TelegramSignalLifecycleStore, payload: Mapping[str, Any]) -> None:
    BASE._atomic_json(Path(mapping.path), dict(payload))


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


def _ensure_alias_first_publication(
    signal: Mapping[str, Any],
    *,
    mapping: V2.TelegramSignalLifecycleStore,
) -> dict[str, Any] | None:
    signal_id = str(signal.get("signal_id") or "")
    existing = mapping.get(signal_id) if signal_id else None
    if existing and existing.get("entry_message_id") is not None:
        return existing

    payload = V2._mapping_payload(mapping)
    selected = select_entry_owner(
        incoming=signal,
        signals_by_id=_signals_by_id(mapping),
        mapping_payload=payload,
    )
    if selected is not None:
        owner_signal_id, owner_mapping = selected
        payload = bind_alias(
            incoming=signal,
            owner_signal_id=owner_signal_id,
            owner_mapping=owner_mapping,
            mapping_payload=payload,
        )
        _write_mapping(mapping, payload)
        _METRICS["first_publication_alias_bound"] += 1
        return mapping.get(signal_id)

    # If no previously-published active owner exists, Continuation may still
    # adopt its exact canonical V4 Entry. This is deliberately second choice:
    # a Macro/other strategy that actually published first wins the episode.
    if str(signal.get("strategy_id") or "").upper() == "CONTINUATION_V4":
        return V2._ensure_continuation_entry_mapping(signal, mapping=mapping)
    return existing


def _ack_suppressed(
    *, signal: Mapping[str, Any], mapping: V2.TelegramSignalLifecycleStore,
    now: datetime, action: str,
) -> dict[str, Any]:
    result = {
        "status": "PASS",
        "action": action,
        "telegram_contract": V2.CONTRACT,
        "telegram_model": V2.TELEGRAM_MODEL,
        "runtime_patch": RUNTIME_PATCH,
        "route_source": "PUBLIC_EPISODE_FIRST_PUBLICATION_V2",
        "telegram_timezone": "Asia/Jakarta",
    }
    V2._mark_delivery_ack(
        mapping,
        signal,
        result=result,
        now=now,
        route_source="PUBLIC_EPISODE_FIRST_PUBLICATION_V2",
    )
    return result


def _closed_old_signal(
    signal: Mapping[str, Any], mapping_row: Mapping[str, Any] | None
) -> bool:
    if not isinstance(mapping_row, Mapping) or not mapping_row.get("public_episode_closed_at"):
        return False
    closed_at = BASE.parse_timestamp(mapping_row.get("public_episode_closed_at"))
    decision_at = BASE.parse_timestamp(signal.get("decision_at"))
    return bool(closed_at is not None and decision_at is not None and decision_at <= closed_at)


def _terminal_via_update_owner(
    *,
    entry_owner_signal: Mapping[str, Any],
    update_owner_signal_id: str,
    mapping: V2.TelegramSignalLifecycleStore,
    now: datetime,
) -> dict[str, Any]:
    sibling = _signals_by_id(mapping).get(update_owner_signal_id)
    if not isinstance(sibling, Mapping):
        raise RuntimeError("PUBLIC_UPDATE_OWNER_SIGNAL_MISSING")
    terminal = dict(sibling)
    terminal["state"] = "INVALID"
    terminal["invalid_at"] = entry_owner_signal.get("invalid_at")
    result = ORIGINAL_V2_NOTIFY(terminal, mapping=mapping, now=now)
    _METRICS["terminal_delegated_to_update_owner"] += 1
    _ack_suppressed(
        signal=entry_owner_signal,
        mapping=mapping,
        now=now,
        action="PUBLIC_EPISODE_TERMINAL_DELEGATED_TO_UPDATE_OWNER",
    )
    return result


def _close_episode(
    *, signal: Mapping[str, Any], mapping: V2.TelegramSignalLifecycleStore,
    key: str,
) -> None:
    payload = V2._mapping_payload(mapping)
    payload = close_public_episode(
        mapping_payload=payload,
        public_episode_key=key,
        closed_at=signal.get("invalid_at") or BASE.utc_iso(datetime.now(UTC)),
        reason="FIRST_PUBLICATION_OWNER_TERMINAL",
    )
    _write_mapping(mapping, payload)


def _notify(
    signal: Mapping[str, Any],
    *,
    mapping: V2.TelegramSignalLifecycleStore,
    now: datetime,
) -> dict[str, Any]:
    signal_id = str(signal.get("signal_id") or "")
    existing = _ensure_alias_first_publication(signal, mapping=mapping)
    existing = mapping.get(signal_id) if signal_id else existing

    if _closed_old_signal(signal, existing):
        _METRICS["closed_episode_old_signal_suppressed"] += 1
        return _ack_suppressed(
            signal=signal,
            mapping=mapping,
            now=now,
            action="NOOP_CLOSED_PUBLIC_EPISODE_OLD_SIGNAL",
        )

    key = str(existing.get("public_episode_key") or "") if isinstance(existing, Mapping) else ""
    state = str(signal.get("state") or "").upper()
    highest = int(signal.get("highest_tp_hit") or 0)

    if key:
        payload = V2._mapping_payload(mapping)
        public_owner = lifecycle_owner(payload, key)
        current_update_owner = update_owner(payload, key)

        if state == "INVALID":
            if public_owner and public_owner != signal_id:
                _METRICS["secondary_terminal_suppressed"] += 1
                return _ack_suppressed(
                    signal=signal,
                    mapping=mapping,
                    now=now,
                    action="NOOP_SECONDARY_TERMINAL_PUBLIC_OWNER_ACTIVE",
                )

            if public_owner == signal_id:
                if current_update_owner and current_update_owner != signal_id:
                    result = _terminal_via_update_owner(
                        entry_owner_signal=signal,
                        update_owner_signal_id=current_update_owner,
                        mapping=mapping,
                        now=now,
                    )
                else:
                    result = ORIGINAL_V2_NOTIFY(signal, mapping=mapping, now=now)
                _close_episode(signal=signal, mapping=mapping, key=key)
                _METRICS["public_owner_terminal"] += 1
                return {
                    **result,
                    "public_episode_action": "CLOSED_ON_FIRST_PUBLICATION_OWNER_TERMINAL",
                }

        if highest > 0 and current_update_owner and current_update_owner != signal_id:
            _METRICS["secondary_update_suppressed"] += 1
            return _ack_suppressed(
                signal=signal,
                mapping=mapping,
                now=now,
                action="NOOP_PUBLIC_EPISODE_UPDATE_OWNED",
            )

    result = ORIGINAL_V2_NOTIFY(signal, mapping=mapping, now=now)

    refreshed = mapping.get(signal_id) if signal_id else None
    if isinstance(refreshed, Mapping) and refreshed.get("entry_message_id") is not None:
        payload = V2._mapping_payload(mapping)
        row = dict(payload.get(signal_id) or refreshed)
        if not row.get("public_episode_key"):
            entry_id = int(row["entry_message_id"])
            symbol = str(signal.get("symbol") or "").upper()
            row.update({
                "public_episode_model": "SPOT_V4_TELEGRAM_PUBLIC_EPISODE_V1",
                "public_episode_key": f"{symbol}|LONG|{entry_id}",
                "public_entry_owner_signal_id": signal_id,
                "symbol": symbol,
            })
            payload[signal_id] = row
            _write_mapping(mapping, payload)
            refreshed = mapping.get(signal_id)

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
    return result


# Replace V1 delivery only; settlement and internal multi-strategy state remain
# owned by the existing base producer.
BASE._notify = _notify
V1._notify = _notify
V2._notify = _notify


def run_cycle_with_first_publication(**kwargs: Any) -> dict[str, Any]:
    _reset_metrics()
    summary = dict(ORIGINAL_V1_RUN_CYCLE(**kwargs))
    state_root = Path(kwargs.get("state_root") or DEFAULT_STATE_ROOT)
    summary["telegram_public_episode_v2"] = {
        "runtime_patch": RUNTIME_PATCH,
        "ownership": "FIRST_PUBLICATION_WINS",
        "strategy_priority": False,
        "release_on_public_owner_terminal": True,
        "retroactive_old_sibling_reopen": False,
        "fresh_post_terminal_signal_may_open_new_episode": True,
        "paper_signal_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "metrics": dict(_METRICS),
    }
    BASE._atomic_json(state_root / "latest_summary.json", summary)
    return summary


def print_compact_first_publication(summary: Mapping[str, Any]) -> None:
    ORIGINAL_V1_PRINT(summary)
    v2 = summary.get("telegram_public_episode_v2")
    v2 = v2 if isinstance(v2, Mapping) else {}
    metrics = v2.get("metrics")
    metrics = metrics if isinstance(metrics, Mapping) else {}
    print("TELEGRAM_PUBLIC_EPISODE_V2=YES")
    print("PUBLIC_OWNER=FIRST_PUBLICATION")
    print("STRATEGY_PRIORITY=NO")
    print("OWNER_RELEASE_ON_INVALID=YES")
    print("RETROACTIVE_SIBLING_REOPEN=NO")
    print(f"FIRST_PUBLICATION_ALIAS_BOUND={metrics.get('first_publication_alias_bound', 0)}")
    print(f"CLOSED_OLD_SIGNAL_SUPPRESSED={metrics.get('closed_episode_old_signal_suppressed', 0)}")


BASE.run_cycle = run_cycle_with_first_publication
BASE.print_compact = print_compact_first_publication


def main() -> int:
    return int(BASE.main())


if __name__ == "__main__":
    raise SystemExit(main())
