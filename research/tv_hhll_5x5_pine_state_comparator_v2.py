from __future__ import annotations

"""Read-only causal Pine v6 HHLL state comparator for existing BS structure research.

Translation target: Library hh-script(1).md (hl/zz, valuewhen, findprevious,
a..e). Never substitute this for canonical pivots, READY, execution or SL.
Pine's equal-value pivot tie ordering must be certified against TV export
before parity can be claimed for plateaus or simultaneous pivots.
"""

from typing import Any

import pandas as pd

MODEL = "TV_HHLL_V6_5X5_CAUSAL_STATE_COMPARATOR"
LEFT, RIGHT, MAX_LOOKBACK = 5, 5, 300
DECISION_AUTHORITY = "NONE"
SAFETY = {
    "research_only": True,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
}


def classify_pattern(a: float, b: float | None, c: float | None,
                     d: float | None, e: float | None) -> str | None:
    """Exactly the four independent boolean clauses from user Pine v6."""
    if any(v is None for v in (b, c, d, e)):
        return None
    if a > b and a > c and c > b and c > d:
        return "HH"
    if a < b and a < c and c < b and c < d:
        return "LL"
    if ((a >= c and (b > c and b > d and d > c and d > e))
            or (a < b and a > c and b < d)):
        return "HL"
    if ((a <= c and (b < c and b < d and d < c and d < e))
            or (a > b and a < c and b > d)):
        return "LH"
    return None


def _frame_closed(frame: pd.DataFrame, cutoff: Any) -> pd.DataFrame:
    required = {"open", "high", "low", "close", "open_time", "close_time"}
    if not isinstance(frame, pd.DataFrame) or not required.issubset(frame.columns):
        raise ValueError("OHLC_WITH_EXPLICIT_CLOSE_TIME_REQUIRED")
    if cutoff is None:
        raise ValueError("CAUSAL_DECISION_CUTOFF_REQUIRED")
    cutoff_ts = pd.Timestamp(cutoff)
    if cutoff_ts.tzinfo is None:
        raise ValueError("CUTOFF_TIMEZONE_REQUIRED")
    data = frame.copy()
    data["close_time"] = pd.to_datetime(data["close_time"], utc=True, errors="coerce")
    if data["close_time"].isna().any():
        raise ValueError("INVALID_CANDLE_OR_TIMESTAMP")
    # All price, open-time and closed-flag validation is as-of the decision.
    # Future prices must not influence a valid earlier prefix replay.
    data = data.loc[data["close_time"] <= cutoff_ts].copy()
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True, errors="coerce")
    for key in ("open", "high", "low", "close"):
        data[key] = pd.to_numeric(data[key], errors="coerce")
    if data[list(required)].isna().any().any():
        raise ValueError("INVALID_CANDLE_OR_TIMESTAMP")
    if not data["close_time"].is_monotonic_increasing or data["close_time"].duplicated().any():
        raise ValueError("UNSORTED_OR_DUPLICATE_CLOSE_TIME")
    if (data["open_time"] >= data["close_time"]).any():
        raise ValueError("NONPOSITIVE_BAR_DURATION")
    if (data["high"] < data["low"]).any():
        raise ValueError("INVALID_OHLC_RANGE")
    if "is_closed" in data.columns:
        closed = data["is_closed"].eq(True).tolist()
        first_open = next((i for i, ok in enumerate(closed) if not ok), len(closed))
        if any(closed[first_open:]):
            raise ValueError("INTERIOR_UNCONFIRMED_BAR")
        data = data.iloc[:first_open]
    return data.reset_index(drop=True)


def _findprevious(events: list[dict[str, Any]], direction: int,
                  confirmed_index: int, lookback: int) -> list[float | None]:
    """Pine backward confirmation-bar scans, x=1..max_lookback."""
    wanted = (-direction, direction, -direction, direction)
    last_offset = 0
    found: list[float | None] = []
    for target in wanted:
        value = None
        for e in reversed(events):
            distance = confirmed_index - e["confirmed_index"]
            if distance <= last_offset or distance > lookback:
                continue
            if e["direction"] == target:
                value = e["price"]
                last_offset = distance
                break
        if value is None:
            # Pine continues with xx=0 when prior search fails; four
            # required values remain unavailable unless later found.
            found.append(None)
        else:
            found.append(value)
    return found


def compare_hhll(
    frame: pd.DataFrame, *, decision_cutoff: Any,
    left: int = LEFT, right: int = RIGHT, max_lookback: int = MAX_LOOKBACK,
) -> dict[str, Any]:
    if left < 1 or right < 1 or max_lookback < 1:
        raise ValueError("INVALID_PINE_PIVOT_PARAMETERS")
    data = _frame_closed(frame, decision_cutoff)
    highs = data["high"].to_numpy(dtype=float)
    lows = data["low"].to_numpy(dtype=float)

    events: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    # Pine hl can remain a direction even on a bar whose zz was removed.
    # Retaining this history is necessary for ta.valuewhen(hl!=0, hl, 1).
    hl_history: list[int] = []
    last_zigzag: float | None = None

    for k in range(left + right, len(data)):
        i = k - right
        high = highs[i]
        low = lows[i]
        # Assumption for Pine plateau ties: newest candidate in a plateau
        # wins (left inclusive / right strict); needs TV-export verification.
        is_high = all(high >= v for v in highs[i-left:i]) and all(
            high > v for v in highs[i+1:k+1]
        )
        is_low = all(low <= v for v in lows[i-left:i]) and all(
            low < v for v in lows[i+1:k+1]
        )
        if not is_high and not is_low:
            continue
        # Script priority: if both pivots confirm on one bar, use HIGH.
        direction = 1 if is_high else -1
        price = float(high if is_high else low)
        prev_hl = next((v for v in reversed(hl_history) if v), None)
        prev_zz = last_zigzag
        reason: str | None = None

        if prev_hl == direction and prev_zz is not None:
            if direction == -1 and price > prev_zz:
                reason = "WEAKER_SAME_DIRECTION_LOW"
            elif direction == 1 and price < prev_zz:
                reason = "WEAKER_SAME_DIRECTION_HIGH"
        if reason is None and prev_hl == -direction and prev_zz is not None:
            if direction == -1 and price > prev_zz:
                reason = "INCONSISTENT_LOW_AFTER_HIGH"
            elif direction == 1 and price < prev_zz:
                reason = "INCONSISTENT_HIGH_AFTER_LOW"
        # pine evaluates hl-valuewhen history after the same-bar raw
        # assignment but before the final zz := na(hl) ? na : zz.
        hl_history.append(direction if reason is None or reason.startswith("WEAKER") else 0)
        if reason:
            rejected.append({
                "pivot_index": i, "confirmed_index": k,
                "direction": direction, "price": price, "reason": reason,
            })
            continue
        b, c, d, e = _findprevious(events, direction, k, max_lookback)
        label = classify_pattern(price, b, c, d, e)
        event = {
            "pivot_index": i, "confirmed_index": k,
            "kind": "HIGH" if direction == 1 else "LOW",
            "direction": direction, "price": price, "label": label,
            "pivot_time": data.iloc[i]["open_time"].isoformat(),
            "available_at": data.iloc[k]["close_time"].isoformat(),
            "pattern": {"a": price, "b": b, "c": c, "d": d, "e": e},
        }
        events.append(event)
        last_zigzag = price
    return {
        "model": MODEL,
        "decision_authority": DECISION_AUTHORITY,
        "safety": dict(SAFETY),
        "left": left, "right": right, "max_lookback": max_lookback,
        "decision_cutoff": pd.Timestamp(decision_cutoff).isoformat(),
        "closed_bar_count": len(data),
        "points": events,
        "labeled_points": [e for e in events if e["label"] is not None],
        "rejected_candidates": rejected,
        "tie_handling": "ASSUMED_LAST_IN_PLATEAU_NOT_TV_VERIFIED",
        "parity_status": "PARTIAL_SOURCE_SEMANTIC_NOT_TV_EXPORT_CERTIFIED",
    }

