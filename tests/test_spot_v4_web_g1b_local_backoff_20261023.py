"""Three focused no-network tests of shared Web REST 429/418 backoff."""
from email.message import Message
from urllib.error import HTTPError
from urllib.request import Request

import pytest
from spot_v4_web import g1b_spot_rest_sender_telemetry_v1 as web

URL="https://api.binance.com/api/v3/klines"
PRICE="https://api.binance.com/api/v3/ticker/price"

@pytest.fixture(autouse=True)
def reset(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_BACKOFF","1")
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_TELEMETRY","0")
    monkeypatch.setattr(web,"_local_blocked_until_mono",0.0)


def limit_error(url,status,retry=None):
    headers=Message()
    if retry is not None:
        headers["Retry-After"]=retry
    return HTTPError(url,status,"limit",headers,None)


def test_429_suppresses_all_web_rest_paths_then_expires(monkeypatch):
    clock=[1000.0]
    monkeypatch.setattr(web.time,"monotonic",lambda:clock[0])
    err=limit_error(URL,429,"17")
    calls=[]
    def first(*_args,**_kwargs):
        calls.append("first")
        raise err
    with pytest.raises(HTTPError) as thrown:
        web.observed_public_urlopen(Request(URL),timeout=3,opener=first)
    assert thrown.value is err
    with pytest.raises(web.WebRESTLocalCooldown):
        web.observed_public_urlopen(Request(PRICE),timeout=3,
            opener=lambda *_a,**_k:pytest.fail("market request leaked"))
    assert calls==["first"]
    clock[0]+=18
    assert web.observed_public_urlopen(Request(PRICE),timeout=3,
        opener=lambda *_a,**_k:"AFTER_HOLD")=="AFTER_HOLD"


def test_418_missing_retry_after_conservative_1hour(monkeypatch):
    clock=[1000.0]
    monkeypatch.setattr(web.time,"monotonic",lambda:clock[0])
    with pytest.raises(HTTPError):
        web.observed_public_urlopen(Request(URL),timeout=3,
            opener=lambda *_a,**_k:(_ for _ in ()).throw(limit_error(URL,418,"corrupt")))
    clock[0]+=3500
    with pytest.raises(web.WebRESTLocalCooldown):
        web.observed_public_urlopen(Request(PRICE),timeout=3,
            opener=lambda *_a,**_k:pytest.fail("should still be held"))
    clock[0]+=101
    assert web.observed_public_urlopen(Request(PRICE),timeout=3,
        opener=lambda *_a,**_k:"PASS")=="PASS"


def test_feature_flag_can_be_disabled_without_adding_requests(monkeypatch):
    clock=[1000.0]
    monkeypatch.setattr(web.time,"monotonic",lambda:clock[0])
    with pytest.raises(HTTPError):
        web.observed_public_urlopen(Request(URL),timeout=3,
           opener=lambda *_a,**_k:(_ for _ in ()).throw(limit_error(URL,429,"120")))
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_BACKOFF","0")
    assert web.observed_public_urlopen(Request(PRICE),timeout=3,
       opener=lambda *_a,**_k:"FLAG_OFF")=="FLAG_OFF"
