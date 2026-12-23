from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from spot_v4_web.resistance_break import (  # noqa: E402
    aggregate_candles,
    build_resistance_break,
    detect_interval,
    drop_unclosed_candles,
    summarize,
)

HOUR = 3_600_000


def _bar(index, *, high, low, close, open_time_ms=None):
    return {
        "open_time_ms": index * HOUR if open_time_ms is None else open_time_ms,
        "open": close,
        "high": high,
        "low": low,
        "close": close,
        "volume": 1.0,
        "quote_volume": 100.0,
    }


def _series(count=70, *, pivot_index=30, pivot_high=105.0, level=100.0):
    """Flat series with two confirmed high pivots (first pivot seeds the label)."""
    rows = []
    for index in range(count):
        high = level + 0.5
        low = level - 0.5
        if index == 20:
            high = pivot_high - 1.0
        if index == pivot_index:
            high = pivot_high
        rows.append(_bar(index, high=high, low=low, close=level))
    return rows


def test_aggregate_keeps_only_complete_hour_buckets():
    rows = [_bar(index, high=10 + index, low=9 + index, close=9.5 + index) for index in range(13)]
    six_hour = aggregate_candles(rows, 6)
    # 13 one-hour candles -> two complete 6h buckets, trailing partial dropped.
    assert len(six_hour) == 2
    assert six_hour[0]["high"] == 15.0
    assert six_hour[1]["close"] == rows[11]["close"]
    assert six_hour[0]["quote_volume"] == 600.0


def test_unclosed_last_candle_is_dropped():
    rows = [_bar(index, high=10, low=9, close=9.5) for index in range(3)]
    rows[0]["close_time_ms"] = 1_000
    rows[1]["close_time_ms"] = 2_000
    rows[2]["close_time_ms"] = 9_000_000
    closed = drop_unclosed_candles(rows, 5_000)
    assert len(closed) == 2
    assert closed[-1]["close_time_ms"] == 2_000
    # Old candles without a close timestamp are kept, never silently dropped.
    assert len(drop_unclosed_candles([{"high": 1, "low": 1, "close": 1}], 5_000)) == 1


def test_breakout_when_close_clears_prior_pivot_resistance():
    history = _series()
    candles = history + [_bar(len(history), high=106.5, low=104.0, close=106.0)]
    row = detect_interval(candles, "1h")
    assert row["state"] == "BREAKOUT"
    assert row["breakout"] is True
    assert row["resistance_price"] == 105.0
    assert row["resistance_method"] == "PRESENTATION_PIVOT_CLUSTER_SNR"
    assert row["break_pct"] is not None and row["break_pct"] > 0


def test_no_breakout_when_close_stays_below_resistance():
    history = _series()
    candles = history + [_bar(len(history), high=104.0, low=101.0, close=103.0)]
    row = detect_interval(candles, "1h")
    assert row["state"] == "BELOW_RESISTANCE"
    assert row["breakout"] is False
    assert row["resistance_price"] == 105.0


def test_insufficient_history_is_reported_not_guessed():
    row = detect_interval(_series(count=10), "1d")
    assert row["state"] == "INSUFFICIENT_HISTORY"
    assert row["breakout"] is False
    assert row["resistance_price"] is None


def test_summary_orders_timeframes_and_labels():
    rows = [
        {"interval": "1d", "breakout": True},
        {"interval": "15m", "breakout": False},
        {"interval": "4h", "breakout": True},
    ]
    summary = summarize(rows)
    assert summary["broken_timeframes"] == ["4h", "1d"]
    assert summary["highest_timeframe"] == "1d"
    assert summary["label"] == "Break resistance 4H, 1D"
    assert summarize([])["label"] == "Belum break resistance"


def test_build_marks_missing_source_interval_unavailable():
    result = build_resistance_break("AAAUSDT", {"1h": _series(80)})
    states = {row["interval"]: row["state"] for row in result["intervals"]}
    assert states["1h"] in {"BREAKOUT", "BELOW_RESISTANCE", "NO_ACTIVE_RESISTANCE"}
    assert states["15m"] == "UNAVAILABLE"
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"
    assert result["presentation_only"] is True


def test_endpoint_and_ui_are_wired():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/live-v2.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/live-v2.js").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/resistance-break/{symbol}")' in app
    assert "_RESISTANCE_BREAK_TTL_SECONDS = 180.0" in app
    assert "Notifikasi Khusus · Resistance Break" in html
    assert 'id="breakGrid"' in html
    assert "/api/v2/resistance-break/" in js
