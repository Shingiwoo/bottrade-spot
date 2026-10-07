from __future__ import annotations

"""Capital Rotation V1 deterministic 4x30D memory primitives.

Phase-A scope in this file is historical memory + BTC-relative trajectory.
Sector maps, dual scores and live ignition are layered on top in later phases.

No function in this module has trading authority.
"""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import math
from typing import Any, Iterable, Mapping, Sequence

MODEL = "SPOT_V4_BS_CAPITAL_ROTATION_V1"
SCHEMA_VERSION = "1.0.0"
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

BLOCK_DAYS = 30
BLOCK_COUNT = 4
HISTORY_DAYS = BLOCK_DAYS * BLOCK_COUNT
MIN_ROTATION_BLOCKS = 3
BOUNDARY_MAX_LAG_DAYS = 2
ACCEL_WEIGHTS = (0.50, 0.30, 0.20)


def _float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def iso_ms(value: int) -> str:
    return datetime.fromtimestamp(int(value) / 1000.0, tz=UTC).isoformat().replace(
        "+00:00", "Z"
    )


def pct_change(start: float | None, end: float | None) -> float | None:
    if start in (None, 0) or end is None:
        return None
    return (float(end) / float(start) - 1.0) * 100.0


@dataclass(frozen=True)
class DailyPoint:
    open_time_ms: int
    close_time_ms: int
    close: float


class DailySeries:
    def __init__(self, rows: Iterable[Mapping[str, Any]]) -> None:
        mapping: dict[int, DailyPoint] = {}
        for raw in rows:
            open_ms = int(raw["open_time_ms"])
            close_ms = int(raw["close_time_ms"])
            close = _float(raw.get("close"))
            if close is None or close_ms < open_ms:
                continue
            mapping[open_ms] = DailyPoint(open_ms, close_ms, close)
        points = [mapping[key] for key in sorted(mapping)]
        self.points = tuple(points)
        self.close_times = tuple(point.close_time_ms for point in points)

    def __len__(self) -> int:
        return len(self.points)

    def closed_points(self, observed_at_ms: int) -> tuple[DailyPoint, ...]:
        end = bisect_right(self.close_times, int(observed_at_ms))
        return self.points[:end]

    def point_at_or_before(
        self,
        target_ms: int,
        *,
        observed_at_ms: int,
        max_lag_days: int = BOUNDARY_MAX_LAG_DAYS,
    ) -> DailyPoint | None:
        end = bisect_right(self.close_times, min(int(target_ms), int(observed_at_ms))) - 1
        if end < 0:
            return None
        point = self.points[end]
        lag_ms = int(target_ms) - point.close_time_ms
        if lag_ms < 0:
            return None
        if lag_ms > max_lag_days * 24 * 60 * 60 * 1000:
            return None
        return point

    def latest_closed(self, observed_at_ms: int) -> DailyPoint | None:
        end = bisect_right(self.close_times, int(observed_at_ms)) - 1
        return self.points[end] if end >= 0 else None


def boundary_times(observed_at_ms: int) -> tuple[int, ...]:
    """Return T, T-30D, ... T-120D boundaries, newest first."""
    observed = datetime.fromtimestamp(observed_at_ms / 1000.0, tz=UTC)
    return tuple(
        int((observed - timedelta(days=BLOCK_DAYS * step)).timestamp() * 1000)
        for step in range(BLOCK_COUNT + 1)
    )


def return_blocks(
    series: DailySeries,
    *,
    observed_at_ms: int,
    max_lag_days: int = BOUNDARY_MAX_LAG_DAYS,
) -> dict[str, Any]:
    boundaries = boundary_times(observed_at_ms)
    points = [
        series.point_at_or_before(
            stamp,
            observed_at_ms=observed_at_ms,
            max_lag_days=max_lag_days,
        )
        for stamp in boundaries
    ]

    returns: list[float | None] = []
    blocks: list[dict[str, Any]] = []
    for k in range(BLOCK_COUNT):
        end_point = points[k]
        start_point = points[k + 1]
        value = (
            pct_change(start_point.close, end_point.close)
            if start_point is not None and end_point is not None
            else None
        )
        returns.append(value)
        blocks.append(
            {
                "k": k,
                "start_target_at": iso_ms(boundaries[k + 1]),
                "end_target_at": iso_ms(boundaries[k]),
                "start_source_at": (
                    iso_ms(start_point.close_time_ms) if start_point else None
                ),
                "end_source_at": iso_ms(end_point.close_time_ms) if end_point else None,
                "start_close": start_point.close if start_point else None,
                "end_close": end_point.close if end_point else None,
                "return_pct": value,
            }
        )

    contiguous = 0
    for value in returns:
        if value is None:
            break
        contiguous += 1
    history_coverage = min(contiguous / BLOCK_COUNT, 1.0)
    if contiguous >= BLOCK_COUNT:
        confidence = "FULL"
    elif contiguous >= MIN_ROTATION_BLOCKS:
        confidence = "PARTIAL"
    elif contiguous >= 2:
        confidence = "LOW"
    else:
        confidence = "INSUFFICIENT"

    used_points = [
        point.close_time_ms for point in points if point is not None
    ]
    return {
        "return_30d_0": returns[0],
        "return_30d_1": returns[1],
        "return_30d_2": returns[2],
        "return_30d_3": returns[3],
        "blocks": blocks,
        "periods_available": contiguous,
        "history_coverage": history_coverage,
        "history_confidence": confidence,
        "max_source_timestamp_ms": max(used_points) if used_points else None,
    }


def weighted_acceleration(
    returns_newest_first: Sequence[float | None],
    *,
    minimum_blocks: int = MIN_ROTATION_BLOCKS,
) -> float | None:
    contiguous: list[float] = []
    for value in returns_newest_first[:BLOCK_COUNT]:
        parsed = _float(value)
        if parsed is None:
            break
        contiguous.append(parsed)
    if len(contiguous) < minimum_blocks:
        return None

    deltas = [
        contiguous[idx] - contiguous[idx + 1]
        for idx in range(len(contiguous) - 1)
    ]
    weights = ACCEL_WEIGHTS[: len(deltas)]
    weight_sum = sum(weights)
    if weight_sum <= 0:
        return None
    return sum(delta * weight for delta, weight in zip(deltas, weights)) / weight_sum


def percentile_rank(values: Sequence[float | None]) -> list[float | None]:
    """Deterministic average-tie percentile in 0..100."""
    valid = sorted(float(value) for value in values if value is not None and math.isfinite(float(value)))
    if not valid:
        return [None for _ in values]
    out: list[float | None] = []
    for value in values:
        if value is None or not math.isfinite(float(value)):
            out.append(None)
            continue
        target = float(value)
        lower = 0
        equal = 0
        for item in valid:
            if item < target:
                lower += 1
            elif item == target:
                equal += 1
        out.append((lower + 0.5 * equal) / len(valid) * 100.0)
    return out


def historical_memory_row(
    *,
    symbol: str,
    coin_series: DailySeries,
    btc_series: DailySeries,
    observed_at_ms: int,
) -> dict[str, Any]:
    coin = return_blocks(coin_series, observed_at_ms=observed_at_ms)
    btc = return_blocks(btc_series, observed_at_ms=observed_at_ms)

    coin_returns = [
        coin[f"return_30d_{k}"] for k in range(BLOCK_COUNT)
    ]
    btc_returns = [
        btc[f"return_30d_{k}"] for k in range(BLOCK_COUNT)
    ]
    rs_returns = [
        (
            float(coin_value) - float(btc_value)
            if coin_value is not None and btc_value is not None
            else None
        )
        for coin_value, btc_value in zip(coin_returns, btc_returns)
    ]

    trajectory_raw = weighted_acceleration(coin_returns)
    rs_accel_raw = weighted_acceleration(rs_returns)

    current = coin_series.latest_closed(observed_at_ms)
    stale_days: float | None = None
    active_at_snapshot = False
    if current is not None:
        stale_days = max(
            0.0,
            (observed_at_ms - current.close_time_ms) / (24 * 60 * 60 * 1000),
        )
        active_at_snapshot = stale_days <= BOUNDARY_MAX_LAG_DAYS

    max_source_candidates = [
        value
        for value in (
            coin.get("max_source_timestamp_ms"),
            btc.get("max_source_timestamp_ms"),
            current.close_time_ms if current else None,
        )
        if value is not None
    ]

    return {
        "symbol": str(symbol).upper(),
        "observed_at": iso_ms(observed_at_ms),
        "active_at_snapshot": active_at_snapshot,
        "latest_close": current.close if current else None,
        "latest_close_source_at": iso_ms(current.close_time_ms) if current else None,
        "stale_days": stale_days,
        "history": {
            **coin,
            "trajectory_raw": trajectory_raw,
            "trajectory_score": None,
        },
        "relative_strength": {
            "rs30_0": rs_returns[0],
            "rs30_1": rs_returns[1],
            "rs30_2": rs_returns[2],
            "rs30_3": rs_returns[3],
            "rs30_accel_raw": rs_accel_raw,
            "rs30_accel_score": None,
        },
        "provenance": {
            "max_source_timestamp_ms": (
                max(max_source_candidates) if max_source_candidates else None
            ),
            "max_source_timestamp": (
                iso_ms(max(max_source_candidates))
                if max_source_candidates
                else None
            ),
            "no_lookahead": bool(
                not max_source_candidates
                or max(max_source_candidates) <= observed_at_ms
            ),
        },
    }


def build_historical_memory_snapshot(
    series_by_symbol: Mapping[str, DailySeries],
    *,
    observed_at_ms: int,
    btc_symbol: str = "BTCUSDT",
) -> dict[str, Any]:
    btc_series = series_by_symbol.get(btc_symbol)
    if btc_series is None or len(btc_series) == 0:
        raise ValueError("BTC_HISTORY_REQUIRED")

    rows: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    for symbol in sorted(series_by_symbol):
        if symbol == btc_symbol:
            continue
        series = series_by_symbol[symbol]
        if len(series) == 0:
            gaps.append({"symbol": symbol, "reason": "NO_DAILY_HISTORY"})
            continue
        row = historical_memory_row(
            symbol=symbol,
            coin_series=series,
            btc_series=btc_series,
            observed_at_ms=observed_at_ms,
        )
        if not row["active_at_snapshot"]:
            gaps.append(
                {
                    "symbol": symbol,
                    "reason": "INACTIVE_OR_STALE_AT_SNAPSHOT",
                    "latest_close_source_at": row["latest_close_source_at"],
                }
            )
        rows.append(row)

    trajectory_scores = percentile_rank(
        [
            row["history"]["trajectory_raw"]
            if row["active_at_snapshot"]
            else None
            for row in rows
        ]
    )
    rs_scores = percentile_rank(
        [
            row["relative_strength"]["rs30_accel_raw"]
            if row["active_at_snapshot"]
            else None
            for row in rows
        ]
    )

    for row, trajectory_score, rs_score in zip(rows, trajectory_scores, rs_scores):
        row["history"]["trajectory_score"] = trajectory_score
        row["relative_strength"]["rs30_accel_score"] = rs_score

    eligible = [
        row
        for row in rows
        if row["active_at_snapshot"]
        and row["history"]["periods_available"] >= MIN_ROTATION_BLOCKS
    ]
    max_source = max(
        (
            int(row["provenance"]["max_source_timestamp_ms"])
            for row in rows
            if row["provenance"]["max_source_timestamp_ms"] is not None
        ),
        default=None,
    )
    snapshot = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "snapshot_at": iso_ms(observed_at_ms),
        "max_source_timestamp_ms": max_source,
        "max_source_timestamp": iso_ms(max_source) if max_source is not None else None,
        "no_lookahead": bool(max_source is None or max_source <= observed_at_ms),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "counts": {
            "series": len(series_by_symbol),
            "rows": len(rows),
            "active_at_snapshot": sum(bool(row["active_at_snapshot"]) for row in rows),
            "rotation_history_eligible": len(eligible),
            "coverage_gaps": len(gaps),
        },
        "rows": rows,
        "coverage_gaps": gaps,
    }
    if not snapshot["no_lookahead"]:
        raise AssertionError("NO_LOOKAHEAD_VIOLATION")
    return snapshot
