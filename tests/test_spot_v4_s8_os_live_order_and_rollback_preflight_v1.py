"""Non-network positive/negative S8 OS capability gate fixtures."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_os_live_order_and_rollback_preflight_v1.py"


def module():
    spec = importlib.util.spec_from_file_location("os_boundary_v1", SOURCE)
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def safe_properties(m):
    return dict(m.POLICY, CapabilityBoundingSet="", AmbientCapabilities="",
                User="spotv4paper", EnvironmentFiles="", LoadCredential="",
                SupplementaryGroups="")


def test_positive_synthetic_airgap_has_no_direct_inet():
    m = module()
    decision = m.assess_os_boundary(safe_properties(m))
    assert decision["os_direct_inet_isolated"] is True
    assert all(x == "MATCH" for x in decision["checks"].values())
    assert decision["transitive_signed_order_capability"] == "NOT_ATTESTED"
    assert "TELEGRAM_ALSO_UNAVAILABLE" in decision["network_effect"]


@pytest.mark.parametrize("removed", [
    "PrivateNetwork", "IPAddressDeny", "RestrictAddressFamilies",
    "NoNewPrivileges", "ProtectSystem", "ProtectHome",
    "PrivateDevices", "RestrictNamespaces",
    "CapabilityBoundingSet", "AmbientCapabilities",
    "User", "EnvironmentFiles", "LoadCredential", "SupplementaryGroups",
])
def test_unsafe_or_absent_field_blocks(removed):
    m = module()
    raw = safe_properties(m)
    raw.pop(removed)
    verdict = m.assess_os_boundary(raw)
    assert verdict["os_direct_inet_isolated"] is False
    assert verdict["checks"][removed] == "MISMATCH_OR_ABSENT"


@pytest.mark.parametrize("unsafe", [
    ("PrivateNetwork", "no"),
    ("IPAddressDeny", ""),
    ("RestrictAddressFamilies", "~"),
    ("CapabilityBoundingSet", "cap_sys_admin"),
    ("AmbientCapabilities", "cap_net_admin"),
    ("User", "root"),
    ("EnvironmentFiles", "/etc/service-trade.env"),
    ("LoadCredential", "key:/etc/secret"),
    ("SupplementaryGroups", "sudo"),
])
def test_explicit_bypass_blocks(unsafe):
    m = module()
    raw = safe_properties(m)
    key, value = unsafe
    raw[key] = value
    assert m.assess_os_boundary(raw)["os_direct_inet_isolated"] is False


def test_real_legacy_process_never_counted_as_exact_candidate(monkeypatch):
    m = module()
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    monkeypatch.setattr(m, "systemd_show", lambda _: {
        **safe_properties(m), "ActiveState": "active",
        "LoadState": "loaded", "User": "root",
        "ExecStart": "/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python old.py",
        "FragmentPath": "/etc/systemd/system/safe.service",
        "DropInPaths": "",
    })
    monkeypatch.setattr(m, "manifest_paths", lambda *_: {
        "unit_files": [], "state_roots": [], "errors": [],
        "consistent_atomic_snapshot": False,
    })
    result = m.run()
    assert result["exact_candidate_root_release_installed"] is False
    assert result["cutover_authorized"] is False
    assert result["verdict"] == "BLOCKED_NO_S8_PAPER_CUTOVER"
    assert any(x.startswith("CANDIDATE_EXEC_NOT_INSTALLED:") for x in result["blockers"])


def test_main_nonroot_is_fail_closed_without_systemctl(monkeypatch, capsys):
    m = module()
    monkeypatch.setattr(m.os, "geteuid", lambda: 994)
    monkeypatch.setattr(m, "run", lambda: (_ for _ in ()).throw(RuntimeError("must not run")))
    assert m.main() == 40
    data = json.loads(capsys.readouterr().out)
    assert data == {"cutover_authorized": False, "verdict": "BLOCKED_ROOT_REQUIRED"}


def test_root_main_never_authorizes_cutover_even_with_hypothetical_success(monkeypatch, capsys):
    m = module()
    monkeypatch.setattr(m.os, "geteuid", lambda: 0)
    monkeypatch.setattr(m, "run", lambda: {
        "cutover_authorized": False, "verdict": "BLOCKED_NO_S8_PAPER_CUTOVER",
        "live_order_hard_block": "NOT_ATTESTED", "blockers": [],
    })
    assert m.main() == 4
    out = json.loads(capsys.readouterr().out)
    assert out["cutover_authorized"] is False
    assert out["live_order_hard_block"] == "NOT_ATTESTED"


def test_rollback_inventory_rejects_untrusted_unit(monkeypatch, tmp_path):
    m = module()
    unsafe = tmp_path / "not-systemd.service"
    unsafe.write_text("fake")
    row = m.manifest_paths({
        "unit": {"FragmentPath": str(unsafe), "DropInPaths": ""}
    })
    assert "UNEXPECTED_UNIT_FRAGMENT:unit" in row["errors"]
    assert row["consistent_atomic_snapshot"] is False
    assert row["rollback_restoration_tested"] is False
