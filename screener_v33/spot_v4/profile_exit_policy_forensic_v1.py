from __future__ import annotations

"""Management-independent Spot V4 movement labels and exit-policy replay.

Research-only.  The module never mutates READY, paper state, Telegram, or orders.
It consumes an already-filled trade plus conservative post-fill 5m bars.
Existing active stop/lock wins over a same-bar new target so target/stop order is
never invented.
"""

from collections import defaultdict
from datetime import UTC, datetime
import math
import statistics
from typing import Any, Iterable, Mapping

VERSION = "SPOT_V4_PROFILE_EXIT_POLICY_FORENSIC_V1"
EXECUTION_EFFECT = "NONE"
EPSILON = 1e-12

POLICY_SPLITS: dict[str, tuple[float, float, float]] = {
    "A_FULL_TP1": (1.00, 0.00, 0.00),
    "B_60_20_20": (0.60, 0.20, 0.20),
    "C_50_20_30": (0.50, 0.20, 0.30),
    "D_40_30_30": (0.40, 0.30, 0.30),
    "E_30_30_40": (0.30, 0.30, 0.40),
    "F_20_20_60": (0.20, 0.20, 0.60),
}
ADAPTIVE_POLICY = "G_ADAPTIVE_TP_LADDER"
POLICIES = tuple(POLICY_SPLITS) + (ADAPTIVE_POLICY,)
UNIVERSAL_BASELINE_POLICY = "B_60_20_20"


def fnum(value: Any) -> float | None:
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if math.isfinite(out) else None


def ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    text = str(value).strip().replace("Z", "+00:00")
    try:
        out = datetime.fromisoformat(text)
    except ValueError:
        return None
    return out.astimezone(UTC) if out.tzinfo else out.replace(tzinfo=UTC)


def bar_time(row: Mapping[str, Any]) -> datetime | None:
    return ts(row.get("close_time") or row.get("closed_at") or row.get("open_time"))


def sorted_targets(targets: Iterable[Mapping[str, Any]], *, entry: float) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw in targets:
        row = dict(raw)
        price = fnum(row.get("price"))
        if price is not None and price > entry:
            row["price"] = price
            rows.append(row)
    rows.sort(key=lambda row: float(row["price"]))
    for idx, row in enumerate(rows, start=1):
        row["level"] = idx
    return rows[:10]


def policy_target_fractions(policy: str, target_count: int) -> list[float]:
    name = str(policy).upper()
    if name in POLICY_SPLITS:
        first, second, runner = POLICY_SPLITS[name]
        if target_count <= 0:
            return []
        if target_count == 1:
            # Remaining quantity cannot be credited to a non-existent TP2.
            return [first]
        return [first, second] + [0.0] * max(0, target_count - 2) + [runner]
    if name == ADAPTIVE_POLICY:
        count = max(1, min(10, int(target_count)))
        return [1.0 / count] * count
    raise ValueError(f"UNKNOWN_EXIT_POLICY:{policy}")


def _sell(
    *,
    fraction: float,
    price: float,
    entry: float,
    fee_rate: float,
    state: dict[str, float],
) -> None:
    fraction = max(0.0, min(float(fraction), state["remaining_fraction"]))
    if fraction <= EPSILON:
        return
    proceeds = fraction * price / entry
    state["gross_proceeds_ratio"] += proceeds
    state["exit_fee_ratio"] += proceeds * fee_rate
    state["remaining_fraction"] -= fraction


def replay_policy(
    *,
    policy: str,
    entry: Any,
    stop: Any,
    targets: Iterable[Mapping[str, Any]],
    bars: Iterable[Mapping[str, Any]],
    fee_rate: float = 0.001,
) -> dict[str, Any]:
    """Replay one fixed/adaptive exit policy on conservative post-fill bars.

    A-F semantics:
      TP1 sells split[0], TP2 sells split[1], residual is runner.  Original
      structural stop stays active until TP2.  After TP2, break-even activates
      on the next bar; each TP3+ confirms a previous-milestone lock for the next
      bar.  If TP2 is never reached, residual remains on the original stop.

    G semantics:
      Equal-weight liquidation across all frozen valid targets (max 10), with
      the same stop/BE/previous-milestone safety lifecycle.
    """
    name = str(policy).upper()
    entry_f, stop_f = fnum(entry), fnum(stop)
    if entry_f is None or stop_f is None or not (0 < stop_f < entry_f):
        return {"valid": False, "reason": "INVALID_ENTRY_STOP", "policy": name}
    ladder = sorted_targets(targets, entry=entry_f)
    if not ladder:
        return {"valid": False, "reason": "NO_TARGETS", "policy": name}
    rows = [dict(row) for row in bars]
    rows.sort(key=lambda row: bar_time(row) or datetime.max.replace(tzinfo=UTC))
    fee = max(0.0, float(fee_rate))

    fixed = POLICY_SPLITS.get(name)
    adaptive = name == ADAPTIVE_POLICY
    if fixed is None and not adaptive:
        return {"valid": False, "reason": "UNKNOWN_POLICY", "policy": name}

    state = {
        "remaining_fraction": 1.0,
        "gross_proceeds_ratio": 0.0,
        "exit_fee_ratio": 0.0,
    }
    events: list[dict[str, Any]] = []
    highest = 0
    active_stop = stop_f
    pending_lock: tuple[int, float, int] | None = None
    ambiguity = 0
    exit_at: str | None = None
    window_close = entry_f
    tp1_at: str | None = None
    tp2_at: str | None = None

    if adaptive:
        fractions = [1.0 / len(ladder)] * len(ladder)
        fixed_runner_fraction = 0.0
    else:
        tp1_fraction, tp2_fraction, fixed_runner_fraction = fixed
        fractions = [0.0] * len(ladder)
        fractions[0] = tp1_fraction
        if len(ladder) >= 2:
            fractions[1] = tp2_fraction

    for index, row in enumerate(rows):
        high, low = fnum(row.get("high")), fnum(row.get("low"))
        op, close = fnum(row.get("open")), fnum(row.get("close"))
        at = bar_time(row)
        if close is not None:
            window_close = close
        if high is None or low is None or at is None:
            continue

        if pending_lock is not None and index >= pending_lock[0]:
            _, candidate, source_level = pending_lock
            active_stop = max(active_stop, candidate)
            events.append({
                "event": "LOCK_ACTIVATED",
                "source_level": source_level,
                "price": active_stop,
                "bar_index": index,
                "at": at.isoformat(),
            })
            pending_lock = None

        reached = [
            level
            for level, target in enumerate(ladder, start=1)
            if level > highest and high + EPSILON >= float(target["price"])
        ]
        stop_touched = low <= active_stop + EPSILON
        if stop_touched:
            if reached:
                ambiguity += 1
                events.append({
                    "event": "STOP_TARGET_SAME_BAR_AMBIGUOUS",
                    "active_stop": active_stop,
                    "candidate_levels": reached,
                    "bar_index": index,
                    "at": at.isoformat(),
                })
            exit_price = active_stop
            if op is not None and op < active_stop:
                exit_price = op
            _sell(
                fraction=state["remaining_fraction"],
                price=exit_price,
                entry=entry_f,
                fee_rate=fee,
                state=state,
            )
            exit_at = at.isoformat()
            events.append({"event": "STOP_OR_LOCK_EXIT", "price": exit_price, "bar_index": index, "at": exit_at})
            break

        if not reached:
            continue

        new_highest = max(reached)
        for level in range(highest + 1, new_highest + 1):
            target_price = float(ladder[level - 1]["price"])
            sell_fraction = fractions[level - 1] if level - 1 < len(fractions) else 0.0
            if sell_fraction > EPSILON:
                _sell(
                    fraction=sell_fraction,
                    price=target_price,
                    entry=entry_f,
                    fee_rate=fee,
                    state=state,
                )
                events.append({
                    "event": "TARGET_PARTIAL_EXIT",
                    "level": level,
                    "fraction": sell_fraction,
                    "price": target_price,
                    "bar_index": index,
                    "at": at.isoformat(),
                })
            if level == 1:
                tp1_at = at.isoformat()
                if name == "A_FULL_TP1":
                    exit_at = at.isoformat()
                    state["remaining_fraction"] = 0.0
                    break
            elif level == 2:
                tp2_at = at.isoformat()
                # BE is known only after TP2 close and becomes active next bar.
                pending_lock = (index + 1, entry_f, 2)
            elif level >= 3:
                previous_target = float(ladder[level - 2]["price"])
                pending_lock = (index + 1, max(entry_f, previous_target), level)
        highest = max(highest, new_highest)
        if state["remaining_fraction"] <= EPSILON:
            state["remaining_fraction"] = 0.0
            exit_at = exit_at or at.isoformat()
            break

    if state["remaining_fraction"] > EPSILON:
        # For fixed policies the residual runner is whatever remains after TP2;
        # if TP2 was never reached it still exits at the original/active stop or
        # window close.  For G this closes unreached equal-weight slices.
        _sell(
            fraction=state["remaining_fraction"],
            price=window_close,
            entry=entry_f,
            fee_rate=fee,
            state=state,
        )
        exit_at = exit_at or (bar_time(rows[-1]).isoformat() if rows and bar_time(rows[-1]) else None)
        events.append({"event": "WINDOW_END_EXIT", "price": window_close, "at": exit_at})

    gross_return = (state["gross_proceeds_ratio"] - 1.0) * 100.0
    net_return = (
        state["gross_proceeds_ratio"]
        - 1.0
        - fee
        - state["exit_fee_ratio"]
    ) * 100.0
    return {
        "version": VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "valid": True,
        "policy": name,
        "state": "EXITED",
        "highest_tp_reached": highest,
        "tp1_at": tp1_at,
        "tp2_at": tp2_at,
        "exit_at": exit_at,
        "gross_return_pct": round(gross_return, 6),
        "net_return_pct": round(net_return, 6),
        "same_bar_ambiguity_count": ambiguity,
        "events": events,
        "remaining_fraction": round(state["remaining_fraction"], 12),
        "fixed_runner_fraction": fixed_runner_fraction,
    }


def movement_profile(
    *,
    canonical_outcome: str,
    highest_tp_hit: int,
    mfe_pct: float | None,
    tp2_delay_hours: float | None,
) -> str:
    outcome = str(canonical_outcome or "").upper()
    if outcome == "STOP_FIRST":
        return "DIRECT_FAILURE"
    if outcome != "TP1_FIRST":
        return "UNRESOLVED"
    highest = int(highest_tp_hit or 0)
    mfe = float(mfe_pct or 0.0)
    if highest <= 1:
        return "TP1_ONLY_NO_FOLLOW_THROUGH"
    if highest >= 6 or mfe >= 30.0:
        return "MAJOR_EXPANSION"
    if tp2_delay_hours is not None and tp2_delay_hours > 24.0:
        return "SWING_DELAYED_RUNNER"
    if highest >= 4:
        return "MULTI_STAGE_RUNNER"
    return "SHORT_CONTINUATION"


def causal_profile_key(
    *,
    target_profile: str,
    target_count: int,
    time_to_tp1_hours: float | None,
    pre_tp1_mae_r: float | None,
) -> tuple[str, str, str, str]:
    depth = "DEPTH_1_3" if target_count <= 3 else "DEPTH_4_5" if target_count <= 5 else "DEPTH_6_10"
    t = float(time_to_tp1_hours) if time_to_tp1_hours is not None else float("inf")
    speed = "TP1_LE_1H" if t <= 1.0 else "TP1_LE_6H" if t <= 6.0 else "TP1_LE_24H" if t <= 24.0 else "TP1_GT_24H"
    mae = float(pre_tp1_mae_r) if pre_tp1_mae_r is not None else float("inf")
    adverse = "MAE_LE_0_5R" if mae <= 0.5 else "MAE_LE_1R" if mae <= 1.0 else "MAE_GT_1R"
    return (str(target_profile or "UNKNOWN").upper(), depth, speed, adverse)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def train_causal_policy_selector(
    rows: Iterable[Mapping[str, Any]],
    *,
    prior_weight: float = 8.0,
    min_specific_n: int = 3,
) -> dict[str, Any]:
    """Train a hierarchical selector using only features known by TP1.

    Policy outcome is learned on the chronological train sample.  Group means
    are shrunk toward the train-global policy mean; sparse cells fall back from
    full key -> profile/depth/speed -> profile/depth -> profile -> global.
    """
    data = [dict(row) for row in rows if str(row.get("canonical_outcome") or "") == "TP1_FIRST"]
    global_values: dict[str, list[float]] = {p: [] for p in POLICIES}
    buckets: dict[tuple[str, ...], dict[str, list[float]]] = defaultdict(lambda: {p: [] for p in POLICIES})
    for row in data:
        key = tuple(row.get("causal_profile_key") or ())
        if len(key) != 4:
            continue
        levels = (key, key[:3], key[:2], key[:1])
        for policy in POLICIES:
            payload = row.get("policy_results", {}).get(policy, {})
            value = fnum(payload.get("net_return_pct")) if isinstance(payload, Mapping) else None
            if value is None:
                continue
            global_values[policy].append(value)
            for level in levels:
                buckets[level][policy].append(value)

    global_means = {p: _mean(v) for p, v in global_values.items()}
    global_policy = max(POLICIES, key=lambda p: global_means.get(p, float("-inf")))

    choices: dict[str, dict[str, Any]] = {}
    for key, policy_values in buckets.items():
        n = max((len(v) for v in policy_values.values()), default=0)
        if n < min_specific_n:
            continue
        scores: dict[str, float] = {}
        for policy in POLICIES:
            vals = policy_values[policy]
            prior = global_means.get(policy, 0.0)
            scores[policy] = (sum(vals) + prior_weight * prior) / (len(vals) + prior_weight) if vals else prior
        chosen = max(POLICIES, key=lambda p: scores[p])
        choices["|".join(key)] = {"policy": chosen, "n": n, "shrunk_scores": scores}
    return {
        "global_policy": global_policy,
        "global_means": global_means,
        "choices": choices,
        "prior_weight": prior_weight,
        "min_specific_n": min_specific_n,
        "train_tp1_count": len(data),
    }


def select_causal_policy(model: Mapping[str, Any], key: Iterable[str]) -> tuple[str, str]:
    parts = tuple(str(x) for x in key)
    choices = model.get("choices") if isinstance(model.get("choices"), Mapping) else {}
    for width in (4, 3, 2, 1):
        lookup = "|".join(parts[:width])
        payload = choices.get(lookup) if isinstance(choices, Mapping) else None
        if isinstance(payload, Mapping) and payload.get("policy") in POLICIES:
            return str(payload["policy"]), f"LEVEL_{width}"
    return str(model.get("global_policy") or UNIVERSAL_BASELINE_POLICY), "GLOBAL"


def summarize_returns(rows: Iterable[Mapping[str, Any]], *, policy: str) -> dict[str, Any]:
    records = [dict(row) for row in rows]
    values: list[float] = []
    gross_values: list[float] = []
    hold_hours: list[float] = []
    captures: list[float] = []
    givebacks: list[float] = []
    tp1_rows = 0
    tp1_to_loss = 0
    tp2plus = 0
    runner_delta = 0.0
    for row in records:
        payload = row.get("policy_results", {}).get(policy, {})
        if not isinstance(payload, Mapping):
            continue
        net = fnum(payload.get("net_return_pct"))
        gross = fnum(payload.get("gross_return_pct"))
        if net is None or gross is None:
            continue
        values.append(net)
        gross_values.append(gross)
        h = fnum(payload.get("holding_hours"))
        if h is not None:
            hold_hours.append(h)
        mfe = fnum(row.get("raw_mfe_pct"))
        if mfe is not None and mfe > EPSILON:
            captures.append(max(0.0, gross) / mfe * 100.0)
            givebacks.append(max(0.0, mfe - gross))
        if str(row.get("canonical_outcome") or "") == "TP1_FIRST":
            tp1_rows += 1
            if net <= 0:
                tp1_to_loss += 1
            if int(row.get("raw_highest_tp_hit") or 0) >= 2:
                tp2plus += 1
            base = row.get("policy_results", {}).get("A_FULL_TP1", {})
            if isinstance(base, Mapping):
                base_net = fnum(base.get("net_return_pct"))
                if base_net is not None:
                    runner_delta += net - base_net

    wins = [v for v in values if v > 0]
    losses = [abs(v) for v in values if v < 0]
    pf = sum(wins) / sum(losses) if losses else (float("inf") if wins else 0.0)
    # Fixed-$100 sequential normalization; this is not a capital-allocation replay.
    equity = 100.0
    peak = 100.0
    max_dd = 0.0
    for value in values:
        equity += value
        peak = max(peak, equity)
        if peak > 0:
            max_dd = max(max_dd, (peak - equity) / peak * 100.0)
    sorted_values = sorted(values)
    downside = None
    if sorted_values:
        idx = max(0, min(len(sorted_values) - 1, math.floor((len(sorted_values) - 1) * 0.05)))
        downside = sorted_values[idx]
    total_hold = sum(hold_hours)
    return {
        "trade_count": len(values),
        "net_pnl_per_100_fixed_notional": round(sum(values), 6),
        "expectancy_pct": round(statistics.mean(values), 6) if values else None,
        "profit_factor": round(pf, 6) if math.isfinite(pf) else "INF",
        "win_rate_pct": round(len(wins) / len(values) * 100.0, 6) if values else None,
        "max_drawdown_pct_fixed100_sequence": round(max_dd, 6),
        "median_mfe_capture_pct": round(statistics.median(captures), 6) if captures else None,
        "median_giveback_pct_points": round(statistics.median(givebacks), 6) if givebacks else None,
        "median_profit_retention_ratio_pct": round(statistics.median(captures), 6) if captures else None,
        "tp1_to_loss_conversion_pct": round(tp1_to_loss / tp1_rows * 100.0, 6) if tp1_rows else None,
        "tp2plus_continuation_rate_pct": round(tp2plus / tp1_rows * 100.0, 6) if tp1_rows else None,
        "runner_contribution_vs_full_tp1_pct_points": round(runner_delta, 6),
        "median_holding_hours": round(statistics.median(hold_hours), 6) if hold_hours else None,
        "capital_recycling_efficiency_pct_points_per_24h": round(sum(values) / total_hold * 24.0, 6) if total_hold > 0 else None,
        "downside_tail_p05_return_pct": round(downside, 6) if downside is not None else None,
        "exit_efficiency_median_pct": round(statistics.median(captures), 6) if captures else None,
    }


__all__ = [
    "VERSION",
    "POLICIES",
    "UNIVERSAL_BASELINE_POLICY",
    "replay_policy",
    "movement_profile",
    "causal_profile_key",
    "train_causal_policy_selector",
    "select_causal_policy",
    "summarize_returns",
]
