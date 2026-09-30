from pathlib import Path
import time

from spot_v4_web.market_stream import (
    BinanceSpotMoverStream,
    STREAM_URL,
    STALE_AFTER_MS,
)

ROOT = Path(__file__).resolve().parents[1]


def _seed():
    return {
        "model": "SPOT_V4_MARKET_MOVER_ROTATION_V2",
        "captured_at_utc": "2026-09-30T13:00:00+00:00",
        "rank_index": {
            "AAAUSDT": {
                "symbol": "AAAUSDT", "price": 1.0,
                "change_1h_pct": 1.0, "change_4h_pct": 2.0, "change_24h_pct": 3.0,
                "quote_volume_1h": 1_000_000, "quote_volume_4h": 4_000_000,
                "quote_volume_24h": 20_000_000,
            },
            "BBBUSDT": {
                "symbol": "BBBUSDT", "price": 2.0,
                "change_1h_pct": -1.0, "change_4h_pct": -2.0, "change_24h_pct": -3.0,
                "quote_volume_1h": 2_000_000, "quote_volume_4h": 5_000_000,
                "quote_volume_24h": 30_000_000,
            },
        },
    }


def _message(stream, a_change, b_change, event_ms=1_800_000_000_000):
    return {
        "stream": stream,
        "data": [
            {"s": "AAAUSDT", "P": str(a_change), "c": "1.1", "q": "1000000", "E": event_ms},
            {"s": "BBBUSDT", "P": str(b_change), "c": "1.9", "q": "2000000", "E": event_ms},
            {"s": "NOTINSEEDUSDT", "P": "99", "c": "1", "q": "1", "E": event_ms},
        ],
    }


def test_ui5_combined_stream_is_one_backend_connection_for_three_windows():
    assert STREAM_URL.startswith("wss://stream.binance.com:9443/stream?streams=")
    assert "!ticker_1h@arr" in STREAM_URL
    assert "!ticker_4h@arr" in STREAM_URL
    assert "!ticker_1d@arr" in STREAM_URL


def test_ui5_stream_cache_merges_changed_arrays_into_seeded_state():
    stream = BinanceSpotMoverStream()
    stream.seed_from_market_movers(_seed())
    stream._exchange_symbols = {"AAAUSDT", "BBBUSDT"}
    now = time.monotonic()
    assert stream.feed_combined_message(_message("!ticker_1h@arr", 5.0, -4.0), received_mono=now) == 2
    assert stream.feed_combined_message(_message("!ticker_4h@arr", 8.0, -7.0), received_mono=now) == 2
    assert stream.feed_combined_message(_message("!ticker_1d@arr", 12.0, -11.0), received_mono=now) == 2

    snap = stream.snapshot(top_n=20)
    assert snap["decision_authority"] == "NONE"
    assert snap["changes_admission"] is False
    assert snap["freshness"]["ready"] is True
    assert snap["freshness"]["stale"] is False
    assert snap["windows"]["1h"]["gainers"][0]["symbol"] == "AAAUSDT"
    assert snap["windows"]["1h"]["losers"][0]["symbol"] == "BBBUSDT"
    assert snap["windows"]["24h"]["gainers"][0]["change_24h_pct"] == 12.0
    assert "NOTINSEEDUSDT" not in {r["symbol"] for r in snap["windows"]["1h"]["gainers"]}


def test_ui5_stream_stale_is_fail_closed_for_live_preference():
    stream = BinanceSpotMoverStream()
    stream.seed_from_market_movers(_seed())
    stream._exchange_symbols = {"AAAUSDT", "BBBUSDT"}
    old = time.monotonic() - ((STALE_AFTER_MS + 1000) / 1000)
    for name in ("!ticker_1h@arr", "!ticker_4h@arr", "!ticker_1d@arr"):
        stream.feed_combined_message(_message(name, 1.0, -1.0), received_mono=old)
    assert stream.snapshot()["freshness"]["stale"] is True


def test_ui5_exchange_filter_contract_is_trading_usdt_spot_market_limit():
    text = (ROOT / "spot_v4_web/market_stream.py").read_text(encoding="utf-8")
    assert 'str(info.get("status") or "").upper() == "TRADING"' in text
    assert 'str(info.get("quoteAsset") or "").upper() == "USDT"' in text
    assert 'bool(info.get("isSpotTradingAllowed"))' in text
    assert '"MARKET" in order_types' in text
    assert '"LIMIT" in order_types' in text
    assert "UPSTREAM_CRYPTO_ONLY_USDT_ELIGIBLE_UNIVERSE" in text


def test_ui5_backend_route_has_no_browser_binance_fanout():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/market-movers/live")' in app
    assert "MARKET_MOVER_STREAM.ensure_started(producer_movers)" in app
    assert '"browser_binance_streams": 0' in app
    assert '/api/v2/market-movers/live?top_n=10' in js
    assert "stream.binance.com" not in js
    assert "data-stream.binance" not in js


def test_ui5_browser_prefers_fresh_live_cache_and_falls_back_when_stale():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    assert "function effectiveMarketMovers(payload)" in js
    assert "freshness.ready && !freshness.stale" in js
    assert "return payload?.market_movers || {};" in js
    assert "MARKET_MOVER_REFRESH_MS = 3000" in js
    assert "document.hidden" in js
    assert "PRODUCER FALLBACK · LIVE WS STALE/BOOTSTRAP" in js
    assert "LIVE WS ·" in js


def test_ui5_reseeding_prunes_symbols_that_leave_upstream_crypto_universe():
    stream = BinanceSpotMoverStream()
    seed = _seed()
    stream.seed_from_market_movers(seed)
    assert "BBBUSDT" in stream._rows["1h"]

    next_seed = {
        **seed,
        "captured_at_utc": "2026-09-30T13:05:00+00:00",
        "rank_index": {"AAAUSDT": seed["rank_index"]["AAAUSDT"]},
    }
    stream.seed_from_market_movers(next_seed)
    assert "BBBUSDT" not in stream._rows["1h"]
    assert stream._eligible_symbols == {"AAAUSDT"}
