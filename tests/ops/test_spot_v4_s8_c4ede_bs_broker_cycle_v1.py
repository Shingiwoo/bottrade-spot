"""Offline-only S8 b8fc one-cycle operator regression. Never start real units."""
from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path
import subprocess
from datetime import datetime, timezone

import pytest

ROOT = Path(__file__).resolve().parents[2]
OP = ROOT / "scripts/ops/spot_v4_s8_c4ede_bs_broker_cycle_v1.py"


def load():
    spec = importlib.util.spec_from_file_location("s8_b8fc_operator", OP)
    assert spec and spec.loader
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def test_fixed_source_identity_and_unchanged_system_pointers():
    m = load()
    assert m.NEW == "c4ede52ea40b041528158a6e33daccfefe4b7c70"
    assert m.BS_OLD == "1dfe2c311d9a24af351d9370028224529be1340f"
    assert m.MARKET_OLD == "3b433d6758c152d1a01166e0ae2fd08971e51303"
    assert m.PAPER_OLD == "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
    assert m.BS_DROP.name == "52-s8-c4ede-bs-only-pointer.conf"
    assert m.MARKET_DROP.name == "32-s8-c4ede-public-market-bs-only.conf"
    assert m.GUARD.name == "APPROVED_FOR_PAPER_CUTOVER"
    assert m.REPORT.name == "S8_C4EDE_NATURAL_BS_20261012.json"
    assert m.STAGE_ROOT.name == "spot_v4_s8_bs_stage_receipts_v1"
    assert m.STAGE_ARCHIVE.name.endswith("prior_b8fc_20261012")


def test_runtime_limits_use_real_cgroup_deadline_not_startup_deadline():
    m = load()
    unit, argv = m.transient_command()
    assert unit.startswith("spot-s8-c4ede-bs-once-")
    assert "--wait" in argv and "--collect" in argv
    assert "--pipe" not in argv
    assert "--property=RuntimeMaxSec=1020s" in argv
    assert "--property=TimeoutStartSec=30s" in argv
    assert "--property=KillMode=control-group" in argv
    assert "--property=SendSIGKILL=yes" in argv
    assert "--property=PrivateNetwork=yes" in argv
    assert "--property=RestrictAddressFamilies=AF_UNIX" in argv
    assert "--property=User=spotv4bs" in argv
    assert "--property=IPAddressDeny=any" in argv
    assert any("BLOCK_LIVE_ORDER=true" in x for x in argv)
    assert any("LIVE_TRADING=false" in x for x in argv)
    assert m.OUTER_WAIT_SECONDS > m.MAX_SECONDS


def test_scope_environment_contains_no_live_or_paper_activation():
    m = load()
    assert m.bs_environment()["LIVE_TRADING"] == "false"
    assert m.bs_environment()["BLOCK_LIVE_ORDER"] == "true"
    assert "SPOT_V4_S8_TRUSTED_CODE_ROOT" in m.bs_environment()
    assert "SPOT_V4_S8_EXACT_MERGED_SHA" in m.bs_environment()
    assert m.PAPER_UNIT not in m.transient_command()[1]
    assert "APPROVED_FOR_PAPER_CUTOVER" not in m.bs_drop_bytes().decode()
    assert "[Install]" not in m.market_drop_bytes().decode()


@pytest.mark.parametrize(("states", "rc", "expected"), [
    (["PASS"] * 9, 0, "UPSTREAM_AND_DOWNSTREAM_PASS_READY_UNVERIFIED"),
    (["PASS"] * 8 + ["FAIL_OPEN"], 0,
     "UPSTREAM_PASS_DOWNSTREAM_NOT_VERIFIED"),
    (["PASS", "FAIL_CLOSED"] + ["MISSING"] * 7, 0,
     "BLOCKED_STAGE_EVIDENCE_MISSING_OR_UNTRUSTED"),
    (["FAIL_CLOSED", "PASS"] + ["PASS"] * 7, 0,
     "BLOCKED_DISCOVERY_FAIL_CLOSED"),
    (["PASS"] * 9, 1, "BLOCKED_CYCLE_EXIT"),
    (["PASS"] * 9, None, "BLOCKED_TRANSIENT_WAIT_TIMEOUT_OR_EXCEPTION"),
    (["PASS", "RUNNING"] + ["MISSING"] * 7, 0,
     "BLOCKED_STAGE_EVIDENCE_MISSING_OR_UNTRUSTED"),
])
def test_six_exact_transient_receipts_fail_closed(monkeypatch, states, rc, expected):
    m = load()
    data = dict(zip(m.STAGE_NAMES, states))
    data[m.TERMINAL_NAME] = "PASS"
    monkeypatch.setattr(m, "_one_stage_receipt",
                        lambda name, stamp: {"status": data[name]})
    record = m.stage_evidence(rc, datetime.now(timezone.utc))
    assert record["s8_bs_natural_cycle"] == expected
    assert record["s8_ready_identity"] == "UNVERIFIED_NO_CUTOVER"
    assert len(record["stages"]) == 9



def test_six_pass_cannot_replace_missing_end_of_cycle_receipt(monkeypatch):
    m=load()
    monkeypatch.setattr(m, "_one_stage_receipt", lambda name, start: {
        "status": "MISSING" if name == m.TERMINAL_NAME else "PASS"})
    record=m.stage_evidence(0, datetime.now(timezone.utc))
    assert record["s8_bs_natural_cycle"] == "BLOCKED_TERMINAL_RECEIPT_MISSING_OR_UNTRUSTED"
    assert record["terminal_reached"] is False

def test_wrong_or_stale_release_receipts_rejected(tmp_path, monkeypatch):
    m = load()
    monkeypatch.setattr(m, "STAGE_ROOT", tmp_path)
    name = m.STAGE_NAMES[0]
    p = tmp_path / (name.lower() + ".json")
    now = datetime.now(timezone.utc)
    p.write_text(json.dumps({
        "stage": name, "status": "PASS",
        "model": "SPOT_V4_S8_BS_STAGE_RECEIPT_V1",
        "source_release": "/opt/bottrade-spot/releases/WRONG",
        "time_utc": now.isoformat(),
        "paper_mutation": False, "telegram_mutation": False,
        "be_mutation": False, "live_order_change": False
    }))
    with monkeypatch.context() as patch:
        original = m.os.fstat
        def fake_fd(fd):
            s = original(fd)
            from types import SimpleNamespace
            return SimpleNamespace(st_mode=s.st_mode, st_uid=979, st_nlink=s.st_nlink,
                                   st_size=s.st_size)
        patch.setattr(m.os, "fstat", fake_fd)
        assert m._one_stage_receipt(name, now)["status"] == "INVALID_PROVENANCE"
        obj = json.loads(p.read_text())
        obj["source_release"] = str(m.ROOT)
        obj["time_utc"] = "2025-01-01T00:00:00Z"
        p.write_text(json.dumps(obj))
        assert m._one_stage_receipt(name, now)["status"] == "STALE_OR_FUTURE"


def test_nonroot_preflight_denied(monkeypatch):
    m = load()
    monkeypatch.setattr(m.os, "geteuid", lambda: 994)
    with pytest.raises(RuntimeError, match="root_required"):
        m.preflight()


@pytest.mark.parametrize("kind", ["PASS", "TIMEOUT"])
def test_postcondition_rollback_even_on_wait_timeout(tmp_path, monkeypatch, kind):
    m = load()
    monkeypatch.setattr(m, "BS_DROP_DIR", tmp_path / "bs")
    m.BS_DROP_DIR.mkdir()
    monkeypatch.setattr(m, "BS_DROP", m.BS_DROP_DIR / m.BS_DROP.name)
    monkeypatch.setattr(m, "MARKET_DROP_DIR", tmp_path / "market")
    monkeypatch.setattr(m, "MARKET_DROP", m.MARKET_DROP_DIR / m.MARKET_DROP.name)
    monkeypatch.setattr(m, "GUARD", tmp_path / "guard_absent")
    monkeypatch.setattr(m, "preflight", lambda: None)
    monkeypatch.setattr(m, "STAGE_ROOT", tmp_path / "stage")
    monkeypatch.setattr(m, "STAGE_ARCHIVE", tmp_path / "archived_prior")
    monkeypatch.setattr(m.os, "chown", lambda *a, **k: None)
    m.STAGE_ROOT.mkdir()
    (m.STAGE_ROOT / "bs_pure_discovery_sidecar.json").write_text('{"stage":"OLD_B8FC"}')
    monkeypatch.setattr(m, "dir_safe", lambda *a, **k: None)
    monkeypatch.setattr(m, "file_safe", lambda *a, **k: None)
    monkeypatch.setattr(m, "wait_socket", lambda: None)
    monkeypatch.setattr(m, "assert_post_pointers", lambda: None)
    monkeypatch.setattr(m, "stage_evidence", lambda code, stamp: {
        "s8_bs_natural_cycle": "UPSTREAM_AND_DOWNSTREAM_PASS_READY_UNVERIFIED",
        "stages": {n: {"status": "PASS"} for n in m.STAGE_NAMES},
        "s8_ready_identity": "UNVERIFIED_NO_CUTOVER",
    })
    state = {"broker": "inactive", "transient": "inactive"}
    def fake_unit(name, active, enabled):
        if name == m.MARKET_UNIT:
            assert state["broker"] == active
        elif name.startswith("spot-s8-c4ede-bs-once"):
            assert state["transient"] == active
        else:
            assert active == "inactive" or "timer" in name
        return {"ExecStart": m.BS_OLD if name == m.BS_UNIT else
                m.MARKET_OLD if name == m.MARKET_UNIT else m.PAPER_OLD,
                "WorkingDirectory": ("/opt/bottrade-spot/releases/" +
                        (m.BS_OLD if name == m.BS_UNIT else m.MARKET_OLD) + "/app")}
    def props(unit):
        if unit.startswith("spot-s8-c4ede-bs-once"):
            return {"ActiveState": state["transient"]}
        return {"ExecStart": (m.BS_OLD if unit == m.BS_UNIT else
                              m.MARKET_OLD if unit == m.MARKET_UNIT else m.PAPER_OLD),
                "WorkingDirectory": "/opt/bottrade-spot/releases/" + (
                    m.BS_OLD if unit == m.BS_UNIT else m.MARKET_OLD) + "/app",
                "ActiveState": state["broker"] if unit == m.MARKET_UNIT else "inactive"}
    def cmd(argv, *, timeout=30, check=True):
        if argv[:2] == ["systemctl", "start"]:
            state["broker"] = "active"
        if argv[:2] == ["systemctl", "stop"]:
            if argv[2] == m.MARKET_UNIT: state["broker"] = "inactive"
            else: state["transient"] = "inactive"
        if argv and argv[0] == "systemd-run":
            state["transient"] = "active"
            if kind == "TIMEOUT":
                raise subprocess.TimeoutExpired(argv, timeout)
            state["transient"] = "inactive"
        return subprocess.CompletedProcess(argv, 0, "", "")
    monkeypatch.setattr(m, "assert_unit", fake_unit)
    monkeypatch.setattr(m, "properties", props)
    monkeypatch.setattr(m, "run", cmd)
    if kind == "TIMEOUT":
        with pytest.raises(subprocess.TimeoutExpired):
            m.apply()
    else:
        result = m.apply()
        assert result["result"] == "PASS_BS_ALL_STAGES_READY_UNVERIFIED"
    assert m._ROLLBACK_OK
    assert not m.BS_DROP.exists()
    assert not m.MARKET_DROP.exists()
    assert state["broker"] == "inactive"
    assert state["transient"] == "inactive"
    assert (m.STAGE_ARCHIVE / "bs_pure_discovery_sidecar.json").is_file()
    assert (m.STAGE_ROOT / "bs_pure_discovery_sidecar.json").exists() is False

def test_prior_receipt_name_contract_matches_all_real_bs_stages():
    m = load()
    assert len(m.STAGE_NAMES) == 9
    names = [key.lower() + ".json" for key in (*m.STAGE_NAMES, m.TERMINAL_NAME)]
    assert all(re.fullmatch(r"[a-z0-9_]{3,90}\\.json", name) for name in names)
    assert len(set(names)) == 10

def test_provenance_declares_distinct_old_and_new_source():
    m = load()
    assert m.STAGE_ARCHIVE != m.STAGE_ROOT
    assert m.NEW == "c4ede52ea40b041528158a6e33daccfefe4b7c70"
    assert str(m.REPORT) != "/mnt/spot/ext/tmp/s8-diagnostics/S8_B8FC_NATURAL_BS_20261012.json"
    assert m.STAGE_ARCHIVE.name.endswith("prior_b8fc_20261012")
