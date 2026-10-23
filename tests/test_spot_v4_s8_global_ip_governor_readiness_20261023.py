"""Readiness returns HOLD even when synthetic persistence looks complete."""
from pathlib import Path
import pytest
from scripts.ops import spot_v4_s8_global_ip_governor_readiness_v1 as probe
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import GovernorDenied


def test_absent_operator_inventory_is_explicit_hold(monkeypatch):
    monkeypatch.setattr(probe.os, "geteuid", lambda:977)
    monkeypatch.setattr(probe.os, "getegid", lambda:971)
    monkeypatch.setattr(probe, "load_policy", lambda *_a,**_k: (_ for _ in ()).throw(GovernorDenied("absent")))
    v=probe.assess()
    assert v["status"]=="HOLD_COMPLETE_OWNER_ATTESTATION_MISSING"
    assert not v["live_ip_admission"] and not v["all_senders_wired"]
    assert v["market_requests"]==v["state_mutations"]==v["trading_mutations"]==0


@pytest.mark.parametrize("uid,gid",[(0,0),(978,973),(979,973),(980,974),(977,973)])
def test_wrong_owner_identity_does_not_read_attestation(monkeypatch,uid,gid):
    monkeypatch.setattr(probe.os,"geteuid",lambda:uid)
    monkeypatch.setattr(probe.os,"getegid",lambda:gid)
    monkeypatch.setattr(probe,"load_policy",lambda *_a,**_k:pytest.fail("NO_POLICY_READ"))
    assert probe.assess()["status"]=="BLOCK_WRONG_OWNER_UID"


def test_attestation_without_initialized_ledger_not_pass(monkeypatch):
    monkeypatch.setattr(probe.os,"geteuid",lambda:977)
    monkeypatch.setattr(probe.os,"getegid",lambda:971)
    monkeypatch.setattr(probe,"load_policy",lambda *_a,**_k:{"fake":"root"})
    monkeypatch.setattr(probe,"LockedIPGovernor",lambda *_a,**_k: (_ for _ in ()).throw(GovernorDenied("missing")))
    assert probe.assess()["status"]=="HOLD_SHARED_IP_LEDGER_UNINITIALIZED"


def test_local_ledger_present_still_not_global_proof(monkeypatch):
    monkeypatch.setattr(probe.os,"geteuid",lambda:977)
    monkeypatch.setattr(probe.os,"getegid",lambda:971)
    monkeypatch.setattr(probe,"load_policy",lambda *_a,**_k:{"fake":"root"})
    class Fake:
        def _read(self):return {"fake":"ledger"}
    monkeypatch.setattr(probe,"LockedIPGovernor",lambda *_a,**_k:Fake())
    result=probe.assess()
    assert result["status"]=="HOLD_BROKER_SENDERS_NOT_WIRED"
    assert result["live_ip_admission"] is False


def test_no_timer_or_readwrite_files():
    unit=(Path(__file__).resolve().parents[1] /
          "ops/systemd/sonar-s8-delegation/spot-v4-s8-global-ip-governor-readiness.service").read_text()
    assert "User=spotv4market" in unit
    assert "PrivateNetwork=yes" in unit
    assert "RestrictAddressFamilies=AF_UNIX" in unit
    assert "NoNewPrivileges=yes" in unit
    assert "CapabilityBoundingSet=" in unit
    assert "ReadWritePaths=" not in unit
    assert "[Timer]" not in unit and "OnSuccess=" not in unit
    assert "REVIEWED_RELEASE_SHA" in unit
