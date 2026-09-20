from datetime import UTC, datetime, timedelta

import pandas as pd

from screener_v33.spot_v4 import early_setup_profile_forward_v1 as e


def kline(open_at: datetime, minutes: int, o: float, h: float, l: float, c: float, qv: float = 1000.0):
    open_ms = int(open_at.timestamp() * 1000)
    close_ms = open_ms + minutes * 60_000 - 1
    return [
        open_ms,
        str(o),
        str(h),
        str(l),
        str(c),
        "100",
        close_ms,
        str(qv),
        10,
        "50",
        str(qv / 2),
        "0",
    ]


def test_plan_geometry_recomputes_target_from_candidate_entry():
    out = e._plan_geometry(
        entry_price=100.0,
        hl_price=98.0,
        break_close=100.5,
        hh_price=100.0,
    )
    assert out["valid"] is True
    assert out["structural_invalid"] == 97.902
    assert round(out["risk_pct"], 3) == 2.098
    assert out["tp1_distance_pct"] == 4.196
    assert out["tp1"] == 104.196
    assert out["research_risk_cap_pass"] is True


def test_frame_parser_excludes_not_yet_closed_bar_but_can_keep_open_bar_for_entry():
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    rows = [
        kline(start, 5, 100, 101, 99, 100.5),
        kline(start + timedelta(minutes=5), 5, 100.5, 102, 100, 101.5),
    ]
    cutoff = start + timedelta(minutes=7)
    closed = e._frame_from_klines(rows, cutoff, closed_only=True)
    available = e._frame_from_klines(rows, cutoff, closed_only=False)
    assert len(closed) == 1
    assert len(available) == 2
    assert float(available.iloc[-1]["open"]) == 100.5


def test_candidate_requires_5m_hh_hl_break_and_15m_hh_hl(monkeypatch):
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    f5 = pd.DataFrame(
        [
            {
                "open_time": pd.Timestamp(start + timedelta(minutes=5 * i)),
                "close_time": pd.Timestamp(start + timedelta(minutes=5 * (i + 1)) - timedelta(milliseconds=1)),
                "open": 100 + i * 0.1,
                "high": 101 + i * 0.1,
                "low": 99 + i * 0.1,
                "close": 100 + i * 0.1,
                "quote_volume": 1000,
                "volume": 100,
            }
            for i in range(12)
        ]
    )
    # Force the break on bar 8 and preserve a next-bar open.
    f5.loc[8, "close"] = 105.0
    f5.loc[9, "open"] = 105.1

    f15 = pd.DataFrame(
        [
            {
                "open_time": pd.Timestamp(start + timedelta(minutes=15 * i)),
                "close_time": pd.Timestamp(start + timedelta(minutes=15 * (i + 1)) - timedelta(milliseconds=1)),
                "open": 100,
                "high": 101,
                "low": 99,
                "close": 100,
                "quote_volume": 1000,
                "volume": 100,
            }
            for i in range(5)
        ]
    )

    five_chain = {
        "available": True,
        "points": [
            {"kind": "LOW", "label": "LL", "price": 95.0, "confirmed_at": (start + timedelta(minutes=10)).isoformat()},
            {"kind": "HIGH", "label": "LH", "price": 102.0, "confirmed_at": (start + timedelta(minutes=15)).isoformat()},
            {"kind": "HIGH", "label": "HH", "price": 104.0, "confirmed_at": (start + timedelta(minutes=25)).isoformat()},
            {"kind": "LOW", "label": "HL", "price": 99.0, "confirmed_at": (start + timedelta(minutes=30)).isoformat()},
        ],
    }
    fifteen_chain = {
        "available": True,
        "points": [
            {"kind": "HIGH", "label": "HH", "price": 103.0, "confirmed_at": (start + timedelta(minutes=15)).isoformat()},
            {"kind": "LOW", "label": "HL", "price": 98.0, "confirmed_at": (start + timedelta(minutes=30)).isoformat()},
        ],
    }
    calls = iter([five_chain, fifteen_chain])
    monkeypatch.setattr(e.smc, "alternating_swing_chain", lambda *a, **k: next(calls))

    out = e._candidate_geometry(
        closed_5m=f5,
        all_5m=f5,
        closed_15m=f15,
        first_detected_at=start + timedelta(minutes=5),
        observed_at=start + timedelta(minutes=55),
    )
    assert out["status"] == "CANDIDATE"
    assert out["high"]["label"] == "HH"
    assert out["low"]["label"] == "HL"
    assert out["entry_price"] == 105.1
    assert out["entry_at"] > out["break_at"]


def test_candidate_waits_when_15m_is_not_supportive(monkeypatch):
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    f5 = pd.DataFrame(
        [
            {
                "open_time": pd.Timestamp(start + timedelta(minutes=5 * i)),
                "close_time": pd.Timestamp(start + timedelta(minutes=5 * (i + 1)) - timedelta(milliseconds=1)),
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 105.0 if i >= 7 else 100.0,
            }
            for i in range(10)
        ]
    )
    f15 = pd.DataFrame(
        [
            {
                "open_time": pd.Timestamp(start + timedelta(minutes=15 * i)),
                "close_time": pd.Timestamp(start + timedelta(minutes=15 * (i + 1)) - timedelta(milliseconds=1)),
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 100.0,
            }
            for i in range(4)
        ]
    )
    five_chain = {
        "available": True,
        "points": [
            {"kind": "HIGH", "label": "LH", "price": 102.0, "confirmed_at": (start + timedelta(minutes=10)).isoformat()},
            {"kind": "LOW", "label": "LL", "price": 96.0, "confirmed_at": (start + timedelta(minutes=15)).isoformat()},
            {"kind": "HIGH", "label": "HH", "price": 104.0, "confirmed_at": (start + timedelta(minutes=20)).isoformat()},
            {"kind": "LOW", "label": "HL", "price": 99.0, "confirmed_at": (start + timedelta(minutes=25)).isoformat()},
        ],
    }
    weak_15 = {
        "available": True,
        "points": [
            {"kind": "HIGH", "label": "LH", "price": 103.0},
            {"kind": "LOW", "label": "HL", "price": 98.0},
        ],
    }
    calls = iter([five_chain, weak_15])
    monkeypatch.setattr(e.smc, "alternating_swing_chain", lambda *a, **k: next(calls))
    out = e._candidate_geometry(
        closed_5m=f5,
        all_5m=f5,
        closed_15m=f15,
        first_detected_at=start,
        observed_at=start + timedelta(minutes=50),
    )
    assert out["status"] == "WAIT"
    assert out["reason"] == "NO_CAUSAL_HH_HL_BREAK_CANDIDATE"


def test_frozen_snapshot_is_outcome_free_and_has_no_authority(monkeypatch):
    start = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)
    rows5 = [
        kline(start + timedelta(minutes=5 * i), 5, 100 + i * 0.05, 101 + i * 0.05, 99 + i * 0.05, 100 + i * 0.05)
        for i in range(60)
    ]
    rows15 = [
        kline(start + timedelta(minutes=15 * i), 15, 100 + i * 0.1, 101 + i * 0.1, 99 + i * 0.1, 100 + i * 0.1)
        for i in range(24)
    ]
    btc5 = [
        kline(start + timedelta(minutes=5 * i), 5, 80000 + i, 80010 + i, 79990 + i, 80000 + i)
        for i in range(60)
    ]
    break_at = start + timedelta(minutes=200) - timedelta(milliseconds=1)
    entry_at = start + timedelta(minutes=200)
    monkeypatch.setattr(
        e,
        "_candidate_geometry",
        lambda **kwargs: {
            "status": "CANDIDATE",
            "high": {"kind": "HIGH", "label": "HH", "price": 108.0, "confirmed_at": (start + timedelta(minutes=150)).isoformat()},
            "low": {"kind": "LOW", "label": "HL", "price": 104.0, "confirmed_at": (start + timedelta(minutes=175)).isoformat()},
            "break_at": break_at,
            "break_close": 108.5,
            "entry_at": entry_at,
            "entry_price": 108.6,
            "zigzag_5m": {"policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1"},
            "zigzag_15m_at_break": {"policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1"},
        },
    )
    monkeypatch.setattr(
        e,
        "_strategy_projection",
        lambda facts: {
            "matched_cells": ["FAST_BREAKOUT", "MEDIUM_MOMENTUM"],
            "matched_lanes": ["FAST", "MEDIUM"],
            "matched_strategy_families": ["BREAKOUT", "MOMENTUM"],
            "selection_uses_outcome": False,
            "authority": "RESEARCH_HYPOTHESIS_ONLY",
        },
    )
    monkeypatch.setattr(
        e.elliott,
        "classify_frame",
        lambda frame: {
            "model": e.elliott.MODEL,
            "stage": "EW_W3_CANDIDATE",
            "structure_profile": "BULLISH_FLIP_HH_HL",
            "reason": "TEST",
        },
    )
    monkeypatch.setattr(
        e,
        "_snr_snapshot",
        lambda **kwargs: {
            "policy": "MERGED_POINT_IN_TIME_ZONE_ENGINE",
            "nearest_support": {"base_price": 104.0},
            "support_maturity_gate_pass": True,
            "nearest_resistance": None,
            "inside_active_resistance": False,
            "nearest_resistance_room_pct": None,
            "room_gate_pass": True,
        },
    )

    out = e.build_candidate_snapshot_from_klines(
        symbol="TESTUSDT",
        episode_id="EPI-1",
        first_detected_at=start + timedelta(minutes=5),
        first_detected_price=101.0,
        observed_at=start + timedelta(minutes=250),
        coin_5m_rows=rows5,
        coin_15m_rows=rows15,
        btc_5m_rows=btc5,
    )
    assert out["status"] == "CANDIDATE_FROZEN"
    assert out["authority"] == "RESEARCH_ONLY"
    assert out["ready_mutation"] is False
    assert out["strategy_mutation"] is False
    assert out["profile_authority_mutation"] is False
    assert out["telegram_mutation"] is False
    assert out["selection_uses_outcome"] is False
    assert out["outcome_fields_frozen"] is False
    assert "outcome" not in out
    assert out["research_plan"]["tp1_distance_pct"] >= 4.0
    assert out["early_profile_axis"]["stage"] == "EW_W3_CANDIDATE"


def test_forward_observer_bootstrap_does_not_backfill(tmp_path):
    root = tmp_path / "runtime"
    (root / "research").mkdir(parents=True)
    result = e.observe_from_tracker(
        runtime_root=root,
        now=datetime(2026, 9, 20, 1, 0, tzinfo=UTC),
    )
    assert result["status"] == "ACTIVATED_NO_BACKFILL"
    assert result["historical_backfill"] is False
    assert result["registration_count"] == 0
    assert result["ready_mutation"] is False
