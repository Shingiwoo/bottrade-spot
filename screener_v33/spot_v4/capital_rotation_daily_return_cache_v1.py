from __future__ import annotations

"""Read already-normalized Spot 1D candles. No network/API collection."""

import csv
import gzip
from datetime import UTC, datetime, timedelta
from math import isfinite
from pathlib import Path
from typing import Any, Sequence

MODEL = "SPOT_V4_CAPITAL_ROTATION_DAILY_RETURN_CACHE_V1"
SCHEMA_VERSION = "1.0.0"
DAILY_MAX_AGE_SECONDS = 36 * 3600
DAY_MS = 86_400_000


def _months(now: datetime) -> tuple[str, ...]:
    start = now - timedelta(days=8)
    return tuple(sorted({start.strftime("%Y-%m"), now.strftime("%Y-%m")}))


def read_closed_daily_returns_7d(
    *,
    data_root: Path,
    symbols: Sequence[str],
    evaluated_at: datetime,
) -> dict[str, Any]:
    if evaluated_at.tzinfo is None:
        raise ValueError("EVALUATED_AT_MUST_BE_TIMEZONE_AWARE")
    now = evaluated_at.astimezone(UTC)
    asof_ms = int(now.timestamp() * 1000)
    folder = Path(data_root) / "market/binance/spot/capital_rotation_v1/normalized/1d"
    result: dict[str, dict[str, Any]] = {}
    for symbol in sorted(set(str(s).upper() for s in symbols)):
        daily: dict[int, float] = {}
        for month in _months(now):
            path = folder / symbol / f"{symbol}-1d-{month}.csv.gz"
            if not path.is_file():
                continue
            try:
                with gzip.open(path, "rt", newline="") as handle:
                    for raw in csv.DictReader(handle):
                        cutoff = int(raw["close_time_ms"])
                        close = float(raw["close"])
                        if 0 < cutoff <= asof_ms and isfinite(close) and close > 0:
                            daily[cutoff] = close
            except (OSError, ValueError, KeyError, EOFError, csv.Error):
                # Corrupt/missing input cannot become zero-filled evidence.
                continue
        status = "MISSING"
        value = None
        cutoff_at = None
        age_seconds = None
        if daily:
            latest_cutoff = max(daily)
            age_seconds = (asof_ms - latest_cutoff) / 1000.0
            cutoff_at = datetime.fromtimestamp(latest_cutoff / 1000, UTC).isoformat()
            if age_seconds > DAILY_MAX_AGE_SECONDS:
                status = "STALE_REJECTED"
            else:
                older = daily.get(latest_cutoff - 7 * DAY_MS)
                complete = all(
                    latest_cutoff - days * DAY_MS in daily
                    for days in range(8)
                )
                if older is None or not complete:
                    status = "INSUFFICIENT_CONTIGUOUS_HISTORY"
                else:
                    value = (daily[latest_cutoff] / older - 1.0) * 100.0
                    status = "AVAILABLE"
        result[symbol] = {
            "source_status": status,
            "return_7d_pct": value,
            "closed_bar_cutoff_at": cutoff_at,
            "source_age_seconds": age_seconds,
        }
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_path_family": "capital_rotation_v1/normalized/1d",
        "semantics": "LAST_COMPLETED_1D_CLOSE_TO_CLOSE_7_CALENDAR_DAYS",
        "source_max_age_seconds": DAILY_MAX_AGE_SECONDS,
        "evaluated_at": now.isoformat(),
        "rows": result,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
