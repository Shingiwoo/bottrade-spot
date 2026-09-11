from datetime import UTC, datetime

from screener_v33.spot_v4 import initial_detection_elliott_wave_profile_v1 as ew
from screener_v33.spot_v4 import initial_detection_structure_snapshot_v1 as snap


def test_pre_reclaim_when_lh_not_hit():
    out = ew.classify_geometry(
        origin_low=100.0,
        target_lh=110.0,
        wave1_high=109.9,
        pullback_low=None,
    )
    assert out["stage"] == ew.EW_PRE_RECLAIM


def test_wave1_reclaim_and_fib_levels():
    out = ew.classify_geometry(
        origin_low=100.0,
        target_lh=110.0,
        wave1_high=120.0,
        pullback_low=None,
    )
    assert out["stage"] == ew.EW_W1_RECLAIM
    assert out["fib_0383"] == 112.34
    assert out["fib_0500"] == 110.0


def test_wave2_0383_and_0500_are_distinct():
    w2_383 = ew.classify_geometry(
        origin_low=100.0,
        target_lh=110.0,
        wave1_high=120.0,
        pullback_low=112.0,
    )
    w2_500 = ew.classify_geometry(
        origin_low=100.0,
        target_lh=110.0,
        wave1_high=120.0,
        pullback_low=109.0,
    )
    assert w2_383["stage"] == ew.EW_W2_FIB_0383
    assert w2_500["stage"] == ew.EW_W2_FIB_0500


def test_deep_wave2_and_origin_invalidation_are_separate():
    deep = ew.classify_geometry(
        origin_low=100.0,
        target_lh=110.0,
        wave1_high=120.0,
        pullback_low=105.0,
    )
    invalid = ew.classify_geometry(
        origin_low=100.0,
        target_lh=110.0,
        wave1_high=120.0,
        pullback_low=99.0,
    )
    assert deep["stage"] == ew.EW_W2_DEEP
    assert invalid["stage"] == ew.EW_INVALID


def test_wave3_candidate_requires_post_wave2_rebound():
    out = ew.classify_geometry(
        origin_low=100.0,
        target_lh=110.0,
        wave1_high=120.0,
        pullback_low=110.0,
        rebound_high_close=116.0,
    )
    assert out["stage"] == ew.EW_W3_CANDIDATE
    assert out["rebound_ratio"] >= 0.5


def test_snapshot_embeds_research_only_elliott_profile(monkeypatch):
    rows = []
    start = 1_789_160_000_000
    for i in range(40):
        open_ms = start + i * 900_000
        close_ms = open_ms + 899_999
        price = 1.0 + i * 0.001
        rows.append([
            open_ms,
            str(price),
            str(price + 0.01),
            str(price - 0.01),
            str(price + 0.002),
            "1000",
            close_ms,
            "1000",
            1,
            "500",
            "500",
            "0",
        ])
    monkeypatch.setattr(
        snap.elliott,
        "classify_frame",
        lambda frame: {
            "model": ew.MODEL,
            "stage": ew.EW_W2_FIB_0500,
            "authority": "RESEARCH_SHADOW_ONLY",
            "ready_mutation": False,
            "live_order_change": False,
        },
    )
    detected = datetime.fromtimestamp((start + 41 * 900_000) / 1000, tz=UTC)
    out = snap.build_snapshot_from_klines(symbol="TESTUSDT", detected_at=detected, rows=rows)
    assert out["capture_status"] == "OK"
    assert out["elliott_wave"]["stage"] == ew.EW_W2_FIB_0500
    assert out["elliott_wave"]["authority"] == "RESEARCH_SHADOW_ONLY"
    assert out["ready_mutation"] is False
    assert out["live_order_change"] is False
