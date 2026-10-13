"""Separate P1 V2 BS-only once operator: strictly unexecuted source tests."""
from __future__ import annotations
from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
from subprocess import CompletedProcess,TimeoutExpired
from unittest.mock import patch
from types import SimpleNamespace
import json
import os
import pytest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py"
SHA="a"*40

def load():
    spec=spec_from_file_location("p1_stage_v2_natural_once_test",SCRIPT)
    module=module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_no_implicit_operation_without_explicit_root_once(monkeypatch,capsys):
    m=load()
    with patch("sys.argv",["one-shot","--source-sha",SHA,
            "--operator-sha256","b"*64,"--run-id","fresh-natural-20261013"]):
        with patch.object(m,"preflight",side_effect=AssertionError("MUST_NOT_RUN")):
            assert m.main()==4
    assert "BLOCKED_NO_EXPLICIT_ONCE_APPROVAL" in capsys.readouterr().out


@pytest.mark.parametrize("sha,op,token",[
    ("short","b"*64,"fresh-natural-20261013"),
    (SHA,"wrong","fresh-natural-20261013"),
    (SHA,"b"*64,"short"),
])
def test_wrong_parameters_rejected_before_files_and_services(sha,op,token):
    m=load()
    with patch.object(m.os,"geteuid",return_value=0):
        with pytest.raises(RuntimeError):
            m.preflight(sha,op,token)


def test_root_only_before_any_app_or_systemd_inspection():
    m=load()
    with patch.object(m.os,"geteuid",return_value=979):
        with patch.object(m,"_trusted_dir",side_effect=AssertionError("NO_ACCESS")):
            with pytest.raises(RuntimeError,match="ROOT_REQUIRED"):
                m.preflight(SHA,"b"*64,"fresh-natural-20261013")


def test_no_root_staging_broker_start_pointer_mutation():
    source=SCRIPT.read_text()
    assert "os.rename" not in source
    assert '["systemctl","start"' not in source
    assert '["systemctl","stop"' not in source
    assert '["systemctl","restart"' not in source
    assert '"daemon-reload"' not in source
    assert "APPROVED_FOR_PAPER_CUTOVER" in source
    assert "APPROVED_STAGE_V2_WRITER" not in source
    assert "--execute-approved-once" in source
    assert "PARENT_BUDGET_SECONDS=1080" in source
    assert "OUTER_WAIT_SECONDS=1140" in source


def test_one_shot_child_privileges_and_market_only_transport():
    m=load()
    root=m.RELEASES/SHA
    cfg={"app":root/"app","python":root/"venv/bin/python",
         "run_id":"natural_20261013_01","source_release_sha":SHA}
    argv=m._transient(cfg)
    text=" ".join(argv)
    for item in (
        "--property=User=spotv4bs", "--property=Group=spotv4bs",
        "--property=PrivateNetwork=yes",
        "--property=RestrictAddressFamilies=AF_UNIX",
        "--property=IPAddressDeny=any",
        "--property=NoNewPrivileges=yes",
        "--property=ProtectHome=yes",
        "--property=ProtectSystem=strict",
        "--property=KillMode=control-group",
        "--property=SendSIGKILL=yes",
        "--setenv=BLOCK_LIVE_ORDER=true",
        "--setenv=LIVE_TRADING=false",
        "--setenv=SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA="+SHA,
        "--setenv=SPOT_V4_S8_EXACT_MERGED_SHA="+SHA,
        "spot_v4_strategy_matrix_shadow_v1.py",
    ):
        assert item in text
    assert text.count("SPOT_V4_STAGE_V2_SOURCE_RELEASE_SHA")==1
    assert "canonical_signal_dev_paper" not in text
    assert "telegram" not in text.lower()


def test_broker_must_be_active_and_trusted_exact_source():
    m=load()
    assert m.TRUSTED_MARKET_BROKER_SHA=="3b433d6758c152d1a01166e0ae2fd08971e51303"
    assert m.MARKET_UNIT not in m.DENIED_UNITS
    assert len(m.DENIED_UNITS)==4
    assert len(m.TIMERS)==3


def test_missing_source_history_is_unobserved_not_pass(tmp_path):
    m=load()
    with patch.object(m,"_trusted_file",side_effect=AssertionError("NO_FILE")):
        assert m._v2_rows(tmp_path/"nonexistent.jsonl")==[]


def test_one_shot_token_reservation_is_exclusive_and_durable(tmp_path):
    m=load()
    path=tmp_path/"natural_20261013_01.started.json"
    payload={"model":"P1_STAGE_V2_ONCE_RESERVATION_V1","run_id":"natural_20261013_01"}
    m._reserve(path,payload)
    first=path.read_bytes()
    assert json.loads(first)==payload
    assert path.stat().st_mode & 0o077==0
    with pytest.raises(FileExistsError):
        m._reserve(path,payload)
    assert path.read_bytes()==first


def test_preflight_never_calls_execute_if_root_denied(monkeypatch,capsys):
    m=load()
    monkeypatch.setattr(m.os,"geteuid",lambda:979)
    with patch.object(m,"execute",side_effect=AssertionError("NO_RUNTIME")):
        with patch("sys.argv",["one-shot","--source-sha",SHA,
            "--operator-sha256","b"*64,"--run-id","fresh-natural-20261013",
            "--execute-approved-once"]):
            assert m.main()==4
    assert "BLOCKED_NATURAL_ONCE_PREFLIGHT" in capsys.readouterr().out


def test_root_result_does_not_claim_stage_when_no_new_rows(tmp_path,monkeypatch):
    m=load()
    monkeypatch.setattr(m,"RECEIPTS",tmp_path/"private")
    root=m.RELEASES/SHA
    cfg={"app":root/"app","python":root/"venv/bin/python",
         "run_id":"natural_20261013_01","source_release_sha":SHA,
         "started":m.RECEIPTS/"natural_20261013_01.started.json",
         "result":m.RECEIPTS/"natural_20261013_01.result.json"}
    monkeypatch.setattr(m,"_trusted_dir",lambda *a:None)
    monkeypatch.setattr(m,"_source_ready",lambda *a:None)
    monkeypatch.setattr(m,"_v2_rows",lambda *a:[])
    monkeypatch.setattr(m,"_unit",lambda *a:{"ActiveState":"inactive","UnitFileState":"disabled"})
    p=CompletedProcess(["systemd-run"],0)
    with patch.object(m.subprocess,"run",return_value=p) as command:
        out=m.execute(cfg)
    assert out["status"]=="UNOBSERVED_NO_NEW_V2_STAGE"
    assert command.call_args.kwargs["timeout"]==1140
    assert cfg["started"].exists() and cfg["result"].exists()
    assert not out["paper_cutover"] and not out["be_live_change"]
    assert not out["telegram_sent"]


def test_failed_cycle_retains_token_and_records_fail_closed(tmp_path,monkeypatch):
    m=load()
    monkeypatch.setattr(m,"RECEIPTS",tmp_path/"private")
    root=m.RELEASES/SHA
    cfg={"app":root/"app","python":root/"venv/bin/python",
         "run_id":"natural_20261013_02","source_release_sha":SHA,
         "started":m.RECEIPTS/"natural_20261013_02.started.json",
         "result":m.RECEIPTS/"natural_20261013_02.result.json"}
    monkeypatch.setattr(m,"_trusted_dir",lambda *a:None)
    monkeypatch.setattr(m,"_source_ready",lambda *a:None)
    monkeypatch.setattr(m,"_v2_rows",lambda *a:[])
    with patch.object(m.subprocess,"run",side_effect=TimeoutExpired("systemd-run",1140)):
        out=m.execute(cfg)
    assert out["status"]=="BLOCKED_NATURAL_ONCE_EXCEPTION"
    assert cfg["started"].exists() and cfg["result"].exists()
    assert "error_type" in out and out["error_type"]=="TimeoutExpired"


def test_stage_owner_no_new_network_scanner():
    owner=(ROOT/"scripts/spot_v4_unified_opportunity_v1.py").read_text()
    s=SCRIPT.read_text()
    assert "spot_v4_strategy_matrix_shadow_v1.py" in s
    assert "--stage-receipts-only" not in s
    assert "_dispatch_stage_v2_after_owner_unlock" in owner
