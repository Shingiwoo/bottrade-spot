from __future__ import annotations

"""Forward-only fill and paired-outcome state for Entry Planner Shadow V1.

Runtime updates use only post-plan point snapshots (current_price + timestamp)
for fill semantics.  Detection-based MFE/MAE may be attached after selection
for paired reporting, but never influence plan eligibility or geometry.
"""

from datetime import UTC, datetime
import json
import math
from typing import Any, Mapping

MODEL = "SPOT_V4_ENTRY_PLANNER_OUTCOME_V1"
SCHEMA_VERSION = "1.0.0"
EXECUTION_EFFECT = "NONE"
EPSILON = 1e-12


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def utc_iso(value: Any) -> str:
    stamp = _ts(value)
    if stamp is None:
        raise ValueError(f"TIMESTAMP_INVALID:{value}")
    return stamp.isoformat().replace("+00:00", "Z")


def new_outcome(plan: Mapping[str, Any]) -> dict[str, Any]:
    plan_state = str(plan.get("entry_plan_state") or plan.get("status") or "").upper()
    waiting = plan_state == "WAITING_FOR_FILL"
    plan_at = plan.get("plan_frozen_at") or plan.get("entry_plan_created_at")
    targets = [dict(item) for item in (plan.get("targets") or []) if isinstance(item, Mapping)]
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "entry_plan_id": plan.get("entry_plan_id"),
        "setup_episode_id": plan.get("setup_episode_id"),
        "strategy_candidate_id": plan.get("strategy_candidate_id"),
        "detection_id": str(plan.get("strategy_candidate_id") or "").split("::", 1)[0],
        "matrix_cell": plan.get("matrix_cell"),
        "symbol": plan.get("symbol"),
        "entry_type": plan.get("entry_type"),
        "fill_state": "WAITING" if waiting else "EVIDENCE_MISSING",
        "fill_model": "POINT_SNAPSHOT_CROSS_PROXY",
        "plan_frozen_at": plan_at,
        "first_observation_at": None,
        "last_observation_at": None,
        "last_observation_price": None,
        "breakout_armed": False,
        "breakout_armed_at": None,
        "first_entry_touch_at": None,
        "fill_at": None,
        "fill_price": None,
        "time_to_fill_min": None,
        "plan_to_touch_seconds": None,
        "plan_to_fill_seconds": None,
        "planned_entry_mid": plan.get("entry_reference_price"),
        "actual_fill_price": None,
        "entry_slippage_pct": None,
        "invalidated_before_fill": False,
        "invalidated_at": None,
        "expired_before_fill": False,
        "no_fill_reason": None,
        "first_tp_hit": None,
        "highest_tp_hit": 0,
        "first_hit_at": {f"TP{idx}": None for idx in range(1, len(targets) + 1)},
        "planner_mfe_pct": None,
        "planner_mae_pct": None,
        "planner_window_high": None,
        "planner_window_low": None,
        "detection_mfe_pct": None,
        "detection_mae_pct": None,
        "avoided_pre_fill_drawdown_pct": None,
        "post_fill_tp_hit": False,
        "targets": targets,
        "same_bar_ambiguity": None,
        "selection_uses_outcome": False,
        "market_fetch": False,
    }


def _crossed_down(previous: float | None, current: float, level: float) -> bool:
    return previous is not None and previous > level + EPSILON and current <= level + EPSILON


def _fill_candidate(plan: Mapping[str, Any], state: Mapping[str, Any], *, price: float) -> tuple[bool, bool]:
    entry_type = str(plan.get("entry_type") or "").upper()
    reference = _float(plan.get("entry_reference_price"))
    previous = _float(state.get("last_observation_price"))
    if reference is None or reference <= 0:
        return False, bool(state.get("breakout_armed"))
    if entry_type == "CURRENT_PRICE":
        ceiling = _float(plan.get("max_entry_ceiling")) or reference
        return price <= ceiling + EPSILON, bool(state.get("breakout_armed"))
    if entry_type == "PENDING_PULLBACK":
        return (abs(price - reference) <= max(EPSILON, abs(reference) * 1e-10) or _crossed_down(previous, price, reference), bool(state.get("breakout_armed")))
    if entry_type == "PENDING_RETEST":
        armed = bool(state.get("breakout_armed"))
        if previous is not None and max(previous, price) > reference + EPSILON:
            armed = True
        if not armed:
            return False, False
        touched = abs(price - reference) <= max(EPSILON, abs(reference) * 1e-10) or _crossed_down(previous, price, reference)
        return touched, armed
    return False, bool(state.get("breakout_armed"))


def apply_observation(plan: Mapping[str, Any], outcome: Mapping[str, Any], *, observed_at: Any, current_price: Any) -> dict[str, Any]:
    updated = json.loads(json.dumps(dict(outcome)))
    observed = _ts(observed_at)
    plan_at = _ts(plan.get("plan_frozen_at") or plan.get("entry_plan_created_at"))
    price = _float(current_price)
    if observed is None or plan_at is None or price is None or price <= 0:
        return updated
    if observed <= plan_at:
        return updated
    last_at = _ts(updated.get("last_observation_at"))
    if last_at is not None and observed <= last_at:
        return updated
    if updated.get("first_observation_at") is None:
        updated["first_observation_at"] = utc_iso(observed)
    fill_state = str(updated.get("fill_state") or "").upper()
    invalid = _float(plan.get("execution_invalid") or plan.get("invalidation_price"))
    if fill_state == "WAITING":
        if invalid is not None and price <= invalid + EPSILON:
            updated["fill_state"] = "INVALID_BEFORE_FILL"
            updated["invalidated_before_fill"] = True
            updated["invalidated_at"] = utc_iso(observed)
            updated["no_fill_reason"] = "EXECUTION_INVALID_BEFORE_FILL"
        else:
            should_fill, armed = _fill_candidate(plan, updated, price=price)
            if armed and not updated.get("breakout_armed"):
                updated["breakout_armed"] = True
                updated["breakout_armed_at"] = utc_iso(observed)
            if should_fill:
                reference = _float(plan.get("entry_reference_price"))
                fill_price = price if str(plan.get("entry_type")).upper() == "CURRENT_PRICE" else reference
                if fill_price is not None and fill_price > 0:
                    updated["fill_state"] = "FILLED"
                    updated["first_entry_touch_at"] = utc_iso(observed)
                    updated["fill_at"] = utc_iso(observed)
                    updated["fill_price"] = round(fill_price, 12)
                    updated["actual_fill_price"] = round(fill_price, 12)
                    delay = max(0.0, (observed - plan_at).total_seconds())
                    updated["plan_to_touch_seconds"] = round(delay, 3)
                    updated["plan_to_fill_seconds"] = round(delay, 3)
                    updated["time_to_fill_min"] = round(delay / 60.0, 6)
                    planned = _float(plan.get("entry_reference_price"))
                    if planned is not None and planned > 0:
                        updated["entry_slippage_pct"] = round((fill_price / planned - 1.0) * 100.0, 6)
                    updated["planner_window_high"] = round(fill_price, 12)
                    updated["planner_window_low"] = round(fill_price, 12)
                    updated["planner_mfe_pct"] = 0.0
                    updated["planner_mae_pct"] = 0.0
    if str(updated.get("fill_state") or "").upper() == "FILLED":
        fill = _float(updated.get("fill_price"))
        fill_at = _ts(updated.get("fill_at"))
        if fill is not None and fill_at is not None and observed >= fill_at:
            high = _float(updated.get("planner_window_high")) or fill
            low = _float(updated.get("planner_window_low")) or fill
            high = max(high, price)
            low = min(low, price)
            updated["planner_window_high"] = round(high, 12)
            updated["planner_window_low"] = round(low, 12)
            updated["planner_mfe_pct"] = round((high / fill - 1.0) * 100.0, 6)
            updated["planner_mae_pct"] = round((low / fill - 1.0) * 100.0, 6)
            targets = updated.get("targets") or []
            for index, target in enumerate(targets, start=1):
                tp_price = _float(target.get("price")) if isinstance(target, Mapping) else None
                if tp_price is None or price + EPSILON < tp_price:
                    break
                label = f"TP{index}"
                if updated["first_hit_at"].get(label) is None:
                    updated["first_hit_at"][label] = utc_iso(observed)
                updated["highest_tp_hit"] = max(int(updated.get("highest_tp_hit") or 0), index)
                if updated.get("first_tp_hit") is None:
                    updated["first_tp_hit"] = label
                    updated["post_fill_tp_hit"] = True
    updated["last_observation_at"] = utc_iso(observed)
    updated["last_observation_price"] = round(price, 12)
    return updated


def attach_detection_outcome(outcome: Mapping[str, Any], *, detection_current: Mapping[str, Any]) -> dict[str, Any]:
    """Attach baseline outcome after selection for paired reporting only."""
    updated = json.loads(json.dumps(dict(outcome)))
    updated["detection_mfe_pct"] = _float(detection_current.get("mfe_pct"))
    updated["detection_mae_pct"] = _float(detection_current.get("mae_pct"))
    planner_mae = _float(updated.get("planner_mae_pct"))
    detection_mae = _float(updated.get("detection_mae_pct"))
    if planner_mae is not None and detection_mae is not None:
        updated["avoided_pre_fill_drawdown_pct"] = round(planner_mae - detection_mae, 6)
    return updated


def outcome_contract() -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "forward_only": True,
        "fill_model": "POINT_SNAPSHOT_CROSS_PROXY",
        "first_market_timestamp_must_be_after_plan": True,
        "historical_backfill": False,
        "selection_uses_outcome": False,
        "detection_outcome_role": "POST_SELECTION_PAIRED_REPORTING_ONLY",
        "market_fetch": False,
    }


__all__ = ["MODEL", "SCHEMA_VERSION", "EXECUTION_EFFECT", "new_outcome", "apply_observation", "attach_detection_outcome", "outcome_contract"]
