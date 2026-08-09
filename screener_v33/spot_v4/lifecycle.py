from __future__ import annotations

"""Exact-boundary Spot lifecycle and staged profit-lock research.

The module is observational.  It never changes the active stop or paper trade.
Price-path policies are activated only on the bar after a milestone is confirmed,
so same-bar high/low ordering is never invented.
"""

from datetime import UTC, datetime
import math
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_PAPER_LIFECYCLE_RESEARCH_V1"
MILESTONE_VERSION = "SPOT_V4_MULTI_TARGET_MILESTONE_TRACKER_V1"
LOCK_VERSION = "SPOT_V4_MULTI_STAGE_PROFIT_LOCK_SHADOW_V1"
NET_PNL_VERSION = "SPOT_V4_PROFIT_LOCK_NET_PNL_V1"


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
    if text.endswith(" UTC"):
        text = text[:-4] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    return parsed.astimezone(UTC) if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def exact_lifecycle_bars(
    bars: Iterable[Mapping[str, Any]], *, opened_at: Any, closed_at: Any
) -> list[dict[str, Any]]:
    """Return only fully-contained bars.

    A bar straddling actual fill/open or close is excluded.  This is intentionally
    conservative and prevents pre-fill highs/post-close lows from entering MFE,
    MAE or profit-lock evidence.
    """
    opened = _ts(opened_at)
    closed = _ts(closed_at)
    if opened is None or closed is None or closed <= opened:
        return []
    output: list[dict[str, Any]] = []
    for raw in bars:
        row = dict(raw)
        open_ts = _ts(row.get("open_time") or row.get("opened_at"))
        close_ts = _ts(row.get("close_time") or row.get("closed_at"))
        if open_ts is None or close_ts is None:
            continue
        if open_ts >= opened and close_ts <= closed and close_ts > open_ts:
            output.append(row)
    output.sort(key=lambda row: _ts(row.get("close_time") or row.get("closed_at")) or datetime.min.replace(tzinfo=UTC))
    return output


def track_milestones(
    *,
    entry: Any,
    stop: Any,
    targets: Iterable[Mapping[str, Any]],
    bars: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    entry_f, stop_f = _float(entry), _float(stop)
    if entry_f is None or stop_f is None or not (0 < stop_f < entry_f):
        return {"version": MILESTONE_VERSION, "valid": False, "reason": "INVALID_ENTRY_STOP"}
    risk = entry_f - stop_f
    ladder = sorted(
        [dict(item) for item in targets if (_float(item.get("price")) or 0) > entry_f],
        key=lambda item: float(item["price"]),
    )
    first_hit: dict[int, str] = {}
    highest_level = 0
    max_high = entry_f
    min_low = entry_f
    running_peak = entry_f
    max_giveback_pct = 0.0
    ambiguous_bars = 0
    stage_history: list[dict[str, Any]] = []
    for index, bar in enumerate(bars):
        high = _float(bar.get("high"))
        low = _float(bar.get("low"))
        close_at = _ts(bar.get("close_time") or bar.get("closed_at"))
        if high is None or low is None or close_at is None:
            continue
        max_high = max(max_high, high)
        min_low = min(min_low, low)
        if running_peak > 0 and low < running_peak:
            max_giveback_pct = max(max_giveback_pct, (running_peak - low) / running_peak * 100.0)
        running_peak = max(running_peak, high)
        reached = [level for level, item in enumerate(ladder, start=1) if high + 1e-12 >= float(item["price"])]
        stop_touched = low <= stop_f + 1e-12
        if reached and stop_touched:
            ambiguous_bars += 1
        for level in reached:
            if level not in first_hit:
                first_hit[level] = close_at.isoformat()
                highest_level = max(highest_level, level)
                stage_history.append({
                    "event": "TARGET_REACHED",
                    "level": level,
                    "at": close_at.isoformat(),
                    "bar_index": index,
                    "lock_eligible_from_bar_index": index + 1,
                })
    mfe_pct = (max_high / entry_f - 1.0) * 100.0
    mae_pct = (min_low / entry_f - 1.0) * 100.0
    return {
        "version": MILESTONE_VERSION,
        "execution_effect": "NONE",
        "valid": True,
        "entry": entry_f,
        "stop": stop_f,
        "risk_pct": round(risk / entry_f * 100.0, 6),
        "highest_tp_hit": highest_level,
        "first_hit_at": {str(k): v for k, v in sorted(first_hit.items())},
        "mfe_pct": round(mfe_pct, 6),
        "mae_pct": round(mae_pct, 6),
        "mfe_r": round((max_high - entry_f) / risk, 6),
        "mae_r": round((entry_f - min_low) / risk, 6),
        "max_giveback_pct": round(max_giveback_pct, 6),
        "same_bar_target_stop_ambiguity_count": ambiguous_bars,
        "stage_history": stage_history,
    }


def _lock_price(policy: str, *, entry: float, risk: float, reached_r: float, previous_target: float | None) -> float:
    policy = policy.upper()
    if policy == "PREVIOUS_MILESTONE_LOCK" and previous_target is not None:
        return max(entry, previous_target)
    if policy == "HALF_REACHED_R_LOCK":
        return entry + risk * max(0.0, reached_r * 0.50)
    if policy == "QUARTER_REACHED_R_LOCK":
        return entry + risk * max(0.0, reached_r * 0.25)
    raise ValueError(f"unknown policy: {policy}")


def replay_staged_profit_lock(
    *,
    entry: Any,
    stop: Any,
    targets: Iterable[Mapping[str, Any]],
    bars: Iterable[Mapping[str, Any]],
    policy: str,
) -> dict[str, Any]:
    entry_f, stop_f = _float(entry), _float(stop)
    if entry_f is None or stop_f is None or not (0 < stop_f < entry_f):
        return {"version": LOCK_VERSION, "valid": False, "reason": "INVALID_ENTRY_STOP"}
    risk = entry_f - stop_f
    ladder = sorted(
        [dict(item) for item in targets if (_float(item.get("price")) or 0) > entry_f],
        key=lambda item: float(item["price"]),
    )
    active_lock: float | None = None
    pending_lock: tuple[int, float, int] | None = None
    highest = 0
    previous_target: float | None = None
    events: list[dict[str, Any]] = []
    for index, bar in enumerate(bars):
        high = _float(bar.get("high"))
        low = _float(bar.get("low"))
        close_at = _ts(bar.get("close_time") or bar.get("closed_at"))
        if high is None or low is None or close_at is None:
            continue
        if pending_lock is not None and index >= pending_lock[0]:
            _, candidate, source_level = pending_lock
            active_lock = max(active_lock or stop_f, candidate)
            events.append({"event": "LOCK_ACTIVATED", "level": source_level, "price": active_lock, "at": close_at.isoformat(), "bar_index": index})
            pending_lock = None
        if active_lock is not None and low <= active_lock + 1e-12:
            return {
                "version": LOCK_VERSION,
                "execution_effect": "NONE",
                "valid": True,
                "policy": policy,
                "state": "LOCK_TRIGGERED",
                "exit_price": round(active_lock, 10),
                "exit_at": close_at.isoformat(),
                "exit_bar_index": index,
                "exit_r": round((active_lock - entry_f) / risk, 6),
                "highest_tp_reached": highest,
                "events": events,
            }
        reached = [level for level, item in enumerate(ladder, start=1) if high + 1e-12 >= float(item["price"])]
        if reached:
            level = max(reached)
            if level > highest:
                highest = level
                target_price = float(ladder[level - 1]["price"])
                reached_r = (target_price - entry_f) / risk
                candidate_lock = _lock_price(
                    policy,
                    entry=entry_f,
                    risk=risk,
                    reached_r=reached_r,
                    previous_target=previous_target,
                )
                pending_lock = (index + 1, candidate_lock, level)
                events.append({"event": "MILESTONE_CONFIRMED", "level": level, "price": target_price, "at": close_at.isoformat(), "bar_index": index, "lock_activates_next_bar": True})
                previous_target = target_price
    return {
        "version": LOCK_VERSION,
        "execution_effect": "NONE",
        "valid": True,
        "policy": policy,
        "state": "UNRESOLVED",
        "exit_price": None,
        "exit_at": None,
        "highest_tp_reached": highest,
        "active_lock": round(active_lock, 10) if active_lock is not None else None,
        "events": events,
    }


def score_spot_net_pnl(
    *,
    entry: Any,
    exit_price: Any,
    notional: Any,
    fee_rate: Any,
    actual_net_pnl: Any = None,
) -> dict[str, Any]:
    entry_f = _float(entry)
    exit_f = _float(exit_price)
    notional_f = _float(notional)
    fee_f = _float(fee_rate)
    actual = _float(actual_net_pnl)
    if entry_f is None or exit_f is None or notional_f is None or fee_f is None or entry_f <= 0 or notional_f <= 0 or fee_f < 0:
        return {"version": NET_PNL_VERSION, "scored": False, "reason": "ACCOUNTING_INPUT_INVALID"}
    quantity = notional_f / entry_f
    gross = quantity * (exit_f - entry_f)
    entry_fee = notional_f * fee_f
    exit_notional = quantity * exit_f
    exit_fee = exit_notional * fee_f
    net = gross - entry_fee - exit_fee
    return {
        "version": NET_PNL_VERSION,
        "execution_effect": "NONE",
        "scored": True,
        "gross_pnl": round(gross, 10),
        "entry_fee": round(entry_fee, 10),
        "exit_fee": round(exit_fee, 10),
        "total_fees": round(entry_fee + exit_fee, 10),
        "net_pnl": round(net, 10),
        "net_roi_pct": round(net / notional_f * 100.0, 6),
        "actual_net_pnl": actual,
        "delta_net_pnl": round(net - actual, 10) if actual is not None else None,
        "funding": 0.0,
    }


def promotion_gate(
    records: Iterable[Mapping[str, Any]],
    *,
    min_forward_trades: int = 50,
    min_win_rate_pct: float = 65.0,
    min_profit_factor: float = 2.0,
) -> dict[str, Any]:
    forward = [dict(row) for row in records if str(row.get("cohort_provenance") or "").upper() == "FORWARD_PRE_ENTRY_FROZEN" and bool(row.get("scored"))]
    wins = [float(row.get("net_pnl") or 0.0) for row in forward if float(row.get("net_pnl") or 0.0) > 0]
    losses = [abs(float(row.get("net_pnl") or 0.0)) for row in forward if float(row.get("net_pnl") or 0.0) < 0]
    win_rate = len(wins) / len(forward) * 100.0 if forward else 0.0
    pf = sum(wins) / sum(losses) if losses else (float("inf") if wins else 0.0)
    hypothetical = sum(float(row.get("net_pnl") or 0.0) for row in forward)
    actual = sum(float(row.get("actual_net_pnl") or 0.0) for row in forward)
    passed = bool(
        len(forward) >= min_forward_trades
        and win_rate + 1e-9 >= min_win_rate_pct
        and (pf + 1e-9 >= min_profit_factor or not losses)
        and hypothetical > actual
    )
    return {
        "version": NET_PNL_VERSION,
        "execution_effect": "NONE",
        "forward_trade_count": len(forward),
        "net_win_rate_pct": round(win_rate, 6),
        "profit_factor": round(pf, 6) if math.isfinite(pf) else "INF",
        "hypothetical_total_net_pnl": round(hypothetical, 10),
        "actual_total_net_pnl": round(actual, 10),
        "decision": "CANDIDATE_FOR_SEPARATE_PAPER_SHADOW_PROMOTION" if passed else "HOLD_FORWARD_COHORT_INSUFFICIENT_OR_UNDERPERFORMING",
        "executor_integration": "NO",
    }


__all__ = [
    "exact_lifecycle_bars",
    "track_milestones",
    "replay_staged_profit_lock",
    "score_spot_net_pnl",
    "promotion_gate",
]
