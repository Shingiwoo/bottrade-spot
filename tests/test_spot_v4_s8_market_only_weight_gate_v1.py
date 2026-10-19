"""Offline S8 sender weight tests: no network or Binance calls."""
from __future__ import annotations
import json
import time
from concurrent.futures import ThreadPoolExecutor
import pytest
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_market_only_weight_gate_v1 import (
 S8SpotWeightGate, endpoint_weight, dynamic_minute_limit, used_header,
)

def guard(*,used=100,cap=80):
 return S8SpotWeightGate(limit=1000,used=used,observed_at=time.time(),
                         peer_uid=991,cap_percent=cap)

def test_weighted_endpoint_parameters():
 assert endpoint_weight("/api/v3/exchangeInfo",{})==20
 assert endpoint_weight("/api/v3/aggTrades",{"symbol":"BTCUSDT"})==4
 assert endpoint_weight("/api/v3/klines",{"symbol":"BTCUSDT"})==2
 assert endpoint_weight("/api/v3/ticker",{"symbol":"BTCUSDT"})==4
 assert endpoint_weight("/api/v3/ticker/24hr",{})==80
 assert endpoint_weight("/api/v3/ticker/24hr",{"symbol":"BTCUSDT"})==2
 for n,cost in ((20,2),(21,40),(100,40)):
  p={"symbols":json.dumps([f"BTC{x:03d}USDT" for x in range(n)])}
  assert endpoint_weight("/api/v3/ticker/24hr",p)==cost
 p={"symbols":json.dumps([f"BTC{x:03d}USDT" for x in range(60)])}
 assert endpoint_weight("/api/v3/ticker",p)==200

@pytest.mark.parametrize("path,params",[
 ("/api/v3/depth",{}),("/api/v3/ticker/price",{"symbol":"BTCUSDT"}),
 ("/api/v3/order",{}),("/fapi/v1/premiumIndex",{}),
 ("/api/v3/ticker",{}),
 ("/api/v3/ticker",{"symbol":"BTCUSDT","symbols":'["BTCUSDT"]'}),
 ("/api/v3/ticker",{"symbols":'["BTCUSDT","BTCUSDT"]'}),
 ("/api/v3/ticker",{"symbols":"malformed"}),
])
def test_unapproved_or_unknown_cost_denied(path,params):
 with pytest.raises(MarketOnlyRejected):endpoint_weight(path,params)

def test_dynamic_limit_from_exchange_info_only():
 assert dynamic_minute_limit({"rateLimits":[{"rateLimitType":"REQUEST_WEIGHT",
  "interval":"MINUTE","intervalNum":1,"limit":6000}]})==6000
 for obj in (None,{},{"rateLimits":[]},{"rateLimits":[{
  "rateLimitType":"REQUEST_WEIGHT","interval":"MINUTE",
  "intervalNum":1,"limit":"6000"}]}):
  with pytest.raises(MarketOnlyRejected):dynamic_minute_limit(obj)

def test_ip_header_and_peer_uid_are_untrusted_by_default():
 assert used_header({"X-MBX-USED-WEIGHT-1M":"123"})==123
 for h in ({},{"X-MBX-USED-WEIGHT-1M":"bad"},
           {"X-MBX-USED-WEIGHT-1M":"-1"}):
  with pytest.raises(MarketOnlyRejected):used_header(h)
 with pytest.raises(MarketOnlyRejected):
  guard().reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=0)

def test_atomic_threaded_reservation_does_not_oversubscribe():
 x=guard(used=0,cap=1)
 def attempt(i):
  try:
   x.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=991)
   return True
  except MarketOnlyRejected:return False
 with ThreadPoolExecutor(max_workers=12) as pool:
  outcome=list(pool.map(attempt,range(75)))
 assert outcome.count(True)==5
 assert outcome.count(False)==70

def test_stale_window_rollover_and_429_halt():
 x=S8SpotWeightGate(limit=1000,used=100,observed_at=1200,peer_uid=991)
 with pytest.raises(MarketOnlyRejected):
  x.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=991,now=1213)
 with pytest.raises(MarketOnlyRejected):
  x.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=991,now=1260)
 x.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=991,now=1201)
 with pytest.raises(MarketOnlyRejected):
  x.observe(429,{"X-MBX-USED-WEIGHT-1M":"102"},now=1202)
 assert x.blocked

def test_missing_or_regressing_header_poison():
 for headers in ({},{"X-MBX-USED-WEIGHT-1M":"101"}):
  x=S8SpotWeightGate(limit=1000,used=100,observed_at=1200,peer_uid=991)
  x.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=991,now=1201)
  with pytest.raises(MarketOnlyRejected):x.observe(200,headers,now=1202)
  assert x.blocked

def test_healthy_reservation_and_uncertain_http_poison():
 x=S8SpotWeightGate(limit=1000,used=100,observed_at=1200,peer_uid=991)
 assert x.reserve("/api/v3/klines",{"symbol":"BTCUSDT"},peer_uid=991,now=1201)==2
 x.observe(200,{"X-MBX-USED-WEIGHT-1M":"110"},now=1202)
 assert not x.blocked
 x.poison()
 assert x.blocked

class FakeResponse:
 status_code=200
 headers={"Content-Type":"application/json","X-MBX-USED-WEIGHT-1M":"104"}
 def iter_content(self,chunk_size):yield b'{"ok":true}'
 def close(self):pass

class FakeSession:
 trust_env=False
 auth=None
 proxies={}
 headers={"Accept":"application/json"}
 cookies={}
 cert=None
 def __init__(self):self.calls=0
 def get(self,*args,**kwargs):
  self.calls+=1
  return FakeResponse()

def test_existing_s8_sender_reconciles_synthetic_header():
 from scripts.ops.spot_v4_s8_public_market_unix_broker_v1 import handle_untrusted_payload
 p=json.dumps({"method":"GET","path":"/api/v3/ticker",
               "params":{"symbol":"BTCUSDT"}}).encode()
 session=FakeSession()
 g=guard()
 result=handle_untrusted_payload(p,session,governor=g,peer_uid=991)
 assert result=={"ok":True,"data":{"ok":True}}
 assert session.calls==1
 assert not g.blocked

def test_s8_no_governor_never_forwards_real_http(monkeypatch):
 import requests
 from scripts.ops.spot_v4_s8_public_market_unix_broker_v1 import handle_untrusted_payload
 calls=[]
 monkeypatch.setattr(requests.Session,"get",lambda *args,**kw:calls.append(1))
 p=json.dumps({"method":"GET","path":"/api/v3/klines",
               "params":{"symbol":"BTCUSDT"}}).encode()
 with requests.Session() as session:
  result=handle_untrusted_payload(p,session)
 assert result=={"ok":False,"reason":"MARKET_ONLY_DENIED"}
 assert not calls

def test_s8_cli_without_trusted_governor_remains_default_off():
 import inspect
 from scripts.ops import spot_v4_s8_public_market_unix_broker_v1 as broker
 source=inspect.getsource(broker.run)
 assert "if governor is None:" in source
 assert "NOT approved for activation" in source
