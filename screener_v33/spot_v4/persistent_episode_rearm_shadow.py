from __future__ import annotations

"""Execution-neutral post-invalid continuation state for Spot V4 research.

A canonical STOP_FIRST closes the position, but this shadow preserves a
research watch so a fresh structural generation can be observed.  It never
reopens the canonical position and never turns STOP_FIRST itself into BUY.
"""

from datetime import UTC, datetime
import hashlib
import json
from typing import Any, Mapping

from .entry_structure_confirmation import utc_iso

MODEL = "SPOT_V4_PERSISTENT_EPISODE_REARM_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"

REARM_STATES = frozenset(
    {
        "POST_INVALID_WATCH",
        "EARLY_RECOVERY_SHADOW",
        "STRUCTURE_CONFIRMED_SHADOW",
        "HANDOFF_PENDING_GEOMETRY_SHADOW",
        "TERMINAL_SHADOW",
    }
)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _stable_id(*values: Any) -> str:
    payload = "|".join(str(value) for value in values)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]


def new_rearm_watch(
    *,
    snapshot_id: str,
    signal_id: str | None,
    symbol: str,
    stop_at: Any,
    stop_price: Any,
    entry_price: Any,
    source_episode_id: str | None = None,
) -> dict[str, Any]:
    at = _ts(stop_at)
    if at is None:
        raise ValueError("STOP_TIMESTAMP_INVALID")
    watch_id = "REARM-" + _stable_id(snapshot_id, symbol, utc_iso(at))
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "rearm_watch_id": watch_id,
        "snapshot_id": str(snapshot_id),
        "signal_id": str(signal_id or ""),
        "symbol": str(symbol).upper(),
        "side": "LONG",
        "source_episode_id": source_episode_id,
        "canonical_position_state": "CLOSED_STOP_FIRST",
        "canonical_stop_first_preserved": True,
        "stop_at": utc_iso(at),
        "stop_price": float(stop_price),
        "prior_entry_price": float(entry_price),
        "rearm_state": "POST_INVALID_WATCH",
        "confirmation_state": "WAIT_STRUCTURE_SHADOW",
        "shadow_trigger_at": None,
        "shadow_trigger_price": None,
        "handoff": None,
        "created_at": utc_iso(at),
        "updated_at": utc_iso(at),
        "selection_uses_outcome": False,
        "direct_entry_allowed": False,
        "canonical_ready_allowed": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }


def apply_confirmation(
    watch: Mapping[str, Any],
    confirmation: Mapping[str, Any],
) -> dict[str, Any]:
    updated = json.loads(json.dumps(dict(watch)))
    if str(updated.get("rearm_state") or "") == "TERMINAL_SHADOW":
        return updated
    state = str(confirmation.get("confirmation_state") or "WAIT_STRUCTURE_SHADOW")
    updated["confirmation_state"] = state
    updated["updated_at"] = str(confirmation.get("observed_at") or updated.get("updated_at"))
    updated["confirmation"] = dict(confirmation)

    if bool(confirmation.get("core_confirmed")):
        updated["rearm_state"] = "HANDOFF_PENDING_GEOMETRY_SHADOW"
        updated["shadow_trigger_at"] = confirmation.get("shadow_trigger_at")
        updated["shadow_trigger_price"] = confirmation.get("shadow_trigger_price")
        updated["handoff"] = {
            "consumer": "ENTRY_PLANNER_SHADOW",
            "reason": "POST_INVALID_FRESH_STRUCTURE_CONFIRMED",
            "requires_new_generation": True,
            "requires_geometry_rebuild": True,
            "requires_new_execution_invalidation": True,
            "reuse_old_stop_as_new_stop": False,
            "reuse_old_entry_as_direct_entry": False,
            "trigger_at": confirmation.get("shadow_trigger_at"),
            "trigger_price": confirmation.get("shadow_trigger_price"),
        }
    elif state == "EARLY_RECOVERY_SHADOW":
        updated["rearm_state"] = "EARLY_RECOVERY_SHADOW"
    else:
        updated["rearm_state"] = "POST_INVALID_WATCH"
    return updated


def terminalize_watch(
    watch: Mapping[str, Any], *, reason: str, terminal_at: Any
) -> dict[str, Any]:
    updated = json.loads(json.dumps(dict(watch)))
    updated["rearm_state"] = "TERMINAL_SHADOW"
    updated["terminal_reason"] = str(reason).upper()
    updated["terminal_at"] = utc_iso(terminal_at)
    updated["updated_at"] = utc_iso(terminal_at)
    return updated


def rearm_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "stop_first_closes_position": True,
        "stop_first_is_direct_buy": False,
        "episode_may_remain_observed_after_position_close": True,
        "fresh_structure_required_for_handoff": True,
        "new_geometry_required": True,
        "new_execution_invalidation_required": True,
        "old_stop_reuse_forbidden": True,
        "direct_entry_allowed": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "states": sorted(REARM_STATES),
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "EXECUTION_EFFECT",
    "REARM_STATES",
    "new_rearm_watch",
    "apply_confirmation",
    "terminalize_watch",
    "rearm_contract",
]
