"""S8 P0.4 timeout observability: synthetic subprocess, no live producer or state."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest


SOURCE = (Path(__file__).resolve().parents[1] /
          "scripts/spot_v4_strategy_matrix_shadow_v1.py")


@pytest.fixture
def runner(monkeypatch):
    # Import with legacy context, no S8 activation or child environment mutation.
    monkeypatch.delenv("SPOT_V4_S8_TRUSTED_CODE_ROOT", raising=False)
    spec = importlib.util.spec_from_file_location("sonar_timeout_evidence_v1", SOURCE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def app(tmp_path):
    script = tmp_path / "app/scripts/spot_v4_unified_attention_sonar_v1.py"
    script.parent.mkdir(parents=True)
    script.write_text("# fake existing runner path (NEVER executed)\n")
    source = tmp_path / "research/spot_v4_unified_opportunity_v1/latest.json"
    source.parent.mkdir(parents=True)
    source.write_text('{"synthetic":true}')
    return tmp_path


def test_success_preserves_status_and_contract_adds_elapsed(runner, monkeypatch, app):
    calls = []
    def fake(cmd, **kwargs):
        calls.append((cmd,kwargs))
        return subprocess.CompletedProcess(cmd, 0, "ok", "")
    monkeypatch.setattr(runner, "subprocess", SimpleNamespace(run=fake))
    monkeypatch.setattr(runner, "time", SimpleNamespace(monotonic=iter([10.0,10.057]).__next__))
    out = runner._run_unified_attention_sonar_sidecar(app)
    assert out == {
        "status":"PASS","execution_effect":"NONE","decision_authority":"NONE",
        "returncode":0,"stdout_tail":"ok","stderr_tail":"",
        "timed_out":False,"timeout_seconds":45,"elapsed_ms":57,
    }
    assert len(calls)==1
    assert calls[0][1]["timeout"]==45
    assert calls[0][1]["check"] is False
    assert calls[0][1]["capture_output"] is True
    assert calls[0][1]["text"] is True
    assert "--events" in calls[0][0]
    assert "events.jsonl" in " ".join(calls[0][0])
    assert not (app/"research/spot_v4_unified_attention_sonar_v1").exists()


def test_nonzero_exit_preserves_fail_open(runner, monkeypatch, app):
    monkeypatch.setattr(runner, "subprocess", SimpleNamespace(
        run=lambda cmd,**kw: subprocess.CompletedProcess(cmd, 2, "", "failed")
    ))
    monkeypatch.setattr(runner, "time", SimpleNamespace(monotonic=iter([10.0,10.03]).__next__))
    out=runner._run_unified_attention_sonar_sidecar(app)
    assert out["status"] == "FAIL_OPEN"
    assert out["returncode"] == 2
    assert out["timed_out"] is False
    assert out["elapsed_ms"] == 30
    assert out["stderr_tail"] == "failed"


def test_timeout_error_emits_explicit_evidence_without_message_payload(runner, monkeypatch, app):
    def expire(cmd,**kw):
        assert kw["timeout"]==45
        raise subprocess.TimeoutExpired(cmd=cmd,timeout=45,output=b"secret bytes",
                                        stderr=b"synthetic secret in stderr")
    monkeypatch.setattr(runner, "subprocess", SimpleNamespace(run=expire))
    monkeypatch.setattr(runner, "time", SimpleNamespace(monotonic=iter([1.0,46.2]).__next__))
    out=runner._run_unified_attention_sonar_sidecar(app)
    assert out == {
        "status":"FAIL_OPEN","execution_effect":"NONE",
        "decision_authority":"NONE","error_type":"TimeoutExpired",
        "timed_out":True,"timeout_seconds":45,"elapsed_ms":45200,
    }
    assert "secret" not in str(out)
    assert "returncode" not in out
    assert not (app/"research/spot_v4_unified_attention_sonar_v1").exists()


def test_non_timeout_exception_preserves_fail_open(runner, monkeypatch, app):
    monkeypatch.setattr(runner, "subprocess", SimpleNamespace(
        run=lambda *a,**k: (_ for _ in ()).throw(OSError("synthetic error"))
    ))
    monkeypatch.setattr(runner, "time", SimpleNamespace(monotonic=iter([0.0,0.004]).__next__))
    out=runner._run_unified_attention_sonar_sidecar(app)
    assert out["status"]=="FAIL_OPEN"
    assert out["error_type"]=="OSError"
    assert out["timed_out"] is False
    assert out["elapsed_ms"] == 4
    assert "synthetic error" not in str(out)


def test_missing_source_preserves_skip_without_launch(runner, monkeypatch, tmp_path):
    monkeypatch.setattr(runner,"subprocess",SimpleNamespace(
        run=lambda *_a,**_k: (_ for _ in ()).throw(AssertionError("must not run"))
    ))
    out=runner._run_unified_attention_sonar_sidecar(tmp_path)
    assert out == {"status":"SKIP_SOURCE_MISSING",
                   "execution_effect":"NONE","decision_authority":"NONE"}


def test_monotonic_elapsed_is_bounded_below_zero(runner,monkeypatch,app):
    monkeypatch.setattr(runner, "subprocess",SimpleNamespace(
        run=lambda cmd,**kw: subprocess.CompletedProcess(cmd,0,"","")
    ))
    monkeypatch.setattr(runner,"time",SimpleNamespace(monotonic=iter([20.0,19.999]).__next__))
    assert runner._run_unified_attention_sonar_sidecar(app)["elapsed_ms"]==0


def test_synthetic_timeout_can_leave_child_temp_after_force_termination(tmp_path):
    """Mechanism demonstration, not production causality or cleanup authorization."""
    src=tmp_path/"child.py"
    src.write_text(
        "from pathlib import Path\n"
        "import time\n"
        "Path('temporary.tmp').write_bytes(b'FIXTURE_UNFINISHED')\n"
        "time.sleep(10)\n"
    )
    with pytest.raises(subprocess.TimeoutExpired):
        subprocess.run([sys.executable,str(src)],cwd=tmp_path,timeout=0.5,
                       capture_output=True,check=False)
    assert (tmp_path/"temporary.tmp").read_bytes()==b"FIXTURE_UNFINISHED"
