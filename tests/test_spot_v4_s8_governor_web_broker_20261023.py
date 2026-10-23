"""Four strict offline tests; no Binance request or live quota authority."""
from pathlib import Path

import pytest
from scripts.ops import spot_v4_s8_governed_web_broker_v1 as broker


def test_no_root_owner_attestation_never_sends(monkeypatch):
    monkeypatch.setattr(broker,"_is_verified_web_process",lambda pid,uid:pid==12345 and uid==0)
    monkeypatch.setattr(broker,"ATTESTATION",Path("/unavailable/g1b/web.json"))
    monkeypatch.setattr(broker,"ROOT",Path("/unavailable/g1b/ledger"))
    assert broker.governed_dispatch(
        b'{"method":"GET","path":"/api/v3/ticker/price","params":{"symbol":"BTCUSDT"}}',
        peer_pid=12345,peer_uid=0,
        session_factory=lambda:pytest.fail("NO_BINANCE_SEND"))==broker.HOLD


def test_nonweb_root_and_nonroot_rejected_without_packet_read(monkeypatch):
    monkeypatch.setattr(broker,"_is_verified_web_process",lambda pid,uid:False)
    for uid,pid in [(0,1),(978,12345),(979,12345),(980,12345)]:
        assert broker.governed_dispatch(
            b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{}}',
            peer_pid=pid,peer_uid=uid,
            session_factory=lambda:pytest.fail("NO_SEND"))==broker.HOLD


def test_route_validation_refuses_private_and_extra_query():
    for packet in [
        b'{"method":"GET","path":"/api/v3/order","params":{}}',
        b'{"method":"POST","path":"/api/v3/klines","params":{}}',
        b'{"method":"GET","path":"/api/v3/ticker/price","params":{"symbol":"BTCUSDT","signature":"abc"}}',
        b'{"method":"GET","path":"/api/v3/klines","params":{"symbol":"BTCUSDT"}}',
    ]:
        with pytest.raises((ValueError,Exception)):
            broker.web_frame(packet)


def test_service_strict_no_network_no_writable_state_no_trigger():
    unit=(Path(__file__).parents[1] /
          "ops/systemd/sonar-s8-delegation/spot-v4-s8-governor-web-hold.service").read_text()
    assert "User=spotv4market" in unit and "Group=spotv4market" in unit
    assert "PrivateNetwork=yes" in unit and "RestrictAddressFamilies=AF_UNIX" in unit
    assert "IPAddressDeny=any" in unit and "ProtectSystem=strict" in unit
    assert "CapabilityBoundingSet=" in unit and "NoNewPrivileges=yes" in unit
    assert "ReadWritePaths=" not in unit and "OnSuccess=" not in unit
    assert "[Timer]" not in unit and "Restart=no" in unit
