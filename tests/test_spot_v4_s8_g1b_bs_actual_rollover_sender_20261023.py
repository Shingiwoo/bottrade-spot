"""BS real sender: reserved exchangeInfo response-body-coupled minute refresh.

No Binance network, synthetic upstream and in-memory quota recordings.
"""
import json
import pytest

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MARKET_DATA_ORIGIN
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import GovernorDenied
from scripts.ops import spot_v4_s8_g1b_governed_session_v1 as hook
from scripts.ops import spot_v4_s8_public_market_bs_singleflight_v1 as bs


class Response:
    def __init__(self, data, status=200):
        self.status_code=status
        self.headers={"Content-Type":"application/json", "X-MBX-USED-WEIGHT-1M":"42"}
        self.data=data
        self.closed=False
    def iter_content(self, chunk_size=65536):
        yield self.data
    def close(self): self.closed=True


class Session:
    trust_env=False
    auth=None
    proxies={}
    cert=None
    cookies={}
    headers={"Accept":"application/json"}
    def __init__(self, events, raw=b'{"rateLimits":[{"rateLimitType":"REQUEST_WEIGHT","interval":"MINUTE","intervalNum":1,"limit":6000}]}', status=200):
        self.events=events;self.raw=raw;self.status=status
    def get(self, url, **kw):
        self.events.append("HTTP_GET")
        assert url==MARKET_DATA_ORIGIN+"/api/v3/exchangeInfo"
        return Response(self.raw,self.status)
    def close(self): self.events.append("SESSION_CLOSED")


def fake_policy(monkeypatch, events, *, rollover=True):
    class Gov:
        def __init__(self,*a,**kw):events.append("GOV_CREATED")
        def reserve(self,path,params,peer_uid,request_id):
            events.append(("RESERVE",path,peer_uid,request_id))
            if rollover: raise GovernorDenied("minute expired")
        def begin_minute_probe(self,peer_uid,request_id):
            events.append(("PROBE_INTENT_FSYNC",peer_uid,request_id))
        def complete_minute_probe(self,request_id,data,headers,status):
            events.append(("COMPLETE_AFTER_JSON",request_id,data["rateLimits"][0]["limit"],status))
        def observe(self,request_id,status,headers):
            events.append(("OBSERVE",request_id,status))
        def poison(self,**kw):
            events.append("BLOCKED_ON_UNCERTAINTY")
    monkeypatch.setattr(hook,"LockedIPGovernor",Gov)


def wrapped_session(events, uid=979,raw=None,status=200):
    s=Session(events,status=status) if raw is None else Session(events,raw=raw,status=status)
    return hook.guarded_public_session(s, fixed_owner_uid=uid)


@pytest.fixture(autouse=True)
def governed(monkeypatch):
    monkeypatch.setenv(hook.MODE_ENV,"governed")
    monkeypatch.setattr(bs,"observe_sender_response",lambda *_:None)


def test_real_bs_exchangeinfo_one_get_reserve_then_decoded_complete(monkeypatch):
    e=[];fake_policy(monkeypatch,e)
    payload=b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{}}'
    out=bs.handle_packet(payload,bs.ExchangeInfoSingleflight(),
                         session_factory=lambda:wrapped_session(e))
    assert out["ok"]
    kinds=[x[0] if isinstance(x,tuple) else x for x in e]
    assert kinds==["GOV_CREATED","RESERVE","PROBE_INTENT_FSYNC","HTTP_GET",
                   "COMPLETE_AFTER_JSON","SESSION_CLOSED"],kinds
    assert e[1][3]==e[2][2]==e[4][1]
    assert e[4][2]==6000


def test_paper_cannot_bootstrap_from_exchangeinfo(monkeypatch):
    e=[];fake_policy(monkeypatch,e)
    s=wrapped_session(e,uid=978)
    try:
        with pytest.raises(GovernorDenied):
            s.get(MARKET_DATA_ORIGIN+"/api/v3/exchangeInfo",
                  params={},headers={"Accept":"application/json"},
                  allow_redirects=False,verify=True,timeout=(3,8),stream=True)
    finally:s.close()
    assert not any(x=="HTTP_GET" or isinstance(x,tuple) and x[0]=="PROBE_INTENT_FSYNC" for x in e)


def test_decoder_failure_keeps_uncertain_next_minute_blocked(monkeypatch):
    e=[];fake_policy(monkeypatch,e)
    payload=b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{}}'
    out=bs.handle_packet(payload,bs.ExchangeInfoSingleflight(),
                         session_factory=lambda:wrapped_session(e,raw=b'not-json'))
    assert out["ok"] is False
    assert e.count("HTTP_GET")==1 and e.count("BLOCKED_ON_UNCERTAINTY")==1
    assert not any(isinstance(x,tuple) and x[0]=="COMPLETE_AFTER_JSON" for x in e)


def test_non200_never_exposes_unreconciled_response(monkeypatch):
    e=[];fake_policy(monkeypatch,e)
    payload=b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{}}'
    out=bs.handle_packet(payload,bs.ExchangeInfoSingleflight(),
                         session_factory=lambda:wrapped_session(e,status=429))
    assert out["ok"] is False
    assert e.count("HTTP_GET")==1 and e.count("BLOCKED_ON_UNCERTAINTY")==1
    assert not any(isinstance(x,tuple) and x[0]=="COMPLETE_AFTER_JSON" for x in e)


def test_same_minute_normal_reserve_get_observe_and_no_probe(monkeypatch):
    e=[];fake_policy(monkeypatch,e,rollover=False)
    payload=b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{}}'
    out=bs.handle_packet(payload,bs.ExchangeInfoSingleflight(),
                         session_factory=lambda:wrapped_session(e))
    assert out["ok"]
    kinds=[x[0] if isinstance(x,tuple) else x for x in e]
    assert kinds==["GOV_CREATED","RESERVE","HTTP_GET","OBSERVE","SESSION_CLOSED"]
