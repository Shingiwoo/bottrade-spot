from __future__ import annotations

"""Read-only cross-path gate for canonical Spot V4 Telegram READY delivery.

The canonical Continuation presentation and Multi-Strategy lifecycle are
separate processes. This helper lets the canonical path see whether another
strategy has already published an active public Entry for the same symbol.
If so, the canonical path suppresses its duplicate publication. No paper or
strategy state is mutated here.
"""

import json
from pathlib import Path
from typing import Any, Mapping

from screener_v33.spot_v4.telegram_public_episode_v1 import select_entry_owner

STATE_REL = Path("research/spot_v4_multi_strategy_paper_v1")


def _json(path: Path, default: Any) -> Any:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default
    return value


def _signals(state_root: Path) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    signal_dir = state_root / "signals"
    if not signal_dir.is_dir():
        return result
    for path in signal_dir.glob("*.json"):
        row = _json(path, {})
        if not isinstance(row, Mapping):
            continue
        signal_id = str(row.get("signal_id") or "")
        if signal_id:
            result[signal_id] = dict(row)
    return result


def active_public_owner_for_stage_event(
    *, runtime_root: Path, event: Mapping[str, Any]
) -> tuple[str, dict[str, Any]] | None:
    """Return existing first-published owner active at this READY decision."""
    state_root = Path(runtime_root) / STATE_REL
    mappings = _json(state_root / "telegram_messages.json", {})
    if not isinstance(mappings, Mapping):
        return None

    decision_at = event.get("trigger_at") or event.get("observed_at")
    symbol = str(event.get("symbol") or "").upper()
    if not symbol or not decision_at:
        return None

    incoming = {
        "signal_id": "CANONICAL_STAGE_EVENT",
        "symbol": symbol,
        "decision_at": decision_at,
    }
    return select_entry_owner(
        incoming=incoming,
        signals_by_id=_signals(state_root),
        mapping_payload={
            str(k): dict(v) for k, v in mappings.items() if isinstance(v, Mapping)
        },
    )


__all__ = ["active_public_owner_for_stage_event"]
