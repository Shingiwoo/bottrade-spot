"""Small offline acceptance: no sockets opened, no Binance API."""
from pathlib import Path
import pytest
from scripts.ops import spot_v4_s8_g1b_egress_inventory_v1 as inv


def sample() -> str:
    return (
        '0 0 164.68.1.2:5000 3.4.5.6:443 users:(("python",pid=10,fd=3))\n'
        '0 0 164.68.1.2:5001 3.4.5.7:443 users:(("python",pid=11,fd=4))\n'
        '0 0 164.68.1.2:5002 3.4.5.8:9443 users:(("python",pid=12,fd=5))\n'
        '0 0 164.68.1.2:22 9.9.9.9:43000 users:(("sshd",pid=13,fd=6))\n'
    )


def test_socket_owners_classified_without_remote_ip_output(monkeypatch):
    monkeypatch.setattr(inv.os,"geteuid",lambda:0)
    identity={10:(977,"spot-s8-public-market-bs.service"),
              11:(977,"spot-s8-public-market-paper.service"),
              12:(0,"fresh-rotation-web.service")}
    result=inv.assess(collect=sample,identify=identity.__getitem__,
        attest=lambda:sorted(unit for unit,_uid in inv.APPROVED))
    assert result["status"]=="HOLD_ADDITIONAL_EGRESS_OWNERS_OBSERVED"
    assert result["outbound_socket_count"]==3
    assert result["attributed_broker_socket_count"]==2
    assert result["unattributed_socket_count"]==1
    assert result["snapshot_complete"] is False
    assert result["live_ip_admission"] is False
    assert result["market_requests"]==result["state_mutations"]==0
    assert "3.4.5" not in str(result)
    assert "fresh-rotation-web.service" in str(result)


def test_empty_sample_never_claims_full_inventory(monkeypatch):
    monkeypatch.setattr(inv.os,"geteuid",lambda:0)
    output=inv.assess(collect=lambda:"",identify=lambda _:pytest.fail("no lookups"),
        attest=lambda:sorted(unit for unit,_uid in inv.APPROVED))
    assert output["status"]=="HOLD_SNAPSHOT_CANNOT_ATTEST_ALL_TENANTS"
    assert not output["same_ip_tenants_attested"]


def test_wrong_uid_denied_before_host_inspection(monkeypatch):
    monkeypatch.setattr(inv.os,"geteuid",lambda:977)
    result=inv.assess(collect=lambda:pytest.fail("no socket inspection"))
    assert result["status"]=="BLOCK_REQUIRES_READONLY_ROOT_PROC_VIEW"


def test_unavailable_snapshot_block(monkeypatch):
    monkeypatch.setattr(inv.os,"geteuid",lambda:0)
    def failed():
        raise OSError("ss unavailable")
    result=inv.assess(collect=failed,attest=lambda:[])
    assert result["status"]=="BLOCK_EGRESS_INVENTORY_UNAVAILABLE"


def test_systemd_manually_triggered_readonly():
    unit=(Path(__file__).parents[1]/
          "ops/systemd/sonar-s8-delegation/spot-v4-s8-g1b-egress-inventory.service").read_text()
    assert "Type=oneshot" in unit and "PrivateNetwork=no" in unit
    assert "NoNewPrivileges=yes" in unit and "ProtectSystem=strict" in unit
    assert "RestrictAddressFamilies=AF_UNIX AF_NETLINK" in unit
    assert "CapabilityBoundingSet=CAP_SYS_PTRACE" in unit
    assert "AmbientCapabilities=CAP_SYS_PTRACE" in unit
    assert "SystemCallFilter=~ptrace process_vm_readv process_vm_writev" in unit
    assert "ReadWritePaths=" not in unit and "[Timer]" not in unit
    assert "OnSuccess=" not in unit


def test_running_brokers_are_not_confused_with_socket_sample(monkeypatch):
    monkeypatch.setattr(inv.os,"geteuid",lambda:0)
    result=inv.assess(collect=lambda:"",attest=lambda:sorted(u for u,_ in inv.APPROVED))
    assert result["active_broker_service_count"]==2
    assert result["attributed_broker_socket_count"]==0
    assert result["status"]=="HOLD_SNAPSHOT_CANNOT_ATTEST_ALL_TENANTS"
    assert not result["same_ip_tenants_attested"]


def test_missing_broker_service_never_accepted(monkeypatch):
    monkeypatch.setattr(inv.os,"geteuid",lambda:0)
    result=inv.assess(collect=lambda:"",attest=lambda:["spot-s8-public-market-bs.service"])
    assert result["active_broker_service_count"]==1
    assert result["status"]=="HOLD_BROKER_SERVICE_ATTESTATION_INCOMPLETE"
