from datetime import UTC, datetime

import pandas as pd

from screener_v33.spot_v4 import initial_detection_mtf_early_w3_profile_v1 as mtf
from screener_v33.spot_v4 import initial_detection_structure_snapshot_v1 as snap


def _frame(count=12):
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


def test_30m_context_is_derived_locally_from_15m_bars():
    closed30, provisional = mtf._resample_30m(_frame(9))
    assert len(closed30) == 4
    assert provisional is not None
    assert provisional["constituent_15m_count"] == 1


def test_mtf_profile_declares_no_additional_network_dependency(monkeypatch):
    frame = _frame(12)
    calls = []

    def fake_ew(current):
        calls.append(len(current))
        return {
            "model": "EW",
            "stage": "EW_W1_RECLAIM",
            "origin_ll": 99.0,
            "fib_0383": 104.0,
            "fib_0500": 103.0,
        }

    monkeypatch.setattr(mtf.elliott, "classify_frame", fake_ew)
    out = mtf.classify_mtf(frame)
    assert out["authority"] == "RESEARCH_SHADOW_ONLY"
    assert out["entry_authority"] == "NO"
    assert out["latency_guard"] == "NO_ADDITIONAL_NETWORK_CALLS_RESAMPLE_15M_ONLY"
    assert out["primary_timeframe"] == "15m"
    assert out["secondary_timeframe"] == "30m"
    assert calls


def test_snapshot_embeds_mtf_profile_without_second_http_call(monkeypatch):
    rows = []
    start = 1_789_160_000_000
    for i in range(40):
        open_ms = start + i * 900_000
        close_ms = open_ms + 899_999
        price = 1.0 + i * 0.001
        rows.append([
            open_ms, str(price), str(price + 0.01), str(price - 0.01),
            str(price + 0.002), "1000", close_ms, "1000", 1, "500", "500", "0",
        ])
    monkeypatch.setattr(snap.mtf_w3, "classify_mtf", lambda frame: {
        "model": mtf.MODEL,
        "stage": mtf.W2_30M_FIB_ZONE_PROVISIONAL,
        "authority": "RESEARCH_SHADOW_ONLY",
        "latency_guard": "NO_ADDITIONAL_NETWORK_CALLS_RESAMPLE_15M_ONLY",
        "entry_authority": "NO",
    })
    detected = datetime.fromtimestamp((start + 41 * 900_000) / 1000, tz=UTC)
    out = snap.build_snapshot_from_klines(symbol="TESTUSDT", detected_at=detected, rows=rows)
    assert out["schema_version"] == "1.2.0"
    assert out["mtf_early_w3"]["stage"] == mtf.W2_30M_FIB_ZONE_PROVISIONAL
    assert out["mtf_early_w3"]["entry_authority"] == "NO"
    assert out["ready_mutation"] is False
    assert out["live_order_change"] is False
