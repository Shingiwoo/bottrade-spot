"""G1B opt-in response-only metadata: cannot infer per-owner IP request costs."""
from __future__ import annotations

from datetime import datetime, timezone
from io import StringIO
import json
from types import SimpleNamespace

import pytest
from requests.structures import CaseInsensitiveDict
from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.p2a_g1b_spot_response_telemetry_v1 import (
    ENABLED_ENV, OWNER_ENV, observe_final_response, sanitize_final_http_event,
)


def fake_client(monkeypatch, status=200, headers=None, body=None):
    class Response:
        status_code = status

        def __init__(self):
            self.headers = CaseInsensitiveDict(headers or {})
        def raise_for_status(self):
            if self.status_code >= 400:
                raise ValueError("FAKE_HTTP_ERROR")
        def json(self):
            return {"payload": "OK"} if body is None else body

    class Session:
        calls = 0
        def get(self, url, **kwargs):
            self.calls += 1
            assert url.startswith("https://api.binance.com/api/v3/")
            return Response()
    session=Session()
    c=BinancePublicClient()
    monkeypatch.setattr(c, "_session_for_thread", lambda: session)
    monkeypatch.setattr(c, "_wait_for_request_slot", lambda: None)
    return c,session


def test_disabled_by_default_even_owner_set(monkeypatch,capsys):
    monkeypatch.delenv(ENABLED_ENV,raising=False)
    monkeypatch.setenv(OWNER_ENV,"ORIGINAL_UNIFIED_BS")
    client,session=fake_client(monkeypatch,headers={"X-MBX-USED-WEIGHT-1M":"2100"})
    assert client._get_json("/api/v3/klines",{"symbol":"SECRETUSDT"})=={"payload":"OK"}
    assert session.calls==1
    assert capsys.readouterr().err==""


def test_opt_in_observes_only_final_existing_response(monkeypatch,capsys):
    monkeypatch.setenv(ENABLED_ENV,"1")
    monkeypatch.setenv(OWNER_ENV,"ORIGINAL_UNIFIED_BS")
    client,session=fake_client(monkeypatch,headers={
        "X-MBX-USED-WEIGHT-1M":"2100",
        "Authorization":"SHOULD_NOT_LOG",
        "Set-Cookie":"COOKIE_SECRET",
    })
    assert client._get_json("/api/v3/klines",{"symbol":"PRIVATEUSDT","signature":"SIGNSECRET"})=={"payload":"OK"}
    assert session.calls==1
    line=capsys.readouterr().err
    x=json.loads(line)
    assert x["endpoint_class"]=="SPOT_KLINES"
    assert x["owner_declared"]=="ORIGINAL_UNIFIED_BS"
    assert x["ip_used_weight_1m"]==2100
    assert x["internal_http_adapter_retries_visible"] is False
    assert x["owner_weight_attributable"] is False
    assert x["budget_granted"] is False
    assert x["p2a_four_coin_pilot_authorized"] is False
    assert x["decision_authority"]=="NONE"
    assert "PRIVATEUSDT" not in line and "SIGNSECRET" not in line
    assert "SHOULD_NOT_LOG" not in line and "COOKIE_SECRET" not in line
    assert "api.binance.com" not in line


def test_owner_untrusted_is_not_assigned_automatically(monkeypatch,capsys):
    monkeypatch.setenv(ENABLED_ENV,"1")
    monkeypatch.setenv(OWNER_ENV,"RANDOM_OWNER")
    client,_=fake_client(monkeypatch,headers={"X-MBX-USED-WEIGHT-1M":"200"})
    client._get_json("/api/v3/klines")
    assert json.loads(capsys.readouterr().err)["owner_declared"]=="UNATTRIBUTED"


def test_header_invalid_never_fabricates_zero():
    for v in ("", "-1","nan","9.5","1"*100,True,{},None):
        e=sanitize_final_http_event(
            path="/api/v3/depth",status=200,headers={"X-MBX-USED-WEIGHT-1M":v},
            owner="SIGNAL_DEV_PAPER",pid=123,timestamp=datetime(2026,10,19,tzinfo=timezone.utc),
        )
        assert e["ip_used_weight_1m"] is None
        assert e["weight_header_present_valid"] is False
        assert e["owner_weight_attributable"] is False
        assert e["budget_granted"] is False


def test_unknown_endpoint_and_owner_never_leak_raw_values():
    marker="https://user:secret@malicious.invalid/api/v3/secret?symbol=XYZ"
    e=sanitize_final_http_event(
        path=marker,status="bad",headers={"authorization":"TOKEN"},
        owner="OWNER_PASSWORD",pid=True,
    )
    raw=json.dumps(e)
    assert e["endpoint_class"]=="UNKNOWN_ENDPOINT"
    assert e["owner_declared"]=="UNATTRIBUTED"
    assert e["http_status"] is None
    assert e["pid"] is None
    assert marker not in raw and "OWNER_PASSWORD" not in raw and "TOKEN" not in raw


def test_429_preserves_original_exception_semantics(monkeypatch,capsys):
    monkeypatch.setenv(ENABLED_ENV,"1")
    c,ss=fake_client(monkeypatch,status=429,headers={
        "Retry-After":"125","X-MBX-USED-WEIGHT-1M":"5900"})
    with pytest.raises(RuntimeError,match="Binance rate limit HTTP 429"):
        c._get_json("/api/v3/time")
    assert ss.calls==1
    e=json.loads(capsys.readouterr().err)
    assert e["http_status"]==429
    assert e["ip_used_weight_1m"]==5900
    assert e["owner_weight_attributable"] is False


def test_metadata_sink_failure_is_nonblocking():
    class Broken:
        def write(self,_):raise OSError("disk full")
    observe_final_response(path="/api/v3/time",status=200,
       headers={"X-MBX-USED-WEIGHT-1M":"200"},
       environment={ENABLED_ENV:"1",OWNER_ENV:"ORIGINAL_UNIFIED_BS"},out=Broken())


def test_disabled_helper_does_not_touch_output():
    class Broken:
        def write(self,_):raise AssertionError("should never write")
    observe_final_response(path="/api/v3/time",status=200,headers={},
       environment={ENABLED_ENV:"0"},out=Broken())


def test_s8_uds_branch_does_not_execute_direct_http_hook(monkeypatch,capsys):
    monkeypatch.setenv(ENABLED_ENV,"1")
    monkeypatch.setenv("SPOT_V4_S8_TRUSTED_CODE_ROOT","/trusted")
    import screener_v33.spot_v4.s8_public_market_uds_client_v1 as uds
    monkeypatch.setattr(uds,"get_public_market_json",lambda path,params:{"uds":"OK"})
    client,session=fake_client(monkeypatch)
    assert client._get_json("/api/v3/klines",{"symbol":"BTCUSDT"})=={"uds":"OK"}
    assert session.calls==0
    assert capsys.readouterr().err==""
    monkeypatch.delenv("SPOT_V4_S8_TRUSTED_CODE_ROOT",raising=False)


def test_only_one_transport_call_when_log_opted_in(monkeypatch,capsys):
    monkeypatch.setenv(ENABLED_ENV,"1")
    c,s=fake_client(monkeypatch,headers={"X-MBX-USED-WEIGHT-1M":"1"})
    for _ in range(3):
        c._get_json("/api/v3/time")
    assert s.calls==3
    assert len(capsys.readouterr().err.strip().splitlines())==3
