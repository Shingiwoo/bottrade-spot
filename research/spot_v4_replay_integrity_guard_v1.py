#!/usr/bin/env python3
from __future__ import annotations

"""Replay closed-candle / observation-time integrity guard.

Research-only utility. Binance request endTime is a request boundary, not proof
that the returned bar was closed at the replay's observation time.

For any historical replay:
- observed_at is fixed once;
- outcome horizon must be fully elapsed before scoring;
- every returned kline is clipped to close_time <= observed_at.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pandas as pd


class ReplayHorizonIncomplete(RuntimeError):
    """Raised when outcome scoring is requested before the full horizon elapsed."""


def utc_timestamp(value: Any) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def require_complete_horizon(
    *,
    decision_at: Any,
    horizon_hours: float,
    observed_at: Any,
) -> pd.Timestamp:
    decision = utc_timestamp(decision_at)
    observed = utc_timestamp(observed_at)
    horizon_end = decision + pd.to_timedelta(float(horizon_hours), unit="h")
    if horizon_end > observed:
        raise ReplayHorizonIncomplete(
            "OUTCOME_HORIZON_INCOMPLETE:"
            f"decision={decision.isoformat()};"
            f"horizon_end={horizon_end.isoformat()};"
            f"observed_at={observed.isoformat()}"
        )
    return horizon_end


def clip_closed_frame(frame: pd.DataFrame, observed_at: Any) -> pd.DataFrame:
    if frame is None or frame.empty:
        return frame.copy() if frame is not None else pd.DataFrame()
    if "close_time" not in frame.columns:
        raise ValueError("KLINE_CLOSE_TIME_REQUIRED")
    observed = utc_timestamp(observed_at)
    out = frame.copy()
    out["close_time"] = pd.to_datetime(out["close_time"], utc=True)
    return out.loc[out["close_time"] <= observed].reset_index(drop=True)


@dataclass
class ClosedCandleClient:
    """Proxy that caps kline requests and returned rows to observed_at."""

    base: Any
    observed_at: pd.Timestamp

    def __init__(self, base: Any, observed_at: Any):
        self.base = base
        self.observed_at = utc_timestamp(observed_at)

    def _effective_end(self, end: Any) -> pd.Timestamp:
        requested = utc_timestamp(end)
        return min(requested, self.observed_at)

    def get_klines_between(
        self,
        symbol: str,
        interval: str,
        start: Any,
        end: Any,
        limit: int = 1000,
    ) -> pd.DataFrame:
        start_ts = utc_timestamp(start)
        effective_end = self._effective_end(end)
        if start_ts > effective_end:
            return pd.DataFrame()
        frame = self.base.get_klines_between(
            symbol,
            interval,
            start_ts,
            effective_end,
            limit=limit,
        )
        return clip_closed_frame(frame, self.observed_at)

    def get_klines_between_paginated(
        self,
        symbol: str,
        interval: str,
        start: Any,
        end: Any,
        max_rows: int = 20_000,
    ) -> pd.DataFrame:
        start_ts = utc_timestamp(start)
        effective_end = self._effective_end(end)
        if start_ts > effective_end:
            return pd.DataFrame()
        frame = self.base.get_klines_between_paginated(
            symbol,
            interval,
            start_ts,
            effective_end,
            max_rows=max_rows,
        )
        return clip_closed_frame(frame, self.observed_at)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.base, name)


def fixed_observation_now() -> datetime:
    """Return one UTC observation timestamp to freeze at replay start."""
    return datetime.now(UTC)
