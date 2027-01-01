"""Tests for the MTF_3DRIVE_V3 spot plugin and its Tradoor drives port.

Runs offline: synthetic 4h bars, no network, no paper state.
"""
from __future__ import annotations

from pathlib import Path
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1] / "research" / "multi_strategy_paper"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from plugins import PLUGINS  # noqa: E402
from plugins import tradoor_drives as td  # noqa: E402

H4 = 4 * 3_600_000


def legs(corners):
    closes = []
    for (i0, p0), (i1, p1) in zip(corners, corners[1:]):
        for i in range(i0, i1):
            closes.append(p0 + (p1 - p0) * (i - i0) / (i1 - i0))
    closes.append(corners[-1][1])
    peaks = [i for i, _ in corners]
    rows = []
    for i, p in enumerate(closes):
        close = p if any(abs(i - q) <= 2 for q in peaks) else p + (0.9 if i % 2 == 0 else -0.9)
        rows.append(
            {
                "open_time": i * H4,
                "open": close,
                "high": close + 0.5,
                "low": close - 0.5,
                "close": close,
                "volume": 100.0,
                "quote_volume": 100.0 * close,
                "taker_buy": 50.0,
            }
        )
    return rows


def three_up(after):
    corners = [(0, 95.0), (60, 110.0), (75, 100.0), (90, 115.0), (105, 105.0), (120, 120.0)]
    corners.extend(after)
    return legs(corners)


def mirror(rows):
    return [
        {
            "open_time": r["open_time"],
            "open": 300.0 - r["open"],
            "high": 300.0 - r["low"],
            "low": 300.0 - r["high"],
            "close": 300.0 - r["close"],
            "volume": r["volume"],
            "quote_volume": r["quote_volume"],
            "taker_buy": r["volume"] - r["taker_buy"],
        }
        for r in rows
    ]


def bull_bars():
    """Mirrored three-push pattern: three lower lows, turn at bar 122."""
    return mirror(three_up([(126, 114.0)]))


# ----------------------------------------------------------------- port
def test_drives_port_finds_bear_and_bull_patterns():
    found = td.find(three_up([(126, 114.0)]), side="bear")
    assert found is not None
    assert [d.index for d in found.drives] == [60, 90, 120]
    assert [round(d.price, 2) for d in found.drives] == [110.5, 115.5, 120.5]
    assert found.score >= 30
    bull = td.find(bull_bars(), side="bull")
    assert bull is not None
    assert [round(d.price, 2) for d in bull.drives] == [189.5, 184.5, 179.5]
    assert td.find(bull_bars(), side="bear") is None


def test_drives_port_history_sees_turn_at_122():
    reported = td.history(three_up([(126, 114.0), (150, 104.0)]), side="bear")
    assert len(reported) == 1
    at, found = reported[0]
    assert at == 122
    assert found.turn is not None and found.turn.index == 121
    assert abs(found.extreme - 120.5) < 1e-9


def test_drives_port_rejects_off_line_and_hot_patterns():
    off = [(0, 95.0), (60, 110.0), (75, 100.0), (90, 115.0), (105, 105.0), (120, 125.0), (126, 118.0)]
    assert td.find(legs(off), side="bear") is None
    hot = three_up([(130, 117.0)])
    assert td.find(hot, side="bear") is None
    prep = td.Prepared(td._candles(hot), None, "bear")
    assert prep.ended(120 * H4) == "hot"


def test_drives_port_levels_fib_atr_bull():
    lv = td.levels("bull", 100.0, 96.0, 100.0, 2.0)
    assert lv.tp[0] == pytest.approx(96.0 + 0.382 * 4.0)
    assert lv.tp[1] == pytest.approx(96.0 + 0.618 * 4.0)
    assert lv.tp[2] == pytest.approx(100.0)
    assert lv.sl == pytest.approx(96.0 - 1.5 * 2.0)


# --------------------------------------------------------------- plugin
def make_frames(bars, regime_up=True):
    frame = pd.DataFrame(
        {
            "open_time": pd.to_datetime([b["open_time"] for b in bars], unit="ms", utc=True),
            "close_time": pd.to_datetime(
                [b["open_time"] + H4 - 1 for b in bars], unit="ms", utc=True
            ),
            "open": [b["open"] for b in bars],
            "high": [b["high"] for b in bars],
            "low": [b["low"] for b in bars],
            "close": [b["close"] for b in bars],
            "volume": [b["volume"] for b in bars],
            "taker_buy_base": [b["taker_buy"] for b in bars],
        }
    )
    closes = [100.0 + i * 0.05 for i in range(400)]
    if not regime_up:
        closes = closes[::-1]
    regime = pd.DataFrame(
        {
            "close": closes,
            "open_time": pd.to_datetime(
                [i * 3_600_000 for i in range(400)], unit="ms", utc=True
            ),
            "close_time": pd.to_datetime(
                [i * 3_600_000 + 3_599_999 for i in range(400)], unit="ms", utc=True
            ),
        }
    )
    return {"4h": frame, "__regime__": {"1h": regime}}


def plugin(params=None):
    cfg = {"strategy_id": "MTF_3DRIVE_V3", "timeframe": "4h"}
    if params:
        cfg["params"] = params
    return PLUGINS["MTF_3DRIVE_V3"]("MTF_3DRIVE_V3", cfg)


def test_plugin_registered_and_regime_gate():
    p = plugin()
    assert "MTF_3DRIVE_V3" in PLUGINS
    bars = bull_bars()
    up = p.prepare_symbol("TESTUSDT", make_frames(bars, regime_up=True), None)
    down = p.prepare_symbol("TESTUSDT", make_frames(bars, regime_up=False), None)
    assert up["regime_ok"] is True
    assert down["regime_ok"] is False
    missing = p.prepare_symbol("TESTUSDT", {"4h": make_frames(bars)["4h"]}, None)
    assert missing["regime_ok"] is False


def test_plugin_enters_next_bar_open_and_exits_at_tp1():
    p = plugin({"min_score": 0})
    bars = bull_bars()
    frames = make_frames(bars)
    bundle = p.prepare_symbol("TESTUSDT", frames, None)
    state: dict = {}

    # Bar 122 closed: pattern turned, pending entry set, no fill yet.
    bundle["next_bar_index"] = 122
    assert p.evaluate_entry("TESTUSDT", bundle, state) is None
    pe = state["TESTUSDT"]["pending_entry"]
    assert pe is not None
    assert pe["signal_bar_open_time"] == 122 * H4
    assert pe["tp1"] > pe["stop"]

    # Bar 123 closes: fill at its open.
    bundle["next_bar_index"] = 123
    sig = p.evaluate_entry("TESTUSDT", bundle, state)
    assert sig is not None
    assert sig.entry_price == pytest.approx(bars[123]["open"])
    assert sig.stop_price == pytest.approx(pe["stop"])
    assert sig.reason.startswith("3DRIVE_BULL")
    # Same pattern is never acted on twice.
    state2: dict = {}
    bundle["next_bar_index"] = 123
    assert p.evaluate_entry("TESTUSDT", bundle, state2) is None

    position = {
        "entry_price": sig.entry_price,
        "stop_price": sig.stop_price,
        "entry_bar_open_time": 123 * H4,
    }
    # Bar 124: high above entry but under TP1 -> hold.
    bundle["next_bar_index"] = 124
    assert p.evaluate_exit("TESTUSDT", position, bundle, state) is None
    # Bar 125: force a take-profit touch.
    bundle["exec"]["high"][125] = float(pe["tp1"]) + 1.0
    bundle["next_bar_index"] = 125
    ex = p.evaluate_exit("TESTUSDT", position, bundle, state)
    assert ex is not None and ex.reason == "TP1_3DRIVE"
    assert ex.exit_price == pytest.approx(pe["tp1"])
    assert ex.exit_price > sig.entry_price


def _entered_state(p, bars):
    frames = make_frames(bars)
    bundle = p.prepare_symbol("TESTUSDT", frames, None)
    state: dict = {}
    bundle["next_bar_index"] = 122
    p.evaluate_entry("TESTUSDT", bundle, state)
    pe = state["TESTUSDT"]["pending_entry"]
    bundle["next_bar_index"] = 123
    sig = p.evaluate_entry("TESTUSDT", bundle, state)
    position = {
        "entry_price": sig.entry_price,
        "stop_price": sig.stop_price,
        "entry_bar_open_time": 123 * H4,
    }
    return bundle, state, position, pe


def test_plugin_stop_wins_over_take_profit():
    p = plugin({"min_score": 0})
    bundle, state, position, pe = _entered_state(p, bull_bars())
    i = 124
    bundle["exec"]["low"][i] = float(pe["stop"]) - 0.5
    bundle["exec"]["high"][i] = float(pe["tp1"]) + 1.0
    bundle["next_bar_index"] = i
    ex = p.evaluate_exit("TESTUSDT", position, bundle, state)
    assert ex is not None and ex.reason == "STOP_3DRIVE"
    assert ex.exit_price == pytest.approx(pe["stop"])


def test_plugin_time_cap_at_24_bars():
    p = plugin({"min_score": 0})
    bars = bull_bars()
    extra = [
        {
            "open_time": (126 + k) * H4,
            "open": 190.0, "high": 190.2, "low": 189.8, "close": 190.0,
            "volume": 100.0, "quote_volume": 19000.0, "taker_buy": 50.0,
        }
        for k in range(1, 30)
    ]
    bundle, state, position, pe = _entered_state(p, bars + extra)
    mid = (float(pe["tp1"]) + float(pe["stop"])) / 2.0
    for j in range(124, len(bundle["candles"])):
        bundle["exec"]["high"][j] = mid + 0.01
        bundle["exec"]["low"][j] = mid - 0.01
        bundle["exec"]["close"][j] = mid
    ex = None
    for j in range(124, 147):
        bundle["next_bar_index"] = j
        ex = p.evaluate_exit("TESTUSDT", position, bundle, state)
        if j < 146:
            assert ex is None
    assert ex is not None and ex.reason == "TIME_3DRIVE"
    assert ex.exit_price == pytest.approx(mid)


def test_plugin_blocks_low_score_and_closed_regime():
    bars = bull_bars()
    frames = make_frames(bars)
    p = plugin({"min_score": 100})
    bundle = p.prepare_symbol("TESTUSDT", frames, None)
    state: dict = {}
    bundle["next_bar_index"] = 122
    assert p.evaluate_entry("TESTUSDT", bundle, state) is None
    assert state["TESTUSDT"]["pending_entry"] is None
    assert state["TESTUSDT"]["acted_third_at"] == [120 * H4]

    p2 = plugin({"min_score": 0})
    down = p2.prepare_symbol("TESTUSDT", make_frames(bars, regime_up=False), None)
    state2: dict = {}
    down["next_bar_index"] = 122
    assert p2.evaluate_entry("TESTUSDT", down, state2) is None
    assert state2["TESTUSDT"]["pending_entry"] is None


def test_variant_plugins_are_registered_with_tf_scaled_defaults():
    for sid, tf, hold in (
        ("MTF_3DRIVE_V3_15M", "15m", 384),
        ("MTF_3DRIVE_V3_1H", "1h", 96),
    ):
        assert sid in PLUGINS
        p = PLUGINS[sid](sid, {"strategy_id": sid, "timeframe": tf})
        assert p.timeframe == tf
        assert p.params["regime_timeframe"] == "1h"
        assert p.params["tp_fib"] == pytest.approx(0.618)
        assert p.params["min_sl_pct"] == pytest.approx(0.8)
        assert p.params["max_hold_bars"] == hold


def test_plugin_tp_fib_controls_take_profit_distance():
    bars = bull_bars()
    frames = make_frames(bars)
    results = []
    for tp_fib in (0.382, 0.618):
        p = plugin({"min_score": 0, "tp_fib": tp_fib})
        bundle = p.prepare_symbol("TESTUSDT", frames, None)
        state: dict = {}
        bundle["next_bar_index"] = 122
        p.evaluate_entry("TESTUSDT", bundle, state)
        pe = state["TESTUSDT"]["pending_entry"]
        results.append(pe["tp1"])
        assert pe["tp1"] > pe["extreme"]
    assert results[1] > results[0]
    # 0.618 target is farther than 0.382 target by the same leg length.
    assert results[1] - results[0] > 0
