from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.sop_momentum_packet_v1 import (
    REQUIRED_TFS,
    build_momentum_packet,
    build_timeframe_momentum,
    validate_momentum_packet,
)


def _bars(count: int = 80, *, minutes: int = 60, live_last: bool = False):
    start = datetime(2026, 10, 1, tzinfo=UTC)
    decision = start + timedelta(minutes=minutes * count)
    rows = []
    for i in range(count):
        close = 100.0 + i * 0.5
        close_time = start + timedelta(minutes=minutes * (i + 1)) - timedelta(milliseconds=1)
        rows.append({
            "open_time": int((start + timedelta(minutes=minutes * i)).timestamp() * 1000),
            "close_time": int(close_time.timestamp() * 1000),
            "open": close - 0.1,
            "high": close + 0.2,
            "low": close - 0.2,
            "close": close,
            "quote_volume": 1000.0,
        })
    if live_last:
        rows[-1]["close"] = 10000.0
        rows[-1]["close_time"] = int((decision + timedelta(minutes=minutes)).timestamp() * 1000)
    return rows, decision


def test_closed_candle_authority_excludes_live_last_bar():
    bars, decision = _bars(live_last=True)
    live = build_timeframe_momentum(bars, decision_at=decision)
    without_live = build_timeframe_momentum(bars[:-1], decision_at=decision)
    assert live["live_candle_present"] is True
    assert live["candle_closed"] is True
    assert live["macd_line"] == without_live["macd_line"]
    assert live["macd_histogram"] == without_live["macd_histogram"]
    assert live["rsi14"] == without_live["rsi14"]


def test_uptrend_has_positive_macd_and_rsi():
    bars, decision = _bars()
    row = build_timeframe_momentum(bars, decision_at=decision)
    assert row["status"] == "COMPLETE"
    assert row["macd_line"] > row["macd_signal"]
    assert row["macd_histogram"] > 0
    assert row["rsi14"] >= 50
    assert row["macd_zero_line_state"] == "ABOVE_ZERO"


def test_all_eight_timeframes_are_mandatory_but_not_all_green():
    bars, decision = _bars()
    packet = build_momentum_packet(
        {interval: bars for interval in ("1d","12h","8h","6h","4h","1h","15m","5m")},
        decision_at=decision,
    )
    validate_momentum_packet(packet)
    assert tuple(packet["timeframes"]) == REQUIRED_TFS
    assert packet["status"] == "COMPLETE"
    assert packet["closed_candle_authority"] is True
    assert packet["all_timeframes_must_agree"] is False


def test_missing_timeframe_is_explicit_partial():
    bars, decision = _bars()
    packet = build_momentum_packet({"1h": bars}, decision_at=decision)
    validate_momentum_packet(packet)
    assert packet["status"] == "MOMENTUM_DATA_PARTIAL"
    assert packet["timeframes"]["D1"]["status"] == "UNAVAILABLE"
    assert packet["timeframes"]["1H"]["status"] == "COMPLETE"
