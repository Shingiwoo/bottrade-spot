from __future__ import annotations

"""Deterministic validation for MTF Early-W3 research profile.

Run with:
    PYTHONPATH=. python research/mtf_early_w3_profile_v1_validation.py
"""

import importlib.util
from pathlib import Path

import pandas as pd

MODULE_PATH = Path(__file__).with_name("mtf_early_w3_profile_v1.py")
_spec = importlib.util.spec_from_file_location("mtf_early_w3_profile_v1", MODULE_PATH)
assert _spec and _spec.loader
mtf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mtf)


def _frame(count: int = 12) -> pd.DataFrame:
    start = pd.Timestamp("2026-09-12T00:00:00Z")
    rows = []
    for i in range(count):
        open_time = start + pd.Timedelta(minutes=15 * i)
        price = 100.0 + i
        rows.append({
            "open_time": open_time,
            "open": price,
            "high": price + 1.0,
            "low": price - 1.0,
            "close": price + 0.5,
            "volume": 1000.0 + i * 10,
            "close_time": open_time + pd.Timedelta(minutes=15) - pd.Timedelta(milliseconds=1),
        })
    return pd.DataFrame(rows)


def main() -> int:
    closed30, provisional = mtf._resample_30m(_frame(9))
    assert len(closed30) == 4
    assert provisional is not None
    assert provisional["constituent_15m_count"] == 1

    frame = _frame(12)
    original = mtf.elliott.classify_frame
    calls: list[int] = []

    def fake_ew(current: pd.DataFrame):
        calls.append(len(current))
        return {
            "model": "EW",
            "stage": "EW_W1_RECLAIM",
            "origin_ll": 99.0,
            "fib_0383": 104.0,
            "fib_0500": 103.0,
        }

    mtf.elliott.classify_frame = fake_ew
    try:
        out = mtf.classify_mtf(frame)
    finally:
        mtf.elliott.classify_frame = original

    assert out["authority"] == "RESEARCH_SHADOW_ONLY"
    assert out["entry_authority"] == "NO"
    assert out["latency_guard"] == "OUTSIDE_DETECTION_CRITICAL_PATH_RESAMPLE_15M_ONLY"
    assert out["primary_timeframe"] == "15m"
    assert out["secondary_timeframe"] == "30m"
    assert out["ready_mutation"] is False
    assert out["strategy_mutation"] is False
    assert out["live_order_change"] is False
    assert calls

    print("MTF_EARLY_W3_VALIDATION=PASS")
    print("CLOSED_30M_BARS=4")
    print("PROVISIONAL_30M=YES")
    print("DETEKSI_AWAL_CRITICAL_PATH_CHANGE=NO")
    print("ENTRY_AUTHORITY=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
