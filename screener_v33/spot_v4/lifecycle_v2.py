from __future__ import annotations

"""SPOT V4 P3 post-TP1 staged runner lifecycle research.

The runner is observational only.  It activates only after canonical TP1 has
been confirmed, starts with a break-even lock on the next bar, never loosens a
lock, and never invents same-bar ordering.  P1 ranking is not an input.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
import math
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_POST_TP1_STAGED_RUNNER_V2"
EXECUTION_EFFECT = "NONE"
EPSILON = 1e-12

PREVIOUS_MILESTONE_LOCK = "PREVIOUS_MILESTONE_LOCK"
HALF_REACHED_R_LOCK = "HALF_REACHED_R_LOCK"
QUARTER_REACHED_R_LOCK = "QUARTER_REACHED_R_LOCK"
POLICIES = (
    PREVIOUS_MILESTONE_LOCK,
    HALF_REACHED_R_LOCK,
    QUARTER_REACHED_R_LOCK,
)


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


def _bar_time(row: Mapping[str, Any]) -> datetime | None:
    return _ts(row.get("close_time") or row.get("closed_at") or row.get("open_time"))


def _sorted_targets(targets: Iterable[Mapping[str, Any]], *, entry: float) -> list[dict[str, Any]]:
    rows = [dict(item) for item in targets if (_float(item.get("price")) or 0.0) > entry]
    rows.sort(key=lambda item: float(item["price"]))
    for index, row in enumerate(rows, start=1):
        row["level"] = int(row.get("level") or index)
    return rows


def _candidate_lock(
    policy: str,
    *,
    entry: float,
    risk: float,
    reached_level: int,
    reached_price: float,
    prior_target_price: float | None,
) -> float:
    policy = str(policy).upper()
    # Canonical contract: TP1 always arms break-even from the next bar.
    if reached_level <= 1:
        return entry
    reached_r = (reached_price - entry) / risk
    if policy == PREVIOUS_MILESTONE_LOCK:
        return max(entry, prior_target_price if prior_target_price is not None else entry)
    if policy == HALF_REACHED_R_LOCK:
        return max(entry, entry + risk * reached_r * 0.50)
    if policy == QUARTER_REACHED_R_LOCK:
        return max(entry, entry + risk * reached_r * 0.25)
    raise ValueError(f"UNKNOWN_RUNNER_POLICY:{policy}")


@dataclass(frozen=True)
class RunnerReplay:
    policy: str
    state: str
    runner_exit_price: float | None
    runner_exit_at: str | None
    highest_tp_reached: int
    active_lock: float | None
    tp1_bar_index: int | None
    same_bar_ambiguity_count: int
    window_end_close: float | None
    events: tuple[Mapping[str, Any], ...]


def replay_post_tp1_runner(
    bars: Iterable[Mapping[str, Any]],
    *,
    entry: Any,
    stop: Any,
    targets: Iterable[Mapping[str, Any]],
    policy: str,
) -> RunnerReplay:
    entry_f = _float(entry)
    stop_f = _float(stop)
    if entry_f is None or stop_f is None or not (0 < stop_f < entry_f):
        return RunnerReplay(policy, "INVALID_GEOMETRY", None, None, 0, None, None, 0, None, tuple())
    ladder = _sorted_targets(targets, entry=entry_f)
    if not ladder:
        return RunnerReplay(policy, "NO_TARGETS", None, None, 0, None, None, 0, None, tuple())
    if str(policy).upper() not in POLICIES:
        return RunnerReplay(policy, "UNKNOWN_POLICY", None, None, 0, None, None, 0, None, tuple())

    rows = [dict(row) for row in bars]
    rows.sort(key=lambda row: _bar_time(row) or datetime.max.replace(tzinfo=UTC))
    tp1 = float(ladder[0]["price"])
    risk = entry_f - stop_f
    tp1_index: int | None = None
    events: list[dict[str, Any]] = []
    ambiguity = 0

    # Find canonical TP1 observation.  The TP1 bar itself cannot activate or
    # trigger a new lock; runner management starts on the following bar.
    for index, row in enumerate(rows):
        high = _float(row.get("high"))
        low = _float(row.get("low"))
        at = _bar_time(row)
        if high is None or low is None or at is None:
            continue
        if high + EPSILON >= tp1:
            if low <= stop_f + EPSILON:
                ambiguity += 1
            tp1_index = index
            events.append({
                "event": "TP1_CONFIRMED",
                "level": 1,
                "price": tp1,
                "at": at.isoformat(),
                "bar_index": index,
                "runner_active_from_bar_index": index + 1,
                "be_lock_from_next_bar": True,
            })
            break
        if low <= stop_f + EPSILON:
            return RunnerReplay(
                str(policy).upper(), "STOP_BEFORE_TP1", stop_f, at.isoformat(), 0,
                None, None, ambiguity, _float(row.get("close")), tuple(events),
            )

    if tp1_index is None:
        window_close = _float(rows[-1].get("close")) if rows else None
        return RunnerReplay(str(policy).upper(), "TP1_NOT_OBSERVED", None, None, 0, None, None, ambiguity, window_close, tuple(events))

    highest = 1
    active_lock: float | None = None
    pending_lock: tuple[int, float, int] = (tp1_index + 1, entry_f, 1)
    prior_target_price: float | None = tp1
    window_close: float | None = None

    for index in range(tp1_index + 1, len(rows)):
        row = rows[index]
        high = _float(row.get("high"))
        low = _float(row.get("low"))
        op = _float(row.get("open"))
        close = _float(row.get("close"))
        at = _bar_time(row)
        if close is not None:
            window_close = close
        if high is None or low is None or at is None:
            continue

        if pending_lock is not None and index >= pending_lock[0]:
            _, candidate, source_level = pending_lock
            active_lock = max(active_lock if active_lock is not None else stop_f, candidate)
            events.append({
                "event": "LOCK_ACTIVATED",
                "source_level": source_level,
                "price": active_lock,
                "at": at.isoformat(),
                "bar_index": index,
            })
            pending_lock = None

        # Existing lock has priority over same-bar new target evidence.  If the
        # bar touches both, target order is unknowable and is not credited.
        reached_levels = [
            int(target.get("level") or level)
            for level, target in enumerate(ladder, start=1)
            if int(target.get("level") or level) > highest
            and high + EPSILON >= float(target["price"])
        ]
        lock_touched = active_lock is not None and low <= active_lock + EPSILON
        if lock_touched:
            if reached_levels:
                ambiguity += 1
                events.append({
                    "event": "LOCK_TARGET_SAME_BAR_AMBIGUOUS",
                    "lock": active_lock,
                    "candidate_levels": reached_levels,
                    "at": at.isoformat(),
                    "bar_index": index,
                })
            exit_price = active_lock
            if op is not None and op < active_lock:
                exit_price = op
            return RunnerReplay(
                str(policy).upper(), "RUNNER_LOCK_EXIT", round(exit_price, 10),
                at.isoformat(), highest, round(active_lock, 10), tp1_index,
                ambiguity, window_close, tuple(events),
            )

        if reached_levels:
            new_level = max(reached_levels)
            reached_price = float(ladder[new_level - 1]["price"])
            previous_price = float(ladder[new_level - 2]["price"]) if new_level >= 2 else prior_target_price
            candidate = _candidate_lock(
                str(policy).upper(),
                entry=entry_f,
                risk=risk,
                reached_level=new_level,
                reached_price=reached_price,
                prior_target_price=previous_price,
            )
            if active_lock is not None:
                candidate = max(candidate, active_lock)
            pending_lock = (index + 1, candidate, new_level)
            highest = new_level
            prior_target_price = reached_price
            events.append({
                "event": "MILESTONE_CONFIRMED",
                "level": new_level,
                "price": reached_price,
                "at": at.isoformat(),
                "bar_index": index,
                "lock_candidate": candidate,
                "lock_activates_next_bar": True,
            })

    if window_close is None and rows:
        window_close = _float(rows[-1].get("close"))
    return RunnerReplay(
        str(policy).upper(), "WINDOW_END", window_close, None, highest,
        round(active_lock, 10) if active_lock is not None else None,
        tp1_index, ambiguity, window_close, tuple(events),
    )


def replay_as_dict(replay: RunnerReplay) -> dict[str, Any]:
    return {
        "version": VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "policy": replay.policy,
        "state": replay.state,
        "runner_exit_price": replay.runner_exit_price,
        "runner_exit_at": replay.runner_exit_at,
        "highest_tp_reached": replay.highest_tp_reached,
        "active_lock": replay.active_lock,
        "tp1_bar_index": replay.tp1_bar_index,
        "same_bar_ambiguity_count": replay.same_bar_ambiguity_count,
        "window_end_close": replay.window_end_close,
        "events": [dict(item) for item in replay.events],
        "runner_only_after_tp1": True,
        "lock_activation_next_bar_only": True,
        "lock_monotonic": True,
    }


def normalized_net_return_pct(
    *,
    entry: Any,
    stop: Any,
    tp1: Any,
    canonical_outcome: str,
    runner_exit: Any = None,
    tp1_fraction: float = 0.50,
    fee_rate: float = 0.001,
) -> dict[str, Any]:
    entry_f, stop_f, tp1_f = _float(entry), _float(stop), _float(tp1)
    runner_f = _float(runner_exit)
    if entry_f is None or stop_f is None or tp1_f is None or not (0 < stop_f < entry_f < tp1_f):
        return {"scored": False, "reason": "INVALID_GEOMETRY"}
    fraction = min(1.0, max(0.0, float(tp1_fraction)))
    fee = max(0.0, float(fee_rate))
    outcome = str(canonical_outcome or "").upper()
    entry_fee = fee
    if outcome == "STOP_FIRST":
        gross_proceeds = stop_f / entry_f
        exit_fee = gross_proceeds * fee
        net = gross_proceeds - 1.0 - entry_fee - exit_fee
        return {
            "scored": True,
            "canonical_outcome": outcome,
            "net_return_pct": round(net * 100.0, 6),
            "gross_return_pct": round((gross_proceeds - 1.0) * 100.0, 6),
            "entry_fee_pct": round(entry_fee * 100.0, 6),
            "exit_fee_pct": round(exit_fee * 100.0, 6),
        }
    if outcome != "TP1_FIRST":
        return {"scored": False, "reason": "UNRESOLVED_CANONICAL_OUTCOME"}
    if runner_f is None or runner_f <= 0:
        return {"scored": False, "reason": "RUNNER_EXIT_UNAVAILABLE"}
    gross_proceeds = fraction * (tp1_f / entry_f) + (1.0 - fraction) * (runner_f / entry_f)
    exit_fee = (
        fraction * (tp1_f / entry_f) * fee
        + (1.0 - fraction) * (runner_f / entry_f) * fee
    )
    net = gross_proceeds - 1.0 - entry_fee - exit_fee
    return {
        "scored": True,
        "canonical_outcome": outcome,
        "tp1_fraction": fraction,
        "runner_fraction": 1.0 - fraction,
        "runner_exit": runner_f,
        "net_return_pct": round(net * 100.0, 6),
        "gross_return_pct": round((gross_proceeds - 1.0) * 100.0, 6),
        "entry_fee_pct": round(entry_fee * 100.0, 6),
        "exit_fee_pct": round(exit_fee * 100.0, 6),
    }


def full_tp1_or_stop_benchmark(
    *, entry: Any, stop: Any, tp1: Any, canonical_outcome: str, fee_rate: float = 0.001
) -> dict[str, Any]:
    entry_f, stop_f, tp1_f = _float(entry), _float(stop), _float(tp1)
    if entry_f is None or stop_f is None or tp1_f is None or not (0 < stop_f < entry_f < tp1_f):
        return {"scored": False, "reason": "INVALID_GEOMETRY"}
    outcome = str(canonical_outcome or "").upper()
    if outcome == "TP1_FIRST":
        exit_price = tp1_f
    elif outcome == "STOP_FIRST":
        exit_price = stop_f
    else:
        return {"scored": False, "reason": "UNRESOLVED_CANONICAL_OUTCOME"}
    proceeds = exit_price / entry_f
    fee = max(0.0, float(fee_rate))
    net = proceeds - 1.0 - fee - proceeds * fee
    return {
        "scored": True,
        "canonical_outcome": outcome,
        "exit_price": exit_price,
        "net_return_pct": round(net * 100.0, 6),
        "gross_return_pct": round((proceeds - 1.0) * 100.0, 6),
    }


__all__ = [
    "PREVIOUS_MILESTONE_LOCK",
    "HALF_REACHED_R_LOCK",
    "QUARTER_REACHED_R_LOCK",
    "POLICIES",
    "RunnerReplay",
    "replay_post_tp1_runner",
    "replay_as_dict",
    "normalized_net_return_pct",
    "full_tp1_or_stop_benchmark",
]
