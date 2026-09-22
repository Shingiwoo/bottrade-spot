from __future__ import annotations

"""Lossless Telegram stage-event queue for the active SPOT V4 RC1.1 paper owner.

The live rearm engine persists ``latest_states.json`` before Telegram delivery.
Therefore an event that is omitted by a per-cycle send cap is not regenerated on
an unchanged next cycle.  This adapter persists every actionable stage change
before applying the delivery budget and retries it until the canonical upsert
path confirms the event was consumed.

This module changes delivery reliability only.  It does not create READY,
change qualification math, change room/risk/SMC/anti-chase policy, or enable
live orders.
"""

from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

from screener_v33 import high_mover_telegram as hm
from screener_v33.spot_v4 import telegram_presentation as presentation
from screener_v33.spot_v4.telegram_public_episode_gate_v1 import (
    active_public_owner_for_stage_event,
)

MODEL = "SPOT_V4_TELEGRAM_LOSSLESS_STAGE_QUEUE_V1"
SCHEMA_VERSION = "1.0.0"
QUEUE_STATE_KEY = "pending_stage_events_v1"
QUEUE_VERSION_KEY = "stage_delivery_queue_version"
ACTIONABLE_STATES = frozenset({"V4_WATCH", "V4_ARMED", "V4_SHADOW_READY"})
CONSUMED_ACTIONS = frozenset({"SENT", "EDITED", "DEDUPLICATED"})
EARLY_STATES = frozenset({"V4_WATCH", "V4_ARMED"})
STATE_PRIORITY = {
    "V4_SHADOW_READY": 0,
    "V4_ARMED": 1,
    "V4_WATCH": 2,
}


def _truthy(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() in {"1", "true", "yes", "on", "enabled"}


def _semantic_fingerprint(event: Mapping[str, Any]) -> str:
    existing = str(event.get("fingerprint") or "").strip()
    if existing:
        return existing
    payload = {
        "symbol": str(event.get("symbol") or "").upper(),
        "state": str(event.get("state") or ""),
        "generation_id": event.get("generation_id"),
        "trigger_at": event.get("trigger_at"),
        "entry_reference": event.get("entry_reference"),
        "invalid_below": event.get("invalid_below"),
        "tp1": event.get("tp1"),
        "blockers": event.get("blockers") if isinstance(event.get("blockers"), list) else [],
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _queue_id(event: Mapping[str, Any]) -> str:
    symbol = str(event.get("symbol") or "").upper()
    return f"{symbol}|{_semantic_fingerprint(event)}"


def _queue(state: dict[str, Any]) -> dict[str, dict[str, Any]]:
    raw = state.get(QUEUE_STATE_KEY)
    if not isinstance(raw, Mapping):
        raw = {}
    queue = {
        str(key): dict(value)
        for key, value in raw.items()
        if isinstance(value, Mapping)
    }
    state[QUEUE_STATE_KEY] = queue
    state[QUEUE_VERSION_KEY] = SCHEMA_VERSION
    return queue


def _event_from_item(item: Mapping[str, Any]) -> dict[str, Any]:
    event = item.get("event")
    return dict(event) if isinstance(event, Mapping) else {}


def _drop_superseded_early(
    queue: dict[str, dict[str, Any]],
    *,
    symbol: str,
) -> int:
    removed = 0
    for key, item in list(queue.items()):
        event = _event_from_item(item)
        if (
            str(event.get("symbol") or "").upper() == symbol
            and str(event.get("state") or "") in EARLY_STATES
        ):
            queue.pop(key, None)
            removed += 1
    return removed


def enqueue_stage_events(
    state: dict[str, Any],
    events: Iterable[Mapping[str, Any]],
    *,
    observations: Mapping[str, Mapping[str, Any]],
    queued_at: Optional[datetime] = None,
) -> dict[str, int]:
    """Persist actionable events before any send budget is applied.

    WATCH/ARMED are one user-facing early family, so only the newest undelivered
    early state per symbol is useful.  A READY event supersedes pending early
    state for the same symbol but is itself never discarded by a later early
    state.
    """

    now = queued_at or datetime.now(UTC)
    queue = _queue(state)
    newly_queued = 0
    duplicate = 0
    superseded = 0

    for raw in events:
        if not isinstance(raw, Mapping):
            continue
        event = dict(raw)
        event_state = str(event.get("state") or "")
        symbol = str(event.get("symbol") or "").upper()
        if event_state not in ACTIONABLE_STATES or not symbol:
            continue
        event["symbol"] = symbol
        key = _queue_id(event)
        if key in queue:
            duplicate += 1
            continue

        if event_state in EARLY_STATES:
            # A pending READY is a canonical event and remains.  Only stale
            # undelivered early-family state is replaced by the newest one.
            superseded += _drop_superseded_early(queue, symbol=symbol)
        elif event_state == "V4_SHADOW_READY":
            # Do not send a stale WATCH/ARMED after READY has already happened.
            superseded += _drop_superseded_early(queue, symbol=symbol)

        observation = observations.get(symbol)
        queue[key] = {
            "queue_id": key,
            "queued_at": now.isoformat(),
            "event": event,
            "observation": (
                dict(observation) if isinstance(observation, Mapping) else {}
            ),
            "attempt_count": 0,
            "last_attempt_at": None,
            "last_action": None,
            "last_detail": None,
        }
        newly_queued += 1

    state[QUEUE_STATE_KEY] = queue
    return {
        "newly_queued": newly_queued,
        "duplicate_queued": duplicate,
        "superseded_early": superseded,
    }


def _sort_key(item: Mapping[str, Any]) -> tuple[int, str, str]:
    event = _event_from_item(item)
    return (
        int(STATE_PRIORITY.get(str(event.get("state") or ""), 99)),
        str(item.get("queued_at") or ""),
        str(item.get("queue_id") or ""),
    )


def _pending_ready_count(queue: Mapping[str, Mapping[str, Any]]) -> int:
    return sum(
        1
        for item in queue.values()
        if str(_event_from_item(item).get("state") or "") == "V4_SHADOW_READY"
    )


def deliver_stage_events(
    events: Iterable[Mapping[str, Any]],
    *,
    runtime_root: Path,
    signal_id_factory: Optional[Any] = None,
) -> dict[str, Any]:
    """Queue every stage event, then drain a bounded number without loss.

    ``DEBOUNCED`` remains queued because high-mover upsert only stores pending
    material; it does not independently flush that material later.  ``ERROR``
    likewise remains queued.  Only SENT/EDITED/DEDUPLICATED consume an event.
    """

    presentation.assert_canonical_contract()
    state_path = runtime_root / "paper" / "telegram_delivery_v4.json"
    state = hm.load_state(state_path)
    queue = _queue(state)
    observations = presentation.load_observations(runtime_root)
    queued_before = len(queue)
    enqueue = enqueue_stage_events(
        state,
        events,
        observations=observations,
    )
    queue = _queue(state)

    enabled = _truthy("SPOT_V4_SHADOW_TELEGRAM_ENABLED", True)
    max_events = max(
        0,
        int(os.environ.get("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "5")),
    )
    result: dict[str, Any] = {
        "enabled": enabled,
        "sent": 0,
        "edited": 0,
        "deduplicated": 0,
        "public_episode_suppressed": 0,
        "debounced": 0,
        "failed": 0,
        "errors": [],
        "attempted": 0,
        "queued_before": queued_before,
        "newly_queued": enqueue["newly_queued"],
        "duplicate_queued": enqueue["duplicate_queued"],
        "superseded_early": enqueue["superseded_early"],
        "queued_after": len(queue),
        "ready_pending_count": _pending_ready_count(queue),
        "queue_model": MODEL,
        "queue_schema_version": SCHEMA_VERSION,
        "presentation_contract": presentation.PRESENTATION_CONTRACT,
        "presentation_version": presentation.PRESENTATION_VERSION,
        "strict_firewall_version": presentation.STRICT_FIREWALL_VERSION,
        "delivery_mode": "LOSSLESS_PERSISTENT_QUEUE_READY_PRIORITY",
    }

    # Queue is persisted even while delivery is disabled.  This closes the old
    # failure mode where latest_states advanced while the Telegram event vanished.
    if not enabled:
        result["reason"] = "SPOT_V4_SHADOW_TELEGRAM_DISABLED_PENDING_RETAINED"
        state["last_queue_cycle_at"] = datetime.now(UTC).isoformat()
        state["last_queue_cycle_summary"] = dict(result)
        hm.save_state(state, state_path)
        return result

    selected = sorted(queue.items(), key=lambda pair: _sort_key(pair[1]))[:max_events]

    for key, item in selected:
        event = _event_from_item(item)
        symbol = str(event.get("symbol") or "").upper()
        item["attempt_count"] = int(item.get("attempt_count") or 0) + 1
        item["last_attempt_at"] = datetime.now(UTC).isoformat()
        result["attempted"] += 1

        try:
            if str(event.get("state") or "") == "V4_SHADOW_READY":
                existing_owner = active_public_owner_for_stage_event(
                    runtime_root=runtime_root,
                    event=event,
                )
                if existing_owner is not None:
                    item["last_action"] = "DEDUPLICATED"
                    item["last_detail"] = "PUBLIC_EPISODE_FIRST_PUBLICATION_WINS"
                    result["deduplicated"] += 1
                    result["public_episode_suppressed"] += 1
                    queue.pop(key, None)
                    continue

            snapshot = item.get("observation")
            if isinstance(snapshot, Mapping) and snapshot:
                event_observations = {symbol: dict(snapshot)}
            else:
                current = observations.get(symbol)
                event_observations = {
                    symbol: dict(current) if isinstance(current, Mapping) else {}
                }

            rendered = presentation.build_presentation_event(
                event,
                observations=event_observations,
                signal_id_factory=signal_id_factory,
            )
            action, detail, _slot = hm._upsert_message(
                family=rendered.family,
                kind=rendered.family,
                symbol=rendered.symbol,
                episode_id=rendered.episode_id,
                material=rendered.material,
                message_factory=lambda _revision, text=rendered.text: text,
                state=state,
                run_dir="V4Q:" + str(event.get("observed_at") or item.get("queued_at") or ""),
                dry_run=False,
            )
            item["last_action"] = action
            item["last_detail"] = detail

            if action == "SENT":
                result["sent"] += 1
            elif action == "EDITED":
                result["edited"] += 1
            elif action == "DEDUPLICATED":
                result["deduplicated"] += 1
            elif action == "DEBOUNCED":
                result["debounced"] += 1
            elif action == "ERROR":
                result["failed"] += 1
                result["errors"].append({
                    "symbol": rendered.symbol,
                    "family": rendered.family,
                    "error": detail,
                    "queue_id": key,
                })

            if action in CONSUMED_ACTIONS:
                queue.pop(key, None)
            else:
                queue[key] = item

        except Exception as exc:  # fail closed per queue item
            item["last_action"] = "EXCEPTION"
            item["last_detail"] = f"{type(exc).__name__}:{exc}"
            queue[key] = item
            result["failed"] += 1
            result["errors"].append({
                "symbol": symbol,
                "queue_id": key,
                "error": item["last_detail"],
            })

    state[QUEUE_STATE_KEY] = queue
    state[QUEUE_VERSION_KEY] = SCHEMA_VERSION
    result["queued_after"] = len(queue)
    result["ready_pending_count"] = _pending_ready_count(queue)
    state["last_queue_cycle_at"] = datetime.now(UTC).isoformat()
    state["last_queue_cycle_summary"] = dict(result)
    hm.save_state(state, state_path)
    return result


__all__ = [
    "ACTIONABLE_STATES",
    "CONSUMED_ACTIONS",
    "MODEL",
    "QUEUE_STATE_KEY",
    "SCHEMA_VERSION",
    "deliver_stage_events",
    "enqueue_stage_events",
]
