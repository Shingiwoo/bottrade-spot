"""T9: concurrent valid V2 ledger writes must never confer a once-run PASS."""
from datetime import datetime, timezone
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch
import json

import pytest

from test_spot_v4_stage_v2_t8_transition_acceptance_20261014 import _execute, _row
from test_spot_v4_stage_v2_natural_once_operator_20261013 import SHA, load


def test_alien_writer_transition_during_once_is_only_unattributed(tmp_path, monkeypatch):
    now=datetime.now(timezone.utc).isoformat()
    seed=_row("PRE_GAINER",now)
    # Exactly this same ledger shape could be appended by another owner.
    transition=_row("EARLY_GAINER",now,parent="f"*64)
    observed=_execute(tmp_path,monkeypatch,[seed],[seed,transition])
    assert observed["status"]=="UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY"
    assert observed["run_provenance_verified"] is False
    assert observed["execution_effect"]=="NONE"


def test_seed_only_remains_nonacceptance(tmp_path, monkeypatch):
    seed=_row("PRE_GAINER",datetime.now(timezone.utc).isoformat())
    observed=_execute(tmp_path,monkeypatch,[],[seed])
    assert observed["status"]=="UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION"
    assert observed["run_provenance_verified"] is False


def test_mixed_seed_and_transition_stays_unattributed(tmp_path, monkeypatch):
    now=datetime.now(timezone.utc).isoformat()
    seed=_row("PRE_GAINER",now)
    transition=_row("EARLY_GAINER",now,parent="e"*64)
    observed=_execute(tmp_path,monkeypatch,[],[seed,transition])
    assert observed["status"]=="UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY"
    assert observed["v2_rows_after"]==2


@pytest.mark.parametrize("status,rc",[
    ("UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY",3),
    ("UNOBSERVED_NO_NEW_V2_STAGE",3),
    ("UNOBSERVED_V2_SEED_ONLY_NO_TRANSITION",3),
    ("OBSERVED_V2_STAGE_WATCH_ONLY",4),
    ("BLOCKED_NATURAL_ONCE_EXCEPTION",4),
])
def test_exit_code_denies_unbound_success(monkeypatch, capsys, status, rc):
    m=load()
    monkeypatch.setattr(m,"preflight",lambda *a:{"run_id":"synthetic"})
    monkeypatch.setattr(m,"execute",lambda *a:{"status":status})
    with patch("sys.argv",["t9","--source-sha",SHA,
             "--operator-sha256","b"*64,"--run-id","synthetic_t9_20261014",
             "--execute-approved-once"]):
        assert m.main()==rc
    assert status in capsys.readouterr().out


def test_source_prohibits_unverified_zero_exit_or_runtime_deploy():
    root=Path(__file__).resolve().parents[1]
    source=(root/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert 'status="UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY"' in source
    assert '"run_provenance_verified":False' in source
    assert '    if result.get("status") == "OBSERVED_V2_STAGE_WATCH_ONLY":' not in source
    assert "os.rename" not in source
    assert '["systemctl","start"' not in source
