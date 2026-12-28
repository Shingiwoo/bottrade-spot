"""No-network regression for raw UTF-8 Binance public rolling tickers.

Binance Spot publishes a few legitimate non-ASCII markets (for example
币安人生USDT). GET /api/v3/ticker accepts them as raw UTF-8 and answers
HTTP 400 -1100 for \\uXXXX escapes, so the UDS parameter must stay raw.
"""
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


def test_unicode_symbols_stay_raw_utf8_without_escaping(monkeypatch):
    symbols=["BTCUSDT","币USDT","ΩUSDT"]
    route,query=invoke(monkeypatch,"/api/v3/ticker",
                       {"symbols":json.dumps(symbols,ensure_ascii=False),
                        "windowSize":"1m","type":"FULL"})
    assert route=="/api/v3/ticker"
    assert query["symbols"]=='["BTCUSDT","币USDT","ΩUSDT"]'
    assert "\\u" not in query["symbols"]
    assert json.loads(query["symbols"])==symbols
    assert query["windowSize"]=="1m"


def test_escaped_symbols_are_still_accepted_as_raw_input(monkeypatch):
    # Input escaping is caller-side only; the wire value must be raw UTF-8.
    escaped=json.dumps(["币USDT"],ensure_ascii=True)
    _,query=invoke(monkeypatch,"/api/v3/ticker",
                   {"symbols":escaped,"windowSize":"1h","type":"FULL"})
    assert query["symbols"]=='["币USDT"]'


def test_ascii_symbols_unchanged(monkeypatch):
    _,query=invoke(monkeypatch,"/api/v3/ticker",
                   {"symbols":'["BTCUSDT","ETHUSDT"]',"windowSize":"1m","type":"FULL"})
    assert query["symbols"]=='["BTCUSDT","ETHUSDT"]'


@pytest.mark.parametrize("symbols",["not-json","{}",'[]',json.dumps(["X"]*101),json.dumps([3])])
def test_reject_untrusted_unicode_batch_payloads(monkeypatch,symbols):
    with pytest.raises(MarketOnlyRejected):
        invoke(monkeypatch,"/api/v3/ticker",{"symbols":symbols,"windowSize":"1m"})


@pytest.mark.parametrize("symbols",[
    '["BTC USDT"]',
    '[" BTCUSDT"]',
    '["BTC\\USDT"]',
])
def test_reject_non_canonical_or_unsafe_symbol_values(monkeypatch,symbols):
    with pytest.raises(MarketOnlyRejected):
        invoke(monkeypatch,"/api/v3/ticker",{"symbols":symbols,"windowSize":"1m"})


def test_other_endpoints_are_not_rewritten(monkeypatch):
    path,q=invoke(monkeypatch,"/api/v3/klines",{"symbol":"BTCUSDT","interval":"15m","limit":"5"})
    assert path=="/api/v3/klines" and q["symbol"]=="BTCUSDT"
