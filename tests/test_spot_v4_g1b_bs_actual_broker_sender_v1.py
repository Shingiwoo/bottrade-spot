"""Mock-only original BS broker actual send observation; no Binance calls."""
from email.message import Message
from io import StringIO
import importlib
import json
import threading
import contextlib
from unittest.mock import patch

import requests

from screener_v33.spot_v4.s8_public_market_sender_receipts_v1 import (
    MODEL, observe_sender_response, sanitized_response,
)
from scripts.ops import spot_v4_s8_public_market_bs_singleflight_v1 as broker


def _packet(path="/api/v3/klines"):
    return json.dumps({"method":"GET","path":path,"params":{"symbol":"PRIVATEUSDT"} if path!="/api/v3/exchangeInfo" else {}}).encode()


def test_exact_once_callback_on_real_broker_fetch_stub_no_duplicate_requests(monkeypatch):
    seen=[]
    headers=Message()
    headers["Content-Type"]="application/json"
    headers["X-MBX-USED-WEIGHT-1M"]="221"
    headers["X-MBX-USED-WEIGHT-10S"]="10"
    class Response:
        status_code=200
        def __init__(self): self.headers=headers
        def iter_content(self,chunk_size): return iter([b'{"ok":true}'])
        def close(self): pass
    class Session:
        trust_env=False
        auth=None
        proxies={}
        cert=None
        cookies={}
        headers={"Accept":"application/json"}
        def get(self,url,*,params,headers,allow_redirects,verify,timeout,stream):
            seen.append((url,dict(params)))
            return Response()
        def close(self): pass
    stdout=StringIO()
    with patch("screener_v33.spot_v4.s8_public_market_sender_receipts_v1.sys.stderr",stdout):
        result=broker.handle_packet(_packet(),broker.ExchangeInfoSingleflight(),lambda:Session())
    assert result=={"ok":True,"data":{"ok":True}}
    assert len(seen)==1
    assert seen[0][0]=="https://data-api.binance.vision/api/v3/klines"
    out=stdout.getvalue()
    assert out.count(MODEL)==2  # prefix and model data field
    assert "PRIVATEUSDT" not in out
    assert "221" in out
    assert "10s" in out
    event=json.loads(out.split(MODEL+" ",1)[1])
    assert event["owner"]=="UNIFIED_BS_PUBLIC_BROKER"
    assert event["owner_only_usage_attributable"] is False
    assert event["live_quota_governor"] is False


def test_429_rate_limit_observed_before_unchanged_market_denial(monkeypatch):
    seen=[]
    headers=Message()
    headers["Content-Type"]="application/json"
    headers["X-MBX-USED-WEIGHT-1M"]="5400"
    headers["Retry-After"]="17"
    class Response:
        status_code=429
        def __init__(self):self.headers=headers
        def iter_content(self,chunk_size):raise AssertionError("bad status cannot read body")
        def close(self): pass
    class Session:
        trust_env=False
        auth=None
        proxies={}
        cert=None
        cookies={}
        headers={"Accept":"application/json"}
        def get(self,*args,**kwargs):
            seen.append(1)
            return Response()
        def close(self):pass
    stderr=StringIO()
    with patch("screener_v33.spot_v4.s8_public_market_sender_receipts_v1.sys.stderr",stderr):
        result=broker.handle_packet(_packet(),broker.ExchangeInfoSingleflight(),lambda:Session())
    assert result=={"ok":False,"reason":"MARKET_ONLY_DENIED"}
    assert seen==[1]
    record=json.loads(stderr.getvalue().split(MODEL+" ",1)[1])
    assert record["http_status"]==429
    assert record["retry_after_seconds"]==17


def test_secrets_and_untrusted_headers_never_logged():
    headers=Message()
    headers["X-MBX-USED-WEIGHT-1M"]="NO_AUTH_TOKEN"
    headers["X-PRIVATE-SESSION"]="VERY_SECRET"
    e=sanitized_response("/api/v3/exchangeInfo",418,headers)
    assert e["used_weight_intervals"]=={}
    assert "VERY_SECRET" not in json.dumps(e)
    assert "NO_AUTH_TOKEN" not in json.dumps(e)
    assert e["retry_after_seconds"] is None


def test_logging_failure_does_not_fail_fetch(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_BS_SENDER_TELEMETRY","1")
    class Block:
        def write(self,_v): raise OSError("unavailable")
        def flush(self): pass
    with patch("screener_v33.spot_v4.s8_public_market_sender_receipts_v1.sys.stderr",Block()):
        assert observe_sender_response("/api/v3/exchangeInfo",200,{"X-MBX-USED-WEIGHT-1M":"1"}) is None


def test_off_switch_no_logging(monkeypatch):
    monkeypatch.setenv("SPOT_V4_G1B_BS_SENDER_TELEMETRY","0")
    out=StringIO()
    with patch("screener_v33.spot_v4.s8_public_market_sender_receipts_v1.sys.stderr",out):
        observe_sender_response("/api/v3/klines",200,{})
    assert out.getvalue()==""
