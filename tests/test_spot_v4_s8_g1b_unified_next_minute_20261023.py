"""Three real gateway path simulations; no Internet, no live quota mutation."""
import json
from scripts.ops import spot_v4_s8_g1b_unified_market_egress_gateway_v1 as g
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import GovernorDenied

FRAME=b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{"symbol":"BTCUSDT"}}'
INFO={"rateLimits":[{"rateLimitType":"REQUEST_WEIGHT","interval":"MINUTE","intervalNum":1,"limit":6000}]}


class MockResponse:
    def __init__(self,status):
        self.status_code=status
        self.headers={"Content-Type":"application/json","X-MBX-USED-WEIGHT-1M":"40","Retry-After":"120"}
    def iter_content(self,chunk_size=65536):
        yield json.dumps(INFO).encode()
    def close(self):pass


def setup(monkeypatch,events,status=200,owner="BS"):
    monkeypatch.setattr(g,"verified_peer",lambda *args:(owner,979 if owner=="BS" else 978))
    class Governor:
        def __init__(self,*args,**kwargs):events.append("GOVERNOR")
        def reserve(self,*args,**kwargs):
            events.append("RESERVE");raise GovernorDenied("expired minute")
        def begin_minute_probe(self,*,peer_uid,request_id):
            events.append(("INTENT",peer_uid,request_id))
        def complete_minute_probe(self,request_id,body,headers,*,status):
            events.append(("COMMIT",request_id,body["rateLimits"][0]["limit"],status))
        def poison(self,**kwargs):events.append("POISON")
    monkeypatch.setattr(g,"LockedIPGovernor",Governor)
    class Session:
        def get(self,*args,**kwargs):
            events.append("BINANCE_GET")
            return MockResponse(status)
        def close(self):pass
    return lambda:Session()


def test_actual_next_minute_exchangeinfo_intent_get_same_body_commit(monkeypatch):
    events=[]
    factory=setup(monkeypatch,events)
    answer=g.dispatch(FRAME,pid=777,uid=977,gid=973,sender_factory=factory)
    assert answer["status"]==200
    assert [x[0] if isinstance(x,tuple) else x for x in events]==[
        "GOVERNOR","RESERVE","INTENT","BINANCE_GET","COMMIT"]
    assert events[2][2]==events[4][1]
    assert events[4][2:]==(6000,200)


def test_429_blocks_and_never_commits_next_minute(monkeypatch):
    events=[]
    factory=setup(monkeypatch,events,status=429)
    answer=g.dispatch(FRAME,pid=777,uid=977,gid=973,sender_factory=factory)
    assert answer["status"]==429
    assert any(x=="POISON" for x in events)
    assert not any(isinstance(x,tuple) and x[0]=="COMMIT" for x in events)
    assert sum(x=="BINANCE_GET" for x in events)==1


def test_paper_cannot_claim_bs_next_minute_and_no_http(monkeypatch):
    events=[]
    factory=setup(monkeypatch,events,owner="PAPER")
    answer=g.dispatch(FRAME,pid=777,uid=977,gid=972,sender_factory=factory)
    assert answer["status"]==503
    assert "BINANCE_GET" not in events
    assert not any(isinstance(x,tuple) and x[0]=="INTENT" for x in events)


def test_unfiltered_exchangeinfo_cannot_reserve_next_minute(monkeypatch):
    events=[]
    factory=setup(monkeypatch,events)
    old=b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{}}'
    result=g.dispatch(old,pid=777,uid=977,gid=973,sender_factory=factory)
    assert result["status"]==503
    assert "BINANCE_GET" not in events
    assert not any(isinstance(event,tuple) and event[0]=="INTENT" for event in events)
