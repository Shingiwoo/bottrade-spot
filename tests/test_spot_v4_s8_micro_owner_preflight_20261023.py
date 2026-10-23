"""Read-only deployable negative admission milestone with offline fixtures."""
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scripts.ops import spot_v4_s8_micro_owner_preflight_v1 as probe

CLOCK=datetime(2026,10,23,2,15,tzinfo=timezone.utc)


def prepare(monkeypatch, *, id_good=True, release_good=True,
            state_good=True, socket_good=False):
    monkeypatch.setattr(probe.os,"geteuid",lambda:980 if id_good else 978)
    monkeypatch.setattr(probe.os,"getegid",lambda:974 if id_good else 973)
    monkeypatch.setattr(probe.os,"getgroups",lambda:[974] if id_good else [973])
    monkeypatch.setattr(probe,"root_owned_release",lambda _:release_good)
    monkeypatch.setattr(probe,"protected_state_passed",lambda:state_good)
    monkeypatch.setattr(probe,"micro_socket_passed",lambda:socket_good)


def test_no_market_socket_returns_hold_without_side_effect(monkeypatch):
    prepare(monkeypatch)
    data=probe.assessed_state(CLOCK,root=Path("/opt/bottrade-spot/releases/"+"a"*40+"/app"))
    assert data["status"]=="HOLD_MICRO_BROKER_NOT_APPROVED"
    assert data["new_market_requests"]==data["state_mutations"]==data["trading_mutations"]==0
    assert data["producer_admitted"] is False
    assert data["global_ip_budget_attested"] is False
    assert data["execution_effect"]=="NONE"


@pytest.mark.parametrize("which,reason",[
    ("uid","BLOCK_WRONG_UID"),
    ("release","BLOCK_RELEASE_UNTRUSTED"),
    ("state","BLOCK_MICRO_STATE_UNTRUSTED"),
])
def test_untrusted_identity_code_or_state_never_admitted(monkeypatch,which,reason):
    prepare(monkeypatch,id_good=which!="uid",release_good=which!="release",
            state_good=which!="state")
    d=probe.assessed_state(CLOCK,root=Path("/tmp"))
    assert d["status"]==reason
    assert d["producer_admitted"] is False


def test_socket_present_without_global_quota_is_still_hold(monkeypatch):
    prepare(monkeypatch,socket_good=True)
    d=probe.assessed_state(CLOCK,root=Path("/tmp"))
    assert d["status"]=="HOLD_GLOBAL_IP_GOVERNOR_NOT_ATTESTED"
    assert d["global_ip_budget_attested"] is False
    assert d["producer_admitted"] is False


def test_no_timer_auto_trigger_or_network_authority():
    unit=(Path(__file__).parents[1] /
          "ops/systemd/sonar-s8-delegation/spot-v4-micro-owner-preflight-s8.service").read_text()
    assert "User=spotv4micro" in unit
    assert "Group=spotv4micro" in unit
    assert "PrivateNetwork=yes" in unit
    assert "RestrictAddressFamilies=AF_UNIX" in unit
    assert "NoNewPrivileges=yes" in unit
    assert "CapabilityBoundingSet=" in unit
    assert "[Timer]" not in unit and "OnSuccess=" not in unit
    assert "ExecStartPost=" not in unit
    assert "REVIEWED_RELEASE_SHA" in unit
    assert "ReadWritePaths=" not in unit


def test_naive_clock_denied(monkeypatch):
    prepare(monkeypatch)
    with pytest.raises(ValueError):
        probe.assessed_state(datetime(2026,10,23,2,15),root=Path("/tmp"))
