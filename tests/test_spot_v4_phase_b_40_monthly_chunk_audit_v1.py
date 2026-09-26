from __future__ import annotations

import importlib.util
from datetime import date, timedelta
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_phase_b_40_monthly_chunk_audit_v1.py"
spec = importlib.util.spec_from_file_location("monthly_audit_tested", P)
assert spec and spec.loader
MOD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MOD)


def open_guard():
    return {"reasons": [], "load1": 0.1}


def test_phase_b_window_is_33_atomic_periods():
    periods = MOD.month_periods(date(2024, 1, 1), date(2026, 9, 24))
    assert len(periods) == 33
    assert periods[0] == "2024-01"
    assert periods[-2] == "2026-08"
    assert periods[-1] == "2026-09-partial"


def test_phase_b_atomic_periods_sum_to_998_days():
    start = date(2024, 1, 1)
    end = date(2026, 9, 24)
    periods = MOD.month_periods(start, end)
    assert sum(len(MOD.expected_dates(p, start, end)) for p in periods) == 998


def test_bounded_run_processes_only_three_period_tasks_then_resumes():
    calls = []

    def loader(symbol, periods):
        calls.append((symbol, tuple(periods)))
        out = {}
        for period in periods:
            if len(period) == 7:
                year, month = [int(x) for x in period.split("-")]
                dates = MOD.expected_dates(period, date(2024, 1, 1), date(2024, 4, 30))
            else:
                dates = tuple(date.fromisoformat(x) for x in periods)
            for i, d in enumerate(dates):
                out[d] = float(i + 1)
        return out

    with tempfile.TemporaryDirectory() as td:
        cache = Path(td)
        first = MOD.run_bounded_audit(
            ["AAAUSDT"],
            cache_root=cache,
            start=date(2024, 1, 1),
            end=date(2024, 4, 30),
            max_period_tasks=3,
            loader=loader,
            guard=open_guard,
        )
        assert first["status"] == "IN_PROGRESS_BOUNDED"
        assert first["processed_period_tasks_this_run"] == 3
        assert first["cached_period_tasks"] == 3
        assert len(calls) == 3

        second = MOD.run_bounded_audit(
            ["AAAUSDT"],
            cache_root=cache,
            start=date(2024, 1, 1),
            end=date(2024, 4, 30),
            max_period_tasks=3,
            loader=loader,
            guard=open_guard,
        )
        assert second["status"] == "COMPLETE"
        assert second["processed_period_tasks_this_run"] == 1
        assert second["completed_symbol_count"] == 1
        assert len(calls) == 4


def test_global_median_uses_all_daily_values_not_month_medians():
    start = date(2024, 1, 1)
    end = date(2024, 2, 29)
    periods = MOD.month_periods(start, end)
    with tempfile.TemporaryDirectory() as td:
        cache = Path(td)
        jan_dates = MOD.expected_dates("2024-01", start, end)
        feb_dates = MOD.expected_dates("2024-02", start, end)
        jan = {
            "model": MOD.MODEL,
            "schema_version": MOD.SCHEMA_VERSION,
            "symbol": "AAAUSDT",
            "period": "2024-01",
            "status": "PASS",
            "expected_days": len(jan_dates),
            "observed_days": len(jan_dates),
            "missing_days": [],
            "extra_days": [],
            "daily": [{"date": d.isoformat(), "quote_volume_usdt": 1.0} for d in jan_dates],
        }
        feb_values = [1000.0] * len(feb_dates)
        feb = {
            "model": MOD.MODEL,
            "schema_version": MOD.SCHEMA_VERSION,
            "symbol": "AAAUSDT",
            "period": "2024-02",
            "status": "PASS",
            "expected_days": len(feb_dates),
            "observed_days": len(feb_dates),
            "missing_days": [],
            "extra_days": [],
            "daily": [{"date": d.isoformat(), "quote_volume_usdt": v} for d, v in zip(feb_dates, feb_values)],
        }
        MOD.write_period_cache(cache, "AAAUSDT", "2024-01", jan)
        MOD.write_period_cache(cache, "AAAUSDT", "2024-02", feb)
        result = MOD.summarize_symbol(cache, "AAAUSDT", periods, start=start, end=end)
        assert result is not None
        assert result["status"] == "PASS"
        assert result["observed_days"] == 60
        assert result["median_daily_quote_volume_usdt"] == 1.0


def test_resource_guard_stops_before_period_work():
    calls = []

    def loader(symbol, periods):
        calls.append((symbol, periods))
        return {}

    def blocked_guard():
        return {"reasons": ["LOAD1_GUARD"], "load1": 2.0}

    with tempfile.TemporaryDirectory() as td:
        result = MOD.run_bounded_audit(
            ["AAAUSDT"],
            cache_root=Path(td),
            start=date(2024, 1, 1),
            end=date(2024, 1, 31),
            max_period_tasks=3,
            loader=loader,
            guard=blocked_guard,
        )
        assert result["status"] == "SKIP_RESOURCE_GUARD"
        assert calls == []
