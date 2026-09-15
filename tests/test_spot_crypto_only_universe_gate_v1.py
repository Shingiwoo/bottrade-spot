from screener_v33.client import BinancePublicClient
from screener_v33.config import EXCLUDED_BASE_ASSETS


def _info(base: str) -> dict:
    return {
        "symbol": f"{base}USDT",
        "status": "TRADING",
        "quoteAsset": "USDT",
        "baseAsset": base,
        "isSpotTradingAllowed": True,
        "orderTypes": ["LIMIT", "MARKET"],
    }


def test_crypto_only_universe_excludes_non_crypto_assets(monkeypatch):
    client = BinancePublicClient()
    bases = ["BTC", "ETH", "ARB", "PAXG", "XAUT", "MUB", "NVDAB", "EWYB", "AAPLB"]
    exchange = {f"{base}USDT": _info(base) for base in bases}
    tickers = [{"symbol": f"{base}USDT"} for base in bases]

    monkeypatch.setattr(client, "get_spot_exchange_info", lambda: exchange)
    monkeypatch.setattr(client, "_get_json", lambda path, params=None: tickers)
    monkeypatch.setattr(
        "screener_v33.client.evaluate_live_ticker_guard",
        lambda *args, **kwargs: {"passed": True},
    )

    result = client.get_all_tickers("USDT")
    symbols = {row["symbol"] for row in result}

    assert symbols == {"BTCUSDT", "ETHUSDT", "ARBUSDT"}


def test_b_suffix_is_not_a_classification_rule():
    assert "ARB" not in EXCLUDED_BASE_ASSETS
    assert "AAPLB" in EXCLUDED_BASE_ASSETS
