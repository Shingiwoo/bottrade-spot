from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import subprocess
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_phase_b_40_cohort_freeze_v1.py"
SPEC = importlib.util.spec_from_file_location("phase_b_40", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def test_phase_b_audit_window_is_frozen_998_days():
    assert MOD.START.isoformat() == "2024-01-01"
    assert MOD.END.isoformat() == "2026-09-24"
    assert MOD.EXPECTED_DAYS == 998


def test_phase_a_membership_remains_exactly_frozen():
    assert list(MOD.PHASE_A) == [
        "BTCUSDT",
        "ETHUSDT",
        "SOLUSDT",
        "XRPUSDT",
        "BNBUSDT",
        "DOGEUSDT",
        "PEPEUSDT",
        "ADAUSDT",
        "TRXUSDT",
        "AVAXUSDT",
    ]


def test_asset_type_filter_is_deterministic():
    assert MOD.symbol_allowed("BTCUSDT") is True
    assert MOD.symbol_allowed("ETHUSDT") is True
    assert MOD.symbol_allowed("USDCUSDT") is False
    assert MOD.symbol_allowed("EURUSDT") is False
    assert MOD.symbol_allowed("BTCUPUSDT") is False
    assert MOD.symbol_allowed("ETHDOWNUSDT") is False


def test_timestamp_normalization_matches_binance_archive_boundary_units():
    assert MOD.normalize_epoch_ms(1704067200000) == 1704067200000
    assert MOD.normalize_epoch_ms(1735689600000000) == 1735689600000


def test_required_periods_cover_full_window_boundary():
    assert MOD.REQ_MONTHS[0] == "2024-01"
    assert MOD.REQ_MONTHS[-1] == "2026-08"
    assert len(MOD.REQ_MONTHS) == 32
    assert MOD.REQ_DAYS[0] == "2026-09-01"
    assert MOD.REQ_DAYS[-1] == "2026-09-24"
    assert len(MOD.REQ_DAYS) == 24


def test_digest_is_order_sensitive_and_reproducible():
    a = MOD.symbols_digest(["BTCUSDT", "ETHUSDT"])
    b = MOD.symbols_digest(["BTCUSDT", "ETHUSDT"])
    c = MOD.symbols_digest(["ETHUSDT", "BTCUSDT"])
    assert a == b
    assert a != c


def test_cached_parallel_stage_reuses_cached_result_without_worker_call():
    calls = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        cache = root / "cache"
        def worker(symbol):
            calls.append(symbol)
            return {"symbol": symbol, "value": 1}
        values, errors, guard, complete = MOD.cached_parallel_stage(
            ["AAAUSDT"],
            stage="sample",
            worker_fn=worker,
            cache_dir=cache,
            workers=1,
            chunk_size=1,
            guard_root=root,
            max_load1=999.0,
            min_available_memory_gib=0.0,
            min_free_gib=0.0,
        )
        assert complete is True
        assert errors == []
        assert values == [{"symbol": "AAAUSDT", "value": 1}]
        assert calls == ["AAAUSDT"]

        values2, errors2, guard2, complete2 = MOD.cached_parallel_stage(
            ["AAAUSDT"],
            stage="sample",
            worker_fn=worker,
            cache_dir=cache,
            workers=1,
            chunk_size=1,
            guard_root=root,
            max_load1=999.0,
            min_available_memory_gib=0.0,
            min_free_gib=0.0,
        )
        assert complete2 is True
        assert errors2 == []
        assert values2 == [{"symbol": "AAAUSDT", "value": 1}]
        assert calls == ["AAAUSDT"]


def test_cached_parallel_stage_stops_before_work_when_guard_fails():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        calls = []
        def worker(symbol):
            calls.append(symbol)
            return {"symbol": symbol}
        values, errors, guard, complete = MOD.cached_parallel_stage(
            ["AAAUSDT"],
            stage="sample",
            worker_fn=worker,
            cache_dir=root / "cache",
            workers=1,
            chunk_size=1,
            guard_root=root,
            max_load1=-1.0,
            min_available_memory_gib=0.0,
            min_free_gib=0.0,
        )
        assert complete is False
        assert "LOAD1_GUARD" in guard["reasons"]
        assert values == []
        assert errors == []
        assert calls == []


def test_cached_transient_error_is_retried_not_reused():
    import json
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        cache = root / "cache" / "sample"
        cache.mkdir(parents=True)
        (cache / "AAAUSDT.json").write_text(json.dumps({
            "ok": False,
            "error": {"symbol": "AAAUSDT", "error": "RuntimeError:HTTP_RETRY_EXHAUSTED:test"},
        }))
        calls = []
        def worker(symbol):
            calls.append(symbol)
            return {"symbol": symbol, "value": 7}
        values, errors, guard, complete = MOD.cached_parallel_stage(
            ["AAAUSDT"],
            stage="sample",
            worker_fn=worker,
            cache_dir=root / "cache",
            workers=1,
            chunk_size=1,
            guard_root=root,
            max_load1=999.0,
            min_available_memory_gib=0.0,
            min_free_gib=0.0,
        )
        assert complete is True
        assert calls == ["AAAUSDT"]
        assert values == [{"symbol": "AAAUSDT", "value": 7}]
        assert errors == []


def test_cached_404_is_structural_and_reused_without_worker_call():
    import json
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        cache = root / "cache" / "sample"
        cache.mkdir(parents=True)
        (cache / "LATEUSDT.json").write_text(json.dumps({
            "ok": False,
            "error": {"symbol": "LATEUSDT", "error": "HTTPError:HTTP Error 404: Not Found"},
        }))
        calls = []
        def worker(symbol):
            calls.append(symbol)
            return {"symbol": symbol}
        values, errors, guard, complete = MOD.cached_parallel_stage(
            ["LATEUSDT"],
            stage="sample",
            worker_fn=worker,
            cache_dir=root / "cache",
            workers=1,
            chunk_size=1,
            guard_root=root,
            max_load1=999.0,
            min_available_memory_gib=0.0,
            min_free_gib=0.0,
        )
        assert complete is True
        assert calls == []
        assert values == []
        assert len(errors) == 1
        assert errors[0]["structural_absence"] is True


def test_direct_entrypoint_help_imports_monthly_audit():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--help"],
        text=True,
        capture_output=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    assert "--audit-periods-per-cycle" in proc.stdout


def test_internal_run_lock_is_nonblocking_and_exclusive():
    with tempfile.TemporaryDirectory() as td:
        lock_path = Path(td) / "phaseb.lock"
        first = MOD.acquire_run_lock(lock_path)
        assert first is not None
        try:
            second = MOD.acquire_run_lock(lock_path)
            assert second is None
        finally:
            first.close()
        third = MOD.acquire_run_lock(lock_path)
        assert third is not None
        third.close()
