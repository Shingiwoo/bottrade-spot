"""Three offline checks for Web's exclusive, PID-bound unified socket path."""
import os
from urllib.request import Request
import pytest

from spot_v4_web import g1b_governed_rest_uds_client_v1 as uds
from spot_v4_web import g1b_spot_rest_sender_telemetry_v1 as sender


def test_unified_pid_requires_actual_systemd_active_mainpid(monkeypatch):
    class Result:
        def __init__(self, stdout):self.stdout=stdout
    monkeypatch.setattr(uds.subprocess,"run",lambda *a,**k: Result("MainPID=110\nActiveState=active\n"))
    assert uds._unified_gateway_pid_verified(110)
    assert not uds._unified_gateway_pid_verified(111)
    monkeypatch.setattr(uds.subprocess,"run",lambda *a,**k: Result("MainPID=110\nActiveState=failed\n"))
    assert not uds._unified_gateway_pid_verified(110)


def test_unified_mode_missing_socket_never_calls_direct_http(monkeypatch):
    request=Request("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT")
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_TRANSPORT","governed_uds_unified")
    monkeypatch.setattr(uds,"UNIFIED_SOCKET","/run/never-exists-g1b-unified-00001.sock")
    def forbidden(*a,**kw):pytest.fail("BYPASS TO DIRECT HTTP")
    with pytest.raises(uds.WebGovernorUnavailable):
        sender.observed_public_urlopen(request,timeout=3,opener=forbidden)


def test_original_direct_mode_preserves_original_opener(monkeypatch):
    request=Request("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT")
    monkeypatch.setenv("SPOT_V4_G1B_WEB_REST_TRANSPORT","direct")
    monkeypatch.setattr(sender,"_check_local_rest_admission",lambda:None)
    class Response:
        status=200
        code=200
        headers={"X-MBX-USED-WEIGHT-1M":"2"}
    response=Response()
    seen=[]
    def original(*args,**kwargs):
        seen.append(1)
        return response
    assert sender.observed_public_urlopen(request,timeout=3,opener=original) is response
    assert seen==[1]
