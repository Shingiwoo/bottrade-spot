"""Four focused no-network acceptance checks for explicit real minute probe."""
import json
import pytest
from pathlib import Path
from scripts.ops import spot_v4_s8_g1b_singleflight_minute_heartbeat_v1 as hb


def test_exact_fixed_exchangeinfo_without_private_or_arbitrary_query():
    assert hb.MAX_REPLY == 16 * 1024 * 1024 + 2048
    assert hb.FRAME == b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{"symbol":"BTCUSDT"}}\n'
    assert b"signature" not in hb.FRAME and b"apiKey" not in hb.FRAME


def test_bounded_real_exchangeinfo_reply_and_denied_server():
    good={"ok":True,"data":{"rateLimits":[{"rateLimitType":"REQUEST_WEIGHT",
      "interval":"MINUTE","intervalNum":1,"limit":6000}],"symbols":[{},{}]}}
    assert hb.validate_reply(json.dumps(good).encode()+b"\n")==(6000,2)
    with pytest.raises(hb.HeartbeatDenied,match="MARKET_ONLY_DENIED"):
        hb.validate_reply(b'{"ok":false,"reason":"MARKET_ONLY_DENIED"}\n')
    good["data"]["rateLimits"][0]["limit"]=0
    with pytest.raises(hb.HeartbeatDenied,match="DYNAMIC_LIMIT"):
        hb.validate_reply(json.dumps(good).encode()+b"\n")


def test_default_hold_must_not_even_open_unix_socket(monkeypatch):
    monkeypatch.delenv(hb.MODE_ENV,raising=False)
    monkeypatch.setattr(hb.socket,"socket",lambda *_args,**_kw:pytest.fail("SOCKET_OPENED"))
    with pytest.raises(hb.HeartbeatDenied,match="NOT_ACTIVATED"):
        hb.heartbeat()


def test_real_pid_gate_and_offline_unit_spec(monkeypatch):
    class Result:
        stdout="MainPID=888\nActiveState=active\nPrivateNetwork=yes\nEnvironment=SPOT_V4_G1B_PUBLIC_SENDER_MODE=governed_uds\n"
    monkeypatch.setenv(hb.MODE_ENV,"governed")
    monkeypatch.setattr(hb.subprocess,"run",lambda *args,**kwargs:Result())
    assert hb.verified_broker(888,977,973)
    assert not hb.verified_broker(889,977,973)
    assert not hb.verified_broker(888,0,973)
    root=Path(__file__).parents[1]/"ops/systemd/sonar-s8-delegation"
    unit=(root/"spot-v4-s8-g1b-minute-heartbeat.service").read_text()
    timer=(root/"spot-v4-s8-g1b-minute-heartbeat.timer").read_text()
    for prop in ("User=spotv4bs","PrivateNetwork=yes",
                 "RestrictAddressFamilies=AF_UNIX","IPAddressDeny=any",
                 "SPOT_V4_G1B_MINUTE_HEARTBEAT=hold"):
        assert prop in unit
    assert "OnCalendar=*-*-* *:*:02" in timer and "Persistent=false" in timer
