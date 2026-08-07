from __future__ import annotations

import copy
import hashlib
import json
from typing import Any, Optional

import pandas as pd

from .config import CONFIG, ensure_utc_timestamp


CONTINUATION_MODE = "CONTINUATION_RECLAIM"
REARM_ELIGIBLE_STATUSES = {
    "WAIT_TRIGGER",
    "READY_CANDIDATE",
    "READY_SIGNAL",
}


def _trade_reference(record: dict[str, Any]) -> dict[str, Any]:
    source = record.get("trade_reference")
    return source if isinstance(source, dict) else {}


def _phase(record: dict[str, Any]) -> dict[str, Any]:
    source = record.get("recent_impulse_phase")
    if isinstance(source, dict):
        return source
    feature = record.get("feature_snapshot", {})
    source = feature.get("recent_impulse_phase") if isinstance(feature, dict) else None
    return source if isinstance(source, dict) else {}


def _continuation(record: dict[str, Any]) -> dict[str, Any]:
    source = record.get("continuation_reclaim")
    if isinstance(source, dict):
        return source
    feature = record.get("feature_snapshot", {})
    source = feature.get("continuation_reclaim") if isinstance(feature, dict) else None
    return source if isinstance(source, dict) else {}


def _timestamp(record: dict[str, Any]) -> pd.Timestamp:
    raw = record.get("snapshot_as_of") or record.get("detected_at")
    if raw is None:
        raise ValueError("PLAN_SNAPSHOT_TIME_MISSING")
    return ensure_utc_timestamp(raw)


def _episode_id(record: dict[str, Any]) -> str:
    phase = _phase(record)
    value = phase.get("episode_id")
    if value:
        return str(value)
    symbol = str(record.get("symbol", "UNKNOWN"))
    mode = str(record.get("best_mode") or record.get("watch_lane") or "UNKNOWN")
    trade = _trade_reference(record)
    setup = _continuation(record)
    structural = {
        "symbol": symbol,
        "mode": mode,
        "entry_reference": trade.get("entry_reference"),
        "invalid_below": trade.get("invalid_below"),
        "trigger_source": trade.get("trigger_source"),
        "micro_lh": trade.get("micro_lh") or setup.get("micro_lh"),
        "recent_low": setup.get("recent_low"),
        "prior_low": setup.get("prior_low"),
    }
    digest = hashlib.sha256(
        json.dumps(structural, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:16]
    return f"{symbol}::{mode}::STRUCTURAL-{digest}"


def plan_generation_id(record: dict[str, Any]) -> str:
    """Return a deterministic identifier for one immutable trade plan.

    A plan generation is tied to the symbol, strategy mode, impulse episode,
    snapshot checkpoint, entry reference, invalidation and trigger reference.
    A later scan can therefore prove that it created a new plan instead of
    resurrecting a terminal plan.
    """
    trade = _trade_reference(record)
    payload = {
        "symbol": str(record.get("symbol", "")),
        "mode": str(record.get("best_mode") or record.get("watch_lane") or ""),
        "episode_id": _episode_id(record),
        "entry_reference": trade.get("entry_reference"),
        "invalid_below": trade.get("invalid_below"),
        "trigger_source": trade.get("trigger_source"),
        "micro_lh": trade.get("micro_lh"),
    }
    digest = hashlib.sha256(
        json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:20]
    return f"PG-{digest}"


def attach_plan_generation(
    record: Optional[dict[str, Any]],
    *,
    generation_number: int = 1,
    parent_generation_id: Optional[str] = None,
    rearmed_after_invalid_before_fill: bool = False,
    rearm_evidence: Optional[dict[str, Any]] = None,
) -> Optional[dict[str, Any]]:
    if record is None:
        return None
    updated = copy.deepcopy(record)
    generation_id = plan_generation_id(updated)
    updated["episode_id"] = _episode_id(updated)
    updated["plan_generation_id"] = generation_id
    updated["plan_generation_number"] = int(generation_number)
    updated["parent_plan_generation_id"] = parent_generation_id
    updated["rearmed_after_invalid_before_fill"] = bool(
        rearmed_after_invalid_before_fill
    )
    updated["plan_lifecycle"] = {
        "schema_version": "1.0.0",
        "plan_generation_id": generation_id,
        "generation_number": int(generation_number),
        "parent_plan_generation_id": parent_generation_id,
        "episode_id": updated["episode_id"],
        "rearmed_after_invalid_before_fill": bool(
            rearmed_after_invalid_before_fill
        ),
        "rearm_evidence": dict(rearm_evidence or {}),
    }
    return updated


def continuation_rearm_decision(
    previous_record: dict[str, Any],
    current_record: dict[str, Any],
) -> dict[str, Any]:
    """Decide whether a new continuation plan may replace an invalid plan.

    This never revives the previous plan. It permits a *new generation* only
    when the old plan never filled, the invalidation occurred before READY,
    and a later closed-candle checkpoint forms a new local continuation base.
    """
    previous_replay = previous_record.get("historical_replay", {})
    current_trade = _trade_reference(current_record)
    previous_trade = _trade_reference(previous_record)
    current_phase = _phase(current_record)
    current_setup = _continuation(current_record)

    reasons: list[str] = []
    if str(previous_record.get("best_mode")) != CONTINUATION_MODE:
        reasons.append("PREVIOUS_MODE_NOT_CONTINUATION")
    if str(current_record.get("best_mode")) != CONTINUATION_MODE:
        reasons.append("CURRENT_MODE_NOT_CONTINUATION")
    if str(previous_replay.get("status")) != "INVALID_BEFORE_READY":
        reasons.append("PREVIOUS_PLAN_NOT_INVALID_BEFORE_READY")
    if bool(previous_replay.get("ready_signal_produced", False)):
        reasons.append("PREVIOUS_PLAN_ALREADY_READY_OR_FILLED")
    if str(current_record.get("status")) not in REARM_ELIGIBLE_STATUSES:
        reasons.append("CURRENT_PLAN_NOT_READY_ELIGIBLE")

    invalidated_raw = previous_replay.get("invalidated_at")
    if invalidated_raw is None:
        reasons.append("PREVIOUS_INVALIDATION_TIME_MISSING")
        invalidated_at = None
    else:
        invalidated_at = ensure_utc_timestamp(invalidated_raw)
        if _timestamp(current_record) <= invalidated_at:
            reasons.append("CURRENT_CHECKPOINT_NOT_AFTER_INVALIDATION")

    if not bool(current_phase.get("episode_active", False)):
        reasons.append("CURRENT_EPISODE_NOT_ACTIVE")
    if bool(current_phase.get("post_pump_retrace", False)):
        reasons.append("CURRENT_PHASE_POST_PUMP_RETRACE")
    if str(current_phase.get("phase")) not in {
        "INITIAL_IMPULSE",
        "ACTIVE_CONTINUATION",
    }:
        reasons.append("CURRENT_PHASE_NOT_REARMABLE")

    hold_count = int(current_setup.get("hold_count", 0) or 0)
    if hold_count < int(CONFIG["MAIN_CONTINUATION_HOLD_MIN"]):
        reasons.append("EMA13_HOLD_NOT_REBUILT")
    if not bool(current_setup.get("ema13_rising", False)):
        reasons.append("EMA13_NOT_RISING_AFTER_INVALIDATION")
    if not bool(current_setup.get("higher_low", False)):
        reasons.append("NEW_HIGHER_LOW_NOT_CONFIRMED")

    previous_entry = float(previous_trade.get("entry_reference", 0.0) or 0.0)
    current_entry = float(current_trade.get("entry_reference", 0.0) or 0.0)
    previous_invalid = float(previous_trade.get("invalid_below", 0.0) or 0.0)
    current_invalid = float(current_trade.get("invalid_below", 0.0) or 0.0)
    if not bool(current_trade.get("complete", False)):
        reasons.append("CURRENT_TRADE_PLAN_INCOMPLETE")
    if not (0 < current_invalid < current_entry):
        reasons.append("CURRENT_PLAN_GEOMETRY_INVALID")

    min_shift_pct = float(CONFIG["CONTINUATION_REARM_MIN_REFERENCE_SHIFT_PCT"])
    entry_shift_pct = (
        abs(current_entry / previous_entry - 1.0) * 100.0
        if previous_entry > 0 and current_entry > 0
        else 0.0
    )
    invalid_raised = current_invalid > previous_invalid
    episode_changed = _episode_id(current_record) != _episode_id(previous_record)
    if not (
        entry_shift_pct >= min_shift_pct
        or invalid_raised
        or episode_changed
    ):
        reasons.append("NO_NEW_LOCAL_BASE_OR_TRIGGER_REFERENCE")

    passed = not reasons
    return {
        "passed": passed,
        "reason": (
            "REARM_NEW_PLAN_GENERATION"
            if passed else reasons[0]
        ),
        "reasons": reasons,
        "previous_plan_generation_id": previous_record.get(
            "plan_generation_id"
        ) or plan_generation_id(previous_record),
        "previous_invalidated_at": (
            invalidated_at.isoformat() if invalidated_at is not None else None
        ),
        "current_checkpoint": _timestamp(current_record).isoformat(),
        "previous_episode_id": _episode_id(previous_record),
        "current_episode_id": _episode_id(current_record),
        "entry_reference_shift_pct": round(entry_shift_pct, 6),
        "invalid_reference_raised": bool(invalid_raised),
        "episode_changed": bool(episode_changed),
        "previous_entry_reference": previous_entry,
        "current_entry_reference": current_entry,
        "previous_invalid_below": previous_invalid,
        "current_invalid_below": current_invalid,
        "previous_plan_never_filled": not bool(
            previous_replay.get("ready_signal_produced", False)
        ),
    }
