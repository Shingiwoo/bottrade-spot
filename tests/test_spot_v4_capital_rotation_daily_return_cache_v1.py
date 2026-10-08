from __future__ import annotations

import csv
import pytest
import gzip
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.capital_rotation_daily_return_cache_v1 import (
    read_closed_daily_returns_7d,
)


def _write_daily(tmp_path, sym, days, dates):
    p = (
        tmp_path
        / "market/binance/spot/capital_rotation_v1/normalized/1d"
        / sym
        / f"{sym}-1d-2026-10.csv.gz"
    )
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wt", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["close_time_ms", "close"])
        writer.writeheader()
        for dt, close in zip(dates, days):
            writer.writerow(
                {
                    "close_time_ms": int(dt.timestamp() * 1000) - 1,
                    "close": close,
                }
            )


def test_e2_daily_7d_cache_uses_only_closed_candles(tmp_path):
    evaluated = datetime(2026, 10, 8, 0, 30, tzinfo=UTC)
    dates = [datetime(2026, 10, 1 + n, tzinfo=UTC) for n in range(9)]
    _write_daily(tmp_path, "AAAUSDT", [100] * 7 + [110, 999], dates)
    out = read_closed_daily_returns_7d(
        data_root=tmp_path, symbols=["AAAUSDT"], evaluated_at=evaluated
    )
    row = out["rows"]["AAAUSDT"]
    # Latest closed candle ends October 7 23:59 UTC; October 8 candle is future.
    assert row["source_status"] == "AVAILABLE"
    assert row["return_7d_pct"] == pytest.approx(10.0)
    assert row["closed_bar_cutoff_at"].startswith("2026-10-07T23:59")


def test_e2_daily_7d_stale_cannot_create_breadth(tmp_path):
    dates = [datetime(2026, 10, 1 + n, tzinfo=UTC) for n in range(8)]
    _write_daily(tmp_path, "AAAUSDT", [100] * 7 + [120], dates)
    out = read_closed_daily_returns_7d(
        data_root=tmp_path,
        symbols=["AAAUSDT"],
        evaluated_at=datetime(2026, 10, 12, tzinfo=UTC),
    )
    row = out["rows"]["AAAUSDT"]
    assert row["source_status"] == "STALE_REJECTED"
    assert row["return_7d_pct"] is None


def test_e2_daily_7d_missing_or_discontinuous_history_is_null(tmp_path):
    dates = [datetime(2026, 10, 1, tzinfo=UTC), datetime(2026, 10, 8, tzinfo=UTC)]
    _write_daily(tmp_path, "AAAUSDT", [100, 115], dates)
    out = read_closed_daily_returns_7d(
        data_root=tmp_path,
        symbols=["AAAUSDT", "MISSINGUSDT"],
        evaluated_at=datetime(2026, 10, 8, 0, 30, tzinfo=UTC),
    )
    assert out["rows"]["AAAUSDT"]["source_status"] == "INSUFFICIENT_CONTIGUOUS_HISTORY"
    assert out["rows"]["AAAUSDT"]["return_7d_pct"] is None
    assert out["rows"]["MISSINGUSDT"]["source_status"] == "MISSING"
