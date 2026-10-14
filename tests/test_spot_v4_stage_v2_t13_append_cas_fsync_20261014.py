"""T13: real temporary ledger CAS + post-fsync bytes, NO root or market API."""
import hashlib
import json
from copy import deepcopy
from pathlib import Path
import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V2_LEDGER, _append_checked, _locked_dir, _read_ledger,
)
from test_spot_v4_stage_episode_owner_ledger_v2_20261013 import _root, seed_from_verified_v1_owner


@pytest.fixture(autouse=True)
def _test_only_root_marker(monkeypatch):
    # Match the source owner's test fixture; never create an actual marker.
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args: True)


def _setup(tmp_path):
    root,kwargs=_root(tmp_path)
    assert seed_from_verified_v1_owner(**kwargs)["appended"]==1
    previous=json.loads((root/V2_LEDGER).read_text().splitlines()[0])
    proposed=deepcopy(previous)
    proposed.update(
        stage="EARLY_GAINER",previous_stage="PRE_GAINER",
        previous_episode_receipt_id=previous["receipt_id"],
        previous_v2_receipt_id=previous["receipt_id"],
        source_close_time="2026-10-13T02:00:00+00:00",
        evaluated_at="2026-10-13T02:00:20+00:00",
        event_kind="SYNTHETIC_NATIVE_CLOSED_1H",
    )
    proposed["stage_state"]["stage"]="EARLY_GAINER"
    proposed["receipt_id"]=_digest({k:v for k,v in proposed.items() if k!="receipt_id"})
    return root,previous,proposed


def _append(root,row,count,tail):
    with _locked_dir(root) as fd:
        return _append_checked(fd,row,count,expected_tail_receipt_id=tail)


def test_live_temp_ledger_fsync_witness_tracks_exact_appended_bytes(tmp_path):
    root,previous,proposed=_setup(tmp_path)
    file=root/V2_LEDGER
    first=file.read_bytes()
    proof=_append(root,proposed,1,previous["receipt_id"])
    after=file.read_bytes()
    assert after.startswith(first)
    assert len(after.splitlines())==2
    assert proof["receipt_id"]==proposed["receipt_id"]
    assert proof["prior_receipt_id"]==previous["receipt_id"]
    assert proof["prior_count"]==1
    assert proof["start_offset"]==len(first)
    assert proof["end_offset"]==len(after)
    assert proof["payload_sha256"]==hashlib.sha256(after[len(first):]).hexdigest()
    assert proof["inode"]==file.stat().st_ino
    assert proof["device"]==file.stat().st_dev
    assert proof["file_fsynced"] is True and proof["authority"]=="WATCH_ONLY"
    assert "run_id" not in proof and "mac_sha256" not in proof
    with _locked_dir(root) as fd:
        assert len(_read_ledger(fd,V2_LEDGER,required=True))==2


@pytest.mark.parametrize("claimed_count",[0,2,-1,True])
def test_old_or_invalid_snapshot_count_never_appends(tmp_path,claimed_count):
    root,previous,proposed=_setup(tmp_path)
    before=(root/V2_LEDGER).read_bytes()
    with pytest.raises(ValueError):
        _append(root,proposed,claimed_count,previous["receipt_id"])
    assert (root/V2_LEDGER).read_bytes()==before


def test_same_count_but_different_tail_id_refused(tmp_path):
    root,previous,proposed=_setup(tmp_path)
    before=(root/V2_LEDGER).read_bytes()
    proposed["previous_v2_receipt_id"]="a"*64
    proposed["receipt_id"]=_digest({k:v for k,v in proposed.items() if k!="receipt_id"})
    with pytest.raises(ValueError,match="STALE_OWNER_LEDGER_CAS"):
        _append(root,proposed,1,"a"*64)
    assert (root/V2_LEDGER).read_bytes()==before


def test_new_receipt_parent_must_match_previous_owner_digest(tmp_path):
    root,previous,proposed=_setup(tmp_path)
    proposed["previous_v2_receipt_id"]=None
    proposed["receipt_id"]=_digest({k:v for k,v in proposed.items() if k!="receipt_id"})
    with pytest.raises(ValueError,match="PARENT_OR_HASH_MISMATCH"):
        _append(root,proposed,1,previous["receipt_id"])


def test_new_receipt_hash_mismatch_denied_without_write(tmp_path):
    root,previous,proposed=_setup(tmp_path)
    before=(root/V2_LEDGER).read_bytes()
    proposed["symbol"]="TAMPERUSDT"
    with pytest.raises(ValueError,match="PARENT_OR_HASH_MISMATCH"):
        _append(root,proposed,1,previous["receipt_id"])
    assert (root/V2_LEDGER).read_bytes()==before


def test_external_valid_hash_row_added_after_snapshot_denies_stale_owner(tmp_path):
    root,previous,proposed=_setup(tmp_path)
    # The first owner appended after caller's prior V2 snapshot; a second
    # invocation cannot use its old count or tail, even with valid row.
    _append(root,proposed,1,previous["receipt_id"])
    before=(root/V2_LEDGER).read_bytes()
    with pytest.raises(ValueError,match="STALE_OWNER_LEDGER_CAS"):
        _append(root,proposed,1,previous["receipt_id"])
    assert (root/V2_LEDGER).read_bytes()==before


def test_existing_ledger_hash_corruption_rejected_before_append(tmp_path):
    root,previous,proposed=_setup(tmp_path)
    file=root/V2_LEDGER
    old=json.loads(file.read_text().splitlines()[0]);old["symbol"]="INVALID"
    file.write_text(json.dumps(old)+"\n")
    before=file.read_bytes()
    with pytest.raises(ValueError,match="HASH_MISMATCH"):
        _append(root,proposed,1,previous["receipt_id"])
    assert file.read_bytes()==before


def test_stale_positive_count_never_creates_missing_ledger(tmp_path):
    root=tmp_path/"root"
    root.mkdir(mode=0o700)
    row={"previous_v2_receipt_id":"b"*64}
    row["receipt_id"]=_digest(row)
    with pytest.raises(FileNotFoundError):
        _append(root,row,1,"b"*64)
    assert not (root/V2_LEDGER).exists()


def test_no_runtime_wiring_or_root_signature_claim():
    src=Path(__file__).resolve().parents[1]
    code=(src/"screener_v33/spot_v4/stage_episode_owner_ledger_v2.py").read_text()
    once=(src/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "V2_APPEND_STALE_OWNER_LEDGER_CAS" in code
    assert "os.fsync(fd)" in code and "os.fsync(dirfd)" in code
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in once
    assert "return 0" not in once
