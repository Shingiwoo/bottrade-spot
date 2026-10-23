"""Five focused synthetic acceptance checks. No actual Binance network."""
import base64
import json
from pathlib import Path
import pytest
from urllib.request import Request

from scripts.ops import spot_v4_s8_g1b_unified_market_egress_gateway_v1 as gateway
from scripts.ops import spot_v4_s8_g1b_unified_uds_session_v1 as client
from scripts.ops import spot_v4_s8_g1b_governed_session_v1 as wrapper


def test_nonpeer_denied_before_ledger_or_network(monkeypatch):
    monkeypatch.setattr(gateway,"verified_peer",lambda pid,uid,gid:None)
    assert gateway.dispatch(b'{"method":"GET","path":"/api/v3/klines","params":{}}',
                            pid=100,uid=977,gid=973,sender_factory=lambda:pytest.fail("NETWORK"))==gateway.HOLD


def test_owner_valid_paths_validate_and_private_denied():
    x=b'{"method":"GET","path":"/api/v3/klines","params":{"symbol":"BTCUSDT","interval":"15m","limit":"100"}}'
    assert gateway.validate_frame(x,"BS")[0]=="/api/v3/klines"
    for p in (b'{"method":"GET","path":"/api/v3/order","params":{}}',
              b'{"method":"POST","path":"/api/v3/klines","params":{}}'):
        with pytest.raises(Exception): gateway.validate_frame(p,"PAPER")


def test_governed_uds_mode_socket_absent_never_calls_original_http(monkeypatch):
    import requests
    monkeypatch.setenv(wrapper.MODE_ENV,"governed_uds")
    monkeypatch.setattr(client,"SOCKET_PATH","/tmp/g1b-nonexistent-market-uds-134243.socket")
    s=requests.Session()
    def network(*a,**kw):pytest.fail("DIRECT_GET_MUST_NOT_BE_CALLED")
    s.get=network
    wrapped=wrapper.guarded_public_session(s,fixed_owner_uid=979)
    with pytest.raises(Exception):
        wrapped.get("https://data-api.binance.vision/api/v3/klines",
                    params={"symbol":"BTCUSDT","interval":"15m","limit":"100"},
                    headers={"Accept":"application/json"},
                    allow_redirects=False,verify=True,timeout=(3,8),stream=True)


def test_complete_real_ordered_reserve_send_observe_with_mocked_binance(monkeypatch):
    events=[]
    monkeypatch.setattr(gateway,"verified_peer",lambda *args:("BS",979))
    class Gov:
        def __init__(self,*a,**kw):events.append("GOV")
        def reserve(self,path,params,peer_uid,request_id):
            assert peer_uid==979
            events.append(("RESERVE",request_id))
        def observe(self,id,status,headers):
            assert status==200
            events.append(("OBSERVE",id))
        def poison(self,**kwargs):events.append("POISON")
    monkeypatch.setattr(gateway,"LockedIPGovernor",Gov)
    class Resp:
        status_code=200
        headers={"Content-Type":"application/json","X-MBX-USED-WEIGHT-1M":"11"}
        def iter_content(self,chunk_size=0):
            yield b'{"symbol":"BTCUSDT"}'
        def close(self):pass
    class Session:
        def get(self,*a,**kw):
            events.append("HTTP_GET");return Resp()
        def close(self):pass
    frame=b'{"method":"GET","path":"/api/v3/klines","params":{"symbol":"BTCUSDT","interval":"15m","limit":"100"}}'
    out=gateway.dispatch(frame,pid=123,uid=977,gid=973,sender_factory=lambda:Session())
    assert out["status"]==200
    assert json.loads(base64.b64decode(out["body"]))["symbol"]=="BTCUSDT"
    assert [x[0] if isinstance(x,tuple) else x for x in events]==[
        "GOV","RESERVE","HTTP_GET","OBSERVE"]
    assert events[1][1]==events[3][1]


def test_static_gateway_has_no_egress_no_timer_and_no_ledger_write():
    unit=(Path(__file__).parents[1]/
          "ops/systemd/sonar-s8-delegation/spot-v4-s8-global-market-egress-hold.service").read_text()
    for x in ("PrivateNetwork=yes","RestrictAddressFamilies=AF_UNIX",
              "IPAddressDeny=any","NoNewPrivileges=yes","ProtectSystem=strict",
              "Restart=no"):
        assert x in unit
    assert "ReadWritePaths=" not in unit
    assert "[Timer]" not in unit and "OnSuccess=" not in unit
