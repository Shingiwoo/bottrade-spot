"""S8 80f22 single-cycle operator: offline-only safety and evidence tests.

Never start the candidate or broker during tests.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import pytest

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_80f_bs_broker_cycle_v1.py"


def operator():
    spec = importlib.util.spec_from_file_location("s8_80f_cycle", SOURCE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_fixed_immutable_release_and_prior_independent_pointers():
    m = operator()
    assert m.NEW == "80f22e9ab00776d017f25d38b360307877e691f1"
    assert m.BS_OLD == "1dfe2c311d9a24af351d9370028224529be1340f"
    assert m.MARKET_OLD == "3b433d6758c152d1a01166e0ae2fd08971e51303"
    assert m.PAPER_OLD == "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
    assert m.BS_DROP.name == "50-s8-80f-bs-only-pointer.conf"
    assert m.MARKET_DROP.name == "30-s8-80f-public-market-bs-only.conf"
    assert m.GUARD.name == "APPROVED_FOR_PAPER_CUTOVER"
    assert m.MARKET_UNIT not in m.UNTOUCHED_UNITS
    assert m.PAPER_UNIT not in (m.BS_UNIT, m.MARKET_UNIT)


def test_staged_source_uds_fix_sha256_not_same_as_prior_release():
    import hashlib
    m = operator()
    path = ROOT / "screener_v33/spot_v4/s8_public_market_uds_client_v1.py"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == m.FILES[
        "app/screener_v33/spot_v4/s8_public_market_uds_client_v1.py"
    ]
    source = path.read_text()
    assert 'permitted_params.setdefault("showPermissionSets", "false")' in source
    assert len(m.FILES) == 5


def test_rendered_unit_overrides_have_no_paper_or_trading_activation():
    m = operator()
    b = m.bs_drop_bytes().decode()
    g = m.market_drop_bytes().decode()
    assert m.NEW in b and m.NEW in g
    assert "Environment=BLOCK_LIVE_ORDER=true" in b
    assert "Environment=LIVE_TRADING=false" in b
    assert "SPOT_V4_S8_PUBLIC_MARKET_SOCKET" in b
    assert "SPOT_V4_S8_MARKET_BROKER_UID=977" in b
    assert "--allowed-peer-uid 979" in g
    for raw in (b, g):
        assert "ExecStart=" in raw
        assert "[Install]" not in raw
        assert "APPROVED_FOR_PAPER_CUTOVER" not in raw
        assert "signal-dev-paper" not in raw
        assert "telegram" not in raw.lower()
    assert m.BS_OLD not in b and m.MARKET_OLD not in g
    assert m.BS_UNIT not in g


@pytest.mark.parametrize(("states", "rc", "classification"), [
    (["PASS"] * 6, 0, "UPSTREAM_AND_DOWNSTREAM_PASS_READY_UNVERIFIED"),
    (["FAIL_CLOSED"] + ["PASS"] * 5, 0, "BLOCKED_DISCOVERY_FAIL_CLOSED"),
    (["PASS", "FAIL_CLOSED"] + ["SKIP_UPSTREAM_NOT_PASS"] * 4, 0, "BLOCKED_DISCOVERY_FAIL_CLOSED"),
    (["PASS"] * 2 + ["SKIP_UPSTREAM_NOT_PASS"] * 4, 0, "UPSTREAM_PASS_DOWNSTREAM_NOT_VERIFIED"),
    (["PASS"] * 6, 2, "BLOCKED_CYCLE_EXIT"),
    (["PASS"] * 2, 0, "BLOCKED_STAGE_EVIDENCE_MISSING"),
])
def test_real_cycle_receipt_never_infers_ready(states, rc, classification):
    m = operator()
    stdout = "\n".join(
        name + "=" + json.dumps({"status": status})
        for name, status in zip(m.STAGE_NAMES, states)
    )
    report = m.stage_evidence(stdout, rc)
    assert report["s8_bs_natural_cycle"] == classification
    assert report["s8_ready_identity"] == "NO_NATURAL_READY_UNTIL_INDEPENDENTLY_VERIFIED"


def test_preflight_is_root_only(monkeypatch):
    m = operator()
    monkeypatch.setattr(m.os, "geteuid", lambda: 994)
    with pytest.raises(RuntimeError, match="root_required"):
        m.preflight()


def test_one_cycle_command_uses_only_bs_user_and_private_network():
    m = operator()
    unit, command = m.transient_command()
    assert unit.startswith("spot-s8-80f-bs-once-")
    assert any("User=spotv4bs" in item for item in command)
    assert any("PrivateNetwork=yes" in item for item in command)
    assert any("RestrictAddressFamilies=AF_UNIX" in item for item in command)
    assert any("IPAddressDeny=any" in item for item in command)
    assert any("BLOCK_LIVE_ORDER=true" in item for item in command)
    assert any("LIVE_TRADING=false" in item for item in command)
    assert m.MARKET_UNIT not in command
    assert m.PAPER_UNIT not in command
    assert "--wait" in command


@pytest.mark.parametrize(("sidecar_states", "expected"), [
    (["PASS"] * 6, "PASS_BS_ALL_STAGES_READY_UNVERIFIED"),
    (["PASS", "PASS"] + ["SKIP_UPSTREAM_NOT_PASS"] * 4,
     "PARTIAL_BS_DISCOVERY_PASS_DOWNSTREAM_NOT_VERIFIED"),
    (["FAIL_CLOSED", "FAIL_CLOSED"] + ["SKIP_UPSTREAM_NOT_PASS"] * 4, None),
])
def test_success_partial_and_failure_all_restore_owned_unit_pointers(
        monkeypatch, tmp_path, capsys, sidecar_states, expected):
    """No root/systemd: verify real exclusive files removed even on PASS."""
    m = operator()
    bs_dir = tmp_path / "bs"
    market_dir = tmp_path / "broker"
    bs_dir.mkdir()
    monkeypatch.setattr(m, "BS_DROP_DIR", bs_dir)
    monkeypatch.setattr(m, "BS_DROP", bs_dir / m.BS_DROP.name)
    monkeypatch.setattr(m, "MARKET_DROP_DIR", market_dir)
    monkeypatch.setattr(m, "MARKET_DROP", market_dir / m.MARKET_DROP.name)
    monkeypatch.setattr(m, "GUARD", tmp_path / "NO_PAPER_APPROVAL")
    monkeypatch.setattr(m, "preflight", lambda: None)
    monkeypatch.setattr(m, "dir_safe", lambda *a, **kw: None)
    monkeypatch.setattr(m, "wait_socket", lambda: None)
    monkeypatch.setattr(m, "assert_post_pointers",
                        lambda: (m.BS_DROP.is_file() and m.MARKET_DROP.is_file())
                        or pytest.fail("new pointers missing at transient launch"))
    state = {"market_active": False}
    events = []
    stdout = "\n".join(
        name + "=" + json.dumps({"status": stage})
        for name, stage in zip(m.STAGE_NAMES, sidecar_states)
    ) + "\n"

    def fake_run(argv, **kwargs):
        events.append(" ".join(argv[:3]))
        if argv[:3] == ["systemctl", "start", m.MARKET_UNIT]:
            state["market_active"] = True
        if argv[:3] == ["systemctl", "stop", m.MARKET_UNIT]:
            state["market_active"] = False
        if argv[0] == "systemd-run":
            assert state["market_active"]
            assert m.BS_DROP.is_file() and m.MARKET_DROP.is_file()
            return subprocess.CompletedProcess(argv, 0, stdout, "")
        return subprocess.CompletedProcess(argv, 0, "", "")

    def fake_properties(name):
        if name == m.BS_UNIT:
            sha = m.NEW if m.BS_DROP.exists() else m.BS_OLD
        elif name == m.MARKET_UNIT:
            sha = m.NEW if m.MARKET_DROP.exists() else m.MARKET_OLD
        elif name == m.PAPER_UNIT:
            sha = m.PAPER_OLD
        else:
            return {"ActiveState": "inactive", "UnitFileState": "disabled"}
        root = "/opt/bottrade-spot/releases/" + sha
        return {"ExecStart": "path=" + root + "/venv/bin/python",
                "WorkingDirectory": root + "/app",
                "ActiveState": "active" if name == m.MARKET_UNIT
                               and state["market_active"] else "inactive",
                "UnitFileState": "disabled"}

    def fake_assert_unit(name, active, enabled):
        if name in m.TIMERS:
            assert (active, enabled) == ("active", "enabled")
            return {"ActiveState": "active", "UnitFileState": "enabled"}
        got = fake_properties(name)
        assert (got["ActiveState"], got["UnitFileState"]) == (active, enabled)
        return got

    monkeypatch.setattr(m, "run", fake_run)
    monkeypatch.setattr(m, "properties", fake_properties)
    monkeypatch.setattr(m, "assert_unit", fake_assert_unit)
    if expected is None:
        with pytest.raises(RuntimeError, match="natural_cycle_BLOCKED_DISCOVERY_FAIL_CLOSED"):
            m.apply()
        assert '"stage_receipt"' in capsys.readouterr().out
    else:
        result = m.apply()
        assert result["result"] == expected
        assert result["scoped_pointers_rolled_back"] is True
        assert result["paper_cutover"] == "NO"
    assert not state["market_active"]
    assert not m.BS_DROP.exists() and not m.MARKET_DROP.exists()
    assert not market_dir.exists()
    assert fake_properties(m.BS_UNIT)["WorkingDirectory"].endswith(m.BS_OLD + "/app")
    assert fake_properties(m.MARKET_UNIT)["WorkingDirectory"].endswith(m.MARKET_OLD + "/app")
    assert any(x.startswith("systemctl start") for x in events)
    assert any(x.startswith("systemctl stop") for x in events)
    assert any(x.startswith("systemctl daemon-reload") for x in events)
