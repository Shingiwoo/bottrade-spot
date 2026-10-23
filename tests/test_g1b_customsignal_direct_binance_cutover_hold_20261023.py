"""Three critical offline Custom Signal direct Binance egress gate checks."""
import pytest
import requests
from scripts import spot_v4_g1b_custom_signal_sender_receipt_v1 as signal


def test_explicit_hold_prevents_any_network(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_CUSTOM_SIGNAL_BINANCE_EGRESS","hold")
    monkeypatch.setattr(signal.requests,"get",lambda *a,**k:pytest.fail("BINANCE_NETWORK_BYPASS"))
    seen=[]
    monkeypatch.setattr(signal,"_emit",seen.append)
    with pytest.raises(requests.ConnectionError,match="CUSTOM_SIGNAL_DIRECT_BINANCE_EGRESS_HOLD"):
        signal.observed_klines_get(signal.ENDPOINT,params={"symbol":"BTCUSDT"})
    assert seen[0]["outcome"]=="CUTOVER_UNGOVERNED_DIRECT_HOLD"


def test_default_direct_mode_is_original_exact_once(monkeypatch):
    monkeypatch.delenv("SPOT_V4_G1B_CUSTOM_SIGNAL_BINANCE_EGRESS",raising=False)
    calls=[]
    response=requests.Response()
    response.status_code=200
    response._content=b"[]"
    response.headers["X-MBX-USED-WEIGHT-1M"]="11"
    def fake_get(url,**kw):
        calls.append((url,kw))
        return response
    monkeypatch.setattr(signal.requests,"get",fake_get)
    monkeypatch.setattr(signal,"_emit",lambda *_:None)
    assert signal.observed_klines_get(signal.ENDPOINT,params={"symbol":"BTCUSDT"}) is response
    assert calls==[(signal.ENDPOINT,{"params":{"symbol":"BTCUSDT"}})]


def test_invalid_transport_mode_rejected_before_network(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_CUSTOM_SIGNAL_BINANCE_EGRESS","unverified-uds")
    monkeypatch.setattr(signal.requests,"get",lambda *a,**k:pytest.fail("UNVERIFIED_DIRECT_GET"))
    with pytest.raises(ValueError,match="UNREVIEWED_CUSTOM_SIGNAL"):
        signal.observed_klines_get(signal.ENDPOINT)
