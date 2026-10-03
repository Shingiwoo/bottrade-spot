from __future__ import annotations

"""Read-only TradingView HH/HL 5x5 semantic comparator.

Mirrors the user-provided HH & LL Scalper v6 reference for causal replay.
Research only: no READY, PAPER, Telegram, strategy, risk, target, BE, or
live-order authority.

Critical invariant:
    pivot_time != available_at

A pivot at index i with right=5 is only observable after bar i+5 closes,
although TradingView visually plots the label back on the pivot candle.
"""

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

MODEL = "TV_HHLL_REFERENCE_5X5"
SCHEMA_VERSION = "1.0.0"
DEFAULT_LEFT = 5
DEFAULT_RIGHT = 5

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "execution_effect": "NONE",
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
}

_REQUIRED = {"open", "high", "low", "close"}


@dataclass(frozen=True, slots=True)
class TVPoint:
    direction: int
    kind: str
    pivot_index: int
    confirmed_index: int
    price: float
    pivot_time: str | None
    available_at: str | None
    label: str | None
    b: float | None
    c: float | None
    d: float | None
    e: float | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "direction": self.direction,
            "kind": self.kind,
            "pivot_index": self.pivot_index,
            "confirmed_index": self.confirmed_index,
            "price": round(self.price, 10),
            "pivot_time": self.pivot_time,
            "available_at": self.available_at,
            "label": self.label,
            "pattern": {"b": self.b, "c": self.c, "d": self.d, "e": self.e},
        }


def _iso(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    ts = pd.Timestamp(value)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    return ts.isoformat()


def _prepare(frame: pd.DataFrame, decision_cutoff: Any | None = None) -> pd.DataFrame:
    if frame is None or frame.empty or not _REQUIRED.issubset(frame.columns):
        return pd.DataFrame()
    data = frame.copy()
    for column in _REQUIRED:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    if time_col not in data.columns:
        return pd.DataFrame()
    data[time_col] = pd.to_datetime(data[time_col], utc=True, errors="coerce")
    if "open_time" in data.columns:
        data["open_time"] = pd.to_datetime(data["open_time"], utc=True, errors="coerce")
    data = (
        data.dropna(subset=[*_REQUIRED, time_col])
        .sort_values(time_col)
        .reset_index(drop=True)
    )
    if decision_cutoff is not None:
        cutoff = pd.Timestamp(decision_cutoff)
        cutoff = (
            cutoff.tz_localize("UTC")
            if cutoff.tzinfo is None
            else cutoff.tz_convert("UTC")
        )
        data = data[data[time_col] <= cutoff].reset_index(drop=True)
    return data


def _candidate_pivots(
    data: pd.DataFrame,
    left: int,
    right: int,
) -> dict[int, tuple[int, int, float]]:
    """Return confirmation-index -> pivot-index, direction, price."""
    out: dict[int, tuple[int, int, float]] = {}
    if data.empty or len(data) < left + right + 1:
        return out
    highs = data["high"].to_numpy(float)
    lows = data["low"].to_numpy(float)
    for i in range(left, len(data) - right):
        high_window = highs[i - left : i + right + 1]
        low_window = lows[i - left : i + right + 1]
        confirmed = i + right
        # Pine selects the pivot-high branch first when both are present.
        if highs[i] == float(np.max(high_window)):
            out[confirmed] = (i, 1, float(highs[i]))
        elif lows[i] == float(np.min(low_window)):
            out[confirmed] = (i, -1, float(lows[i]))
    return out


def classify_pattern(
    a: float,
    b: float | None,
    c: float | None,
    d: float | None,
    e: float | None,
) -> str | None:
    """Mirror the four Pine classification expressions exactly."""
    if any(value is None for value in (b, c, d, e)):
        return None
    assert b is not None and c is not None and d is not None and e is not None

    if a > b and a > c and c > b and c > d:
        return "HH"
    if a < b and a < c and c < b and c < d:
        return "LL"
    if (a >= c and (b > c and b > d and d > c and d > e)) or (
        a < b and a > c and b < d
    ):
        return "HL"
    if (a <= c and (b < c and b < d and d < c and d < e)) or (
        a > b and a < c and b > d
    ):
        return "LH"
    return None


def _find_previous(
    points: list[TVPoint],
    direction: int,
) -> tuple[float | None, float | None, float | None, float | None]:
    wanted = (-direction, direction, -direction, direction)
    cursor = len(points) - 1
    found: list[float | None] = []
    for target in wanted:
        value: float | None = None
        while cursor >= 0:
            point = points[cursor]
            cursor -= 1
            if point.direction == target:
                value = point.price
                break
        found.append(value)
    return found[0], found[1], found[2], found[3]


def tv_hhll_reference(
    frame: pd.DataFrame,
    *,
    decision_cutoff: Any | None = None,
    left: int = DEFAULT_LEFT,
    right: int = DEFAULT_RIGHT,
) -> dict[str, Any]:
    """Evaluate the TV 5/5 reference using only closed bars at the cutoff."""
    if left < 1 or right < 1:
        raise ValueError("left/right must be >= 1")

    data = _prepare(frame, decision_cutoff)
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    raw = _candidate_pivots(data, left, right)
    points: list[TVPoint] = []
    rejected: list[dict[str, Any]] = []

    for confirmed_index in sorted(raw):
        pivot_index, direction, price = raw[confirmed_index]
        previous = points[-1] if points else None

        # Pine filter: reject the weaker same-direction pivot candidate.
        if previous is not None and previous.direction == direction:
            weaker = (direction == -1 and price > previous.price) or (
                direction == 1 and price < previous.price
            )
            if weaker:
                rejected.append(
                    {
                        "pivot_index": pivot_index,
                        "confirmed_index": confirmed_index,
                        "direction": direction,
                        "price": price,
                        "reason": "WEAKER_SAME_DIRECTION",
                    }
                )
                continue

        # Pine cleanup: reject an inconsistent direction change.
        if previous is not None and previous.direction != direction:
            inconsistent = (direction == -1 and price > previous.price) or (
                direction == 1 and price < previous.price
            )
            if inconsistent:
                rejected.append(
                    {
                        "pivot_index": pivot_index,
                        "confirmed_index": confirmed_index,
                        "direction": direction,
                        "price": price,
                        "reason": "INCONSISTENT_DIRECTION_CHANGE",
                    }
                )
                continue

        b, c, d, e = _find_previous(points, direction)
        label = classify_pattern(price, b, c, d, e)
        points.append(
            TVPoint(
                direction=direction,
                kind="HIGH" if direction == 1 else "LOW",
                pivot_index=pivot_index,
                confirmed_index=confirmed_index,
                price=price,
                pivot_time=_iso(data.iloc[pivot_index].get(time_col)),
                available_at=_iso(data.iloc[confirmed_index].get(time_col)),
                label=label,
                b=b,
                c=c,
                d=d,
                e=e,
            )
        )

    labeled = [point for point in points if point.label]
    latest_by_label: dict[str, dict[str, Any] | None] = {}
    for label in ("HH", "HL", "LH", "LL"):
        latest = next(
            (point for point in reversed(labeled) if point.label == label),
            None,
        )
        latest_by_label[label] = latest.as_dict() if latest else None

    cutoff_value = (
        _iso(decision_cutoff)
        if decision_cutoff is not None
        else (_iso(data.iloc[-1].get(time_col)) if not data.empty else None)
    )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "safety": dict(SAFETY),
        "left": left,
        "right": right,
        "decision_cutoff": cutoff_value,
        "closed_bar_count": int(len(data)),
        "points": [point.as_dict() for point in points],
        "labeled_points": [point.as_dict() for point in labeled],
        "latest_by_label": latest_by_label,
        "rejected_candidates": rejected,
        "causal_invariant": "PIVOT_AVAILABLE_ONLY_AT_CONFIRMATION_BAR_CLOSE",
    }
