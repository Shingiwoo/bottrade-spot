"""No real network: preserve original public-only UDS contract."""
from pathlib import Path
import json
import pytest
from scripts.ops import spot_v4_s8_micro_market_dev_broker_v1 as micro
from scripts.ops.spot_v4_s8_public_market_bs_singleflight_v1 import (
    handle_packet, ExchangeInfoSingleflight
)


def test_only_kernel_peer_uid980_gid974_and_bounded_frame_allowed():
    request=b'{"method":"GET","path":"/api/v3/ticker/24hr","params":{}}\n'
    assert micro.authorized(980,974,request)
    assert not micro.authorized(979,974,request)
    assert not micro.authorized(980,973,request)
    assert not micro.authorized(980,974,b"x"*(micro.MAX_PACKET_BYTES+1)+b"\n")
    assert not micro.authorized(980,974,request[:-1])


def test_original_market_only_parser_rejects_private_trade_paths():
    for path,method in [
        ("/api/v3/order","POST"),
        ("/api/v3/account","GET"),
        ("/fapi/v1/order","POST"),
    ]:
        answer=handle_packet(json.dumps(
            {"method":method,"path":path,"params":{}}
        ).encode(),ExchangeInfoSingleflight(),
        session_factory=lambda:pytest.fail("FORBIDDEN_BINANCE_GET"))
        assert answer.get("ok") is False


def test_existing_24hr_public_market_uses_unmodified_provider():
    class Resp:
        status_code=200
        headers={"Content-Type":"application/json","X-MBX-USED-WEIGHT-1M":"25"}
        def iter_content(self,**kwargs):
            yield b'[{"symbol":"BTCUSDT","priceChangePercent":"1.0"}]'
        def close(self):pass
    class Session:
        trust_env=False
        auth=None
        proxies={}
        cert=None
        cookies={}
        headers={"Accept":"application/json"}
        def get(self,url,*,params,**kwargs):
            assert url.endswith("/api/v3/ticker/24hr")
            assert params=={}
            return Resp()
        def close(self):pass
    packet={"method":"GET","path":"/api/v3/ticker/24hr","params":{}}
    answer=handle_packet(json.dumps(packet).encode(),ExchangeInfoSingleflight(),
                         session_factory=Session)
    assert answer["ok"] is True
    assert answer["data"][0]["symbol"]=="BTCUSDT"


def test_existing_public_rolling_window_1m_validation():
    from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import public_request_path
    params={"symbols":'["BTCUSDT"]',"windowSize":"1m","type":"FULL"}
    path,normalized=public_request_path(
        {"method":"GET","path":"/api/v3/ticker","params":params})
    assert path=="/api/v3/ticker"
    assert normalized["windowSize"]=="1m"


def test_micro_public_broker_unit_has_no_privileged_order_paths():
    src=Path(__file__).parents[1]
    conf=(src/"ops/systemd/development/99-micro-dev-market-data-only-20261024.conf").read_text()
    assert "SPOT_V4_G1B_PUBLIC_SENDER_MODE=direct" in conf
    assert "PrivateNetwork=no" in conf
    assert "CapabilityBoundingSet=" in conf and "NoNewPrivileges=yes" in conf
    assert "RELEASE_SHA" in conf
    assert "User=" not in conf and "Group=" not in conf
    assert "/api/v3/order" not in conf


def test_micro_worker_original_uid980_remains_networkless_and_period_bounded():
    root=Path(__file__).parents[1]
    s=(root/"ops/systemd/development/spot-v4-dev-micro-uid980.service").read_text()
    timer=(root/"ops/systemd/development/spot-v4-dev-micro-uid980.timer").read_text()
    assert "User=spotv4micro" in s and "Group=spotv4micro" in s
    assert "PrivateNetwork=yes" in s and "RestrictAddressFamilies=AF_UNIX" in s
    assert "IPAddressDeny=any" in s and "CapabilityBoundingSet=" in s
    assert "spot_v4_s8_micro_delegated_worker_v1" in s
    assert "OnUnitActiveSec=300s" in timer
    assert "Persistent=false" in timer
