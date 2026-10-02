from __future__ import annotations

from statistics import median
from typing import Any

MODEL = "PRESENTATION_CANDLE_PROJECTION_V1"
PIVOT_SPAN = 2
SNR_LOOKBACK = 120
MAX_LEVELS_PER_SIDE = 3
RELATIVE_TOLERANCE = 0.0025
RANGE_TOLERANCE_MULTIPLIER = 0.75


def _finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number != number or number in (float("inf"), float("-inf")):
        return None
    return number


def _confirmed_pivots(candles: list[dict[str, Any]], span: int = PIVOT_SPAN) -> list[dict[str, Any]]:
    pivots: list[dict[str, Any]] = []
    if len(candles) < span * 2 + 3:
        return pivots

    previous_high: float | None = None
    previous_low: float | None = None
    for idx in range(span, len(candles) - span):
        row = candles[idx]
        high = _finite(row.get("high"))
        low = _finite(row.get("low"))
        if high is None or low is None:
            continue

        left = candles[idx - span:idx]
        right = candles[idx + 1:idx + span + 1]
        other_highs = [_finite(item.get("high")) for item in left + right]
        other_lows = [_finite(item.get("low")) for item in left + right]
        if any(value is None for value in other_highs + other_lows):
            continue

        is_high = all(high > value for value in other_highs if value is not None)
        is_low = all(low < value for value in other_lows if value is not None)

        if is_high:
            label = None if previous_high is None else ("HH" if high > previous_high else "LH")
            previous_high = high
            if label:
                pivots.append({
                    "index": idx,
                    "open_time_ms": row.get("open_time_ms"),
                    "price": high,
                    "kind": "HIGH",
                    "label": label,
                })

        if is_low:
            label = None if previous_low is None else ("HL" if low > previous_low else "LL")
            previous_low = low
            if label:
                pivots.append({
                    "index": idx,
                    "open_time_ms": row.get("open_time_ms"),
                    "price": low,
                    "kind": "LOW",
                    "label": label,
                })

    return pivots


def _cluster_prices(points: list[dict[str, Any]], tolerance: float) -> list[dict[str, Any]]:
    if not points:
        return []
    ordered = sorted(points, key=lambda item: float(item["price"]))
    clusters: list[list[dict[str, Any]]] = []
    for point in ordered:
        price = float(point["price"])
        if not clusters:
            clusters.append([point])
            continue
        center = sum(float(item["price"]) for item in clusters[-1]) / len(clusters[-1])
        if abs(price - center) <= tolerance:
            clusters[-1].append(point)
        else:
            clusters.append([point])

    out = []
    for cluster in clusters:
        level = sum(float(item["price"]) for item in cluster) / len(cluster)
        latest = max(cluster, key=lambda item: int(item.get("index") or 0))
        out.append({
            "price": level,
            "touch_count": len(cluster),
            "last_touch_index": int(latest.get("index") or 0),
            "last_touch_time_ms": latest.get("open_time_ms"),
        })
    return out


def _select_levels(
    pivots: list[dict[str, Any]],
    *,
    kind: str,
    current_price: float,
    tolerance: float,
) -> list[dict[str, Any]]:
    points = [point for point in pivots if point.get("kind") == kind]
    clusters = _cluster_prices(points, tolerance)
    if kind == "LOW":
        clusters = [row for row in clusters if row["price"] < current_price]
        clusters.sort(key=lambda row: (
            0 if row["touch_count"] >= 2 else 1,
            abs(current_price - row["price"]),
            -row["last_touch_index"],
        ))
        side = "SUPPORT"
    else:
        clusters = [row for row in clusters if row["price"] > current_price]
        clusters.sort(key=lambda row: (
            0 if row["touch_count"] >= 2 else 1,
            abs(current_price - row["price"]),
            -row["last_touch_index"],
        ))
        side = "RESISTANCE"

    selected = clusters[:MAX_LEVELS_PER_SIDE]
    return [
        {
            **row,
            "side": side,
            "rank": rank,
        }
        for rank, row in enumerate(selected, start=1)
    ]


def build_presentation_overlays(candles: list[dict[str, Any]]) -> dict[str, Any]:
    if not candles:
        return {
            "model": MODEL,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "source": "CHART_CANDLES_ONLY",
            "pivots": [],
            "snr_levels": [],
            "method": {},
        }

    pivots = _confirmed_pivots(candles)
    current_price = _finite(candles[-1].get("close"))
    if current_price is None or current_price <= 0:
        current_price = 0.0

    recent = candles[-SNR_LOOKBACK:]
    ranges = []
    for row in recent:
        high = _finite(row.get("high"))
        low = _finite(row.get("low"))
        if high is not None and low is not None and high >= low:
            ranges.append(high - low)
    median_range = median(ranges) if ranges else 0.0
    tolerance = max(current_price * RELATIVE_TOLERANCE, median_range * RANGE_TOLERANCE_MULTIPLIER)

    recent_floor = max(0, len(candles) - SNR_LOOKBACK)
    recent_pivots = [point for point in pivots if int(point.get("index") or 0) >= recent_floor]
    supports = _select_levels(
        recent_pivots, kind="LOW", current_price=current_price, tolerance=tolerance
    )
    resistances = _select_levels(
        recent_pivots, kind="HIGH", current_price=current_price, tolerance=tolerance
    )

    return {
        "model": MODEL,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "source": "CHART_CANDLES_ONLY",
        "provenance": "PRESENTATION_ONLY_NOT_BS_STRUCTURE",
        "pivots": pivots[-24:],
        "snr_levels": supports + resistances,
        "method": {
            "pivot_span": PIVOT_SPAN,
            "confirmed_only": True,
            "confirmation_bars_right": PIVOT_SPAN,
            "snr_lookback_candles": SNR_LOOKBACK,
            "snr_tolerance_abs": tolerance,
            "snr_relative_floor": RELATIVE_TOLERANCE,
            "snr_range_multiplier": RANGE_TOLERANCE_MULTIPLIER,
            "max_levels_per_side": MAX_LEVELS_PER_SIDE,
        },
    }
