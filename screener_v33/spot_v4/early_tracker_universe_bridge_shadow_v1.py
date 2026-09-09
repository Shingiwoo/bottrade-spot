from __future__ import annotations

"""Research-only bridge from early high-mover tracking into candidate-universe observability.

The bridge does NOT alter main admission, strategy selection, READY qualification,
paper execution, or live orders. It only identifies early-tracked symbols that
are absent from the active strategy-evaluation universe so they can be measured
as a forward shadow cohort.
"""

from datetime import UTC, datetime
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_EARLY_TRACKER_UNIVERSE_BRIDGE_SHADOW_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_MUTATION = False
STRATEGY_MUTATION = False
READY_MUTATION = False
PAPER_EXECUTION_MUTATION = False
LIVE_ORDER_CHANGE = False

TERMINAL_STATUSES = frozenset({"READY", "CLOSED", "INVALID", "EXPIRED", "TERMINAL"})


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def select_shadow_candidates(
    observations: Iterable[Mapping[str, Any]],
    *,
    evaluated_symbols: Iterable[str],
    decision_at: Any,
    max_age_hours: float = 36.0,
) -> list[dict[str, Any]]:
    """Return causal early-tracked gaps; never promote or qualify them."""
    now = _ts(decision_at)
    if now is None:
        raise ValueError("DECISION_TIMESTAMP_INVALID")
    evaluated = {str(symbol).upper() for symbol in evaluated_symbols}
    selected: list[dict[str, Any]] = []
    for raw in observations:
        symbol = str(raw.get("symbol") or "").upper()
        if not symbol or symbol in evaluated:
            continue
        status = str(raw.get("status") or raw.get("lifecycle") or "").upper()
        if status in TERMINAL_STATUSES:
            continue
        detected_at = _ts(raw.get("first_discovered_at") or raw.get("checkpoint_at"))
        if detected_at is None or detected_at > now:
            continue
        age_hours = (now - detected_at).total_seconds() / 3600.0
        if age_hours > float(max_age_hours):
            continue
        checkpoint = raw.get("checkpoint_price")
        latest = raw.get("last_price")
        try:
            checkpoint_f = float(checkpoint)
            latest_f = float(latest)
            move_pct = (latest_f / checkpoint_f - 1.0) * 100.0 if checkpoint_f > 0 else None
        except (TypeError, ValueError):
            move_pct = None
        selected.append({
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "execution_effect": EXECUTION_EFFECT,
            "symbol": symbol,
            "decision_at": now.isoformat(),
            "detected_at": detected_at.isoformat(),
            "age_hours": round(age_hours, 4),
            "checkpoint_price": checkpoint,
            "last_price": latest,
            "move_from_detection_pct": None if move_pct is None else round(move_pct, 4),
            "reason": "EARLY_TRACKED_NOT_IN_ACTIVE_STRATEGY_EVALUATION_UNIVERSE",
            "shadow_only": True,
            "strategy_mutation": False,
            "ready_mutation": False,
            "live_order_change": False,
        })
    return sorted(selected, key=lambda row: (row["detected_at"], row["symbol"]))


__all__ = ["MODEL", "SCHEMA_VERSION", "select_shadow_candidates"]
