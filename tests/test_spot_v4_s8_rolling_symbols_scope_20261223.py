"""No-network: non-ASCII Spot tickers stay, unknown tickers never block a batch."""
import json

import pytest

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MarketOnlyRejected, public_request_path,
)


def packet(symbols):
    return {"method": "GET", "path": "/api/v3/ticker",
            "params": {"symbols": json.dumps(symbols, separators=(",", ":"),
                                             ensure_ascii=False),
                       "windowSize": "1h", "type": "FULL"}}


def test_contract_accepts_unicode_spot_tickers():
    path, params = public_request_path(packet(["BTCUSDT", "币安人生USDT", "牛来USDT"]))
    assert path == "/api/v3/ticker"
    assert params["symbols"] == '["BTCUSDT","币安人生USDT","牛来USDT"]'


def test_contract_rejects_escape_instead_of_unicode():
    bad = {"method": "GET", "path": "/api/v3/ticker",
           "params": {"symbols": '["BTCUSDT","\\u5e01USDT"]', "windowSize": "1h"}}
    with pytest.raises(MarketOnlyRejected):
        public_request_path(bad)


def test_contract_still_rejects_non_ascii_outside_rolling_symbols():
    bad = {"method": "GET", "path": "/api/v3/klines",
           "params": {"symbol": "币安人生USDT", "interval": "15m"}}
    with pytest.raises(MarketOnlyRejected):
        public_request_path(bad)


def test_known_symbols_filter_drops_unknown_and_keeps_unicode():
    from screener_v33.client import BinancePublicClient

    class Offline(BinancePublicClient):
        def __init__(self):
            self.calls = []

        def _get_json(self, path, params=None):
            self.calls.append(json.loads(params["symbols"]))
            return [{"symbol": name} for name in json.loads(params["symbols"])]

    client = Offline()
    known = {"BTCUSDT", "币安人生USDT", "ETHUSDT"}
    result = client.get_rolling_tickers(
        ["BTCUSDT", "DELISTEDUSDT", "币安人生USDT", "ETHUSDT"],
        "1h",
        known_symbols=known,
    )
    assert client.calls == [["BTCUSDT", "币安人生USDT", "ETHUSDT"]]
    assert set(result) == {"BTCUSDT", "币安人生USDT", "ETHUSDT"}


def test_producer_skips_unknown_symbols_without_dropping_unicode():
    import importlib.util
    import sys

    spec = importlib.util.spec_from_file_location(
        "fresh_rotation", "scripts/spot_v4_bs_fresh_rotation_top10_v1.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["fresh_rotation"] = module
    spec.loader.exec_module(module)

    kept, excluded = module.unknown_rolling_symbols(
        ["BTCUSDT", "GONECOINUSDT", "币安人生USDT"],
        {"BTCUSDT", "币安人生USDT"},
    )
    assert kept == ["BTCUSDT", "币安人生USDT"]
    assert excluded == 1
