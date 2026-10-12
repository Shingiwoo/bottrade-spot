"""S8-only native process-group lifecycle and durable timeout receipt tests."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import pytest

ROOT = Path(__file__).resolve().parents[2]


def load(path, name):
    spec=importlib.util.spec_from_file_location(name, ROOT/path)
    assert spec and spec.loader
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_process_group_completes_without_mutation():
    m=load("scripts/spot_v4_s8_native_subprocess_v1.py","s8_process_group_ok")
    r=m.run_native_group([sys.executable,"-c","print('OK')"],env=os.environ,
                         timeout_seconds=3)
    assert r.returncode == 0
    assert r.stdout.strip()=="OK"


def test_process_group_kills_long_lived_child_at_timeout(tmp_path):
    m=load("scripts/spot_v4_s8_native_subprocess_v1.py","s8_process_group_kill")
    marker=tmp_path/"child.pid"
    # The grandchild only reports its PID; no network/trading commands.
    py=("import os,subprocess,sys,time; "
        "p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'],"
        "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL);"
        "open(sys.argv[1],'w').write(str(p.pid));"
        "time.sleep(30)")
    start=time.monotonic()
    with pytest.raises(subprocess.TimeoutExpired):
        m.run_native_group([sys.executable,"-c",py,str(marker)],
                           env=os.environ,timeout_seconds=1,grace_seconds=1)
    assert time.monotonic()-start < 8
    assert marker.exists()
    pid=int(marker.read_text())
    # No process with this PID is allowed to be runnable. Zombie reaping
    # depends on the test container's init and is not evidence of execution.
    status=Path(f"/proc/{pid}/stat")
    try:
        process_state = status.read_text().split()[2]
    except (FileNotFoundError, ProcessLookupError):
        # A process may disappear after stat(2) but before read(2).
        # This is successful cleanup, not a leaked live grandchild.
        process_state = None
    assert process_state in (None, "Z", "X")


def test_s8_timeout_persists_fail_closed_pure_summary(tmp_path,monkeypatch):
    m=load("scripts/spot_v4_bs_pure_discovery_refresh_v1.py","s8_pure_timeout")
    monkeypatch.setattr(m,"S8_CODE_ROOT_ENABLED",True)
    monkeypatch.setattr(m,"_source_parity",lambda *_:(True,{}))
    monkeypatch.setattr(m,"_tracker_fresh",lambda *args,**kwargs:(False,None))
    def timeout(**kwargs):
        assert kwargs["timeout_seconds"]==450
        raise subprocess.TimeoutExpired(cmd=["native"],timeout=450)
    r=m.run(app_root=tmp_path,runtime_root=tmp_path,
            state_root=tmp_path/"research",refresh_timeout_seconds=450,
            refresh_fn=timeout)
    assert r["status"]=="FAIL_CLOSED_NATIVE_DISCOVERY_TIMEOUT"
    assert r["native_timeout_seconds"]==450
    assert r["scanner_returncode"] is None
    disk=json.loads((tmp_path/"research"/"latest_summary.json").read_text())
    assert disk["status"]==r["status"]
    assert "scanner_stderr_tail" not in disk


def test_non_s8_preserves_existing_exception_behavior(tmp_path,monkeypatch):
    m=load("scripts/spot_v4_bs_pure_discovery_refresh_v1.py","s8_pure_legacy")
    monkeypatch.setattr(m,"S8_CODE_ROOT_ENABLED",False)
    monkeypatch.setattr(m,"_source_parity",lambda *_:(True,{}))
    monkeypatch.setattr(m,"_tracker_fresh",lambda *args,**kwargs:(False,None))
    def timeout(**kwargs):
        raise subprocess.TimeoutExpired(cmd=["native"],timeout=300)
    with pytest.raises(subprocess.TimeoutExpired):
        m.run(app_root=tmp_path,runtime_root=tmp_path,
              state_root=tmp_path/"research",refresh_fn=timeout)
    assert not (tmp_path/"research"/"latest_summary.json").exists()


def test_s8_unexpected_native_exception_fails_closed_without_payload(tmp_path,monkeypatch):
    m=load("scripts/spot_v4_bs_pure_discovery_refresh_v1.py","s8_pure_exc")
    monkeypatch.setattr(m,"S8_CODE_ROOT_ENABLED",True)
    monkeypatch.setattr(m,"_source_parity",lambda *_:(True,{}))
    monkeypatch.setattr(m,"_tracker_fresh",lambda *args,**kwargs:(False,None))
    def bad(**_):
        raise ValueError("secret in exception text")
    r=m.run(app_root=tmp_path,runtime_root=tmp_path,
            state_root=tmp_path/"research",refresh_fn=bad)
    assert r["status"]=="FAIL_CLOSED_NATIVE_DISCOVERY_EXCEPTION"
    assert r["error_type"]=="ValueError"
    assert "secret" not in json.dumps(r)


def test_s8_stage_receipt_persists_sanitized_status(tmp_path,monkeypatch):
    m=load("scripts/spot_v4_strategy_matrix_shadow_v1.py","s8_parent")
    monkeypatch.setattr(m,"_S8_UNIFIED_CODE_ROOT",tmp_path/"immutable"/"app")
    m._s8_emit_stage_receipt(
        tmp_path,"BS_PURE_DISCOVERY_SIDECAR",
        {"status":"FAIL_CLOSED","returncode":2,
         "stderr_tail":"SECRET_NEVER_EXPORTED","error_type":"TimeoutExpired"})
    p=tmp_path/"research"/"spot_v4_s8_bs_stage_receipts_v1"/"bs_pure_discovery_sidecar.json"
    item=json.loads(p.read_text())
    assert item["status"]=="FAIL_CLOSED"
    assert item["returncode"]==2
    assert item["error_type"]=="TimeoutExpired"
    assert "stderr_tail" not in item
    assert "SECRET_NEVER_EXPORTED" not in p.read_text()


def test_legacy_stage_receipt_does_not_write(tmp_path,monkeypatch):
    m=load("scripts/spot_v4_strategy_matrix_shadow_v1.py","s8_parent_legacy")
    monkeypatch.setattr(m,"_S8_UNIFIED_CODE_ROOT",None)
    m._s8_emit_stage_receipt(tmp_path,"BS_PURE_DISCOVERY_SIDECAR",{"status":"PASS"})
    assert not (tmp_path/"research").exists()


def test_source_requires_scoped_activation_and_preserves_legacy_timeout():
    s=(ROOT/"scripts/spot_v4_bs_pure_discovery_refresh_v1.py").read_text()
    assert "if S8_CODE_ROOT_ENABLED:" in s
    assert "450 if S8_CODE_ROOT_ENABLED else 300" in s
    assert "if not S8_CODE_ROOT_ENABLED:" in s
    p=(ROOT/"scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text()
    assert "timeout=540 if _S8_UNIFIED_CODE_ROOT is not None else 360" in p
    assert "_s8_emit_stage_receipt" in p
