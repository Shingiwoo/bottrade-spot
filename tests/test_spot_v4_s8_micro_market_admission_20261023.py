import json
import pytest
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_micro_market_admission_v1 import estimated_cycle_weight, handle_offline_micro_packet

class FakeQuota:
    def __init__(self, deny=False):
        self.deny=deny
        self.calls=[]
        self.observed=[]
        self.poisoned=False
    def reserve(self,path,params,*,peer_uid):
        if self.deny: raise MarketOnlyRejected("capacity denied")
        assert peer_uid==980
        self.calls.append(path)
        if path.endswith("exchangeInfo"): return 20
        if path.endswith("/24hr"): return 80
        return min(4*len(json.loads(params["symbols"])),200)
    def observe(self,status,headers):
        self.observed.append(status)
        if status!=200 or "X-MBX-USED-WEIGHT-1M" not in headers:
            raise MarketOnlyRejected("global IP receipt missing")
    def poison(self):self.poisoned=True

def packet(path="/api/v3/ticker",params=None):
    if params is None:params={"symbols":'["BTCUSDT","ETHUSDT"]',"windowSize":"1m","type":"FULL"}
    return json.dumps({"method":"GET","path":path,"params":params}).encode()

def success(path,params):
    return [{"symbol":"BTCUSDT"}],200,{"X-MBX-USED-WEIGHT-1M":"180"}

def test_weight_407():
    estimate=estimated_cycle_weight(407)
    assert (estimate.rolling_batches,estimate.rolling_weight,estimate.total_weight)==(5,828,928)
    assert not estimate.production_admitted

@pytest.mark.parametrize("count",[0,-1,2001,True,"407",407.5])
def test_reject_unbounded(count):
    with pytest.raises(MarketOnlyRejected):estimated_cycle_weight(count)

def test_without_shared_ip_gate_no_send():
    assert not handle_offline_micro_packet(packet(),kernel_peer_uid=980,
        shared_ip_budget=None,fetch=lambda *_:pytest.fail("never call"))["ok"]

@pytest.mark.parametrize("uid",[0,977,978,979,-1,True,"980"])
def test_only_kernel_uid980(uid):
    assert not handle_offline_micro_packet(packet(),kernel_peer_uid=uid,
        shared_ip_budget=FakeQuota(),fetch=lambda *_:pytest.fail("never call"))["ok"]

@pytest.mark.parametrize("path,params",[
    ("/api/v3/klines",{"symbol":"BTCUSDT","interval":"1m"}),
    ("/api/v3/aggTrades",{"symbol":"BTCUSDT"}),
    ("/api/v3/ticker",{"symbols":'["BTCUSDT"]',"windowSize":"1h","type":"FULL"}),
    ("/api/v3/ticker",{"symbols":'["BTCUSDT"]',"windowSize":"1m","type":"MINI"}),
    ("/api/v3/ticker/24hr",{"symbol":"BTCUSDT"}),
    ("/api/v3/exchangeInfo",{}),
])
def test_no_unreviewed_micro_market_paths(path,params):
    q=FakeQuota()
    assert not handle_offline_micro_packet(packet(path,params),kernel_peer_uid=980,
        shared_ip_budget=q,fetch=lambda *_:pytest.fail("never call"))["ok"]
    assert not q.calls

def test_quota_rejection_has_no_market_fetch():
    assert not handle_offline_micro_packet(packet(),kernel_peer_uid=980,
        shared_ip_budget=FakeQuota(deny=True),fetch=lambda *_:pytest.fail("never call"))["ok"]

def test_fake_quota_reconciled_success():
    q=FakeQuota()
    assert handle_offline_micro_packet(packet(),kernel_peer_uid=980,
        shared_ip_budget=q,fetch=success)["ok"]
    assert q.observed==[200] and not q.poisoned

@pytest.mark.parametrize("status,headers",[(429,{}),(418,{}),(503,{}),(200,{})])
def test_bad_upstream_poison(status,headers):
    q=FakeQuota()
    assert not handle_offline_micro_packet(packet(),kernel_peer_uid=980,
        shared_ip_budget=q,fetch=lambda *_:([],status,headers))["ok"]
    assert q.poisoned

def test_mismatched_reservation_poison():
    class WrongQuota(FakeQuota):
        def reserve(self,*a,**kw):return 0
    q=WrongQuota()
    assert not handle_offline_micro_packet(packet(),kernel_peer_uid=980,
        shared_ip_budget=q,fetch=lambda *_:pytest.fail("never call"))["ok"]
    assert q.poisoned

def test_101_rolling_symbols_never_fetch():
    q=FakeQuota()
    values=[f"ASSET{i}USDT" for i in range(101)]
    p={"symbols":json.dumps(values),"windowSize":"1m","type":"FULL"}
    v=handle_offline_micro_packet(packet(params=p),kernel_peer_uid=980,
        shared_ip_budget=q,fetch=lambda *_:pytest.fail("never call"))
    assert v["ok"] is False and not q.calls

def test_duplicate_symbol_never_fetch():
    q=FakeQuota()
    p={"symbols":'["BTCUSDT","BTCUSDT"]',"windowSize":"1m","type":"FULL"}
    v=handle_offline_micro_packet(packet(params=p),kernel_peer_uid=980,
        shared_ip_budget=q,fetch=lambda *_:pytest.fail("never call"))
    assert v["ok"] is False and not q.calls
