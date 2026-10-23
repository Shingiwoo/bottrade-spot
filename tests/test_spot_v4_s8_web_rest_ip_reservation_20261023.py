"""Four focused offline checks; no requests to Binance."""
from pathlib import Path

import pytest
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_web_rest_ip_weight_v1 import web_rest_weight
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import (
    GovernorDenied, LockedIPGovernor, OWNERS,
)
from test_spot_v4_s8_real_ip_governor_core_20261023 import example_policy, INFO, HEAD, T


def test_actual_web_endpoints_weight_and_no_extra_uds_peers():
    assert web_rest_weight("https://api.binance.com/api/v3/exchangeInfo")==("/api/v3/exchangeInfo",20)
    assert web_rest_weight("https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=15m&limit=100")[1]==2
    assert web_rest_weight("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT&symbolStatus=TRADING")[1]==2
    assert web_rest_weight("https://data-api.binance.vision/api/v3/ticker/price")[1]==4
    assert 0 not in OWNERS


@pytest.mark.parametrize("url",[
    "https://api.binance.com/api/v3/order?symbol=BTCUSDT",
    "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT&timestamp=1",
    "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT&symbol=ETHUSDT",
    "https://evil.com/api/v3/ticker/price",
    "http://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=15m&limit=100",
])
def test_unapproved_web_routes_denied_without_market_request(url):
    with pytest.raises(MarketOnlyRejected):
        web_rest_weight(url)


def test_four_owner_reservations_share_one_durable_ledger(tmp_path,monkeypatch):
    root=tmp_path/"ledger"
    root.mkdir(mode=0o700)
    p=tmp_path/"policy.json"
    import json
    p.write_text(json.dumps(example_policy()));p.chmod(0o644)
    g=LockedIPGovernor(root,p)
    g.bootstrap(INFO,HEAD,now=T)
    monkeypatch.setattr("screener_v33.spot_v4.s8_real_ip_governor_core_v1._is_verified_web_process",
                        lambda pid,uid: pid==12345 and uid==0)
    assert g.reserve_web("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT",
                         peer_pid=12345,peer_uid=0,request_id="web-request-001",now=T+1)==2
    assert g.reserve("/api/v3/klines",{"symbol":"BTCUSDT","interval":"15m","limit":"100"},
                     peer_uid=979,request_id="bs-request-001",now=T+2)==2
    state=json.loads((root/"quota.json").read_text())
    assert state["owner_reserved"]["WEB_REST"]==2
    assert state["owner_reserved"]["BS"]==2
    assert state["reserved_total"]==4


def test_web_peer_identity_missing_is_fail_closed(tmp_path,monkeypatch):
    root=tmp_path/"ledger"; root.mkdir(mode=0o700)
    p=tmp_path/"policy.json";p.write_text("{}");p.chmod(0o644)
    # Negative identity must be rejected BEFORE touching an untrusted ledger.
    monkeypatch.setattr("screener_v33.spot_v4.s8_real_ip_governor_core_v1._is_verified_web_process",
                        lambda pid,uid: False)
    fake=object.__new__(LockedIPGovernor)
    with pytest.raises(GovernorDenied,match="untrusted Web REST"):
        fake.reserve_web("https://api.binance.com/api/v3/ticker/price",
                         peer_pid=12345,peer_uid=0,request_id="web-request-002",now=T+1)
    assert not list(root.iterdir())
