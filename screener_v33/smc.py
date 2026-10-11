from __future__ import annotations

"""Deterministic, point-in-time Smart Money Concepts feature extraction.

The module intentionally does not create a new trading lane and does not
change READY eligibility.  It converts a small subset of SMC terminology into
closed-candle price-action features that can be inspected in shadow mode:

- confirmed internal/swing pivots;
- BOS and CHoCH events;
- EQH/EQL and sweep-reclaim evidence;
- premium/discount dealing range;
- latest active fair-value gap;
- latest order block preceding a confirmed BOS.

All pivots require right-side confirmation.  A pivot at index ``i`` is only
available after ``right`` later closed candles exist, preventing look-ahead in
historical replay.
"""

from dataclasses import dataclass
from typing import Any, Iterable, Optional

import numpy as np
import pandas as pd

from .config import CONFIG


REQUIRED_COLUMNS = {"open", "high", "low", "close"}


@dataclass(frozen=True, slots=True)
class Pivot:
    kind: str
    index: int
    confirmed_index: int
    price: float
    time: Optional[str]
    confirmed_at: Optional[str]

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "index": self.index,
            "confirmed_index": self.confirmed_index,
            "price": round(self.price, 10),
            "time": self.time,
            "confirmed_at": self.confirmed_at,
        }


def _iso(value: Any) -> Optional[str]:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    try:
        ts = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    return ts.isoformat()


def _valid_frame(frame: Optional[pd.DataFrame]) -> pd.DataFrame:
    if frame is None or frame.empty or not REQUIRED_COLUMNS.issubset(frame.columns):
        return pd.DataFrame()
    result = frame.copy().reset_index(drop=True)
    for column in REQUIRED_COLUMNS:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    return result.dropna(subset=list(REQUIRED_COLUMNS)).reset_index(drop=True)


def _atr(frame: pd.DataFrame, period: int = 14) -> pd.Series:
    high = frame["high"].astype(float)
    low = frame["low"].astype(float)
    close = frame["close"].astype(float)
    previous = close.shift(1)
    true_range = pd.concat(
        [
            high - low,
            (high - previous).abs(),
            (low - previous).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return true_range.rolling(period, min_periods=3).mean().bfill().fillna(0.0)


def confirmed_pivots(
    frame: pd.DataFrame,
    *,
    left: int,
    right: int,
) -> tuple[list[Pivot], list[Pivot]]:
    """Return confirmed pivot highs and lows without look-ahead leakage."""
    data = _valid_frame(frame)
    if data.empty or len(data) < left + right + 1:
        return [], []
    highs: list[Pivot] = []
    lows: list[Pivot] = []
    high_values = data["high"].to_numpy(dtype=float)
    low_values = data["low"].to_numpy(dtype=float)
    time_column = "close_time" if "close_time" in data.columns else "open_time"
    for index in range(left, len(data) - right):
        high_window = high_values[index - left : index + right + 1]
        low_window = low_values[index - left : index + right + 1]
        confirmed_index = index + right
        time_value = data.iloc[index].get(time_column)
        confirmed_value = data.iloc[confirmed_index].get(time_column)
        # Require uniqueness to avoid repeatedly labelling a flat plateau.
        if high_values[index] == float(np.max(high_window)) and int(
            np.count_nonzero(high_window == high_values[index])
        ) == 1:
            highs.append(
                Pivot(
                    "HIGH",
                    index,
                    confirmed_index,
                    float(high_values[index]),
                    _iso(time_value),
                    _iso(confirmed_value),
                )
            )
        if low_values[index] == float(np.min(low_window)) and int(
            np.count_nonzero(low_window == low_values[index])
        ) == 1:
            lows.append(
                Pivot(
                    "LOW",
                    index,
                    confirmed_index,
                    float(low_values[index]),
                    _iso(time_value),
                    _iso(confirmed_value),
                )
            )
    return highs, lows


def alternating_swing_chain(
    frame: pd.DataFrame,
    *,
    left: int,
    right: int,
) -> dict[str, Any]:
    """Build a causal ZigZag-like alternating swing chain from confirmed pivots.

    The chain keeps exactly one active extreme when consecutive confirmed pivots
    have the same direction: the higher HIGH or lower LOW survives.  This is a
    deterministic, point-in-time structural filter inspired by the PineScript
    HH/HL/LH/LL workflow; it never uses an unconfirmed tail pivot.
    """
    data = _valid_frame(frame)
    highs, lows = confirmed_pivots(data, left=left, right=right)
    if data.empty:
        return {
            "available": False,
            "points": [],
            "raw_pivot_count": 0,
            "retained_pivot_count": 0,
            "removed_same_side_count": 0,
            "latest_high": None,
            "latest_low": None,
        }

    merged: list[Pivot] = sorted(
        [*highs, *lows],
        key=lambda p: (
            p.confirmed_index,
            p.index,
            0 if p.kind == "HIGH" else 1,
        ),
    )

    chain: list[Pivot] = []
    removed_same_side = 0
    for pivot in merged:
        # Pine semantics choose the pivot-high branch when the same candle is
        # simultaneously a confirmed high and low.
        if (
            chain
            and chain[-1].index == pivot.index
            and chain[-1].confirmed_index == pivot.confirmed_index
            and chain[-1].kind == "HIGH"
            and pivot.kind == "LOW"
        ):
            removed_same_side += 1
            continue

        if chain and chain[-1].kind == pivot.kind:
            current = chain[-1]
            better = (
                pivot.price > current.price
                if pivot.kind == "HIGH"
                else pivot.price < current.price
            )
            removed_same_side += 1
            if better:
                chain[-1] = pivot
            continue
        chain.append(pivot)

    points: list[dict[str, Any]] = []
    last_high: Optional[Pivot] = None
    last_low: Optional[Pivot] = None
    for pivot in chain:
        label: Optional[str] = None
        prior_same_side: Optional[Pivot] = None
        if pivot.kind == "HIGH":
            prior_same_side = last_high
            if prior_same_side is not None:
                label = "HH" if pivot.price > prior_same_side.price else "LH"
            last_high = pivot
        else:
            prior_same_side = last_low
            if prior_same_side is not None:
                label = "HL" if pivot.price > prior_same_side.price else "LL"
            last_low = pivot
        point = pivot.as_dict()
        point["label"] = label
        point["previous_same_side_price"] = (
            round(prior_same_side.price, 10)
            if prior_same_side is not None
            else None
        )
        points.append(point)

    latest_high = next(
        (point for point in reversed(points) if point["kind"] == "HIGH"),
        None,
    )
    latest_low = next(
        (point for point in reversed(points) if point["kind"] == "LOW"),
        None,
    )
    return {
        "available": bool(points),
        "points": points,
        "raw_pivot_count": len(merged),
        "retained_pivot_count": len(points),
        "removed_same_side_count": removed_same_side,
        "latest_high": latest_high,
        "latest_low": latest_low,
        "policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1",
    }


def structure_events(
    frame: pd.DataFrame,
    *,
    left: int,
    right: int,
) -> dict[str, Any]:
    """Detect point-in-time BOS/CHoCH events from confirmed pivots."""
    data = _valid_frame(frame)
    highs, lows = confirmed_pivots(data, left=left, right=right)
    if data.empty:
        return {
            "available": False,
            "bias": "UNKNOWN",
            "events": [],
            "last_event": None,
            "bullish_choch_then_bos": False,
        }

    pivots_by_confirmation: dict[int, list[Pivot]] = {}
    for pivot in [*highs, *lows]:
        pivots_by_confirmation.setdefault(pivot.confirmed_index, []).append(pivot)

    active_high: Optional[Pivot] = None
    active_low: Optional[Pivot] = None
    broken_high_indexes: set[int] = set()
    broken_low_indexes: set[int] = set()
    bias = "NEUTRAL"
    events: list[dict[str, Any]] = []
    close_time_col = "close_time" if "close_time" in data.columns else "open_time"

    for index, row in data.iterrows():
        for pivot in pivots_by_confirmation.get(index, []):
            if pivot.kind == "HIGH":
                active_high = pivot
            else:
                active_low = pivot

        close = float(row["close"])
        event_time = _iso(row.get(close_time_col))
        if (
            active_high is not None
            and active_high.index not in broken_high_indexes
            and index > active_high.confirmed_index
            and close > active_high.price
        ):
            kind = "CHOCH" if bias == "BEARISH" else "BOS"
            events.append(
                {
                    "direction": "BULLISH",
                    "kind": kind,
                    "level": round(active_high.price, 10),
                    "pivot_index": active_high.index,
                    "pivot_confirmed_at": active_high.confirmed_at,
                    "event_index": int(index),
                    "event_at": event_time,
                    "close": round(close, 10),
                    "break_pct": round((close / active_high.price - 1.0) * 100.0, 6),
                }
            )
            broken_high_indexes.add(active_high.index)
            bias = "BULLISH"

        if (
            active_low is not None
            and active_low.index not in broken_low_indexes
            and index > active_low.confirmed_index
            and close < active_low.price
        ):
            kind = "CHOCH" if bias == "BULLISH" else "BOS"
            events.append(
                {
                    "direction": "BEARISH",
                    "kind": kind,
                    "level": round(active_low.price, 10),
                    "pivot_index": active_low.index,
                    "pivot_confirmed_at": active_low.confirmed_at,
                    "event_index": int(index),
                    "event_at": event_time,
                    "close": round(close, 10),
                    "break_pct": round((active_low.price / close - 1.0) * 100.0, 6),
                }
            )
            broken_low_indexes.add(active_low.index)
            bias = "BEARISH"

    # Sequence ownership is recency-aware.  An opposite break retires every
    # earlier bullish CHoCH/BOS sequence; stale evidence must not survive a
    # newer bearish structure event (the LINK v3.3.30 failure mode).
    bullish_choch_position: Optional[int] = None
    bullish_bos_position: Optional[int] = None
    last_opposite_position: Optional[int] = None
    for position, event in enumerate(events):
        if event["direction"] == "BEARISH":
            last_opposite_position = position
            bullish_choch_position = None
            bullish_bos_position = None
            continue
        if event["direction"] == "BULLISH" and event["kind"] == "CHOCH":
            bullish_choch_position = position
            bullish_bos_position = None
        elif (
            bullish_choch_position is not None
            and position > bullish_choch_position
            and event["direction"] == "BULLISH"
            and event["kind"] == "BOS"
        ):
            bullish_bos_position = position

    return {
        "available": bool(highs or lows),
        "bias": bias,
        "pivot_high_count": len(highs),
        "pivot_low_count": len(lows),
        "last_confirmed_high": highs[-1].as_dict() if highs else None,
        "last_confirmed_low": lows[-1].as_dict() if lows else None,
        "events": events[-12:],
        "last_event": events[-1] if events else None,
        "bullish_choch_then_bos": (
            bullish_choch_position is not None and bullish_bos_position is not None
        ),
        "fresh_bullish_choch_then_bos": (
            bullish_choch_position is not None and bullish_bos_position is not None
        ),
        "last_opposite_event": (
            events[last_opposite_position]
            if last_opposite_position is not None else None
        ),
        "bullish_choch": (
            events[bullish_choch_position] if bullish_choch_position is not None else None
        ),
        "bullish_bos_after_choch": (
            events[bullish_bos_position] if bullish_bos_position is not None else None
        ),
    }


def equal_levels_and_sweep(
    frame: pd.DataFrame,
    *,
    left: int,
    right: int,
    tolerance_atr: float,
) -> dict[str, Any]:
    data = _valid_frame(frame)
    highs, lows = confirmed_pivots(data, left=left, right=right)
    if data.empty:
        return {"available": False, "eqh": None, "eql": None, "sweep": None}
    atr = _atr(data)
    latest_atr = float(atr.iloc[-1]) if not atr.empty else 0.0
    tolerance = max(0.0, latest_atr * tolerance_atr)

    def pair(levels: list[Pivot], label: str) -> Optional[dict[str, Any]]:
        if len(levels) < 2:
            return None
        first, second = levels[-2], levels[-1]
        difference = abs(second.price - first.price)
        if difference > tolerance:
            return None
        level = (first.price + second.price) / 2.0
        return {
            "type": label,
            "level": round(level, 10),
            "difference": round(difference, 10),
            "tolerance": round(tolerance, 10),
            "first": first.as_dict(),
            "second": second.as_dict(),
        }

    eqh = pair(highs, "EQH")
    eql = pair(lows, "EQL")
    recent = data.tail(int(CONFIG.get("SMC_SWEEP_LOOKBACK_BARS", 8)))
    sweep: Optional[dict[str, Any]] = None
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    for index, row in recent.iterrows():
        if eql is not None and float(row["low"]) < float(eql["level"]) < float(row["close"]):
            sweep = {
                "type": "EQL_SWEEP_RECLAIM",
                "level": eql["level"],
                "event_index": int(index),
                "event_at": _iso(row.get(time_col)),
                "sweep_depth_atr": round(
                    (float(eql["level"]) - float(row["low"])) / latest_atr,
                    6,
                ) if latest_atr > 0 else None,
            }
        if eqh is not None and float(row["high"]) > float(eqh["level"]) > float(row["close"]):
            sweep = {
                "type": "EQH_SWEEP_REJECT",
                "level": eqh["level"],
                "event_index": int(index),
                "event_at": _iso(row.get(time_col)),
                "sweep_depth_atr": round(
                    (float(row["high"]) - float(eqh["level"])) / latest_atr,
                    6,
                ) if latest_atr > 0 else None,
            }
    return {
        "available": bool(eqh or eql),
        "atr": round(latest_atr, 10),
        "tolerance_atr": tolerance_atr,
        "eqh": eqh,
        "eql": eql,
        "sweep": sweep,
    }


def dealing_range(
    frame: pd.DataFrame,
    *,
    left: int,
    right: int,
) -> dict[str, Any]:
    data = _valid_frame(frame)
    highs, lows = confirmed_pivots(data, left=left, right=right)
    if data.empty or not highs or not lows:
        return {"available": False, "zone": "UNKNOWN"}
    last_high = highs[-1]
    last_low = lows[-1]
    high = float(last_high.price)
    low = float(last_low.price)
    if high <= low:
        window = data.iloc[min(last_high.index, last_low.index) :]
        high = float(window["high"].max())
        low = float(window["low"].min())
    if high <= low:
        return {"available": False, "zone": "UNKNOWN"}
    close = float(data["close"].iloc[-1])
    position = (close - low) / (high - low)
    equilibrium_band = float(CONFIG.get("SMC_EQUILIBRIUM_BAND", 0.08))
    if position < 0.5 - equilibrium_band:
        zone = "DISCOUNT"
    elif position > 0.5 + equilibrium_band:
        zone = "PREMIUM"
    else:
        zone = "EQUILIBRIUM"
    return {
        "available": True,
        "swing_low": round(low, 10),
        "swing_high": round(high, 10),
        "equilibrium": round((high + low) / 2.0, 10),
        "close": round(close, 10),
        "position": round(position, 6),
        "zone": zone,
        "source_high": last_high.as_dict(),
        "source_low": last_low.as_dict(),
    }


def latest_fvg(frame: pd.DataFrame) -> dict[str, Any]:
    data = _valid_frame(frame)
    if len(data) < 3:
        return {"available": False, "bullish": None, "bearish": None}
    atr = _atr(data)
    minimum_atr = float(CONFIG.get("SMC_FVG_MIN_SIZE_ATR", 0.15))
    time_col = "close_time" if "close_time" in data.columns else "open_time"
    bullish: list[dict[str, Any]] = []
    bearish: list[dict[str, Any]] = []
    for index in range(2, len(data)):
        atr_value = float(atr.iloc[index])
        if atr_value <= 0:
            continue
        prior_high = float(data["high"].iloc[index - 2])
        prior_low = float(data["low"].iloc[index - 2])
        current_low = float(data["low"].iloc[index])
        current_high = float(data["high"].iloc[index])
        if current_low > prior_high:
            size = current_low - prior_high
            if size / atr_value >= minimum_atr:
                future = data.iloc[index + 1 :]
                mitigated = bool(not future.empty and float(future["low"].min()) <= prior_high)
                bullish.append({
                    "direction": "BULLISH",
                    "low": round(prior_high, 10),
                    "high": round(current_low, 10),
                    "size_atr": round(size / atr_value, 6),
                    "created_index": index,
                    "created_at": _iso(data.iloc[index].get(time_col)),
                    "mitigated": mitigated,
                })
        if current_high < prior_low:
            size = prior_low - current_high
            if size / atr_value >= minimum_atr:
                future = data.iloc[index + 1 :]
                mitigated = bool(not future.empty and float(future["high"].max()) >= prior_low)
                bearish.append({
                    "direction": "BEARISH",
                    "low": round(current_high, 10),
                    "high": round(prior_low, 10),
                    "size_atr": round(size / atr_value, 6),
                    "created_index": index,
                    "created_at": _iso(data.iloc[index].get(time_col)),
                    "mitigated": mitigated,
                })
    return {
        "available": bool(bullish or bearish),
        "bullish": bullish[-1] if bullish else None,
        "bearish": bearish[-1] if bearish else None,
    }


def order_block_from_bos(
    frame: pd.DataFrame,
    structure: dict[str, Any],
) -> dict[str, Any]:
    data = _valid_frame(frame)
    events = structure.get("events") if isinstance(structure, dict) else None
    if data.empty or not isinstance(events, list):
        return {"available": False, "bullish": None, "bearish": None}
    time_col = "close_time" if "close_time" in data.columns else "open_time"

    def block(direction: str) -> Optional[dict[str, Any]]:
        matching = [
            event for event in events
            if event.get("direction") == direction and event.get("kind") == "BOS"
        ]
        if not matching:
            return None
        event = matching[-1]
        event_index = int(event["event_index"])
        start = max(0, event_index - int(CONFIG.get("SMC_ORDER_BLOCK_LOOKBACK", 8)))
        candidates: Iterable[int] = range(event_index - 1, start - 1, -1)
        selected: Optional[int] = None
        for index in candidates:
            row = data.iloc[index]
            bearish_candle = float(row["close"]) < float(row["open"])
            bullish_candle = float(row["close"]) > float(row["open"])
            if (direction == "BULLISH" and bearish_candle) or (
                direction == "BEARISH" and bullish_candle
            ):
                selected = index
                break
        if selected is None:
            return None
        row = data.iloc[selected]
        low = float(row["low"])
        high = float(row["high"])
        future = data.iloc[event_index + 1 :]
        if direction == "BULLISH":
            mitigated = bool(not future.empty and float(future["close"].min()) < low)
        else:
            mitigated = bool(not future.empty and float(future["close"].max()) > high)
        return {
            "direction": direction,
            "low": round(low, 10),
            "high": round(high, 10),
            "created_index": selected,
            "created_at": _iso(row.get(time_col)),
            "bos_at": event.get("event_at"),
            "mitigated": mitigated,
        }

    bullish = block("BULLISH")
    bearish = block("BEARISH")
    return {
        "available": bool(bullish or bearish),
        "bullish": bullish,
        "bearish": bearish,
    }


def _overlap(first: Optional[dict[str, Any]], second: Optional[dict[str, Any]]) -> float:
    if not isinstance(first, dict) or not isinstance(second, dict):
        return 0.0
    low = max(float(first.get("low", 0.0)), float(second.get("low", 0.0)))
    high = min(float(first.get("high", 0.0)), float(second.get("high", 0.0)))
    if high <= low:
        return 0.0
    denominator = max(
        float(first.get("high", 0.0)) - float(first.get("low", 0.0)),
        float(second.get("high", 0.0)) - float(second.get("low", 0.0)),
    )
    return round((high - low) / denominator, 6) if denominator > 0 else 0.0


def _record_bias(record: dict[str, Any], timeframe: str) -> str:
    structure = str(record.get(f"hhll_{timeframe}", {}).get("structure", "UNKNOWN"))
    ema = str(record.get(f"ema_{timeframe}", {}).get("alignment", "UNKNOWN"))
    bullish_structure = structure in {"UPTREND", "UPTREND_WEAK", "ACCUMULATION"}
    bearish_structure = structure in {"DOWNTREND", "DOWN", "DISTRIBUTION"}
    bullish_ema = ema in {"FULL_BULL", "BULL_PARTIAL"}
    bearish_ema = ema in {"FULL_BEAR", "BEAR_PARTIAL"}
    if bullish_structure and bullish_ema:
        return "BULLISH"
    if bearish_structure and bearish_ema:
        return "BEARISH"
    return "MIXED"


def extract_smc_confluence(
    record: dict[str, Any],
    execution_frame: Optional[pd.DataFrame],
    setup_frame: Optional[pd.DataFrame],
) -> dict[str, Any]:
    """Build recency-aware SMC structure and execution evidence.

    v3.3.31 separates slow context from immediate execution readiness.  The
    public ``score`` remains bounded to 0..5 for compatibility; ``raw_score``
    preserves the signed diagnostic total.
    """
    execution = _valid_frame(execution_frame)
    setup = _valid_frame(setup_frame)
    if setup.empty:
        setup = execution
    internal_left = int(CONFIG.get("SMC_INTERNAL_PIVOT_LEFT", 2))
    internal_right = int(CONFIG.get("SMC_INTERNAL_PIVOT_RIGHT", 2))
    setup_left = int(CONFIG.get("SMC_SETUP_PIVOT_LEFT", 3))
    setup_right = int(CONFIG.get("SMC_SETUP_PIVOT_RIGHT", 2))
    internal = structure_events(
        execution,
        left=internal_left,
        right=internal_right,
    )
    setup_structure = structure_events(
        setup,
        left=setup_left,
        right=setup_right,
    )
    internal_zigzag = alternating_swing_chain(
        execution,
        left=internal_left,
        right=internal_right,
    )
    setup_zigzag = alternating_swing_chain(
        setup,
        left=setup_left,
        right=setup_right,
    )
    liquidity = equal_levels_and_sweep(
        setup,
        left=int(CONFIG.get("SMC_EQUAL_LEVEL_PIVOT_LEFT", 2)),
        right=int(CONFIG.get("SMC_EQUAL_LEVEL_PIVOT_RIGHT", 2)),
        tolerance_atr=float(CONFIG.get("SMC_EQUAL_LEVEL_TOLERANCE_ATR", 0.20)),
    )
    dealing = dealing_range(
        setup,
        left=int(CONFIG.get("SMC_SETUP_PIVOT_LEFT", 3)),
        right=int(CONFIG.get("SMC_SETUP_PIVOT_RIGHT", 2)),
    )
    fvg = latest_fvg(setup)
    blocks = order_block_from_bos(setup, setup_structure)
    bullish_overlap = _overlap(blocks.get("bullish"), fvg.get("bullish"))
    swing_1h = _record_bias(record, "1h")
    swing_4h = _record_bias(record, "4h")

    positives: list[str] = []
    warnings: list[str] = []
    structure_points = 0
    execution_points = 0
    raw_score = 0

    internal_last = internal.get("last_event") or {}
    setup_last = setup_structure.get("last_event") or {}
    internal_bearish = internal_last.get("direction") == "BEARISH"
    setup_bearish = setup_last.get("direction") == "BEARISH"
    fresh_sequence = bool(internal.get("fresh_bullish_choch_then_bos"))

    if fresh_sequence:
        execution_points += 3
        raw_score += 3
        positives.append("FRESH_INTERNAL_CHOCH_THEN_BOS")
    elif internal_last.get("direction") == "BULLISH":
        execution_points += 1
        raw_score += 1
        positives.append("LATEST_INTERNAL_BREAK_BULLISH")

    if setup_last.get("direction") == "BULLISH":
        structure_points += 1
        execution_points += 1
        raw_score += 2
        positives.append("LATEST_SETUP_BREAK_BULLISH")

    if swing_1h == "BULLISH":
        structure_points += 1
        raw_score += 1
        positives.append("SWING_1H_BULLISH")
    elif swing_1h == "BEARISH":
        raw_score -= 2
        warnings.append("SWING_1H_BEARISH")
    if swing_4h == "BULLISH":
        structure_points += 1
        raw_score += 1
        positives.append("SWING_4H_BULLISH")
    elif swing_4h == "BEARISH":
        raw_score -= 2
        warnings.append("SWING_4H_BEARISH")

    sweep = liquidity.get("sweep") or {}
    if sweep.get("type") == "EQL_SWEEP_RECLAIM":
        execution_points += 1
        raw_score += 2
        positives.append("EQL_SWEEP_RECLAIM")
    elif sweep.get("type") == "EQH_SWEEP_REJECT":
        raw_score -= 2
        warnings.append("EQH_SWEEP_REJECT")

    if dealing.get("zone") == "DISCOUNT":
        structure_points += 1
        raw_score += 1
        positives.append("DISCOUNT_ZONE")
    elif dealing.get("zone") == "EQUILIBRIUM":
        structure_points += 1
        raw_score += 1
        positives.append("EQUILIBRIUM_ZONE")
    elif dealing.get("zone") == "PREMIUM":
        warnings.append("PREMIUM_ZONE")

    bullish_ob = blocks.get("bullish")
    bullish_fvg = fvg.get("bullish")
    active_ob = isinstance(bullish_ob, dict) and not bullish_ob.get("mitigated")
    active_fvg = isinstance(bullish_fvg, dict) and not bullish_fvg.get("mitigated")
    if active_ob:
        structure_points += 1
        raw_score += 1
        positives.append("ACTIVE_BULLISH_ORDER_BLOCK")
    if active_fvg:
        raw_score += 1
        positives.append("ACTIVE_BULLISH_FVG")
    if bullish_overlap > 0:
        execution_points += 1
        raw_score += 1
        positives.append("OB_FVG_OVERLAP")

    if internal_bearish:
        execution_points -= 3
        raw_score -= 3
        warnings.append("LATEST_INTERNAL_BREAK_BEARISH")
    if setup_bearish:
        execution_points -= 3
        raw_score -= 3
        warnings.append("LATEST_SETUP_BREAK_BEARISH")

    structure_max = int(CONFIG.get("SMC_STRUCTURE_SCORE_MAX", 5))
    execution_max = int(CONFIG.get("SMC_EXECUTION_SCORE_MAX", 5))
    structure_score = max(0, min(structure_max, structure_points))
    execution_score = max(0, min(execution_max, execution_points))
    threshold = int(CONFIG.get("SMC_SHADOW_CONFLUENCE_MIN_SCORE", 5))

    direction_conflicts: list[str] = []
    if internal_bearish:
        direction_conflicts.append("LATEST_INTERNAL_BREAK_BEARISH")
    if setup_bearish:
        direction_conflicts.append("LATEST_SETUP_BREAK_BEARISH")
    if (
        bool(CONFIG.get("SMC_REQUIRE_FRESH_BULLISH_SEQUENCE_FOR_READY", True))
        and direction_conflicts
        and not fresh_sequence
    ):
        direction_conflicts.append("FRESH_BULLISH_CHOCH_BOS_REQUIRED")
    direction_gate_pass = not direction_conflicts
    confluence_pass = (
        execution_score >= min(execution_max, max(3, threshold - 1))
        and structure_score >= 2
        and direction_gate_pass
        and swing_1h != "BEARISH"
    )

    return {
        "schema_version": "2.0.0",
        "shadow_only": False,
        "enabled": bool(CONFIG.get("SMC_SHADOW_ENABLED", True)),
        "score": execution_score,
        "raw_score": raw_score,
        "minimum_score": min(execution_max, max(3, threshold - 1)),
        "structure_score": structure_score,
        "structure_score_max": structure_max,
        "execution_readiness_score": execution_score,
        "execution_readiness_score_max": execution_max,
        "production_confluence": confluence_pass,
        "ready_direction_gate": {
            "passed": direction_gate_pass,
            "conflicts": direction_conflicts,
            "fresh_bullish_choch_then_bos": fresh_sequence,
        },
        "positives": list(dict.fromkeys(positives)),
        "warnings": list(dict.fromkeys(warnings)),
        "swing_bias_1h": swing_1h,
        "swing_bias_4h": swing_4h,
        "internal_execution": internal,
        "setup_structure": setup_structure,
        "internal_zigzag_structure": internal_zigzag,
        "setup_zigzag_structure": setup_zigzag,
        "liquidity": liquidity,
        "dealing_range": dealing,
        "order_blocks": blocks,
        "fair_value_gaps": fvg,
        "bullish_ob_fvg_overlap_pct": bullish_overlap,
        "policy": "RECENCY_AWARE_SMC_WITH_FAIL_CLOSED_DIRECTION_GATE",
    }


def double_reversal_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    pattern_label: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    max_anchor_divergence_pct: float = 1.5,
    min_neckline_height_pct: float = 2.0,
) -> dict[str, Any]:
    """Observe a Double Bottom / Top using existing confirmed SMC swing pivots.

    Evidence-only: no strategy, lane, READY, signal or execution authority.
    A pattern cannot exist before *both* turning-point pivots and the
    intervening neckline pivot have closed-bar right-side confirmation.
    All breakout/invalidating closes are evaluated only after that point.
    The geometrical tolerances are observation filters, not trading gates.
    """
    if pattern_label not in {"DOUBLE_BOTTOM", "DOUBLE_TOP"}:
        raise ValueError("UNSUPPORTED_DOUBLE_REVERSAL_LABEL")
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")

    direction = "BULLISH" if pattern_label == "DOUBLE_BOTTOM" else "BEARISH"
    base: dict[str, Any] = {
        "pattern_label": pattern_label,
        "timeframe": timeframe,
        "direction": direction,
        "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [],
        "neckline": None,
        "invalidation": None,
        "source_close_time": None,
        "pivot_confirmation_time": None,
        "confirmation_close_time": None,
        "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return base | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return base | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or "close_time" not in frame.columns
        or left < 1 or right < 1
        or max_anchor_divergence_pct < 0
        or min_neckline_height_pct <= 0
    ):
        return base | {"status_reason": "MISSING_OHLC_OR_CLOSED_TIME"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return base | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    # Do not allow a candle after the caller's as-of into ATR, pivot,
    # breakout, failure or the current/source close. No future-tail read.
    closed = frame.loc[times <= cutoff].copy().reset_index(drop=True)
    if len(closed) < max(left + right + 1, 5):
        return base | {"status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS"}
    closed["close_time"] = times.loc[times <= cutoff].reset_index(drop=True)
    for col in REQUIRED_COLUMNS:
        closed[col] = pd.to_numeric(closed[col], errors="coerce")
    if (
        closed[list(REQUIRED_COLUMNS)].isna().any().any()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return base | {"status_reason": "INVALID_CLOSED_OHLC"}
    last_close = _iso(closed["close_time"].iloc[-1])
    base = base | {
        "source_close_time": last_close,
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_DOUBLE_REVERSAL_GEOMETRY",
    }
    swing = alternating_swing_chain(closed, left=left, right=right)
    points = swing.get("points") or []
    expected = (["LOW", "HIGH", "LOW"]
                if pattern_label == "DOUBLE_BOTTOM"
                else ["HIGH", "LOW", "HIGH"])
    chosen: tuple[dict[str, Any], dict[str, Any], dict[str, Any]] | None = None
    for idx in range(len(points) - 3, -1, -1):
        anchors = points[idx : idx + 3]
        if [p.get("kind") for p in anchors] != expected:
            continue
        first, neck, second = anchors
        if not (
            first["index"] < neck["index"] < second["index"]
            and all(p.get("confirmed_at") for p in anchors)
            and all(p["confirmed_index"] <= len(closed) - 1 for p in anchors)
        ):
            continue
        a, b, n = float(first["price"]), float(second["price"]), float(neck["price"])
        divergence_pct = abs(a - b) / min(a, b) * 100.0
        height_pct = (
            (n / max(a, b) - 1.0) * 100.0
            if direction == "BULLISH"
            else (min(a, b) / n - 1.0) * 100.0
        )
        if divergence_pct > max_anchor_divergence_pct or height_pct < min_neckline_height_pct:
            continue
        chosen = (first, neck, second)
        break
    if chosen is None:
        return base
    first, neck, second = chosen
    neckline = float(neck["price"])
    invalidation = (
        min(float(first["price"]), float(second["price"]))
        if direction == "BULLISH" else
        max(float(first["price"]), float(second["price"]))
    )
    # The second pivot is invisible until its right-side confirmation CLOSE.
    # Process subsequent closes chronologically, not just the final candle.
    start = max(int(p["confirmed_index"]) for p in chosen)
    status = "FORMING"
    reason = "NECKLINE_NOT_ACCEPTED"
    confirmed_at: str | None = None
    failed_at: str | None = None
    for bar in range(start, len(closed)):
        price = float(closed["close"].iloc[bar])
        if (direction == "BULLISH" and price < invalidation) or (
            direction == "BEARISH" and price > invalidation
        ):
            status = "FAILED"
            failed_at = _iso(closed["close_time"].iloc[bar])
            reason = "STRUCTURAL_INVALIDATION_CLOSE"
            break
        if status == "FORMING" and (
            (direction == "BULLISH" and price > neckline)
            or (direction == "BEARISH" and price < neckline)
        ):
            status = "CONFIRMED"
            confirmed_at = _iso(closed["close_time"].iloc[bar])
            reason = "NECKLINE_ACCEPTED_BY_CLOSED_BAR"

    return base | {
        "pattern_status": status,
        "pivot_anchors": [dict(p) for p in chosen],
        "neckline": round(neckline, 10),
        "invalidation": round(invalidation, 10),
        "pivot_confirmation_time": second["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "status_reason": reason,
        "geometry": {
            "anchor_divergence_pct": round(
                abs(first["price"] - second["price"])
                / min(first["price"], second["price"]) * 100.0, 6
            ),
            "neckline_height_pct": round(
                (neckline / max(first["price"], second["price"]) - 1) * 100
                if direction == "BULLISH" else
                (min(first["price"], second["price"]) / neckline - 1) * 100, 6
            ),
        },
    }


def flag_continuation_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    pattern_label: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    min_pole_pct: float = 5.0,
    max_retracement_fraction: float = 0.55,
    max_flag_bars: int = 25,
    max_slope_deviation_fraction: float = 0.60,
) -> dict[str, Any]:
    """Read-only Bull/Bear Flag geometry on existing right-confirmed SMC swings.

    Uses LOW-HIGH-LOW-HIGH-LOW for a Bullish Flag and the inverse
    HIGH-LOW-HIGH-LOW-HIGH for a Bearish Flag. The first two pivots form
    a directional pole; the last four swing extremes form a countertrend
    channel. All shape anchors are independently right-confirmed before a
    breakout can be observed. Tolerances are geometric, not trading rules.
    """
    if pattern_label not in {"BULLISH_FLAG", "BEARISH_FLAG"}:
        raise ValueError("UNSUPPORTED_FLAG_PATTERN_LABEL")
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")
    direction = "BULLISH" if pattern_label == "BULLISH_FLAG" else "BEARISH"
    result: dict[str, Any] = {
        "pattern_label": pattern_label,
        "timeframe": timeframe,
        "direction": direction,
        "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [],
        "pole": None,
        "trendlines": None,
        "neckline": None,  # A flag has trendlines, not a fabricated neckline.
        "invalidation": None,
        "source_close_time": None,
        "pivot_confirmation_time": None,
        "confirmation_close_time": None,
        "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return result | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return result | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or "close_time" not in frame.columns
        or left < 1 or right < 1
        or min_pole_pct <= 0
        or not (0 < max_retracement_fraction < 1)
        or max_flag_bars < 4
        or not (0 <= max_slope_deviation_fraction < 1)
    ):
        return result | {"status_reason": "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return result | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    mask = times <= cutoff
    closed = frame.loc[mask].copy().reset_index(drop=True)
    if len(closed) < max(left + right + 1, 9):
        return result
    closed["close_time"] = times.loc[mask].reset_index(drop=True)
    for col in REQUIRED_COLUMNS:
        closed[col] = pd.to_numeric(closed[col], errors="coerce")
    prices = closed[list(REQUIRED_COLUMNS)]
    if (
        prices.isna().any().any()
        or not np.isfinite(prices.to_numpy(dtype=float)).all()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return result | {"status_reason": "INVALID_CLOSED_OHLC"}
    result = result | {
        "source_close_time": _iso(closed["close_time"].iloc[-1]),
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_FLAG_GEOMETRY",
    }
    points = alternating_swing_chain(closed, left=left, right=right).get("points") or []
    required_kinds = (
        ["LOW", "HIGH", "LOW", "HIGH", "LOW"]
        if direction == "BULLISH" else
        ["HIGH", "LOW", "HIGH", "LOW", "HIGH"]
    )
    chosen = None
    shape = None
    for offset in range(len(points) - 5, -1, -1):
        pivots = points[offset : offset + 5]
        if [p.get("kind") for p in pivots] != required_kinds:
            continue
        if any(not p.get("confirmed_at") or p["confirmed_index"] >= len(closed) for p in pivots):
            continue
        if any(a["index"] >= b["index"] for a, b in zip(pivots, pivots[1:])):
            continue
        pole_start, pole_end, flag1, flag2, flag3 = pivots
        start_price, end_price = float(pole_start["price"]), float(pole_end["price"])
        pole_height = abs(end_price - start_price)
        pole_pct = pole_height / start_price * 100.0
        flag_length = flag3["index"] - pole_end["index"]
        if pole_pct < min_pole_pct or flag_length < 4 or flag_length > max_flag_bars:
            continue
        first, middle, last = (float(x["price"]) for x in (flag1, flag2, flag3))
        if direction == "BULLISH":
            if not (start_price < last < first < end_price and last < middle < end_price):
                continue
            upper_start, upper_end = pole_end, flag2
            lower_start, lower_end = flag1, flag3
            retracement = (end_price - last) / pole_height
        else:
            if not (end_price < first < last < start_price and end_price < middle < last):
                continue
            upper_start, upper_end = flag1, flag3
            lower_start, lower_end = pole_end, flag2
            retracement = (last - end_price) / pole_height
        if not (0 < retracement <= max_retracement_fraction):
            continue
        upper_slope = (
            (float(upper_end["price"]) - float(upper_start["price"]))
            / (int(upper_end["index"]) - int(upper_start["index"]))
        )
        lower_slope = (
            (float(lower_end["price"]) - float(lower_start["price"]))
            / (int(lower_end["index"]) - int(lower_start["index"]))
        )
        if direction == "BULLISH" and (upper_slope >= 0 or lower_slope >= 0):
            continue
        if direction == "BEARISH" and (upper_slope <= 0 or lower_slope <= 0):
            continue
        parallel_error = abs(upper_slope - lower_slope) / max(abs(upper_slope), abs(lower_slope))
        if parallel_error > max_slope_deviation_fraction:
            continue
        chosen = pivots
        shape = (pole_pct, retracement, upper_start, upper_end, lower_start, lower_end, upper_slope, lower_slope, parallel_error)
        break
    if chosen is None or shape is None:
        return result
    pole_start, pole_end, flag1, flag2, flag3 = chosen
    pole_pct, retracement, upper_start, upper_end, lower_start, lower_end, upper_slope, lower_slope, parallel_error = shape
    upper_at = lambda index: float(upper_start["price"]) + upper_slope * (index - int(upper_start["index"]))
    lower_at = lambda index: float(lower_start["price"]) + lower_slope * (index - int(lower_start["index"]))
    invalidation = (
        min(float(flag1["price"]), float(flag3["price"])) if direction == "BULLISH"
        else max(float(flag1["price"]), float(flag3["price"]))
    )
    start = max(int(p["confirmed_index"]) for p in chosen)
    status, reason = "FORMING", "FLAG_CHANNEL_UNBROKEN"
    confirmed_at = failed_at = None
    # Test only candles already CLOSED, never an unconfirmed or future bar.
    # Invalidation after confirmation remains a failure rather than a stale win.
    for index in range(start, len(closed)):
        price = float(closed["close"].iloc[index])
        if (
            (direction == "BULLISH" and price < invalidation)
            or (direction == "BEARISH" and price > invalidation)
        ):
            status, reason = "FAILED", "FLAG_STRUCTURAL_INVALIDATION_CLOSE"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
        if status == "FORMING" and (
            (direction == "BULLISH" and price > upper_at(index))
            or (direction == "BEARISH" and price < lower_at(index))
        ):
            status, reason = "CONFIRMED", "FLAG_TRENDLINE_ACCEPTED_BY_CLOSED_BAR"
            confirmed_at = _iso(closed["close_time"].iloc[index])
    last_index = len(closed) - 1
    def line_payload(start_p: dict[str, Any], end_p: dict[str, Any], slope: float, at_price: float) -> dict[str, Any]:
        return {
            "from_index": int(start_p["index"]),
            "to_index": int(end_p["index"]),
            "from_time": start_p["time"],
            "to_time": end_p["time"],
            "from_price": float(start_p["price"]),
            "to_price": float(end_p["price"]),
            "slope_per_bar": round(slope, 10),
            "projected_at_source_close": round(at_price, 10),
        }
    return result | {
        "pattern_status": status,
        "pivot_anchors": [dict(p) for p in chosen],
        "pole": {
            "start": dict(pole_start),
            "end": dict(pole_end),
            "move_pct": round(pole_pct, 6),
        },
        "trendlines": {
            "upper": line_payload(upper_start, upper_end, upper_slope, upper_at(last_index)),
            "lower": line_payload(lower_start, lower_end, lower_slope, lower_at(last_index)),
        },
        "invalidation": round(invalidation, 10),
        "pivot_confirmation_time": flag3["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "geometry": {
            "retracement_fraction": round(retracement, 6),
            "channel_parallel_error_fraction": round(parallel_error, 6),
            "flag_bar_count": int(flag3["index"] - pole_end["index"]),
        },
        "status_reason": reason,
    }


def triangle_continuation_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    pattern_label: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    max_flat_level_divergence_pct: float = 1.0,
    min_convergence_pct: float = 0.5,
    min_initial_height_pct: float = 2.0,
    max_remaining_height_fraction: float = 0.85,
    max_pattern_bars: int = 80,
) -> dict[str, Any]:
    """Observational Ascending/Descending Triangle via confirmed SMC pivots.

    Three approximately equal highs and two ascending lows (or three
    approximately equal lows and two descending highs) are required.
    Pivot availability depends on RIGHT-side closed candles. A wick does
    not constitute an accepted breakout and never yields READY.
    """
    if pattern_label not in {"ASCENDING_TRIANGLE", "DESCENDING_TRIANGLE"}:
        raise ValueError("UNSUPPORTED_TRIANGLE_PATTERN_LABEL")
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")
    bullish = pattern_label == "ASCENDING_TRIANGLE"
    base: dict[str, Any] = {
        "pattern_label": pattern_label,
        "timeframe": timeframe,
        "direction": "BULLISH" if bullish else "BEARISH",
        "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [],
        "horizontal_level": None,
        "trendlines": None,
        "neckline": None,
        "invalidation": None,
        "source_close_time": None,
        "pivot_confirmation_time": None,
        "confirmation_close_time": None,
        "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return base | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return base | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty or "close_time" not in frame.columns
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or left < 1 or right < 1
        or max_flat_level_divergence_pct < 0
        or min_convergence_pct <= 0
        or min_initial_height_pct <= 0
        or not (0 < max_remaining_height_fraction < 1)
        or max_pattern_bars < 8
    ):
        return base | {"status_reason": "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return base | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    visible = times <= cutoff
    closed = frame.loc[visible].copy().reset_index(drop=True)
    if len(closed) < max(9, left + right + 5):
        return base
    closed["close_time"] = times.loc[visible].reset_index(drop=True)
    for column in REQUIRED_COLUMNS:
        closed[column] = pd.to_numeric(closed[column], errors="coerce")
    ohlc = closed[list(REQUIRED_COLUMNS)].to_numpy(dtype=float)
    if (
        not np.isfinite(ohlc).all()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return base | {"status_reason": "INVALID_CLOSED_OHLC"}
    base = base | {
        "source_close_time": _iso(closed["close_time"].iloc[-1]),
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_TRIANGLE_GEOMETRY",
    }
    points = alternating_swing_chain(closed, left=left, right=right).get("points") or []
    expected = (
        ["HIGH", "LOW", "HIGH", "LOW", "HIGH"]
        if bullish else ["LOW", "HIGH", "LOW", "HIGH", "LOW"]
    )
    chosen = None
    evidence = None
    # Prefer the latest self-contained causal five-pivot geometry.
    for offset in range(len(points) - 5, -1, -1):
        pivots = points[offset:offset + 5]
        if [p.get("kind") for p in pivots] != expected:
            continue
        if (
            any(not p.get("confirmed_at") or p["confirmed_index"] >= len(closed) for p in pivots)
            or any(a["index"] >= b["index"] for a, b in zip(pivots, pivots[1:]))
            or pivots[-1]["index"] - pivots[0]["index"] > max_pattern_bars
            or pivots[-1]["index"] - pivots[0]["index"] < 8
        ):
            continue
        flats = pivots[::2]
        converge = (pivots[1], pivots[3])
        flat_prices = [float(p["price"]) for p in flats]
        flat_mid = sum(flat_prices) / len(flat_prices)
        flat_divergence = (max(flat_prices) - min(flat_prices)) / min(flat_prices) * 100
        if flat_mid <= 0 or flat_divergence > max_flat_level_divergence_pct:
            continue
        a, b = converge
        first = float(a["price"])
        second = float(b["price"])
        dx = int(b["index"]) - int(a["index"])
        slope = (second - first) / dx
        convergence_pct = (
            (second / first - 1.0) * 100.0 if bullish
            else (first / second - 1.0) * 100.0
        )
        if convergence_pct < min_convergence_pct:
            continue
        horizontal = max(flat_prices) if bullish else min(flat_prices)
        initial_height = (
            horizontal - first if bullish else first - horizontal
        )
        remaining_height = (
            horizontal - second if bullish else second - horizontal
        )
        if (
            initial_height <= 0 or remaining_height <= 0
            or initial_height / min(first, horizontal) * 100 < min_initial_height_pct
            or remaining_height / initial_height > max_remaining_height_fraction
        ):
            continue
        # The converging line must not overtake the horizontal boundary
        # at the final confirmed pattern anchor.
        last_at = second + slope * (pivots[-1]["index"] - b["index"])
        if (bullish and last_at >= horizontal) or (not bullish and last_at <= horizontal):
            continue
        chosen = pivots
        evidence = (flats, converge, horizontal, slope, flat_divergence,
                    convergence_pct, initial_height, remaining_height)
        break
    if chosen is None or evidence is None:
        return base
    flats, converge, horizontal, slope, flat_div, convergence_pct, initial_height, remaining_height = evidence
    trend_start, trend_end = converge
    boundary_at = lambda i: float(trend_start["price"]) + slope * (i - int(trend_start["index"]))
    start = max(int(p["confirmed_index"]) for p in chosen)
    status = "FORMING"
    reason = "TRIANGLE_BOUNDARY_UNBROKEN"
    confirmed_at = failed_at = None
    # Evaluate a time-ordered close path, not the chart's eventual MFE/MAE.
    # A close opposite the expected direction invalidates even a previously
    # confirmed triangle. Breakout wick alone is never confirmation.
    for index in range(start, len(closed)):
        price = float(closed["close"].iloc[index])
        lower_or_upper = boundary_at(index)
        if (bullish and price < lower_or_upper) or (not bullish and price > lower_or_upper):
            status, reason = "FAILED", "TRIANGLE_CONVERGING_BOUNDARY_BREACH_CLOSE"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
        if status == "FORMING" and (
            (bullish and price > horizontal) or (not bullish and price < horizontal)
        ):
            status, reason = "CONFIRMED", "TRIANGLE_FLAT_LEVEL_ACCEPTED_BY_CLOSED_BAR"
            confirmed_at = _iso(closed["close_time"].iloc[index])
    last_index = len(closed) - 1
    return base | {
        "pattern_status": status,
        "pivot_anchors": [dict(p) for p in chosen],
        "horizontal_level": round(horizontal, 10),
        "neckline": round(horizontal, 10),
        "trendlines": {
            "horizontal": {
                "role": "RESISTANCE" if bullish else "SUPPORT",
                "anchors": [dict(p) for p in flats],
                "price": round(horizontal, 10),
            },
            "converging": {
                "role": "RISING_SUPPORT" if bullish else "FALLING_RESISTANCE",
                "anchors": [dict(p) for p in converge],
                "slope_per_bar": round(slope, 10),
                "projected_at_source_close": round(boundary_at(last_index), 10),
            },
        },
        "invalidation": round(boundary_at(last_index), 10),
        "pivot_confirmation_time": chosen[-1]["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "geometry": {
            "flat_level_divergence_pct": round(flat_div, 6),
            "convergence_pct": round(convergence_pct, 6),
            "initial_height": round(initial_height, 10),
            "remaining_height": round(remaining_height, 10),
            "pattern_bar_count": chosen[-1]["index"] - chosen[0]["index"],
        },
        "status_reason": reason,
    }


def wedge_reversal_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    pattern_label: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    min_contraction_fraction: float = 0.20,
    min_initial_width_pct: float = 3.0,
    min_slope_ratio: float = 1.35,
    max_middle_residual_pct: float = 2.0,
    max_pattern_bars: int = 80,
) -> dict[str, Any]:
    """Observe six right-confirmed wedge swings; no decision/execution authority.

    Falling wedge: lower highs + lower lows, upper boundary steeper downward.
    Rising wedge: higher highs + higher lows, lower boundary steeper upward.
    Three pivot touches on *each* trendline distinguish a wedge from a
    two-touch line. Only a closed-bar crossing after the sixth pivot becomes
    visible can confirm. None of this changes Spot BUY or risk policy.
    """
    if pattern_label not in {"FALLING_WEDGE", "RISING_WEDGE"}:
        raise ValueError("UNSUPPORTED_WEDGE_PATTERN_LABEL")
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")
    bullish = pattern_label == "FALLING_WEDGE"
    base: dict[str, Any] = {
        "pattern_label": pattern_label,
        "timeframe": timeframe,
        "direction": "BULLISH" if bullish else "BEARISH",
        "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [],
        "trendlines": None,
        "neckline": None,  # Wedges are bounded by two converging sloped lines.
        "invalidation": None,
        "source_close_time": None,
        "pivot_confirmation_time": None,
        "confirmation_close_time": None,
        "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return base | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return base | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty or "close_time" not in frame.columns
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or left < 1 or right < 1
        or not (0 < min_contraction_fraction < 1)
        or min_initial_width_pct <= 0 or min_slope_ratio <= 1
        or max_middle_residual_pct < 0 or max_pattern_bars < 10
    ):
        return base | {"status_reason": "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return base | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    mask = times <= cutoff
    closed = frame.loc[mask].copy().reset_index(drop=True)
    if len(closed) < max(12, left + right + 6):
        return base
    closed["close_time"] = times.loc[mask].reset_index(drop=True)
    for col in REQUIRED_COLUMNS:
        closed[col] = pd.to_numeric(closed[col], errors="coerce")
    if (
        not np.isfinite(closed[list(REQUIRED_COLUMNS)].to_numpy(dtype=float)).all()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return base | {"status_reason": "INVALID_CLOSED_OHLC"}
    base = base | {
        "source_close_time": _iso(closed["close_time"].iloc[-1]),
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_WEDGE_GEOMETRY",
    }
    points = alternating_swing_chain(closed, left=left, right=right).get("points") or []
    expected = (
        ["HIGH", "LOW", "HIGH", "LOW", "HIGH", "LOW"]
        if bullish else ["LOW", "HIGH", "LOW", "HIGH", "LOW", "HIGH"]
    )
    selected = None
    selected_shape = None
    for offset in range(len(points) - 6, -1, -1):
        anchors = points[offset:offset + 6]
        if [p.get("kind") for p in anchors] != expected:
            continue
        if (
            any(not p.get("confirmed_at") or p["confirmed_index"] >= len(closed) for p in anchors)
            or any(a["index"] >= b["index"] for a, b in zip(anchors, anchors[1:]))
            or not (10 <= anchors[-1]["index"] - anchors[0]["index"] <= max_pattern_bars)
        ):
            continue
        high_points = [a for a in anchors if a["kind"] == "HIGH"]
        low_points = [a for a in anchors if a["kind"] == "LOW"]
        highs = [float(a["price"]) for a in high_points]
        lows = [float(a["price"]) for a in low_points]
        if bullish:
            if not (highs[0] > highs[1] > highs[2] and lows[0] > lows[1] > lows[2]):
                continue
        elif not (highs[0] < highs[1] < highs[2] and lows[0] < lows[1] < lows[2]):
            continue
        h0, h1, h2 = high_points
        l0, l1, l2 = low_points
        upper_slope = (highs[2] - highs[0]) / (h2["index"] - h0["index"])
        lower_slope = (lows[2] - lows[0]) / (l2["index"] - l0["index"])
        if bullish:
            if not (upper_slope < lower_slope < 0):
                continue
            ratio = abs(upper_slope) / abs(lower_slope)
        else:
            if not (lower_slope > upper_slope > 0):
                continue
            ratio = lower_slope / upper_slope
        if ratio < min_slope_ratio:
            continue
        upper_at = lambda index: highs[0] + upper_slope * (index - h0["index"])
        lower_at = lambda index: lows[0] + lower_slope * (index - l0["index"])
        upper_residual = abs(highs[1] - upper_at(h1["index"])) / highs[1] * 100
        lower_residual = abs(lows[1] - lower_at(l1["index"])) / lows[1] * 100
        if max(upper_residual, lower_residual) > max_middle_residual_pct:
            continue
        start_idx = max(h0["index"], l0["index"])
        end_idx = anchors[-1]["index"]
        width_start = upper_at(start_idx) - lower_at(start_idx)
        width_end = upper_at(end_idx) - lower_at(end_idx)
        if (
            width_start <= 0 or width_end <= 0
            or width_start / lower_at(start_idx) * 100 < min_initial_width_pct
            or (width_start - width_end) / width_start < min_contraction_fraction
        ):
            continue
        # Both lines must intersect in the future (not already inverted).
        apex_index = start_idx + width_start / (lower_slope - upper_slope)
        if apex_index <= end_idx:
            continue
        selected = anchors
        selected_shape = (high_points, low_points, upper_slope, lower_slope,
                          width_start, width_end, ratio, upper_residual,
                          lower_residual, apex_index)
        break
    if selected is None or selected_shape is None:
        return base
    (high_points, low_points, upper_slope, lower_slope, width_start,
     width_end, ratio, upper_residual, lower_residual, apex_index) = selected_shape
    h0, _, h2 = high_points
    l0, _, l2 = low_points
    upper_at = lambda index: float(h0["price"]) + upper_slope * (index - h0["index"])
    lower_at = lambda index: float(l0["price"]) + lower_slope * (index - l0["index"])
    pivot_visible_at = max(int(p["confirmed_index"]) for p in selected)
    status = "FORMING"
    reason = "WEDGE_BOUNDARIES_UNBROKEN"
    confirmed_at = failed_at = None
    for index in range(pivot_visible_at, len(closed)):
        current_close = float(closed["close"].iloc[index])
        if (
            (bullish and current_close < lower_at(index))
            or (not bullish and current_close > upper_at(index))
        ):
            status, reason = "FAILED", "WEDGE_OPPOSITE_BOUNDARY_BREACH_CLOSE"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
        if status == "FORMING" and (
            (bullish and current_close > upper_at(index))
            or (not bullish and current_close < lower_at(index))
        ):
            status, reason = "CONFIRMED", "WEDGE_BREAKOUT_ACCEPTED_BY_CLOSED_BAR"
            confirmed_at = _iso(closed["close_time"].iloc[index])
        # An unbroken channel cannot logically remain forming after its
        # boundaries intersect: retire the exhausted geometric evidence.
        if status == "FORMING" and index >= apex_index:
            status, reason = "FAILED", "WEDGE_APEX_EXHAUSTED_WITHOUT_BREAKOUT"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
    latest_index = len(closed) - 1
    return base | {
        "pattern_status": status,
        "pivot_anchors": [dict(p) for p in selected],
        "trendlines": {
            "upper": {
                "anchors": [dict(p) for p in high_points],
                "slope_per_bar": round(upper_slope, 10),
                "projected_at_source_close": round(upper_at(latest_index), 10),
            },
            "lower": {
                "anchors": [dict(p) for p in low_points],
                "slope_per_bar": round(lower_slope, 10),
                "projected_at_source_close": round(lower_at(latest_index), 10),
            },
        },
        "invalidation": round(lower_at(latest_index) if bullish else upper_at(latest_index), 10),
        "pivot_confirmation_time": selected[-1]["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "geometry": {
            "channel_width_at_start": round(width_start, 10),
            "channel_width_at_last_pivot": round(width_end, 10),
            "contraction_fraction": round((width_start - width_end) / width_start, 6),
            "slope_ratio": round(ratio, 6),
            "middle_high_residual_pct": round(upper_residual, 6),
            "middle_low_residual_pct": round(lower_residual, 6),
            "apex_index": round(apex_index, 6),
            "pattern_bar_count": selected[-1]["index"] - selected[0]["index"],
        },
        "status_reason": reason,
    }


def head_shoulders_reversal_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    pattern_label: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    max_shoulder_divergence_pct: float = 5.0,
    min_head_prominence_pct: float = 2.0,
    min_shoulder_neckline_height_pct: float = 2.0,
    max_neckline_divergence_pct: float = 6.0,
    max_shoulder_spacing_ratio: float = 3.0,
    max_pattern_bars: int = 90,
) -> dict[str, Any]:
    """Observe confirmed H&S and inverse H&S, never authorizing entry.

    Five independently right-confirmed SMC swings are required; the
    neckline joins the two intervening confirmed swings, *not* a future
    regression. A neckline wick cannot confirm. The structural head is
    an invalidation boundary even if a breakout previously confirmed.
    """
    if pattern_label not in {"INVERSE_HEAD_AND_SHOULDERS", "HEAD_AND_SHOULDERS"}:
        raise ValueError("UNSUPPORTED_HEAD_SHOULDERS_PATTERN_LABEL")
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")
    bullish = pattern_label == "INVERSE_HEAD_AND_SHOULDERS"
    base: dict[str, Any] = {
        "pattern_label": pattern_label,
        "timeframe": timeframe,
        "direction": "BULLISH" if bullish else "BEARISH",
        "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [],
        "neckline": None,
        "neckline_anchors": [],
        "neckline_trendline": None,
        "invalidation": None,
        "source_close_time": None,
        "pivot_confirmation_time": None,
        "confirmation_close_time": None,
        "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return base | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return base | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty or "close_time" not in frame.columns
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or left < 1 or right < 1
        or max_shoulder_divergence_pct < 0
        or min_head_prominence_pct <= 0
        or min_shoulder_neckline_height_pct <= 0
        or max_neckline_divergence_pct < 0
        or max_shoulder_spacing_ratio < 1
        or max_pattern_bars < 8
    ):
        return base | {"status_reason": "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return base | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    mask = times <= cutoff
    closed = frame.loc[mask].copy().reset_index(drop=True)
    if len(closed) < max(9, left + right + 5):
        return base
    closed["close_time"] = times.loc[mask].reset_index(drop=True)
    for column in REQUIRED_COLUMNS:
        closed[column] = pd.to_numeric(closed[column], errors="coerce")
    prices = closed[list(REQUIRED_COLUMNS)].to_numpy(dtype=float)
    if (
        not np.isfinite(prices).all()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return base | {"status_reason": "INVALID_CLOSED_OHLC"}
    base = base | {
        "source_close_time": _iso(closed["close_time"].iloc[-1]),
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_HEAD_SHOULDERS_GEOMETRY",
    }
    points = alternating_swing_chain(closed, left=left, right=right).get("points") or []
    expected = (
        ["LOW", "HIGH", "LOW", "HIGH", "LOW"]
        if bullish else ["HIGH", "LOW", "HIGH", "LOW", "HIGH"]
    )
    selected = None
    shape = None
    for offset in range(len(points) - 5, -1, -1):
        anchors = points[offset:offset + 5]
        if [p.get("kind") for p in anchors] != expected:
            continue
        if (
            any(not p.get("confirmed_at") or p["confirmed_index"] >= len(closed) for p in anchors)
            or any(a["index"] >= b["index"] for a, b in zip(anchors, anchors[1:]))
            or anchors[-1]["index"] - anchors[0]["index"] > max_pattern_bars
        ):
            continue
        shoulder_l, neck_l, head, neck_r, shoulder_r = anchors
        first, middle, last = (
            float(shoulder_l["price"]),
            float(head["price"]),
            float(shoulder_r["price"]),
        )
        n1, n2 = float(neck_l["price"]), float(neck_r["price"])
        divergence_pct = abs(first - last) / min(first, last) * 100.0
        neckline_divergence = abs(n1 - n2) / min(n1, n2) * 100.0
        if divergence_pct > max_shoulder_divergence_pct or neckline_divergence > max_neckline_divergence_pct:
            continue
        if bullish:
            prominence_pct = (min(first, last) / middle - 1.0) * 100.0
            shoulder_depth_pct = (min(n1, n2) / max(first, last) - 1.0) * 100.0
            if not (middle < min(first, last) < min(n1, n2)):
                continue
        else:
            prominence_pct = (middle / max(first, last) - 1.0) * 100.0
            shoulder_depth_pct = (min(first, last) / max(n1, n2) - 1.0) * 100.0
            if not (middle > max(first, last) > max(n1, n2)):
                continue
        if prominence_pct < min_head_prominence_pct or shoulder_depth_pct < min_shoulder_neckline_height_pct:
            continue
        left_span = int(head["index"]) - int(shoulder_l["index"])
        right_span = int(shoulder_r["index"]) - int(head["index"])
        if max(left_span, right_span) / min(left_span, right_span) > max_shoulder_spacing_ratio:
            continue
        slope = (n2 - n1) / (int(neck_r["index"]) - int(neck_l["index"]))
        projected_at_last = n1 + slope * (int(shoulder_r["index"]) - int(neck_l["index"]))
        if (bullish and last >= projected_at_last) or (not bullish and last <= projected_at_last):
            continue
        selected = anchors
        shape = (slope, divergence_pct, neckline_divergence, prominence_pct,
                 shoulder_depth_pct, left_span, right_span)
        break
    if selected is None or shape is None:
        return base
    shoulder_l, neck_l, head, neck_r, shoulder_r = selected
    slope, shoulder_div, neck_div, prominence_pct, shoulder_depth_pct, left_span, right_span = shape
    n1 = float(neck_l["price"])
    neckline_at = lambda index: n1 + slope * (index - int(neck_l["index"]))
    invalidation = float(head["price"])
    status = "FORMING"
    reason = "HEAD_SHOULDERS_NECKLINE_UNBROKEN"
    confirmed_at = failed_at = None
    visible_from = max(int(p["confirmed_index"]) for p in selected)
    for index in range(visible_from, len(closed)):
        price = float(closed["close"].iloc[index])
        if (bullish and price < invalidation) or (not bullish and price > invalidation):
            status, reason = "FAILED", "HEAD_SHOULDERS_HEAD_BREACH_CLOSE"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
        if status == "FORMING" and (
            (bullish and price > neckline_at(index))
            or (not bullish and price < neckline_at(index))
        ):
            status, reason = "CONFIRMED", "HEAD_SHOULDERS_NECKLINE_ACCEPTED_BY_CLOSED_BAR"
            confirmed_at = _iso(closed["close_time"].iloc[index])
    latest_index = len(closed) - 1
    return base | {
        "pattern_status": status,
        "pivot_anchors": [dict(p) for p in selected],
        "neckline": round(neckline_at(latest_index), 10),
        "neckline_anchors": [dict(neck_l), dict(neck_r)],
        "neckline_trendline": {
            "slope_per_bar": round(slope, 10),
            "projected_at_source_close": round(neckline_at(latest_index), 10),
            "from_index": int(neck_l["index"]),
            "to_index": int(neck_r["index"]),
        },
        "invalidation": round(invalidation, 10),
        "pivot_confirmation_time": shoulder_r["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "geometry": {
            "shoulder_divergence_pct": round(shoulder_div, 6),
            "neckline_divergence_pct": round(neck_div, 6),
            "head_prominence_pct": round(prominence_pct, 6),
            "shoulder_neckline_height_pct": round(shoulder_depth_pct, 6),
            "left_shoulder_to_head_bars": left_span,
            "head_to_right_shoulder_bars": right_span,
        },
        "status_reason": reason,
    }


def cup_handle_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    max_rim_divergence_pct: float = 3.0,
    min_cup_depth_pct: float = 8.0,
    min_bottom_bars: int = 6,
    bottom_band_fraction: float = 0.22,
    min_cup_bars: int = 10,
    max_cup_bars: int = 90,
    max_handle_retracement_fraction: float = 0.50,
    min_handle_bars: int = 3,
    max_handle_bars: int = 30,
) -> dict[str, Any]:
    """Cup & Handle observational geometry from four confirmed SMC pivots.

    Uses HIGH(left rim) -> LOW(cup bottom) -> HIGH(right rim) -> LOW(handle).
    A rounded low-price base across multiple closed candles is required to
    discriminate broad cups from instant V-reversals. It is *not* a READY gate.
    """
    base: dict[str, Any] = {
        "pattern_label": "CUP_AND_HANDLE", "timeframe": timeframe,
        "direction": "BULLISH", "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [], "neckline": None, "invalidation": None,
        "source_close_time": None, "pivot_confirmation_time": None,
        "confirmation_close_time": None, "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "live_order_change": False,
    }
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return base | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return base | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty or "close_time" not in frame.columns
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or left < 1 or right < 1 or max_rim_divergence_pct < 0
        or min_cup_depth_pct <= 0 or min_bottom_bars < 2
        or not (0 < bottom_band_fraction < 1)
        or min_cup_bars < 4 or max_cup_bars < min_cup_bars
        or not (0 < max_handle_retracement_fraction < 1)
        or min_handle_bars < 1 or max_handle_bars < min_handle_bars
    ):
        return base | {"status_reason": "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return base | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    mask = times <= cutoff
    closed = frame.loc[mask].copy().reset_index(drop=True)
    if len(closed) < max(9, left + right + 4):
        return base
    closed["close_time"] = times.loc[mask].reset_index(drop=True)
    for col in REQUIRED_COLUMNS:
        closed[col] = pd.to_numeric(closed[col], errors="coerce")
    ohlc = closed[list(REQUIRED_COLUMNS)].to_numpy(dtype=float)
    if (
        not np.isfinite(ohlc).all()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return base | {"status_reason": "INVALID_CLOSED_OHLC"}
    base = base | {
        "source_close_time": _iso(closed["close_time"].iloc[-1]),
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_ROUNDED_CUP_HANDLE_GEOMETRY",
    }
    points = alternating_swing_chain(closed, left=left, right=right).get("points") or []
    chosen = None
    shape = None
    for offset in range(len(points) - 4, -1, -1):
        anchors = points[offset:offset + 4]
        if [p.get("kind") for p in anchors] != ["HIGH", "LOW", "HIGH", "LOW"]:
            continue
        if (
            any(not p.get("confirmed_at") or p["confirmed_index"] >= len(closed) for p in anchors)
            or any(a["index"] >= b["index"] for a, b in zip(anchors, anchors[1:]))
        ):
            continue
        left_rim, bottom, right_rim, handle = anchors
        width = right_rim["index"] - left_rim["index"]
        handle_width = handle["index"] - right_rim["index"]
        if not (min_cup_bars <= width <= max_cup_bars):
            continue
        if not (min_handle_bars <= handle_width <= max_handle_bars):
            continue
        lr, b, rr, h = (float(p["price"]) for p in anchors)
        if not (b < h < min(lr, rr)):
            continue
        rim_divergence = abs(lr - rr) / min(lr, rr) * 100.0
        depth = min(lr, rr) - b
        depth_pct = depth / b * 100.0
        retracement = (rr - h) / (rr - b)
        if (
            rim_divergence > max_rim_divergence_pct
            or depth_pct < min_cup_depth_pct
            or retracement <= 0
            or retracement > max_handle_retracement_fraction
        ):
            continue
        # Demand a sustained multi-candle low zone within the CUP, not a V:
        # count closed prices inside a depth-scaled bottom band. No candles
        # from after the handle confirmation participate in this decision.
        threshold = b + depth * bottom_band_fraction
        near_bottom = [
            index for index in range(left_rim["index"] + 1, right_rim["index"])
            if float(closed["close"].iloc[index]) <= threshold
        ]
        if len(near_bottom) < min_bottom_bars or near_bottom[-1] - near_bottom[0] < min_bottom_bars - 1:
            continue
        chosen = anchors
        shape = (max(lr, rr), depth_pct, rim_divergence, retracement, len(near_bottom))
        break
    if chosen is None or shape is None:
        return base
    left_rim, bottom, right_rim, handle = chosen
    neckline, depth_pct, rim_div, retracement, base_bars = shape
    invalidation = float(handle["price"])
    status = "FORMING"
    reason = "CUP_HANDLE_RIM_UNBROKEN"
    confirmed_at = failed_at = None
    visible_from = max(int(p["confirmed_index"]) for p in chosen)
    for index in range(visible_from, len(closed)):
        price = float(closed["close"].iloc[index])
        if price < invalidation:
            status, reason = "FAILED", "CUP_HANDLE_LOST_HANDLE_LOW_CLOSE"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
        if status == "FORMING" and price > neckline:
            status, reason = "CONFIRMED", "CUP_HANDLE_RIM_ACCEPTED_BY_CLOSED_BAR"
            confirmed_at = _iso(closed["close_time"].iloc[index])
    return base | {
        "pattern_status": status,
        "pivot_anchors": [dict(p) for p in chosen],
        "neckline": round(neckline, 10),
        "neckline_anchors": [dict(left_rim), dict(right_rim)],
        "invalidation": round(invalidation, 10),
        "pivot_confirmation_time": handle["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "geometry": {
            "cup_depth_pct": round(depth_pct, 6),
            "rim_divergence_pct": round(rim_div, 6),
            "handle_retracement_fraction": round(retracement, 6),
            "rounded_bottom_closed_bar_count": base_bars,
            "cup_bar_count": right_rim["index"] - left_rim["index"],
            "handle_bar_count": handle["index"] - right_rim["index"],
        },
        "status_reason": reason,
    }


def bearish_pennant_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    min_pole_pct: float = 8.0,
    max_flag_retracement_fraction: float = 0.60,
    min_contraction_fraction: float = 0.20,
    min_initial_width_pct: float = 2.0,
    max_pattern_bars: int = 40,
) -> dict[str, Any]:
    """Bearish Pennant: directional pole + convergent correction, watch only.

    Confirmed HIGH->LOW forms the down pole; HIGH->LOW->HIGH->LOW
    forms the compact lower-high/higher-low pennant. This intentionally
    differs from a stand-alone symmetric (bilateral) triangle.
    """
    base: dict[str, Any] = {
        "pattern_label": "BEARISH_PENNANT", "timeframe": timeframe,
        "direction": "BEARISH", "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [], "pole": None, "trendlines": None,
        "neckline": None, "invalidation": None,
        "source_close_time": None, "pivot_confirmation_time": None,
        "confirmation_close_time": None, "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "live_order_change": False,
    }
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return base | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return base | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty or "close_time" not in frame.columns
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or left < 1 or right < 1 or min_pole_pct <= 0
        or not (0 < max_flag_retracement_fraction < 1)
        or not (0 < min_contraction_fraction < 1)
        or min_initial_width_pct <= 0 or max_pattern_bars < 6
    ):
        return base | {"status_reason": "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return base | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    mask = times <= cutoff
    closed = frame.loc[mask].copy().reset_index(drop=True)
    if len(closed) < max(12, left + right + 6):
        return base
    closed["close_time"] = times.loc[mask].reset_index(drop=True)
    for col in REQUIRED_COLUMNS:
        closed[col] = pd.to_numeric(closed[col], errors="coerce")
    ohlc = closed[list(REQUIRED_COLUMNS)].to_numpy(dtype=float)
    if (
        not np.isfinite(ohlc).all()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return base | {"status_reason": "INVALID_CLOSED_OHLC"}
    base = base | {
        "source_close_time": _iso(closed["close_time"].iloc[-1]),
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_BEARISH_PENNANT_GEOMETRY",
    }
    points = alternating_swing_chain(closed, left=left, right=right).get("points") or []
    chosen = None
    shape = None
    for offset in range(len(points) - 6, -1, -1):
        anchors = points[offset:offset + 6]
        if [p.get("kind") for p in anchors] != ["HIGH", "LOW", "HIGH", "LOW", "HIGH", "LOW"]:
            continue
        if (
            any(not p.get("confirmed_at") or p["confirmed_index"] >= len(closed) for p in anchors)
            or any(a["index"] >= b["index"] for a, b in zip(anchors, anchors[1:]))
        ):
            continue
        pole_h, pole_l, upper1, lower1, upper2, lower2 = anchors
        bars = lower2["index"] - pole_l["index"]
        if not (6 <= bars <= max_pattern_bars):
            continue
        pole_h_price, pole_l_price = float(pole_h["price"]), float(pole_l["price"])
        pole_pct = (pole_h_price / pole_l_price - 1.0) * 100.0
        uppers = [float(upper1["price"]), float(upper2["price"])]
        lowers = [float(lower1["price"]), float(lower2["price"])]
        if not (pole_pct >= min_pole_pct and uppers[0] > uppers[1] > lowers[1] > lowers[0] > pole_l_price):
            continue
        retracement = (max(uppers) - pole_l_price) / (pole_h_price - pole_l_price)
        if retracement > max_flag_retracement_fraction:
            continue
        up_slope = (uppers[1] - uppers[0]) / (upper2["index"] - upper1["index"])
        low_slope = (lowers[1] - lowers[0]) / (lower2["index"] - lower1["index"])
        if not (up_slope < 0 < low_slope):
            continue
        upper_at = lambda i: uppers[0] + up_slope * (i - upper1["index"])
        lower_at = lambda i: lowers[0] + low_slope * (i - lower1["index"])
        first_index = lower1["index"]
        last_index = lower2["index"]
        start_width = upper_at(first_index) - lower_at(first_index)
        last_width = upper_at(last_index) - lower_at(last_index)
        if (
            start_width <= 0 or last_width <= 0
            or start_width / lowers[0] * 100 < min_initial_width_pct
            or (start_width - last_width) / start_width < min_contraction_fraction
        ):
            continue
        apex_index = first_index + start_width / (low_slope - up_slope)
        if apex_index <= last_index:
            continue
        chosen = anchors
        shape = (pole_pct, retracement, up_slope, low_slope,
                 start_width, last_width, apex_index)
        break
    if chosen is None or shape is None:
        return base
    pole_h, pole_l, upper1, lower1, upper2, lower2 = chosen
    pole_pct, retracement, up_slope, low_slope, start_width, last_width, apex_index = shape
    upper_at = lambda i: float(upper1["price"]) + up_slope * (i - upper1["index"])
    lower_at = lambda i: float(lower1["price"]) + low_slope * (i - lower1["index"])
    status, reason = "FORMING", "PENNANT_CONVERGENT_CHANNEL_UNBROKEN"
    confirmed_at = failed_at = None
    visible_from = max(int(p["confirmed_index"]) for p in chosen)
    for index in range(visible_from, len(closed)):
        price = float(closed["close"].iloc[index])
        if price > upper_at(index):
            status, reason = "FAILED", "PENNANT_UPPER_BOUNDARY_BREACH_CLOSE"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
        if status == "FORMING" and price < lower_at(index):
            status, reason = "CONFIRMED", "PENNANT_LOWER_BREAK_ACCEPTED_BY_CLOSED_BAR"
            confirmed_at = _iso(closed["close_time"].iloc[index])
        if status == "FORMING" and index >= apex_index:
            status, reason = "FAILED", "PENNANT_APEX_EXHAUSTED_WITHOUT_BREAK"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
    last_index = len(closed) - 1
    return base | {
        "pattern_status": status,
        "pivot_anchors": [dict(p) for p in chosen],
        "pole": {"start": dict(pole_h), "end": dict(pole_l),
                 "move_pct": round(pole_pct, 6)},
        "trendlines": {
            "upper": {"anchors": [dict(upper1), dict(upper2)],
                      "slope_per_bar": round(up_slope, 10),
                      "projected_at_source_close": round(upper_at(last_index), 10)},
            "lower": {"anchors": [dict(lower1), dict(lower2)],
                      "slope_per_bar": round(low_slope, 10),
                      "projected_at_source_close": round(lower_at(last_index), 10)},
        },
        "invalidation": round(upper_at(last_index), 10),
        "pivot_confirmation_time": lower2["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "geometry": {
            "pole_pct": round(pole_pct, 6),
            "retracement_fraction": round(retracement, 6),
            "contraction_fraction": round((start_width - last_width) / start_width, 6),
            "start_width": round(start_width, 10),
            "final_width": round(last_width, 10),
            "apex_index": round(apex_index, 6),
        },
        "status_reason": reason,
    }


def symmetrical_consolidation_pattern(
    frame: pd.DataFrame,
    *,
    timeframe: str,
    pattern_label: str,
    as_of: Any,
    left: int = 2,
    right: int = 2,
    min_contraction_fraction: float = 0.25,
    min_initial_width_pct: float = 3.0,
    min_slope_balance_ratio: float = 0.45,
    max_slope_balance_ratio: float = 2.2,
    max_middle_residual_pct: float = 2.0,
    min_pole_pct: float = 8.0,
    max_pole_retracement_fraction: float = 0.65,
    max_pennant_bars: int = 26,
    max_triangle_bars: int = 85,
) -> dict[str, Any]:
    """Causal BILATERAL triangle/pennant. Shape NEVER preselects BUY or SELL.

    Both shapes require three confirmed declining highs and three confirmed
    rising lows. Pennants additionally require an independently confirmed
    preceding pole and a compact consolidation, not just an old triangle
    relabeled as a directional continuation. Both breakout directions require
    an accepted *closed* candle after the last pivot confirmation.
    """
    if pattern_label not in {"SYMMETRICAL_TRIANGLE", "SYMMETRICAL_PENNANT"}:
        raise ValueError("UNSUPPORTED_SYMMETRICAL_PATTERN_LABEL")
    if not isinstance(timeframe, str) or not timeframe.strip():
        raise ValueError("TIMEFRAME_REQUIRED")
    pennant = pattern_label == "SYMMETRICAL_PENNANT"
    base: dict[str, Any] = {
        "pattern_label": pattern_label,
        "timeframe": timeframe,
        "direction": "UNRESOLVED",
        "breakout_direction": None,
        "pattern_status": "UNAVAILABLE",
        "pivot_anchors": [],
        "pole": None,
        "trendlines": None,
        "neckline": None,
        "invalidation": None,
        "source_close_time": None,
        "pivot_confirmation_time": None,
        "confirmation_close_time": None,
        "failure_close_time": None,
        "status_reason": "INSUFFICIENT_CAUSAL_CLOSED_BARS",
        "causal_boundary_verified": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "live_order_change": False,
    }
    try:
        cutoff = pd.Timestamp(as_of)
        if pd.isna(cutoff):
            return base | {"status_reason": "INVALID_AS_OF"}
        cutoff = cutoff.tz_localize("UTC") if cutoff.tzinfo is None else cutoff.tz_convert("UTC")
    except (TypeError, ValueError, OverflowError):
        return base | {"status_reason": "INVALID_AS_OF"}
    if (
        frame is None or frame.empty or "close_time" not in frame.columns
        or not REQUIRED_COLUMNS.issubset(frame.columns)
        or left < 1 or right < 1
        or not (0 < min_contraction_fraction < 1)
        or min_initial_width_pct <= 0
        or min_slope_balance_ratio <= 0
        or max_slope_balance_ratio < min_slope_balance_ratio
        or max_middle_residual_pct < 0
        or min_pole_pct <= 0
        or not (0 < max_pole_retracement_fraction < 1)
        or max_pennant_bars < 10
        or max_triangle_bars < 10
    ):
        return base | {"status_reason": "INVALID_INPUT_OR_GEOMETRY_PARAMETERS"}
    times = pd.to_datetime(frame["close_time"], errors="coerce", utc=True)
    if times.isna().any() or not times.is_monotonic_increasing or times.duplicated().any():
        return base | {"status_reason": "INVALID_CLOSED_BAR_CHRONOLOGY"}
    mask = times <= cutoff
    closed = frame.loc[mask].copy().reset_index(drop=True)
    if len(closed) < max(12 if not pennant else 16, left + right + (8 if pennant else 6)):
        return base
    closed["close_time"] = times.loc[mask].reset_index(drop=True)
    for column in REQUIRED_COLUMNS:
        closed[column] = pd.to_numeric(closed[column], errors="coerce")
    ohlc = closed[list(REQUIRED_COLUMNS)].to_numpy(dtype=float)
    if (
        not np.isfinite(ohlc).all()
        or (closed["high"] < closed[["open", "low", "close"]].max(axis=1)).any()
        or (closed["low"] > closed[["open", "high", "close"]].min(axis=1)).any()
        or (closed["low"] <= 0).any()
    ):
        return base | {"status_reason": "INVALID_CLOSED_OHLC"}
    base = base | {
        "source_close_time": _iso(closed["close_time"].iloc[-1]),
        "causal_boundary_verified": True,
        "status_reason": "NO_CONFIRMED_SYMMETRICAL_GEOMETRY",
    }
    points = alternating_swing_chain(closed, left=left, right=right).get("points") or []
    required = 8 if pennant else 6
    chosen = None
    geometry = None
    for offset in range(len(points) - required, -1, -1):
        segment = points[offset: offset + required]
        if (
            len(segment) != required
            or any(not p.get("confirmed_at") or p["confirmed_index"] >= len(closed)
                   for p in segment)
            or any(a["index"] >= b["index"] for a, b in zip(segment, segment[1:]))
        ):
            continue
        triangle = segment[-6:]
        kinds = [p["kind"] for p in triangle]
        if kinds not in (
            ["HIGH", "LOW", "HIGH", "LOW", "HIGH", "LOW"],
            ["LOW", "HIGH", "LOW", "HIGH", "LOW", "HIGH"],
        ):
            continue
        high_points = [p for p in triangle if p["kind"] == "HIGH"]
        low_points = [p for p in triangle if p["kind"] == "LOW"]
        highs = [float(p["price"]) for p in high_points]
        lows = [float(p["price"]) for p in low_points]
        if not (
            highs[0] > highs[1] > highs[2]
            and lows[0] < lows[1] < lows[2]
        ):
            continue
        bar_span = triangle[-1]["index"] - triangle[0]["index"]
        if not 10 <= bar_span <= (max_pennant_bars if pennant else max_triangle_bars):
            continue
        h0, _, h2 = high_points
        l0, _, l2 = low_points
        upper_slope = (highs[2] - highs[0]) / (h2["index"] - h0["index"])
        lower_slope = (lows[2] - lows[0]) / (l2["index"] - l0["index"])
        if not upper_slope < 0 < lower_slope:
            continue
        slope_balance = abs(upper_slope) / lower_slope
        if not min_slope_balance_ratio <= slope_balance <= max_slope_balance_ratio:
            continue
        upper_at = lambda i: highs[0] + upper_slope * (i - h0["index"])
        lower_at = lambda i: lows[0] + lower_slope * (i - l0["index"])
        high_middle_residual = abs(highs[1] - upper_at(high_points[1]["index"])) / highs[1] * 100
        low_middle_residual = abs(lows[1] - lower_at(low_points[1]["index"])) / lows[1] * 100
        if max(high_middle_residual, low_middle_residual) > max_middle_residual_pct:
            continue
        first_idx = max(h0["index"], l0["index"])
        last_idx = triangle[-1]["index"]
        first_width = upper_at(first_idx) - lower_at(first_idx)
        last_width = upper_at(last_idx) - lower_at(last_idx)
        if (
            first_width <= 0 or last_width <= 0
            or first_width / lower_at(first_idx) * 100 < min_initial_width_pct
            or (first_width - last_width) / first_width < min_contraction_fraction
        ):
            continue
        apex = first_idx + first_width / (lower_slope - upper_slope)
        if apex <= last_idx:
            continue
        pole_payload = None
        if pennant:
            pole_start, pole_end = segment[:2]
            pole_start_price = float(pole_start["price"])
            pole_end_price = float(pole_end["price"])
            pole_move = abs(pole_end_price / pole_start_price - 1.0) * 100.0
            if pole_move < min_pole_pct:
                continue
            amplitude = abs(pole_end_price - pole_start_price)
            if pole_end["kind"] == "HIGH":
                # Bullish pole: compact triangle stays below pole high and
                # above the initial pole low, without undoing its impulse.
                if not (pole_start["kind"] == "LOW"
                        and max(highs) < pole_end_price
                        and min(lows) > pole_start_price):
                    continue
                retracement = (pole_end_price - min(lows)) / amplitude
                pole_direction = "BULLISH"
            else:
                # Bearish pole: triangle rebounds a bounded fraction.
                if not (pole_start["kind"] == "HIGH"
                        and min(lows) > pole_end_price
                        and max(highs) < pole_start_price):
                    continue
                retracement = (max(highs) - pole_end_price) / amplitude
                pole_direction = "BEARISH"
            if not 0 < retracement <= max_pole_retracement_fraction:
                continue
            pole_payload = {
                "start": dict(pole_start), "end": dict(pole_end),
                "direction": pole_direction,
                "move_pct": round(pole_move, 6),
                "retracement_fraction": round(retracement, 6),
            }
        chosen = triangle
        geometry = (
            high_points, low_points, upper_slope, lower_slope, first_width,
            last_width, slope_balance, apex, bar_span, pole_payload,
            high_middle_residual, low_middle_residual,
        )
        break
    if chosen is None or geometry is None:
        return base
    (high_points, low_points, upper_slope, lower_slope, first_width,
     last_width, slope_balance, apex, bar_span, pole_payload,
     high_middle_residual, low_middle_residual) = geometry
    h0 = high_points[0]
    l0 = low_points[0]
    upper_at = lambda i: float(h0["price"]) + upper_slope * (i - h0["index"])
    lower_at = lambda i: float(l0["price"]) + lower_slope * (i - l0["index"])
    status, reason = "FORMING", "SYMMETRICAL_CHANNEL_UNBROKEN"
    breakout_direction = None
    confirmed_at = failed_at = None
    first_known = max(int(p["confirmed_index"]) for p in chosen)
    # The same confirmed geometric triangle can break EITHER direction.
    # The prior pennant pole is context, not a direction authorization.
    for index in range(first_known, len(closed)):
        close = float(closed["close"].iloc[index])
        above = close > upper_at(index)
        below = close < lower_at(index)
        if status == "FORMING":
            if above or below:
                breakout_direction = "BULLISH" if above else "BEARISH"
                status, reason = "CONFIRMED", "SYMMETRICAL_CLOSED_BAR_BREAKOUT"
                confirmed_at = _iso(closed["close_time"].iloc[index])
            elif index >= apex:
                status, reason = "FAILED", "SYMMETRICAL_APEX_EXPIRED_WITHOUT_BREAKOUT"
                failed_at = _iso(closed["close_time"].iloc[index])
                break
        elif status == "CONFIRMED" and (
            (breakout_direction == "BULLISH" and below)
            or (breakout_direction == "BEARISH" and above)
        ):
            status, reason = "FAILED", "SYMMETRICAL_OPPOSITE_BOUNDARY_BREACH_CLOSE"
            failed_at = _iso(closed["close_time"].iloc[index])
            break
    latest_idx = len(closed) - 1
    return base | {
        "pattern_status": status,
        "direction": breakout_direction or "UNRESOLVED",
        "breakout_direction": breakout_direction,
        "pivot_anchors": [dict(p) for p in chosen],
        "pole": pole_payload,
        "trendlines": {
            "upper": {
                "anchors": [dict(p) for p in high_points],
                "slope_per_bar": round(upper_slope, 10),
                "projected_at_source_close": round(upper_at(latest_idx), 10),
            },
            "lower": {
                "anchors": [dict(p) for p in low_points],
                "slope_per_bar": round(lower_slope, 10),
                "projected_at_source_close": round(lower_at(latest_idx), 10),
            },
        },
        # Both breakout directions are possible, so return BOTH conditional
        # failure boundaries; no singular directional trade invalidation.
        "invalidation": {
            "bullish_breakout": round(lower_at(latest_idx), 10),
            "bearish_breakout": round(upper_at(latest_idx), 10),
        },
        "pivot_confirmation_time": chosen[-1]["confirmed_at"],
        "confirmation_close_time": confirmed_at,
        "failure_close_time": failed_at,
        "geometry": {
            "start_width": round(first_width, 10),
            "last_width": round(last_width, 10),
            "contraction_fraction": round((first_width - last_width) / first_width, 6),
            "slope_balance_ratio": round(slope_balance, 6),
            "middle_high_residual_pct": round(high_middle_residual, 6),
            "middle_low_residual_pct": round(low_middle_residual, 6),
            "apex_index": round(apex, 6),
            "triangle_bar_count": bar_span,
        },
        "status_reason": reason,
    }
