"""Three focused offline regressions: BTC ETF REST cannot bypass UDS governor."""
import json
import pytest
from spot_v4_web import etf_btc_reaction_v1 as etf
from spot_v4_web import g1b_governed_rest_uds_client_v1 as client


def test_etf_klines_use_authorized_common_web_sender(monkeypatch):
    seen=[]
    class Response:
        status=200
        def __enter__(self):return self
        def __exit__(self,*a):return False
        def geturl(self):return "https://api.binance.com/api/v3/klines"
        def read(self,n):return b'[[1,2,3]]'
    def wrapper(req,*,timeout,opener):
        seen.append((req.full_url,timeout,opener is etf.urlopen))
        return Response()
    monkeypatch.setattr(etf,"observed_public_urlopen",wrapper)
    out=etf._binance("klines",{"symbol":"BTCUSDT","interval":"1h","limit":3})
    assert out==[[1,2,3]]
    assert seen==[("https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=3",9,True)]


def test_etf_unified_mode_socket_missing_has_no_direct_fallback(monkeypatch):
    from spot_v4_web.g1b_spot_rest_sender_telemetry_v1 import observed_public_urlopen
    monkeypatch.setattr(etf,"observed_public_urlopen",observed_public_urlopen)
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_TRANSPORT","governed_uds_unified")
    monkeypatch.setattr(client,"UNIFIED_SOCKET","/run/g1b-test-missing-exclusive-20261023.sock")
    def forbidden(*a,**kw):pytest.fail("ETF Binance bypassed exclusive UDS")
    monkeypatch.setattr(etf,"urlopen",forbidden)
    with pytest.raises(client.WebGovernorUnavailable):
        etf._binance("klines",{"symbol":"BTCUSDT","interval":"1h","limit":3})


def test_private_etf_paths_rejected_without_network(monkeypatch):
    def forbidden(*args,**kwargs):pytest.fail("private endpoint network reached")
    monkeypatch.setattr(etf,"observed_public_urlopen",forbidden)
    with pytest.raises(etf.ReactionError,match="ENDPOINT_UNSUPPORTED"):
        etf._binance("order",{"symbol":"BTCUSDT"})
