from __future__ import annotations

from datetime import UTC, datetime
import csv
import gzip

from spot_v4_web.cr_data_freshness_v1 import project_quality

NOW = datetime(2026, 10, 21, 7, 10, tzinfo=UTC)


def _make_d1(root, symbol, dates):
    file = root / symbol / f"{symbol}-1d-2026-10.csv.gz"
    file.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(file, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["close_time_ms", "close"])
        writer.writeheader()
        for day in dates:
            target = datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=UTC)
            writer.writerow({
                "close_time_ms": int((target.timestamp() + 86400) * 1000 - 1),
                "close": 100,
            })


def test_stale_d1_and_memory_fail_closed(tmp_path):
    for symbol in ("BTCUSDT", "ETHUSDT"):
        _make_d1(tmp_path, symbol, ["2026-10-05"])
    result = project_quality({
        "source": {"memory_snapshot_at": "2026-10-05T23:59:59.999Z"},
    }, root=tmp_path, now=NOW)
    assert result["daily_status"] == "STALE"
    assert result["daily"]["BTCUSDT"]["last_closed_day"] == "2026-10-05"
    assert result["daily"]["BTCUSDT"]["gap_days"] == 15
    assert result["memory"]["status"] == "STALE"
    assert result["sector_breadth_7d"] == "NOT_READY_SOURCE_STALE"
    assert result["warning"] is True
    assert result["score_recalculated"] is False
    assert result["decision_authority"] == "NONE"


def test_fresh_benchmark_does_not_prove_universe_breadth(tmp_path):
    for symbol in ("BTCUSDT", "ETHUSDT"):
        _make_d1(tmp_path, symbol, ["2026-10-19", "2026-10-20"])
    result = project_quality({
        "source": {"memory_snapshot_at": "2026-10-20T21:00:00Z"},
    }, root=tmp_path, now=NOW)
    assert result["daily_status"] == "CURRENT_BENCHMARKS_ONLY"
    assert result["sector_breadth_7d"] == "UNVERIFIED_UNIVERSE_COVERAGE"
    assert result["warning"] is False


def test_missing_invalid_and_future_memory_do_not_invent_bars(tmp_path):
    _make_d1(tmp_path, "BTCUSDT", ["2026-10-20"])
    d = project_quality({"source": {"memory_snapshot_at": "2026-10-22T00:00:00Z"}}, root=tmp_path, now=NOW)
    assert d["daily_status"] == "UNAVAILABLE"
    assert d["daily"]["ETHUSDT"]["status"] == "MISSING"
    assert d["memory"]["status"] == "FUTURE_REJECTED"
    assert d["warning"]


def test_current_day_not_counted_as_closed(tmp_path):
    for symbol in ("BTCUSDT", "ETHUSDT"):
        _make_d1(tmp_path, symbol, ["2026-10-20", "2026-10-21"])
    d = project_quality({"source": {}}, root=tmp_path, now=NOW)
    assert d["daily"]["BTCUSDT"]["last_closed_day"] == "2026-10-20"


def test_noncanonical_bad_gzip_fails_closed(tmp_path):
    p = tmp_path / "BTCUSDT/BTCUSDT-1d-2026-10.csv.gz"
    p.parent.mkdir(parents=True)
    with gzip.open(p, "wt") as f:
        f.write("close_time_ms,close\n1791158400000,100\n")
    d = project_quality({"source": {}}, root=tmp_path, now=NOW)
    assert d["daily"]["BTCUSDT"]["status"] == "NONCANONICAL_BAR"
    p.write_bytes(b"corrupt")
    d = project_quality({"source": {}}, root=tmp_path, now=NOW)
    assert d["daily"]["BTCUSDT"]["status"] == "SOURCE_INVALID"
