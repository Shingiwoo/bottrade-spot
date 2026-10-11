"""Synthetic S8 rollback rehearsal: fixtures never use real host files."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile

import pytest

SRC=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_s8_transactional_rollback_synthetic_v1.py"


def mod():
    spec=importlib.util.spec_from_file_location("spot_s8_rollback_synth", SRC)
    assert spec and spec.loader
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m


@pytest.fixture
def fixture_root():
    m=mod()
    with tempfile.TemporaryDirectory(prefix="spot_s8_rollback_qa_") as d:
        root=Path(d)
        (root/m.MARKER).write_text("FAKE_ONLY")
        for k in m.EXPECTED_TOP:(root/k).mkdir()
        (root/"units"/"bs.service").write_text("ExecStart=LEGACY\n")
        (root/"units"/"paper.service").write_text("Environment=PAPER\n")
        (root/"timers"/"bs.timer").write_text("OnCalendar=old\n")
        (root/"timers"/"paper.timer").write_text("OnCalendar=old\n")
        (root/"state"/"signals").mkdir()
        (root/"state"/"signals"/"ready.json").write_text('{"READY":"old"}')
        (root/"ledger"/"events.jsonl").write_text('{"id":"A","state":"PAPER"}\n')
        (root/"telegram"/"messages.json").write_text('{"signal_id":"A","message_id":42}')
        yield root


def test_full_synthetic_units_timers_nested_state_ledger_and_dedup_restore(fixture_root):
    m=mod();root=fixture_root
    original=m.file_manifest(root)
    receipt=m.freeze_synthetic(root)
    assert receipt["frozen"]==original
    (root/"units"/"bs.service").write_text("ExecStart=CANDIDATE\n")
    (root/"timers"/"bs.timer").write_text("OnCalendar=new\n")
    (root/"state"/"signals"/"ready.json").write_text('{"READY":"new"}')
    (root/"ledger"/"events.jsonl").write_text('{"id":"B","state":"PAPER"}\n')
    (root/"telegram"/"messages.json").write_text('{"signal_id":"B","message_id":99}')
    out=m.restore_synthetic(root)
    assert out["result"]=="SYNTHETIC_ROLLBACK_BYTE_PARITY_PASS"
    assert set(out["covered_domains"])==m.EXPECTED_TOP
    assert m.file_manifest(root)==original
    assert out["production_rollback_attested"] is False


def test_abort_snapshot_if_writer_running(fixture_root):
    m=mod();(fixture_root/".qa_writers_running").touch()
    with pytest.raises(m.RollbackBlocked,match="writer active"):
        m.freeze_synthetic(fixture_root)


def test_abort_restore_if_writer_running(fixture_root):
    m=mod();m.freeze_synthetic(fixture_root)
    (fixture_root/".qa_writers_running").touch()
    with pytest.raises(m.RollbackBlocked,match="writer still active"):
        m.restore_synthetic(fixture_root)


def test_tampered_frozen_ledger_denied_before_restore(fixture_root):
    m=mod();m.freeze_synthetic(fixture_root)
    (fixture_root/".frozen_epoch"/"ledger"/"events.jsonl").write_text("TAMPER")
    (fixture_root/"units"/"bs.service").write_text("CANDIDATE")
    with pytest.raises(m.RollbackBlocked,match="tamper"):
        m.restore_synthetic(fixture_root)
    assert (fixture_root/"units"/"bs.service").read_text()=="CANDIDATE"


def test_remote_telegram_side_effects_denied(fixture_root):
    m=mod();m.freeze_synthetic(fixture_root)
    p=fixture_root/".frozen_epoch"/"receipt.json"
    receipt=json.loads(p.read_text())
    receipt["remote_telegram_or_orders_mutated"]=True
    p.write_text(json.dumps(receipt))
    with pytest.raises(m.RollbackBlocked,match="external"):
        m.restore_synthetic(fixture_root)


def test_symlink_in_data_blocks_snapshot(fixture_root):
    m=mod()
    (fixture_root/"state"/"untrusted").symlink_to("/etc/passwd")
    with pytest.raises(m.RollbackBlocked,match="symlink"):
        m.freeze_synthetic(fixture_root)


def test_qa_cannot_point_to_real_host_dirs():
    m=mod()
    for path in ("/etc/systemd/system", "/opt/bottrade-spot", "/home"):
        with pytest.raises(m.RollbackBlocked):
            m.trusted_qa_root(Path(path))


def test_without_explicit_qa_marker_is_blocked(tmp_path):
    m=mod()
    with pytest.raises(m.RollbackBlocked):
        m.trusted_qa_root(tmp_path)


def test_duplicate_snapshot_fail_closed(fixture_root):
    m=mod()
    m.freeze_synthetic(fixture_root)
    with pytest.raises(m.RollbackBlocked,match="backup already exists"):
        m.freeze_synthetic(fixture_root)
