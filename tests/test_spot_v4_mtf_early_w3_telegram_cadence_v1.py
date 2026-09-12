from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_mtf_early_w3_telegram_cadence_v1.py"
spec = importlib.util.spec_from_file_location("spot_v4_mtf_early_w3_telegram_cadence_v1_tested", SCRIPT)
assert spec is not None and spec.loader is not None
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def test_fast_cycle_prefetches_once_and_v1_uses_cache(monkeypatch, tmp_path):
    now = datetime(2026, 9, 12, 4, 0, tzinfo=UTC)
    calls: list[str] = []

    monkeypatch.setattr(mod, "_selection", lambda runtime_root, batch: ["AAAUSDT", "BBBUSDT"])

    def fake_fetch(symbol, clock, *, timeout=5.0):
        calls.append(symbol)
        return f"FRAME:{symbol}"

    monkeypatch.setattr(mod.V1, "_fetch_frame", fake_fetch)

    def fake_run_cycle(runtime_root, clock):
        assert mod.V1._fetch_frame("AAAUSDT", clock) == "FRAME:AAAUSDT"
        assert mod.V1._fetch_frame("BBBUSDT", clock) == "FRAME:BBBUSDT"
        return {"scanned": 2, "sent": 0}

    monkeypatch.setattr(mod.V1, "run_cycle", fake_run_cycle)
    out = mod.run_fast_cycle(tmp_path, now=now, workers=2, batch=2)
    assert sorted(calls) == ["AAAUSDT", "BBBUSDT"]
    assert out["prefetched_symbols"] == 2
    assert out["max_workers"] == 2
    assert out["scan_batch"] == 2
    assert out["canonical_detection_delay_dependency"] == "NO"
    assert out["ready_delay_dependency"] == "NO"


def test_bounds_keep_shared_binance_load_bounded(monkeypatch):
    monkeypatch.setenv("SPOT_V4_MTF_EARLY_W3_MAX_WORKERS", "99")
    monkeypatch.setenv("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH", "999")
    assert mod._bounded_int("SPOT_V4_MTF_EARLY_W3_MAX_WORKERS", 6, 1, mod.MAX_WORKERS) == 8
    assert mod._bounded_int("SPOT_V4_MTF_EARLY_W3_SCAN_BATCH", 100, 1, mod.MAX_BATCH) == 100


def test_default_cadence_covers_five_one_minute_cycles():
    assert mod.DEFAULT_LOOPS == 5
    assert mod.DEFAULT_INTERVAL_SECONDS == 60.0
    assert mod.DEFAULT_WORKERS == 6
    assert mod.DEFAULT_BATCH == 100
