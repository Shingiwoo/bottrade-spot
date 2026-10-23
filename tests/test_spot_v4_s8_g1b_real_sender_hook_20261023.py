"""Five focused no-Binance tests for BS/PAPER optional source sender hooks."""
import os
from pathlib import Path
import pytest
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MarketOnlyRejected, MARKET_DATA_ORIGIN,
)
from scripts.ops import spot_v4_s8_g1b_governed_session_v1 as hook


class FakeSession:
    def __init__(self):
        self.sent = []
        self.closed = False
    def get(self, url, **kwargs):
        self.sent.append((url,kwargs))
        return FakeResponse()
    def close(self):
        self.closed = True


class FakeResponse:
    status_code = 200
    headers = {"X-MBX-USED-WEIGHT-1M":"120"}
    def __init__(self):
        self.closed = False
    def close(self):
        self.closed = True


def kwargs():
    return dict(params={"symbol":"BTCUSDT","interval":"15m","limit":"100"},
                headers={"Accept":"application/json"},
                allow_redirects=False,verify=True,timeout=(3,8),stream=True)


@pytest.fixture(autouse=True)
def mode(monkeypatch):
    monkeypatch.delenv(hook.MODE_ENV, raising=False)


def test_direct_mode_preserves_exact_session_and_peer_scope(monkeypatch):
    s=FakeSession()
    assert hook.guarded_public_session(s,fixed_owner_uid=978) is s
    assert hook.guarded_public_session(s,fixed_owner_uid=979) is s
    assert s.get(MARKET_DATA_ORIGIN+"/api/v3/klines",**kwargs()).status_code==200
    assert len(s.sent)==1
    for bad in (0,977,980,True,"979"):
        with pytest.raises(MarketOnlyRejected):
            hook.guarded_public_session(FakeSession(),fixed_owner_uid=bad)


def test_governed_without_real_root_policy_blocks_before_network(monkeypatch):
    monkeypatch.setenv(hook.MODE_ENV,"governed")
    monkeypatch.setattr(hook,"ROOT",Path("/root/unavailable-20261023-g1b-ledger"))
    s=FakeSession()
    with pytest.raises(MarketOnlyRejected,match="NOT_ATTESTED"):
        hook.guarded_public_session(s,fixed_owner_uid=978)
    assert not s.sent


def test_governed_true_sequence_reserve_get_observe(monkeypatch):
    events=[]
    class FakeGovernor:
        def __init__(self,*a,**k):
            events.append("init")
        def reserve(self,path,params,*,peer_uid,request_id):
            events.append(("reserve",peer_uid,path,request_id))
        def observe(self,request_id,status,headers):
            events.append(("observe",status,request_id))
        def poison(self):
            events.append("poison")
    monkeypatch.setenv(hook.MODE_ENV,"governed")
    monkeypatch.setattr(hook,"LockedIPGovernor",FakeGovernor)
    s=FakeSession()
    original_get=s.get
    def actual(*a,**k):
        events.append("HTTP_SEND")
        return original_get(*a,**k)
    s.get=actual
    guarded=hook.guarded_public_session(s,fixed_owner_uid=979)
    r=guarded.get(MARKET_DATA_ORIGIN+"/api/v3/klines",**kwargs())
    assert r.status_code==200
    assert events[0]=="init"
    assert events[1][0:3]==("reserve",979,"/api/v3/klines")
    assert events[2]=="HTTP_SEND"
    assert events[3][0]=="observe" and events[3][1]==200
    assert events[1][3]==events[3][2]
    assert "poison" not in events


def test_governed_uncertain_send_poisons_without_retry(monkeypatch):
    events=[]
    class FakeGovernor:
        def __init__(self,*a,**k):pass
        def reserve(self,*a,**kw):events.append("reserve")
        def poison(self):events.append("poison")
    monkeypatch.setenv(hook.MODE_ENV,"governed")
    monkeypatch.setattr(hook,"LockedIPGovernor",FakeGovernor)
    s=FakeSession()
    def failure(*a,**kw):
        events.append("HTTP_ATTEMPT")
        raise OSError("offline upstream")
    s.get=failure
    hook.guarded_public_session(s,fixed_owner_uid=978)
    with pytest.raises(OSError):
        s.get(MARKET_DATA_ORIGIN+"/api/v3/klines",**kwargs())
    assert events==["reserve","HTTP_ATTEMPT","poison"]


def test_unknown_mode_or_private_or_redirect_fail_before_http(monkeypatch):
    monkeypatch.setenv(hook.MODE_ENV,"disabled-but-not-approved")
    with pytest.raises(MarketOnlyRejected):
        hook.guarded_public_session(FakeSession(),fixed_owner_uid=979)
    monkeypatch.setenv(hook.MODE_ENV,"governed")
    class FakeGov:
        def __init__(self,*a,**kw):pass
        def reserve(self,*a,**kw): pytest.fail("unexpected reservation")
    monkeypatch.setattr(hook,"LockedIPGovernor",FakeGov)
    s=hook.guarded_public_session(FakeSession(),fixed_owner_uid=978)
    for url in (MARKET_DATA_ORIGIN+"/api/v3/order",
                MARKET_DATA_ORIGIN+"/api/v3/klines?signature=abc",
                "http://evil.test/api/v3/klines"):
        with pytest.raises(MarketOnlyRejected):
            s.get(url,**kwargs())
    assert not s.sent
