"""Four focused tests only. No Binance network and no live policy."""
import json
import pytest

from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import GovernorDenied
from scripts.ops import spot_v4_s8_g1b_unified_market_egress_gateway_v1 as gateway
from test_spot_v4_s8_real_ip_governor_core_20261023 import (
    gov, T, INFO, HEAD, PATH, params, example_policy,
)


@pytest.fixture
def initial(tmp_path):
    root=tmp_path/"ledger";root.mkdir(mode=0o700)
    attestation=tmp_path/"synthetic.policy"
    attestation.write_text(json.dumps(example_policy()))
    attestation.chmod(0o644)
    return gov(root,attestation),root,attestation


def test_one_real_first_minute_proof_retains_spent_control_weight(initial):
    governor,root,_=initial
    governor.begin_initial_probe(peer_uid=979,request_id="first-auth-0001",now=T)
    with pytest.raises(OSError):
        governor.reserve(PATH,params(),peer_uid=978,request_id="regular-0001",now=T+1)
    governor.complete_initial_probe("first-auth-0001",INFO,HEAD,status=200,now=T+2)
    state=json.loads((root/"quota.json").read_text())
    assert state["minute"]==int(T//60)
    assert state["bootstrap_used"]==40
    assert state["reserved_total"]==20
    assert state["owner_reserved"]["BS"]==20
    assert state["seen_ids"]==["first-auth-0001"]
    assert governor.reserve(PATH,params(),peer_uid=978,
                            request_id="regular-0002",now=T+3)==8


def test_duplicate_wrong_owner_and_legacy_reseed_denied(initial):
    g,root,policy=initial
    for owner in (0,977,978,980,True):
        with pytest.raises(GovernorDenied):
            g.begin_initial_probe(peer_uid=owner,request_id="first-auth-0002",now=T)
    g.begin_initial_probe(peer_uid=979,request_id="first-auth-0002",now=T)
    restarted=gov(root,policy)
    with pytest.raises(GovernorDenied):
        restarted.begin_initial_probe(peer_uid=979,request_id="first-auth-0003",now=T+1)
    with pytest.raises(GovernorDenied):
        restarted.bootstrap(INFO,HEAD,now=T+1)
    assert not (root/"quota.json").exists()


def test_corrupt_real_response_is_permanent_hold(initial):
    g,root,_=initial
    g.begin_initial_probe(peer_uid=979,request_id="first-auth-0004",now=T)
    with pytest.raises(Exception):
        g.complete_initial_probe("first-auth-0004",INFO,{},status=200,now=T+1)
    assert (root/"initial-probe.intent").exists()
    assert not (root/"quota.json").exists()
    with pytest.raises(GovernorDenied):
        g.begin_initial_probe(peer_uid=979,request_id="first-auth-0005",now=T+2)
    with pytest.raises(GovernorDenied):
        g.complete_initial_probe("first-auth-0004",INFO,HEAD,status=200,now=T+61)


def test_real_gateway_one_initial_probe_one_get_one_commit(monkeypatch):
    events=[]
    monkeypatch.setattr(gateway,"verified_peer",lambda *args:("BS",979))
    class FakeGov:
        def __init__(self,*args,**kw):events.append("INIT")
        def reserve(self,*args,**kw):
            events.append("RESERVE");raise FileNotFoundError("no quota")
        def begin_initial_probe(self,**kw):
            events.append(("PERSIST_INTENT",kw["request_id"]))
        def complete_initial_probe(self,request_id,body,header,*,status):
            assert body["rateLimits"][0]["limit"]==6000
            events.append(("COMMIT_REAL_RECEIPT",request_id,status))
        def poison(self,**kw):events.append("POISON")
    monkeypatch.setattr(gateway,"LockedIPGovernor",FakeGov)
    class Resp:
        status_code=200
        headers={"Content-Type":"application/json","X-MBX-USED-WEIGHT-1M":"40"}
        def iter_content(self,chunk_size=0):
            yield json.dumps(INFO).encode()
        def close(self):pass
    class Session:
        def get(self,*a,**kw):
            events.append("SINGLE_HTTP_GET");return Resp()
        def close(self):pass
    packet=b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{"symbol":"BTCUSDT"}}'
    response=gateway.dispatch(packet,pid=123,uid=977,gid=973,
                              sender_factory=lambda:Session())
    assert response["status"]==200
    assert [item[0] if isinstance(item,tuple) else item for item in events]==[
        "INIT","RESERVE","PERSIST_INTENT","SINGLE_HTTP_GET","COMMIT_REAL_RECEIPT"]
    assert events[2][1]==events[4][1]
