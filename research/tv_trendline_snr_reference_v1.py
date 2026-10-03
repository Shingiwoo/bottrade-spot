from __future__ import annotations

"""Research-only TradingView Trendline20 and Swing HiLo20 references.

Reference families:
- TV_TRENDLINE20_CLOSE_BODY_REFERENCE
- TV_SNR_SWING_HILO20_REFERENCE

Every pivot is unavailable until its right-side confirmation bar closes.
The existing BS ATR-zone S/R remains canonical and is never replaced here.
"""

from dataclasses import dataclass
from decimal import Decimal
import math
from typing import Any, Mapping, Sequence

import numpy as np
import pandas as pd

TRENDLINE_MODEL = "TV_TRENDLINE20_CLOSE_BODY_REFERENCE"
SNR_MODEL = "TV_SNR_SWING_HILO20_REFERENCE"
SCHEMA_VERSION = "1.0.0"
DEFAULT_PERIOD = 20

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "execution_effect": "NONE",
    "ready_mutation": False,
    "paper_mutation": False,
    "strategy_mutation": False,
    "canonical_snr_replacement": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "selection_uses_outcome": False,
}

_REQUIRED = {"open", "high", "low", "close"}


@dataclass(frozen=True, slots=True)
class PivotPoint:
    kind: str
    origin_index: int
    confirmed_index: int
    price: float
    pivot_time: str | None
    pivot_close_at: str | None
    available_at: str | None
    synthetic: bool = False
    method: str = "PIVOT"

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "origin_index": self.origin_index,
            "confirmed_index": self.confirmed_index,
            "price": round(self.price, 12),
            "pivot_time": self.pivot_time,
            "pivot_close_at": self.pivot_close_at,
            "available_at": self.available_at,
            "synthetic": self.synthetic,
            "method": self.method,
        }


def _ts(value: Any) -> pd.Timestamp | None:
    if value is None or pd.isna(value):
        return None
    ts = pd.Timestamp(value)
    if pd.isna(ts):
        return None
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def _iso(value: Any) -> str | None:
    ts = _ts(value)
    return ts.isoformat() if ts is not None else None


def _prepare(frame: pd.DataFrame, decision_cutoff: Any | None) -> pd.DataFrame:
    if frame is None or frame.empty or not _REQUIRED.issubset(frame.columns):
        return pd.DataFrame()
    data = frame.copy()
    for column in _REQUIRED:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if "open_time" in data.columns:
        data["open_time"] = pd.to_datetime(data["open_time"], utc=True, errors="coerce")
    if "close_time" in data.columns:
        data["close_time"] = pd.to_datetime(data["close_time"], utc=True, errors="coerce")
    causal_col = "close_time" if "close_time" in data.columns else "open_time"
    if causal_col not in data.columns:
        return pd.DataFrame()
    data = data.dropna(subset=[*_REQUIRED, causal_col]).sort_values(causal_col).reset_index(drop=True)
    if decision_cutoff is not None:
        cutoff = _ts(decision_cutoff)
        if cutoff is None:
            return pd.DataFrame()
        data = data[data[causal_col] <= cutoff].reset_index(drop=True)
    return data


def _geometry_time(data: pd.DataFrame, index: int) -> pd.Timestamp:
    column = "open_time" if "open_time" in data.columns else "close_time"
    value = _ts(data.iloc[index][column])
    if value is None:
        raise ValueError("bar geometry timestamp unavailable")
    return value


def _available_time(data: pd.DataFrame, index: int) -> pd.Timestamp:
    column = "close_time" if "close_time" in data.columns else "open_time"
    value = _ts(data.iloc[index][column])
    if value is None:
        raise ValueError("bar availability timestamp unavailable")
    return value


def _series_pivots(
    data: pd.DataFrame,
    values: Sequence[float],
    *,
    period: int,
    kind: str,
    method: str,
) -> list[PivotPoint]:
    if period < 1:
        raise ValueError("period must be >= 1")
    if data.empty or len(data) < period * 2 + 1:
        return []
    array = np.asarray(values, dtype=float)
    out: list[PivotPoint] = []
    for origin in range(period, len(data) - period):
        window = array[origin - period : origin + period + 1]
        value = float(array[origin])
        matched = value == float(np.max(window)) if kind == "HIGH" else value == float(np.min(window))
        if not matched:
            continue
        confirmed = origin + period
        out.append(
            PivotPoint(
                kind=kind,
                origin_index=origin,
                confirmed_index=confirmed,
                price=value,
                pivot_time=_iso(_geometry_time(data, origin)),
                pivot_close_at=_iso(_available_time(data, origin)),
                available_at=_iso(_available_time(data, confirmed)),
                method=method,
            )
        )
    return out


def _project_line(
    first: PivotPoint,
    second: PivotPoint,
    at: pd.Timestamp,
) -> tuple[float, float] | tuple[None, None]:
    x1 = _ts(first.pivot_time)
    x2 = _ts(second.pivot_time)
    if x1 is None or x2 is None or x2 <= x1:
        return None, None
    x1_ms = x1.value / 1_000_000.0
    x2_ms = x2.value / 1_000_000.0
    at_ms = at.value / 1_000_000.0
    slope = (second.price - first.price) / (x2_ms - x1_ms)
    price = second.price + (at_ms - x2_ms) * slope
    return float(price), float(slope)


def _anchor_payload(
    family: str,
    generation: int | None,
    pair: tuple[PivotPoint, PivotPoint] | None,
) -> dict[str, Any] | None:
    if pair is None or generation is None:
        return None
    return {
        "anchor_family": family,
        "generation": generation,
        "anchor_1": pair[0].as_dict(),
        "anchor_2": pair[1].as_dict(),
    }


def _line_geometry(
    upper: float | None,
    lower: float | None,
    price: float,
) -> dict[str, Any]:
    price_vs_upper = (price / upper - 1.0) * 100.0 if upper not in (None, 0) else None
    price_vs_lower = (price / lower - 1.0) * 100.0 if lower not in (None, 0) else None
    if upper is None and lower is None:
        order, crossed, between, width = "UNAVAILABLE", False, False, None
    elif upper is None:
        order, crossed, between, width = "LOWER_ONLY", False, False, None
    elif lower is None:
        order, crossed, between, width = "UPPER_ONLY", False, False, None
    elif upper > lower:
        order, crossed = "UPPER_ABOVE_LOWER", False
        between = lower <= price <= upper
        width = abs(upper - lower) / price * 100.0 if price else None
    elif upper < lower:
        order, crossed = "CROSSED_LOWER_ABOVE_UPPER", True
        between = upper <= price <= lower
        width = abs(upper - lower) / price * 100.0 if price else None
    else:
        order, crossed, between, width = "LINES_EQUAL", True, price == upper, 0.0
    return {
        "line_order": order,
        "crossed_geometry": crossed,
        "between_trendlines": between,
        "trendline_width_pct": round(width, 6) if width is not None else None,
        "price_vs_upper_pct": round(price_vs_upper, 6) if price_vs_upper is not None else None,
        "price_vs_lower_pct": round(price_vs_lower, 6) if price_vs_lower is not None else None,
    }


def trendline20_close_body_reference(
    frame: pd.DataFrame,
    *,
    decision_cutoff: Any | None = None,
    period: int = DEFAULT_PERIOD,
) -> dict[str, Any]:
    data = _prepare(frame, decision_cutoff)
    if data.empty:
        return {
            "model": TRENDLINE_MODEL,
            "schema_version": SCHEMA_VERSION,
            "safety": dict(SAFETY),
            "available": False,
            "period": period,
            "source": "CLOSE_BODY",
        }

    close_values = data["close"].to_numpy(float)
    highs = _series_pivots(
        data, close_values, period=period, kind="HIGH", method="CLOSE_BODY_PIVOT_HIGH"
    )
    lows = _series_pivots(
        data, close_values, period=period, kind="LOW", method="CLOSE_BODY_PIVOT_LOW"
    )
    high_by_confirmation: dict[int, list[PivotPoint]] = {}
    low_by_confirmation: dict[int, list[PivotPoint]] = {}
    for pivot in highs:
        high_by_confirmation.setdefault(pivot.confirmed_index, []).append(pivot)
    for pivot in lows:
        low_by_confirmation.setdefault(pivot.confirmed_index, []).append(pivot)

    seen_highs: list[PivotPoint] = []
    seen_lows: list[PivotPoint] = []
    active_upper: tuple[PivotPoint, PivotPoint] | None = None
    active_lower: tuple[PivotPoint, PivotPoint] | None = None
    upper_generation = 0
    lower_generation = 0

    upper_series: list[float | None] = []
    lower_series: list[float | None] = []
    upper_gen_series: list[int | None] = []
    lower_gen_series: list[int | None] = []
    upper_slope_series: list[float | None] = []
    lower_slope_series: list[float | None] = []
    upper_breaks: list[dict[str, Any]] = []
    lower_breaks: list[dict[str, Any]] = []

    for index in range(len(data)):
        for pivot in high_by_confirmation.get(index, []):
            seen_highs.append(pivot)
            if len(seen_highs) >= 2 and seen_highs[-1].price < seen_highs[-2].price:
                active_upper = (seen_highs[-2], seen_highs[-1])
                upper_generation += 1
        for pivot in low_by_confirmation.get(index, []):
            seen_lows.append(pivot)
            if len(seen_lows) >= 2 and seen_lows[-1].price > seen_lows[-2].price:
                active_lower = (seen_lows[-2], seen_lows[-1])
                lower_generation += 1

        at = _geometry_time(data, index)
        if active_upper is not None:
            upper_price, upper_slope = _project_line(active_upper[0], active_upper[1], at)
            upper_gen: int | None = upper_generation
        else:
            upper_price, upper_slope, upper_gen = None, None, None
        if active_lower is not None:
            lower_price, lower_slope = _project_line(active_lower[0], active_lower[1], at)
            lower_gen: int | None = lower_generation
        else:
            lower_price, lower_slope, lower_gen = None, None, None

        upper_series.append(upper_price)
        lower_series.append(lower_price)
        upper_slope_series.append(upper_slope)
        lower_slope_series.append(lower_slope)
        upper_gen_series.append(upper_gen)
        lower_gen_series.append(lower_gen)

        if index == 0:
            continue
        previous_close = float(data.iloc[index - 1]["close"])
        current_close = float(data.iloc[index]["close"])
        event_at = _iso(_available_time(data, index))

        previous_upper = upper_series[index - 1]
        if (
            previous_upper is not None
            and upper_price is not None
            and previous_close < previous_upper
            and current_close > upper_price
        ):
            upper_breaks.append(
                {
                    "event": "UPPER_BREAK_CONFIRMED",
                    "event_index": index,
                    "event_at": event_at,
                    "generation": upper_gen,
                    "previous_close": round(previous_close, 12),
                    "close": round(current_close, 12),
                    "previous_line_price": round(previous_upper, 12),
                    "line_price": round(upper_price, 12),
                    "source_semantics": "PINE_BREAKUPPER_CLOSE_BODY",
                }
            )

        previous_lower = lower_series[index - 1]
        if (
            previous_lower is not None
            and lower_price is not None
            and previous_close > previous_lower
            and current_close < lower_price
        ):
            lower_breaks.append(
                {
                    "event": "LOWER_BREAK_CONFIRMED",
                    "event_index": index,
                    "event_at": event_at,
                    "generation": lower_gen,
                    "previous_close": round(previous_close, 12),
                    "close": round(current_close, 12),
                    "previous_line_price": round(previous_lower, 12),
                    "line_price": round(lower_price, 12),
                    "source_semantics": "PINE_BREAKLOWER_CLOSE_BODY",
                }
            )

    latest_index = len(data) - 1
    latest_close = float(data.iloc[-1]["close"])
    latest_upper = upper_series[-1]
    latest_lower = lower_series[-1]
    current_upper_gen = upper_gen_series[-1]
    current_lower_gen = lower_gen_series[-1]

    current_upper_breaks = [
        event for event in upper_breaks
        if current_upper_gen is not None and event.get("generation") == current_upper_gen
    ]
    current_lower_breaks = [
        event for event in lower_breaks
        if current_lower_gen is not None and event.get("generation") == current_lower_gen
    ]
    latest_upper_break = current_upper_breaks[-1] if current_upper_breaks else None
    latest_lower_break = current_lower_breaks[-1] if current_lower_breaks else None

    upper_retest: dict[str, Any] | None = None
    if latest_upper_break is not None:
        generation = latest_upper_break["generation"]
        for index in range(int(latest_upper_break["event_index"]) + 1, len(data)):
            line_price = upper_series[index]
            if line_price is None or upper_gen_series[index] != generation:
                continue
            low = float(data.iloc[index]["low"])
            close = float(data.iloc[index]["close"])
            if low <= line_price and close >= line_price:
                upper_retest = {
                    "event": "UPPER_RETEST_HOLD",
                    "event_index": index,
                    "event_at": _iso(_available_time(data, index)),
                    "generation": generation,
                    "line_price": round(line_price, 12),
                    "low": round(low, 12),
                    "close": round(close, 12),
                    "derived_semantics": "POST_BREAK_SAME_FAMILY_TOUCH_AND_CLOSE_AT_OR_ABOVE",
                }
                break

    lower_reclaim: dict[str, Any] | None = None
    if latest_lower_break is not None:
        generation = latest_lower_break["generation"]
        start = max(int(latest_lower_break["event_index"]) + 1, 1)
        for index in range(start, len(data)):
            line_price = lower_series[index]
            previous_line = lower_series[index - 1]
            if (
                line_price is None
                or previous_line is None
                or lower_gen_series[index] != generation
                or lower_gen_series[index - 1] != generation
            ):
                continue
            previous_close = float(data.iloc[index - 1]["close"])
            close = float(data.iloc[index]["close"])
            if previous_close <= previous_line and close > line_price:
                lower_reclaim = {
                    "event": "LOWER_RECLAIM_CONFIRMED",
                    "event_index": index,
                    "event_at": _iso(_available_time(data, index)),
                    "generation": generation,
                    "previous_line_price": round(previous_line, 12),
                    "line_price": round(line_price, 12),
                    "previous_close": round(previous_close, 12),
                    "close": round(close, 12),
                    "derived_semantics": "POST_BREAK_SAME_FAMILY_CLOSE_CROSS_BACK_ABOVE",
                }
                break

    geometry = _line_geometry(latest_upper, latest_lower, latest_close)
    states: list[str] = []
    if latest_lower is not None and latest_close >= latest_lower:
        states.append("ABOVE_LOWER_TRENDLINE")
    if latest_upper is not None and latest_close <= latest_upper:
        states.append("BELOW_UPPER_TRENDLINE")
    if geometry["between_trendlines"]:
        states.append("BETWEEN_TRENDLINES")
    if latest_upper_break is not None:
        states.append("UPPER_BREAK_CONFIRMED")
    if upper_retest is not None:
        states.append("UPPER_RETEST_HOLD")
    if latest_lower_break is not None:
        states.append("LOWER_BREAK_CONFIRMED")
    if lower_reclaim is not None:
        states.append("LOWER_RECLAIMED")
    if geometry["crossed_geometry"]:
        states.append("TRENDLINE_CROSSED")

    upper_anchor = _anchor_payload("UPPER", current_upper_gen, active_upper)
    lower_anchor = _anchor_payload("LOWER", current_lower_gen, active_lower)

    return {
        "model": TRENDLINE_MODEL,
        "schema_version": SCHEMA_VERSION,
        "safety": dict(SAFETY),
        "available": bool(active_upper or active_lower),
        "period": period,
        "source": "CLOSE_BODY",
        "decision_cutoff": _iso(_available_time(data, latest_index)),
        "latest_price": round(latest_close, 12),
        "upper_tl_anchor_1": upper_anchor["anchor_1"] if upper_anchor else None,
        "upper_tl_anchor_2": upper_anchor["anchor_2"] if upper_anchor else None,
        "upper_anchor_family": upper_anchor,
        "upper_tl_price_now": round(latest_upper, 12) if latest_upper is not None else None,
        "upper_tl_slope": upper_slope_series[-1],
        "lower_tl_anchor_1": lower_anchor["anchor_1"] if lower_anchor else None,
        "lower_tl_anchor_2": lower_anchor["anchor_2"] if lower_anchor else None,
        "lower_anchor_family": lower_anchor,
        "lower_tl_price_now": round(latest_lower, 12) if latest_lower is not None else None,
        "lower_tl_slope": lower_slope_series[-1],
        "slope_unit": "PRICE_PER_MILLISECOND",
        **geometry,
        "upper_break_confirmed": latest_upper_break is not None,
        "upper_break_event": latest_upper_break,
        "upper_retest_hold": upper_retest is not None,
        "upper_retest_event": upper_retest,
        "lower_break_confirmed": latest_lower_break is not None,
        "lower_break_event": latest_lower_break,
        "lower_reclaim_confirmed": lower_reclaim is not None,
        "lower_reclaim_event": lower_reclaim,
        "states": states,
        "break_scope": "CURRENT_ACTIVE_ANCHOR_FAMILY",
        "derived_event_contract": {
            "upper_retest_hold": "post-break same-family touch/penetration plus close at-or-above line",
            "lower_reclaim_confirmed": "post-break same-family close cross from at/below back above line",
        },
        "causal_invariant": "PIVOT_AVAILABLE_ONLY_AFTER_RIGHT_PERIOD_CLOSES",
    }


def _raw_hilo_pivots(data: pd.DataFrame, period: int) -> list[PivotPoint]:
    highs = _series_pivots(
        data, data["high"].to_numpy(float), period=period, kind="HIGH", method="RAW_PIVOT_HIGH"
    )
    lows = _series_pivots(
        data, data["low"].to_numpy(float), period=period, kind="LOW", method="RAW_PIVOT_LOW"
    )
    return sorted(
        [*highs, *lows],
        key=lambda pivot: (
            pivot.confirmed_index,
            pivot.origin_index,
            0 if pivot.kind == "HIGH" else 1,
        ),
    )


def _synthetic_between(
    data: pd.DataFrame,
    previous: PivotPoint,
    current: PivotPoint,
) -> PivotPoint | None:
    if previous.kind != current.kind:
        return None
    start = previous.origin_index + 1
    stop = current.origin_index + 1
    if start >= stop:
        return None
    if current.kind == "LOW":
        segment = data.iloc[start:stop]["high"]
        if segment.empty:
            return None
        origin = int(segment.idxmax())
        kind = "HIGH"
        price = float(data.loc[origin, "high"])
        method = "INTERVENING_HIGH_BETWEEN_CONSECUTIVE_LOWS"
    else:
        segment = data.iloc[start:stop]["low"]
        if segment.empty:
            return None
        origin = int(segment.idxmin())
        kind = "LOW"
        price = float(data.loc[origin, "low"])
        method = "INTERVENING_LOW_BETWEEN_CONSECUTIVE_HIGHS"
    return PivotPoint(
        kind=kind,
        origin_index=origin,
        confirmed_index=current.confirmed_index,
        price=price,
        pivot_time=_iso(_geometry_time(data, origin)),
        pivot_close_at=_iso(_available_time(data, origin)),
        available_at=current.available_at,
        synthetic=True,
        method=method,
    )


def _build_fixed_hilo_chain(
    data: pd.DataFrame,
    raw: Sequence[PivotPoint],
) -> list[PivotPoint]:
    fixed: list[PivotPoint] = []
    previous_raw: PivotPoint | None = None
    for current in raw:
        if previous_raw is not None and previous_raw.kind == current.kind:
            synthetic = _synthetic_between(data, previous_raw, current)
            if synthetic is not None:
                fixed.append(synthetic)
        fixed.append(
            PivotPoint(
                kind=current.kind,
                origin_index=current.origin_index,
                confirmed_index=current.confirmed_index,
                price=current.price,
                pivot_time=current.pivot_time,
                pivot_close_at=current.pivot_close_at,
                available_at=current.available_at,
                synthetic=False,
                method="FIXED_PIVOT_HIGH" if current.kind == "HIGH" else "FIXED_PIVOT_LOW",
            )
        )
        previous_raw = current
    return fixed


def _decimals_from_tick_size(tick_size: float | str | None) -> int | None:
    if tick_size is None:
        return None
    exponent = Decimal(str(tick_size)).normalize().as_tuple().exponent
    return max(0, -int(exponent))


def _truncate(value: float, decimals: int | None) -> float:
    if decimals is None:
        return float(value)
    factor = 10 ** decimals
    return math.trunc(float(value) * factor) / factor


def _level_payload(
    point: PivotPoint,
    *,
    label: str,
    decimals: int | None,
) -> dict[str, Any]:
    payload = point.as_dict()
    payload["label"] = label
    payload["raw_price"] = payload["price"]
    payload["price"] = _truncate(point.price, decimals)
    return payload


def snr_swing_hilo20_reference(
    frame: pd.DataFrame,
    *,
    decision_cutoff: Any | None = None,
    period: int = DEFAULT_PERIOD,
    tick_size: float | str | None = None,
) -> dict[str, Any]:
    data = _prepare(frame, decision_cutoff)
    decimals = _decimals_from_tick_size(tick_size)
    if data.empty:
        return {
            "model": SNR_MODEL,
            "schema_version": SCHEMA_VERSION,
            "safety": dict(SAFETY),
            "available": False,
            "period": period,
            "snr_type": "SWING_HILO",
        }

    raw = _raw_hilo_pivots(data, period)
    fixed = _build_fixed_hilo_chain(data, raw)
    support_points = [point for point in fixed if point.kind == "LOW"]
    resistance_points = [point for point in fixed if point.kind == "HIGH"]

    supports = [
        _level_payload(point, label=f"S{offset}", decimals=decimals)
        for offset, point in enumerate(reversed(support_points[-3:]), start=1)
    ]
    resistances = [
        _level_payload(point, label=f"R{offset}", decimals=decimals)
        for offset, point in enumerate(reversed(resistance_points[-3:]), start=1)
    ]
    by_label = {row["label"]: row for row in [*supports, *resistances]}

    return {
        "model": SNR_MODEL,
        "schema_version": SCHEMA_VERSION,
        "safety": dict(SAFETY),
        "available": bool(supports or resistances),
        "period": period,
        "snr_type": "SWING_HILO",
        "decision_cutoff": _iso(_available_time(data, len(data) - 1)),
        "latest_price": round(float(data.iloc[-1]["close"]), 12),
        "S1": by_label.get("S1"),
        "S2": by_label.get("S2"),
        "S3": by_label.get("S3"),
        "R1": by_label.get("R1"),
        "R2": by_label.get("R2"),
        "R3": by_label.get("R3"),
        "supports": supports,
        "resistances": resistances,
        "raw_pivot_count": len(raw),
        "fixed_pivot_count": len(fixed),
        "synthetic_pivot_count": sum(point.synthetic for point in fixed),
        "fixed_pivots": [point.as_dict() for point in fixed],
        "price_truncation": {
            "tick_size": str(tick_size) if tick_size is not None else None,
            "decimals": decimals,
            "mode": (
                "PINE_TRUNCATE_TO_TICK_DECIMALS"
                if decimals is not None
                else "FULL_PRECISION_NO_EXCHANGE_TICK_SUPPLIED"
            ),
        },
        "causal_invariant": "PIVOT_AVAILABLE_ONLY_AFTER_RIGHT_PERIOD_CLOSES",
    }


def _zone_bounds(zone: Any) -> dict[str, float] | None:
    if not isinstance(zone, Mapping):
        return None
    try:
        return {"bottom": float(zone.get("bottom")), "top": float(zone.get("top"))}
    except (TypeError, ValueError):
        return None


def _float_or_none(value: Any) -> float | None:
    try:
        if value is None:
            return None
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _distance_pct(entry: float, level: float | None, *, side: str) -> float | None:
    if entry <= 0 or level is None:
        return None
    return (
        (entry - level) / entry * 100.0
        if side == "SUPPORT"
        else (level - entry) / entry * 100.0
    )


def compare_reference_with_bs_snr(
    reference: Mapping[str, Any],
    bs_snr: Mapping[str, Any],
    *,
    entry_reference: float | None = None,
) -> dict[str, Any]:
    entry = _float_or_none(entry_reference)
    if entry is None:
        entry = _float_or_none(bs_snr.get("entry_reference"))
    if entry is None:
        entry = _float_or_none(reference.get("latest_price"))

    support = bs_snr.get("nearest_support")
    resistance = bs_snr.get("nearest_resistance")
    support_bounds = _zone_bounds(support)
    resistance_bounds = _zone_bounds(resistance)
    support_map = support if isinstance(support, Mapping) else {}
    resistance_map = resistance if isinstance(resistance, Mapping) else {}

    ref_s1 = (
        _float_or_none(reference.get("S1", {}).get("price"))
        if isinstance(reference.get("S1"), Mapping)
        else None
    )
    ref_r1 = (
        _float_or_none(reference.get("R1", {}).get("price"))
        if isinstance(reference.get("R1"), Mapping)
        else None
    )
    bs_support_boundary = support_bounds["top"] if support_bounds else None
    bs_resistance_boundary = resistance_bounds["bottom"] if resistance_bounds else None

    ref_support_distance = _distance_pct(entry, ref_s1, side="SUPPORT") if entry is not None else None
    bs_support_distance = _distance_pct(entry, bs_support_boundary, side="SUPPORT") if entry is not None else None
    ref_resistance_distance = _distance_pct(entry, ref_r1, side="RESISTANCE") if entry is not None else None
    bs_resistance_distance = _distance_pct(entry, bs_resistance_boundary, side="RESISTANCE") if entry is not None else None

    def delta(a: float | None, b: float | None) -> float | None:
        return None if a is None or b is None else a - b

    support_delta = delta(ref_support_distance, bs_support_distance)
    resistance_delta = delta(ref_resistance_distance, bs_resistance_distance)

    return {
        "model": "TV_SNR_SWING_HILO20_VS_BS_ATR_ZONE_COMPARISON_V1",
        "schema_version": SCHEMA_VERSION,
        "safety": dict(SAFETY),
        "authority": "OBSERVATIONAL_ONLY",
        "entry_reference": entry,
        "reference_levels": {
            key: reference.get(key) for key in ("S1", "S2", "S3", "R1", "R2", "R3")
        },
        "bs_nearest_support": support,
        "bs_nearest_resistance": resistance,
        "bs_active_zone_bounds": {
            "support": support_bounds,
            "resistance": resistance_bounds,
        },
        "bs_support_maturity": {
            "gate_pass": bool(bs_snr.get("support_maturity_gate_pass", False)),
            "nearest_support_maturity_pass": (
                bool(support_map.get("maturity_pass")) if support_map else None
            ),
            "maturity_reason": support_map.get("maturity_reason"),
        },
        "bs_role_reversal_state": {
            "support_role_reversal": bool(support_map.get("role_reversal")) if support_map else None,
            "support_reversed_from": support_map.get("role_reversed_from"),
            "resistance_role_reversal": (
                bool(resistance_map.get("role_reversal")) if resistance_map else None
            ),
            "resistance_reversed_from": resistance_map.get("role_reversed_from"),
        },
        "distance_reference_delta": {
            "support": {
                "reference_level": ref_s1,
                "reference_distance_pct": round(ref_support_distance, 6) if ref_support_distance is not None else None,
                "bs_boundary": bs_support_boundary,
                "bs_distance_pct": round(bs_support_distance, 6) if bs_support_distance is not None else None,
                "reference_minus_bs_distance_pct": round(support_delta, 6) if support_delta is not None else None,
            },
            "resistance": {
                "reference_level": ref_r1,
                "reference_distance_pct": round(ref_resistance_distance, 6) if ref_resistance_distance is not None else None,
                "bs_boundary": bs_resistance_boundary,
                "bs_distance_pct": round(bs_resistance_distance, 6) if bs_resistance_distance is not None else None,
                "reference_minus_bs_distance_pct": round(resistance_delta, 6) if resistance_delta is not None else None,
            },
        },
        "inside_active_resistance": bool(bs_snr.get("inside_active_resistance", False)),
        "room_telemetry": {
            "nearest_resistance_room_pct": bs_snr.get("nearest_resistance_room_pct"),
            "room_threshold_pct": bs_snr.get("room_threshold_pct"),
            "room_threshold_pass": bs_snr.get("room_threshold_pass"),
            "room_distance_hard_gate": bs_snr.get("room_distance_hard_gate"),
            "room_gate_policy": bs_snr.get("room_gate_policy"),
            "room_gate_pass": bs_snr.get("room_gate_pass"),
        },
        "canonical_block_preserved": (
            not bool(bs_snr.get("inside_active_resistance", False))
            or not bool(bs_snr.get("room_gate_pass", True))
        ),
        "canonical_snr_replacement": False,
    }
