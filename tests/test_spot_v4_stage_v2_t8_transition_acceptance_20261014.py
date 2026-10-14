"""T8: A causal PRE_GAINER seed must not satisfy natural transition acceptance.

Synthetic source test only: no root, service, protected state or market requests.
"""
from datetime import datetime, timezone
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch
import json

import pytest

from test_spot_v4_stage_v2_natural_once_operator_20261013 import load, SHA


def _row(stage, stamp, parent=None):
    return {
        "stage":stage, "evaluated_at":stamp,
        "source_release_sha":SHA,
        "previous_episode_receipt_id":parent,
        "previous_stage":"PRE_GAINER" if parent else "UNAVAILABLE",
        "event_kind":"NATIVE_CLOSED_1H_TRANSITION" if parent else None,
    }


def _execute(tmp_path, monkeypatch, rows_before, rows_after):
    m=load()
    m.RECEIPTS=tmp_path/"private"
    monkeypatch.setattr(m,"_trusted_dir",lambda *a:None)
    monkeypatch.setattr(m,"_source_ready",lambda *a:None)
    calls=iter((rows_before,rows_after))
    def synthetic_snapshot(_path):
        result=next(calls)
        if result is rows_after:
            # Natural ledger rows are appended AFTER the one-shot start
            # token's reservation, not before the operator invocation.
            for row in result[len(rows_before):]:
                row["evaluated_at"]=datetime.now(timezone.utc).isoformat()
        return result
    monkeypatch.setattr(m,"_v2_rows",synthetic_snapshot)
    monkeypatch.setattr(m,"_unit",lambda *a:{"ActiveState":"inactive",
                                           "UnitFileState":"disabled"})
    cfg={
        "app":m.RELEASES/SHA/"app", "python":m.RELEASES/SHA/"venv/bin/python",
        "run_id":"natural_t8_20261014_01", "source_release_sha":SHA,
        "started":m.RECEIPTS/"natural_t8_20261014_01.started.json",
        "result":m.RECEIPTS/"natural_t8_20261014_01.result.json",
    }
    with patch.object(m.subprocess,"run",return_value=CompletedProcess(["systemd-run"],0)):
        receipt=m.execute(cfg)
    assert cfg["started"].is_file()
    assert json.loads(cfg["result"].read_text())==receipt
    assert receipt["execution_effect"]=="NONE"
    assert receipt["paper_cutover"] is False
    return receipt


def test_no_new_v2_row_is_not_an_acceptance(tmp_path,monkeypatch):
    assert _execute(tmp_path,monkeypatch,[],[])["status"]=="UNOBSERVED_NO_NEW_V2_STAGE"


def test_first_native_pre_gainer_seed_is_not_transition(tmp_path,monkeypatch):
    seed=_row("PRE_GAINER",datetime.now(timezone.utc).isoformat())
    out=_execute(tmp_path,monkeypatch,[],[seed])
    assert out["status"]=="UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION"
    assert out["v2_rows_after"]==1


def test_second_coin_seed_alone_is_not_transition(tmp_path,monkeypatch):
    old=_row("PRE_GAINER",datetime.now(timezone.utc).isoformat())
    fresh=_row("PRE_GAINER",datetime.now(timezone.utc).isoformat())
    out=_execute(tmp_path,monkeypatch,[old],[old,fresh])
    assert out["status"]=="UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION"


def test_native_transition_with_episode_parent_is_watch_observation(tmp_path,monkeypatch):
    now=datetime.now(timezone.utc).isoformat()
    seed=_row("PRE_GAINER",now)
    moved=_row("EARLY_GAINER",now,parent="a"*64)
    out=_execute(tmp_path,monkeypatch,[seed],[seed,moved])
    # T9: native transition in ledger is NOT attributed to the transient.
    assert out["status"]=="UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY"
    assert out["run_provenance_verified"] is False
    assert out["ready_authority"]=="NONE"


@pytest.mark.parametrize("change",[
    {"stage":"EARLY_GAINER","previous_episode_receipt_id":None},
    {"stage":"PRE_GAINER","previous_episode_receipt_id":"a"*64},
    {"stage":"EARLY_GAINER","previous_stage":"UNAVAILABLE"},
    {"stage":"EARLY_GAINER","event_kind":None},
])
def test_unattributed_row_never_confers_transition_success(tmp_path,monkeypatch,change):
    row=_row("EARLY_GAINER",datetime.now(timezone.utc).isoformat(),
             parent="a"*64)
    row.update(change)
    out=_execute(tmp_path,monkeypatch,[],[row])
    assert out["status"]=="UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION"


@pytest.mark.parametrize("status,expected",[
    ("UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION",3),
    ("UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY",3),
    ("OBSERVED_V2_STAGE_WATCH_ONLY",4),
    ("BLOCKED_NATURAL_ONCE_EXCEPTION",4),
])
def test_cli_exit_status_enforces_transition_gate(monkeypatch,status,expected):
    m=load()
    monkeypatch.setattr(m,"preflight",lambda *a:{"run_id":"synthetic"})
    monkeypatch.setattr(m,"execute",lambda *a:{"status":status})
    with patch("sys.argv",["t8","--source-sha",SHA,
            "--operator-sha256","b"*64,
            "--run-id","synthetic_t8_20261014",
            "--execute-approved-once"]):
        assert m.main()==expected


def test_T8_never_modifies_original_sidecar_or_root_stager():
    repo=Path(__file__).resolve().parents[1]
    one=(repo/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION" in one
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in one
    assert "PRE_GAINER" in one
    assert "systemd-run" in one
