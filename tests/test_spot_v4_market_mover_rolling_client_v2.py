from __future__ import annotations

import json

from screener_v33.client import BinancePublicClient


def test_rolling_ticker_client_batches_at_100_symbols_without_network():
    client = BinancePublicClient()
    calls = []

    def fake_get_json(path, params=None):
        calls.append((path, dict(params or {})))
        symbols = json.loads(params["symbols"])
        return [
            {
                "symbol": symbol,
                "priceChangePercent": "1.25",
                "quoteVolume": "1000000",
            }
            for symbol in symbols
        ]

    client._get_json = fake_get_json
    symbols = [f"C{i:03d}USDT" for i in range(205)]
    result = client.get_rolling_tickers(symbols, "1h", batch_size=100)

    assert len(calls) == 3
    assert all(path == "/api/v3/ticker" for path, _ in calls)
    assert [len(json.loads(params["symbols"])) for _, params in calls] == [100, 100, 5]
    assert all(params["windowSize"] == "1h" for _, params in calls)
    assert len(result) == 205
    assert result["C000USDT"]["priceChangePercent"] == "1.25"


def test_rolling_ticker_client_preserves_unicode_symbol_literal():
    client = BinancePublicClient()
    seen = {}

    def fake_get_json(path, params=None):
        seen["symbols"] = params["symbols"]
        return [{
            "symbol": "币安人生USDT",
            "priceChangePercent": "2.0",
            "quoteVolume": "1000000",
        }]

    client._get_json = fake_get_json
    result = client.get_rolling_tickers(["币安人生USDT"], "1h")

    assert "\\u" not in seen["symbols"]
    assert "币安人生USDT" in seen["symbols"]
    assert "币安人生USDT" in result


def test_rolling_ticker_client_rejects_unsupported_window():
    client = BinancePublicClient()
    try:
        client.get_rolling_tickers(["AAAUSDT"], "2d")
    except ValueError as exc:
        assert "tidak didukung" in str(exc)
    else:
        raise AssertionError("expected unsupported window rejection")


def test_rolling_ticker_client_accepts_1m_for_micro_observer():
    client = BinancePublicClient()
    seen = {}

    def fake_get_json(path, params=None):
        seen.update(dict(params or {}))
        return [{
            "symbol": "AAAUSDT",
            "lastPrice": "1.01",
            "priceChangePercent": "1.0",
            "quoteVolume": "12345",
        }]

    client._get_json = fake_get_json
    result = client.get_rolling_tickers(["AAAUSDT"], "1m")
    assert seen["windowSize"] == "1m"
    assert result["AAAUSDT"]["lastPrice"] == "1.01"
