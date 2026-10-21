"""Fixed-time read-only tests for the existing owner recovery planning gate."""
from datetime import UTC, date, datetime, timedelta
import csv
import gzip
from pathlib import Path

import pytest

from scripts.ops.spot_v4_cr_p0_d1_tranche_plan_v1 import plan_tranches

NOW = datetime(2026, 10, 21, 9, 0, tzinfo=UTC)
MEM_BASE = Path("market/binance/spot/capital_rotation_v1/normalized/1d")


def _fixture(root, symbol="BTCUSDT", *, last=date(2026, 10, 5), days=9):
    p = root / MEM_BASE / symbol / f"{symbol}-1d-2026-10.csv.gz"
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wt", encoding="utf-8", newline="") as stream:
        out = csv.DictWriter(stream, fieldnames=["close_time_ms", "close"])
        out.writeheader()
        for n in range(days):
            d = last - timedelta(days=days - n - 1)
            # close at the end of UTC day, not midnight/open time.
            cutoff = int((datetime(d.year, d.month, d.day, tzinfo=UTC).timestamp() + 86400)*1000)-1
            out.writerow({"close_time_ms": cutoff, "close": 123.45})
    return p


def _plan(tmp_path, symbols=None, expected=date(2026, 10, 5), resource=None, now=NOW):
    return plan_tranches(
        data_root=tmp_path,
        symbols=symbols or ["BTCUSDT"],
        observed_at=now,
        expected_last_date=expected,
        resources=resource or {"passed": False, "reasons": ["DISK_FREE_BELOW_120_GIB", "LOAD1_ABOVE_1_5"],
                               "load1": 1.9, "max_load1": 1.5,
                               "min_data_free_gib": 120.0},
    )


def test_fifteen_day_backlog_splits_four_strict_consecutive_windows(tmp_path):
    p=_fixture(tmp_path)
    prior=p.read_bytes()
    r=_plan(tmp_path)
    assert r["source_preflight_pass"] is True
    assert r["total_missing_days"] == 15
    assert [(x["start_day_utc"], x["end_day_utc"], x["closed_days"]) for x in r["tranches"]] == [
        ("2026-10-06", "2026-10-09", 4),
        ("2026-10-10", "2026-10-13", 4),
        ("2026-10-14", "2026-10-17", 4),
        ("2026-10-18", "2026-10-20", 3),
    ]
    assert all(x["checkpoint_required"] and x["next_tranche_requires_previous_verified"] for x in r["tranches"])
    assert r["execution_allowed"] is False and r["market_requests"]==r["storage_writes"]==0
    assert "EXISTING_DQ1B_TOTAL_GAP_LIMIT_BLOCKS_EXECUTION" in r["blocked_reasons"]
    assert "RESOURCE_DISK_FREE_BELOW_120_GIB" in r["blocked_reasons"]
    assert p.read_bytes()==prior


def test_no_automatic_execution_even_when_healthy(tmp_path):
    _fixture(tmp_path)
    r=_plan(tmp_path,resource={"passed":True,"reasons":[]})
    assert r["resource_guard"]["passed"] is True
    assert r["execution_allowed"] is False
    assert "PREVIEW_ONLY_SEPARATE_EXECUTION_GATE_REQUIRED" in r["blocked_reasons"]


def test_two_symbols_with_second_missing_fails_closed(tmp_path):
    _fixture(tmp_path)
    r=_plan(tmp_path,symbols=["BTCUSDT","ETHUSDT"])
    assert r["preflight"][1]["status"] == "MISSING_ARCHIVE"
    assert r["source_preflight_pass"] is False and r["execution_allowed"] is False


def test_eight_bar_contiguity_needed_even_if_latest_cutoff_matches(tmp_path):
    _fixture(tmp_path,days=7)
    r=_plan(tmp_path)
    assert r["preflight"][0]["status"] == "INSUFFICIENT_CONTIGUOUS_HISTORY"
    assert r["execution_allowed"] is False


def test_cutoff_mismatch_or_future_rejected(tmp_path):
    _fixture(tmp_path,last=date(2026,10,4))
    r=_plan(tmp_path)
    assert r["preflight"][0]["status"] == "CUTOFF_MISMATCH"
    with pytest.raises(ValueError, match="LAST_DATE_AFTER"):
        _plan(tmp_path,expected=date(2026,10,22))


def test_valid_four_day_gap_not_downgraded_into_execution_permission(tmp_path):
    _fixture(tmp_path,last=date(2026,10,16))
    r=_plan(tmp_path,expected=date(2026,10,16),resource={"passed":True,"reasons":[]})
    assert [x["closed_days"] for x in r["tranches"]] == [4]
    assert r["execution_allowed"] is False


def test_invalid_symbols_count_and_timezone_rejected(tmp_path):
    _fixture(tmp_path)
    with pytest.raises(ValueError,match="DUPLICATE_OR_INVALID_SYMBOL"):
        _plan(tmp_path,symbols=["BTCUSDT","BTCUSDT"])
    with pytest.raises(ValueError,match="SYMBOL_COUNT"):
        _plan(tmp_path,symbols=["BTCUSDT"]*11)
    with pytest.raises(ValueError,match="TIMEZONE_AWARE"):
        _plan(tmp_path,now=datetime(2026,10,21,9,0))


def test_over_90_day_backlog_rejected_not_unbounded(tmp_path):
    _fixture(tmp_path)
    with pytest.raises(ValueError,match="BACKLOG_OVER_90_DAYS"):
        _plan(tmp_path,expected=date(2026,7,1))


def _cross_month_archive(root, symbol, days):
    from collections import defaultdict
    grouped = defaultdict(list)
    for day in days:
        grouped[day.strftime("%Y-%m")].append(day)
    for month, values in grouped.items():
        p = root / MEM_BASE / symbol / f"{symbol}-1d-{month}.csv.gz"
        p.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(p, "wt", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=["close_time_ms", "close"])
            writer.writeheader()
            for day in values:
                stamp = datetime(day.year, day.month, day.day, tzinfo=UTC)
                writer.writerow({"close_time_ms": int((stamp.timestamp() + 86400)*1000) - 1,
                                 "close": "1.0"})


def test_existing_bounded_dq1b_reads_eight_bars_crossing_september_october(tmp_path):
    from scripts.spot_v4_capital_rotation_dq1b_bounded_resume_v1 import build_plan
    days = [date(2026, 9, 27) + timedelta(days=i) for i in range(9)]
    _cross_month_archive(tmp_path, "BTCUSDT", days)
    result = build_plan(tmp_path, ["BTCUSDT"], NOW, expected_last_date=date(2026,10,5))
    row = result["symbols"][0]
    assert row["last_cutoff_date"] == "2026-10-05"
    assert row["has_8_closed_d1"] is True
    # Still correctly refuses the legacy 15-day TOTAL gap. No bypass.
    assert row["status"] == "BLOCKED_OVER_BATCH_DAY_LIMIT"
    assert result["eligible_to_execute"] is False
    planned = _plan(tmp_path)
    assert planned["source_preflight_pass"] is True
    assert planned["execution_allowed"] is False


def test_missing_prior_month_blocks_contiguous_history(tmp_path):
    _fixture(tmp_path, days=5)
    result = _plan(tmp_path)
    assert result["preflight"][0]["status"] == "INSUFFICIENT_CONTIGUOUS_HISTORY"
    assert result["execution_allowed"] is False


def test_dq1b_month_reader_crosses_year_boundary(tmp_path):
    from scripts.spot_v4_capital_rotation_dq1b_bounded_resume_v1 import _read_current_daily_cutoffs
    last = date(2027,1,4)
    days = [last - timedelta(days=i) for i in reversed(range(8))]
    _cross_month_archive(tmp_path, "BTCUSDT", days)
    observed = datetime(2027,1,20,12,tzinfo=UTC)
    stamps = _read_current_daily_cutoffs(tmp_path,"BTCUSDT",observed)
    assert len(stamps) == 8
