from __future__ import annotations

from datetime import UTC, date, datetime
import io
from pathlib import Path
import zipfile

import pytest

from screener_v33.spot_v4 import capital_rotation_history_v1 as history


def _csv_row(open_ms: int, close_ms: int | None = None) -> str:
    close_ms = close_ms if close_ms is not None else open_ms + 3_599_999
    return ",".join(
        [
            str(open_ms),
            "1.0",
            "1.2",
            "0.9",
            "1.1",
            "100.0",
            str(close_ms),
            "110.0",
            "10",
            "60.0",
            "66.0",
            "0",
        ]
    )


def _zip_bytes(name: str, rows: list[str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(name, "\n".join(rows) + "\n")
    return buf.getvalue()


def test_epoch_normalization_supports_milliseconds_and_microseconds():
    ms = 1_756_684_800_000
    assert history.normalize_epoch_ms(ms) == ms
    assert history.normalize_epoch_ms(ms * 1000) == ms
    with pytest.raises(ValueError):
        history.normalize_epoch_ms(12345)


def test_rotation_symbol_eligibility_uses_canonical_exclusion_plus_leveraged_guard():
    assert history.rotation_symbol_allowed("ARBUSDT") is True
    assert history.rotation_symbol_allowed("USDCUSDT") is False
    assert history.rotation_symbol_allowed("BTCUPUSDT") is False
    assert history.rotation_symbol_allowed("BTCDOWNUSDT") is False
    assert history.rotation_symbol_allowed("ARBFDUSD") is False


def test_archive_period_plan_prefers_monthly_closed_months_and_daily_tail():
    periods = history.archive_period_plan(date(2025, 9, 1), date(2025, 10, 3))
    assert periods[0] == history.ArchivePeriod("monthly", "2025-09")
    assert periods[1:] == (
        history.ArchivePeriod("daily", "2025-10-01"),
        history.ArchivePeriod("daily", "2025-10-02"),
        history.ArchivePeriod("daily", "2025-10-03"),
    )


def test_parse_archive_zip_normalizes_and_deduplicates_last_row_wins():
    ms = 1_756_684_800_000
    raw = _zip_bytes(
        "AAAUSDT-1h.csv",
        [
            _csv_row(ms),
            _csv_row(ms + 3_600_000),
            ",".join(
                [
                    str(ms * 1000),
                    "1.0",
                    "1.3",
                    "0.8",
                    "1.25",
                    "120",
                    str((ms + 3_599_999) * 1000),
                    "150",
                    "12",
                    "70",
                    "87",
                    "0",
                ]
            ),
        ],
    )
    rows = history.parse_archive_zip(raw)
    assert len(rows) == 2
    assert rows[0]["open_time_ms"] == ms
    assert rows[0]["close"] == 1.25
    assert rows[1]["open_time_ms"] == ms + 3_600_000


def test_partition_writer_is_byte_deterministic(tmp_path: Path):
    ms = 1_756_684_800_000
    rows = history.parse_archive_zip(
        _zip_bytes("AAAUSDT-1h.csv", [_csv_row(ms), _csv_row(ms + 3_600_000)])
    )
    path = tmp_path / "AAAUSDT-1h-2025-09.csv.gz"
    first = history.write_partition_atomic(path, rows)
    first_bytes = path.read_bytes()
    second = history.write_partition_atomic(path, rows)
    assert first["sha256"] == second["sha256"]
    assert first_bytes == path.read_bytes()
    assert history.read_partition(path) == rows


def test_backfill_rerun_skips_completed_archive_source(monkeypatch, tmp_path: Path):
    ms = int(datetime(2025, 9, 1, tzinfo=UTC).timestamp() * 1000)
    raw = _zip_bytes("ARBUSDT-1h-2025-09-01.csv", [_csv_row(ms)])
    calls: list[str] = []

    def fake_http(url: str, *, timeout: float = 30.0, retries: int = 3) -> bytes:
        calls.append(url)
        return raw

    monkeypatch.setattr(history, "_http_bytes", fake_http)

    first = history.backfill_symbol_interval(
        tmp_path,
        symbol="ARBUSDT",
        interval="1h",
        start=date(2025, 9, 1),
        archive_end=date(2025, 9, 1),
        rest_tail=False,
    )
    part = history.partition_path(tmp_path, "ARBUSDT", "1h", "2025-09")
    digest_first = history.sha256_bytes(part.read_bytes())
    assert first["archive_rows_ingested"] == 1
    assert len(calls) == 1

    second = history.backfill_symbol_interval(
        tmp_path,
        symbol="ARBUSDT",
        interval="1h",
        start=date(2025, 9, 1),
        archive_end=date(2025, 9, 1),
        rest_tail=False,
    )
    assert second["archive_rows_ingested"] == 0
    assert second["sources_skipped"] == 1
    assert len(calls) == 1
    assert history.sha256_bytes(part.read_bytes()) == digest_first


def test_latest_closed_open_time_never_includes_active_bar():
    now = datetime(2026, 10, 6, 4, 37, tzinfo=UTC)
    hour = history.latest_closed_open_ms("1h", now)
    day = history.latest_closed_open_ms("1d", now)
    assert datetime.fromtimestamp(hour / 1000, tz=UTC) == datetime(
        2026, 10, 6, 3, 0, tzinfo=UTC
    )
    assert datetime.fromtimestamp(day / 1000, tz=UTC) == datetime(
        2026, 10, 5, 0, 0, tzinfo=UTC
    )


def test_latest_closed_micro_intervals_exclude_active_bar():
    now = datetime(2026, 10, 6, 4, 37, 42, tzinfo=UTC)
    five = history.latest_closed_open_ms("5m", now)
    fifteen = history.latest_closed_open_ms("15m", now)
    assert datetime.fromtimestamp(five / 1000, tz=UTC) == datetime(
        2026, 10, 6, 4, 30, tzinfo=UTC
    )
    assert datetime.fromtimestamp(fifteen / 1000, tz=UTC) == datetime(
        2026, 10, 6, 4, 15, tzinfo=UTC
    )


def test_archive_url_supports_targeted_micro_intervals():
    period = history.ArchivePeriod("monthly", "2026-09")
    assert history.archive_url("ARBUSDT", "5m", period).endswith(
        "/ARBUSDT/5m/ARBUSDT-5m-2026-09.zip"
    )
    assert history.archive_url("ARBUSDT", "15m", period).endswith(
        "/ARBUSDT/15m/ARBUSDT-15m-2026-09.zip"
    )
