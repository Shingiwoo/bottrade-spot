"""No-network regression for ASCII-escaped Binance public rolling tickers."""
import json
import pytest
from screener_v33.spot_v4.s8_public_market_uds_client_v1 import get_public_market_json, MarketOnlyRejected


def invoke(monkeypatch, path, params):
    import screener_v33.spot_v4.s8_public_market_uds_client_v1 as mod
    captured=[]
    original=mod.public_request_path
    def check(packet):
        result=original(packet)
        captured.append(result)
        raise StopIteration("offline-before-uds")
    monkeypatch.setattr(mod,'public_request_path',check)
    with pytest.raises(StopIteration):
        get_public_market_json(path,params,environment={"SPOT_V4_S8_TRUSTED_CODE_ROOT":"/test","SPOT_V4_S8_MARKET_BROKER_UID":"977"})
    return captured[0]


def test_unicode_symbols_ascii_escapes_without_semantic_change(monkeypatch):
    symbols=["BTCUSDT","币USDT","ΩUSDT"]
    route,query=invoke(monkeypatch,"/api/v3/ticker",
                       {"symbols":json.dumps(symbols,ensure_ascii=False),
                        "windowSize":"1m","type":"FULL"})
    assert route=="/api/v3/ticker"
    assert query["symbols"].isascii()
    assert json.loads(query["symbols"])==symbols
    assert query["windowSize"]=="1m"


def test_ascii_symbols_unchanged(monkeypatch):
    _,query=invoke(monkeypatch,"/api/v3/ticker",
                   {"symbols":'["BTCUSDT","ETHUSDT"]',"windowSize":"1m","type":"FULL"})
    assert query["symbols"]=='["BTCUSDT","ETHUSDT"]'


@pytest.mark.parametrize("symbols",["not-json","{}",'[]',json.dumps(["X"]*101),json.dumps([3])])
def test_reject_untrusted_unicode_batch_payloads(monkeypatch,symbols):
    with pytest.raises(MarketOnlyRejected):
        invoke(monkeypatch,"/api/v3/ticker",{"symbols":symbols,"windowSize":"1m"})


def test_other_endpoints_are_not_rewritten(monkeypatch):
    path,q=invoke(monkeypatch,"/api/v3/klines",{"symbol":"BTCUSDT","interval":"15m","limit":"5"})
    assert path=="/api/v3/klines" and q["symbol"]=="BTCUSDT"
