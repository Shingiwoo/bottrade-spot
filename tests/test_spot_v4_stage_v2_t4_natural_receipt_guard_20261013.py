"""T4: Real Stage V2 ledger read and fail-closed once receipt regression."""
from __future__ import annotations
import json
from pathlib import Path
from unittest.mock import patch
import pytest

from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V2_LEDGER, seed_from_verified_v1_owner,
)
import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
from test_spot_v4_stage_episode_owner_ledger_v2_20261013 import _root
from test_spot_v4_stage_v2_natural_once_operator_20261013 import load, SHA


def test_actual_v2_owner_seed_passes_natural_ledger_validator(tmp_path, monkeypatch):
    monkeypatch.setattr(writer, "_operator_approved", lambda *a: True)
    root, kw = _root(tmp_path)
    assert seed_from_verified_v1_owner(**kw)["appended"] == 1
    ledger = root / V2_LEDGER
    m = load()
    # Fixture files are owned by the nonroot QA account, not production
    # spotv4bs UID979. Check real source parsing/digest/chain separately.
    monkeypatch.setattr(m, "STATE", tmp_path)
    raw=m._read_bs_owned_blob
    monkeypatch.setattr(m,"_read_bs_owned_blob",
                        lambda p,allow_missing=False:
                        raw(p,allow_missing=allow_missing,owner_uid=__import__("os").geteuid()))
    rows = m._v2_rows(ledger)
    assert len(rows) == 1
    assert rows[0]["model"] == "SPOT_V4_STAGE_PROVENANCE_RECEIPT_V2"
    assert rows[0]["stage_state"]["stage"] == "PRE_GAINER"
    assert rows[0]["decision_authority"] == "NONE"


@pytest.mark.parametrize("change", ["digest", "chain", "torn", "world_readable"])
def test_valid_seed_tamper_or_wrong_mode_rejected(tmp_path, monkeypatch, change):
    monkeypatch.setattr(writer, "_operator_approved", lambda *a: True)
    root, kw = _root(tmp_path)
    assert seed_from_verified_v1_owner(**kw)["appended"] == 1
    ledger = root / V2_LEDGER
    m = load()
    monkeypatch.setattr(m, "STATE", tmp_path)
    raw=m._read_bs_owned_blob
    monkeypatch.setattr(m,"_read_bs_owned_blob",
                        lambda p,allow_missing=False:
                        raw(p,allow_missing=allow_missing,owner_uid=__import__("os").geteuid()))
    if change == "world_readable":
        ledger.chmod(0o644)
        with pytest.raises(RuntimeError, match="BS_SOURCE_FILE_UNTRUSTED"):
            m._v2_rows(ledger)
        return
    data = json.loads(ledger.read_text())
    if change == "digest":
        data["stage_state"]["stage"] = "ACTIVE_MOVER"
    if change == "chain":
        data["previous_v2_receipt_id"] = "a"*64
        from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
        data["receipt_id"] = _digest({k:v for k,v in data.items() if k!="receipt_id"})
    ledger.write_text(json.dumps(data)+"\n" if change!="torn" else json.dumps(data))
    with pytest.raises((RuntimeError, ValueError)):
        m._v2_rows(ledger)


def test_dangling_ledger_symlink_is_not_missing_history(tmp_path):
    m = load()
    folder=tmp_path/"research"/"spot_v4_unified_opportunity_v1"
    folder.mkdir(parents=True,mode=0o700)
    folder.chmod(0o700)
    p = folder/"stage_episode_continuity_v2.jsonl"
    p.symlink_to(tmp_path/"missing-real-ledger.jsonl")
    m.STATE=tmp_path
    raw=m._read_bs_owned_blob
    m._read_bs_owned_blob=lambda path,allow_missing=False:raw(
        path,allow_missing=allow_missing,owner_uid=__import__("os").geteuid())
    with pytest.raises(OSError):
        m._v2_rows(p)


def _cfg(m, tmp_path, name):
    m.RECEIPTS = tmp_path/"private"
    root = m.RELEASES/SHA
    return {
        "app":root/"app", "python":root/"venv/bin/python",
        "run_id":name, "source_release_sha":SHA,
        "started":m.RECEIPTS/(name+".started.json"),
        "result":m.RECEIPTS/(name+".result.json"),
    }


@pytest.mark.parametrize("error", [
    ValueError("INVALID_V2_OWNER_LEDGER_CHAIN"),
    RuntimeError("V2_HISTORY_PRIVATE_MODE_REQUIRED"),
    RuntimeError("V2_HISTORY_SYMLINK"),
])
def test_bad_ledger_after_durable_token_always_writes_fail_receipt(
        tmp_path, monkeypatch, error):
    m=load()
    cfg=_cfg(m,tmp_path,"natural_t4_error_20261013")
    monkeypatch.setattr(m,"_trusted_dir",lambda *a:None)
    monkeypatch.setattr(m,"_source_ready",lambda *a:None)
    def fail_ledger(_p):
        raise error
    monkeypatch.setattr(m,"_v2_rows",fail_ledger)
    with patch.object(m.subprocess,"run",side_effect=AssertionError("MUST_NOT_RUN")) as run:
        result=m.execute(cfg)
    run.assert_not_called()
    assert result["status"]=="BLOCKED_NATURAL_ONCE_EXCEPTION"
    assert result["error_type"]==type(error).__name__
    assert cfg["started"].is_file()
    assert cfg["result"].is_file()
    assert json.loads(cfg["result"].read_text())==result
    assert cfg["started"].stat().st_mode & 0o077==0
    assert cfg["result"].stat().st_mode & 0o077==0
    with pytest.raises(FileExistsError):
        m._reserve(cfg["started"],{"model":"UNTRUSTED_REPLAY"})


@pytest.mark.parametrize("observed,expected_exit", [
    # T9: former WATCH-success code is intentionally retired until the
    # one-shot has independently verified per-run producer attribution.
    ("OBSERVED_V2_STAGE_WATCH_ONLY",4),
    ("UNOBSERVED_NO_NEW_V2_STAGE",3),
    ("BLOCKED_NATURAL_ONCE_EXCEPTION",4),
])
def test_unobserved_is_distinct_nonacceptance_exit(
        monkeypatch, capsys, observed, expected_exit):
    m=load()
    monkeypatch.setattr(m,"preflight",lambda *a:{"run_id":"synthetic"})
    monkeypatch.setattr(m,"execute",lambda *a:{"status":observed})
    from unittest.mock import patch
    with patch("sys.argv",["once",
                "--source-sha",SHA,"--operator-sha256","b"*64,
                "--run-id","synthetic_run_20261013",
                "--execute-approved-once"]):
        assert m.main()==expected_exit
    assert observed in capsys.readouterr().out


def test_old_t3_manifest_fails_closed_when_t4_natural_operator_changes():
    """Previous approved-source pin is immutable, never widened in place."""
    import hashlib
    from importlib.util import spec_from_file_location, module_from_spec
    repo=Path(__file__).resolve().parents[1]
    old=repo/"scripts/ops/spot_v4_s8_p1_v2_t3_immutable_stage_inert_20261013.py"
    spec=spec_from_file_location("previous_t3_stager",old)
    m=module_from_spec(spec)
    spec.loader.exec_module(m)
    rel="scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py"
    data=(repo/rel).read_bytes()
    actual=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    assert actual != m.PINNED_STAGE_V2_T2_BLOBS[rel]
