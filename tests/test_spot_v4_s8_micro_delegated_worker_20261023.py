"""Rootless owner handoff candidate: offline and no real network/market state."""
from __future__ import annotations
import importlib.util
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

SOURCE = (Path(__file__).resolve().parents[1] /
          "scripts/ops/spot_v4_s8_micro_delegated_worker_v1.py")
UNIT = (Path(__file__).resolve().parents[1] /
        "ops/systemd/sonar-s8-delegation/spot-v4-micro-delegated-s8.service")
TRIGGER = (Path(__file__).resolve().parents[1] /
           "ops/systemd/sonar-s8-delegation/99-sonar-s8-micro-owner-trigger.conf")


@pytest.fixture
def worker():
    spec = importlib.util.spec_from_file_location("candidate_micro_worker", SOURCE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_isolated_uid_policy(worker):
    assert worker.identity_passed(980, 974, (974,))
    assert worker.identity_passed(980, 974, ())
    for uid,gid,groups in ((0,0,()),(978,973,()),(979,973,()),
                           (980,974,(0,)),(980,974,(978,)),(980,974,(980,))):
        assert not worker.identity_passed(uid,gid,groups)


def test_missing_broker_is_fail_closed(worker):
    assert worker.micro_socket_passed() is False


def test_actual_candidate_refuses_root_or_paper(monkeypatch,worker,tmp_path):
    monkeypatch.setattr(worker, "STATE", tmp_path)
    monkeypatch.setattr(worker.os, "geteuid", lambda: 978)
    monkeypatch.setattr(worker.os, "getegid", lambda: 973)
    monkeypatch.setattr(worker.os, "getgroups", lambda: [])
    with pytest.raises(worker.MicroDelegateRejected, match="WRONG_PROCESS_IDENTITY"):
        worker.execute(tmp_path)


def test_broker_must_be_approved_before_lock_creation(monkeypatch,worker,tmp_path):
    monkeypatch.setattr(worker, "STATE", tmp_path)
    monkeypatch.setattr(worker.os,"geteuid",lambda:980)
    monkeypatch.setattr(worker.os,"getegid",lambda:974)
    monkeypatch.setattr(worker.os,"getgroups",lambda:[])
    monkeypatch.setattr(worker,"root_owned_release",lambda _:True)
    monkeypatch.setattr(worker,"protected_state_passed",lambda:True)
    with pytest.raises(worker.MicroDelegateRejected,match="BROKER_NOT_APPROVED"):
        worker.execute(tmp_path)
    assert not (tmp_path/".delegated_worker.lock").exists()


def test_isolated_worker_singleflight_and_sanitized_market_only(monkeypatch,worker,tmp_path):
    app=tmp_path/"code"
    app.mkdir()
    state=tmp_path/"protected"
    state.mkdir()
    monkeypatch.setattr(worker,"STATE",state)
    monkeypatch.setattr(worker.os,"geteuid",lambda:980)
    monkeypatch.setattr(worker.os,"getegid",lambda:974)
    monkeypatch.setattr(worker.os,"getgroups",lambda:[974])
    monkeypatch.setattr(worker,"root_owned_release",lambda _:True)
    monkeypatch.setattr(worker,"protected_state_passed",lambda:True)
    monkeypatch.setattr(worker,"micro_socket_passed",lambda:True)
    monkeypatch.setattr(worker,"lock_metadata_passed",lambda _:True)
    monkeypatch.setenv("BINANCE_API_KEY","never-pass")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN","never-pass")
    recorded=[]
    def pretend_runner(args,**kwargs):
        recorded.append((args,kwargs))
        assert kwargs["timeout"]==45
        assert kwargs["check"] is False
        assert kwargs["env"]["SPOT_V4_S8_TRUSTED_CODE_ROOT"]==str(app)
        assert kwargs["env"]["SPOT_V4_S8_PUBLIC_MARKET_SOCKET"]==str(worker.SOCKET)
        assert kwargs["env"]["SPOT_V4_S8_MARKET_BROKER_UID"]=="977"
        assert "BINANCE_API_KEY" not in kwargs["env"]
        assert "TELEGRAM_BOT_TOKEN" not in kwargs["env"]
        return subprocess.CompletedProcess(args,0,"", "")
    assert worker.execute(app,runner=pretend_runner)=="MICRO_DELEGATED_WORKER_PASS"
    assert len(recorded)==1
    assert recorded[0][0][-2:]==["--state-root",str(state)]


def test_child_nonzero_does_not_claim_pass(monkeypatch,worker,tmp_path):
    app=tmp_path/"code"; app.mkdir()
    state=tmp_path/"protected";state.mkdir()
    monkeypatch.setattr(worker,"STATE",state)
    monkeypatch.setattr(worker.os,"geteuid",lambda:980)
    monkeypatch.setattr(worker.os,"getegid",lambda:974)
    monkeypatch.setattr(worker.os,"getgroups",lambda:[])
    monkeypatch.setattr(worker,"root_owned_release",lambda _:True)
    monkeypatch.setattr(worker,"protected_state_passed",lambda:True)
    monkeypatch.setattr(worker,"micro_socket_passed",lambda:True)
    monkeypatch.setattr(worker,"lock_metadata_passed",lambda _:True)
    with pytest.raises(worker.MicroDelegateRejected,match="CHILD_FAILED"):
        worker.execute(app,runner=lambda args,**kw: subprocess.CompletedProcess(args,4,"","private_error"))


def test_unit_is_candidate_only_and_does_not_change_paper_uid():
    src=UNIT.read_text()
    trigger=TRIGGER.read_text()
    assert "User=spotv4micro" in src
    assert "Group=spotv4micro" in src
    assert "PrivateNetwork=yes" in src
    assert "RestrictAddressFamilies=AF_UNIX" in src
    assert "NoNewPrivileges=yes" in src
    assert "CapabilityBoundingSet=" in src
    assert "REVIEWED_RELEASE_SHA" in src
    assert "User=root" not in src
    assert "ExecStartPost" not in src
    assert "OnSuccess=spot-v4-micro-delegated-s8.service" in trigger
    assert "OnCalendar=" not in src+trigger
    assert "[Timer]" not in src+trigger


def test_root_owned_release_does_not_accept_legacy_or_alias_path(worker,tmp_path):
    assert worker.root_owned_release(tmp_path) is False
    assert worker.root_owned_release(
        Path("/opt/bottrade-spot/releases/../unsafe/app")) is False
    assert worker.root_owned_release(
        Path("/opt/bottrade-spot/releases/not-a-commit/app")) is False


def test_worker_does_not_allow_concurrent_start(monkeypatch,worker,tmp_path):
    import fcntl
    import os
    app=tmp_path/"code";app.mkdir()
    state=tmp_path/"protected";state.mkdir()
    monkeypatch.setattr(worker,"STATE",state)
    monkeypatch.setattr(worker.os,"geteuid",lambda:980)
    monkeypatch.setattr(worker.os,"getegid",lambda:974)
    monkeypatch.setattr(worker.os,"getgroups",lambda:[])
    monkeypatch.setattr(worker,"root_owned_release",lambda _:True)
    monkeypatch.setattr(worker,"protected_state_passed",lambda:True)
    monkeypatch.setattr(worker,"micro_socket_passed",lambda:True)
    monkeypatch.setattr(worker,"lock_metadata_passed",lambda _:True)
    fd=os.open(str(state/".delegated_worker.lock"),os.O_CREAT|os.O_RDWR,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with pytest.raises(worker.MicroDelegateRejected,match="ALREADY_RUNNING"):
            worker.execute(
                app,runner=lambda *_a,**_k: (_ for _ in ()).throw(
                    AssertionError("concurrent child forbidden")))
    finally:
        os.close(fd)
