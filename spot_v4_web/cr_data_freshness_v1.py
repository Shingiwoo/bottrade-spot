"""Read-only Capital Rotation D1 + memory freshness status for the existing Web.

Source artifacts are informational, not repaired by this module.
BTC/ETH checks do NOT establish all-universe 7D breadth availability.
"""
from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import csv
import gzip
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_CR_WEB_DATA_FRESHNESS_V1"
SYMBOLS = ("BTCUSDT", "ETHUSDT")
MAX_COMPRESSED_BYTES = 262_144
MAX_ROWS = 450
DAY_MS = 86_400_000
MEMORY_MAX_AGE_DAYS = 2.0
SOURCE_BASE = Path("/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/normalized/1d")


def _parse_utc(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        value = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return value.astimezone(UTC) if value.tzinfo else None


def _daily_last_closed(root: Path, symbol: str, today: date) -> dict[str, Any]:
    folder = root / symbol
    months = {today.strftime("%Y-%m"), (today.replace(day=1) - timedelta(days=1)).strftime("%Y-%m")}
    maximum = None
    status = "MISSING"
    for month in sorted(months):
        file = folder / f"{symbol}-1d-{month}.csv.gz"
        if not file.is_file():
            continue
        try:
            if file.stat().st_size > MAX_COMPRESSED_BYTES:
                return {"status": "SOURCE_OVERSIZE", "last_closed_day": None}
            with gzip.open(file, "rt", encoding="utf-8", newline="") as reader:
                lines = csv.DictReader(reader)
                for index, row in enumerate(lines):
                    if index >= MAX_ROWS:
                        return {"status": "SOURCE_OVERSIZE", "last_closed_day": None}
                    close_ms = int(row["close_time_ms"])
                    if (close_ms + 1) % DAY_MS:
                        return {"status": "NONCANONICAL_BAR", "last_closed_day": None}
                    day = datetime.fromtimestamp(close_ms / 1000, UTC).date()
                    if day >= today:
                        continue  # never count current incomplete day
                    if maximum is None or day > maximum:
                        maximum = day
            status = "PARSED"
        except (OSError, UnicodeError, ValueError, OverflowError, KeyError, csv.Error, EOFError):
            return {"status": "SOURCE_INVALID", "last_closed_day": None}
    if maximum is None:
        return {"status": status if status != "PARSED" else "NO_CLOSED_D1", "last_closed_day": None}
    expected = today - timedelta(days=1)
    gap_days = (expected - maximum).days
    return {
        "status": "CURRENT" if gap_days == 0 else "STALE",
        "last_closed_day": maximum.isoformat(),
        "expected_closed_day": expected.isoformat(),
        "gap_days": max(0, gap_days),
    }


def project_quality(
    source: Mapping[str, Any], *,
    root: Path = SOURCE_BASE,
    now: datetime | None = None,
) -> dict[str, Any]:
    current = (now or datetime.now(UTC)).astimezone(UTC)
    historical_source = source.get("source") if isinstance(source.get("source"), Mapping) else {}
    memory_stamp = historical_source.get("memory_snapshot_at")
    memory_at = _parse_utc(memory_stamp)
    memory_age_days = ((current - memory_at).total_seconds() / 86400) if memory_at else None
    if memory_age_days is None:
        memory_status = "UNAVAILABLE"
    elif memory_age_days < 0:
        memory_status = "FUTURE_REJECTED"
    elif memory_age_days > MEMORY_MAX_AGE_DAYS:
        memory_status = "STALE"
    else:
        memory_status = "CURRENT"
    daily = {sym: _daily_last_closed(root, sym, current.date()) for sym in SYMBOLS}
    if any(row["status"] == "STALE" for row in daily.values()):
        daily_status = "STALE"
    elif any(row["status"] != "CURRENT" for row in daily.values()):
        daily_status = "UNAVAILABLE"
    else:
        daily_status = "CURRENT_BENCHMARKS_ONLY"
    return {
        "model": MODEL,
        "mode": "WEB_OBSERVATION_ONLY",
        "checked_at": current.isoformat().replace("+00:00", "Z"),
        "decision_authority": "NONE",
        "market_fetch": False,
        "producer_modified": False,
        "score_recalculated": False,
        "memory": {
            "status": memory_status,
            "source_at": memory_stamp,
            "age_days": round(memory_age_days, 2) if memory_age_days is not None and memory_age_days >= 0 else None,
        },
        "daily": daily,
        "daily_status": daily_status,
        "sector_breadth_7d": (
            "NOT_READY_SOURCE_STALE" if daily_status == "STALE"
            else "UNVERIFIED_UNIVERSE_COVERAGE"
        ),
        "warning": daily_status != "CURRENT_BENCHMARKS_ONLY" or memory_status != "CURRENT",
        "scope_note": "BTC/ETH benchmark check only; full sector sample not verified",
    }
