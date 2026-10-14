"""T6: verify BS state using a single owner-attested NOFOLLOW fd chain."""
from pathlib import Path
import os
import json
import errno
import pytest

from test_spot_v4_stage_v2_natural_once_operator_20261013 import load


def fixture(tmp_path):
    m=load()
    m.STATE=tmp_path/"bs"
    parent=m.STATE/"research"/"spot_v4_unified_opportunity_v1"
    parent.mkdir(parents=True,mode=0o700)
    for p in (m.STATE,m.STATE/"research",parent):
        p.chmod(0o700)
    p=parent/"latest.json"
    p.write_text('{"model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1"}')
    p.chmod(0o600)
    uid=os.geteuid()
    return m,p,uid


def test_exact_fd_bounded_read_of_owned_private_packet(tmp_path):
    m,p,uid=fixture(tmp_path)
    assert json.loads(m._read_bs_owned_blob(p,owner_uid=uid))["model"]=="SPOT_V4_UNIFIED_OPPORTUNITY_V1"


def test_only_missing_final_stage_history_may_be_unobserved(tmp_path):
    m,p,uid=fixture(tmp_path)
    history=p.with_name("stage_episode_continuity_v2.jsonl")
    assert m._read_bs_owned_blob(history,owner_uid=uid,allow_missing=True) is None
    with pytest.raises(FileNotFoundError):
        m._read_bs_owned_blob(history,owner_uid=uid,allow_missing=False)
    (m.STATE/"research"/"spot_v4_unified_opportunity_v1").rename(
        m.STATE/"research"/"owner_displaced")
    with pytest.raises((OSError,RuntimeError)):
        m._read_bs_owned_blob(history,owner_uid=uid,allow_missing=True)


@pytest.mark.parametrize("tamper", ["file_symlink","dangling_file_symlink","folder_symlink","research_symlink"])
def test_all_state_path_symlinks_are_blocked(tmp_path,tamper):
    m,p,uid=fixture(tmp_path)
    if tamper=="file_symlink":
        p.rename(p.with_name("real.json"))
        p.symlink_to(p.with_name("real.json"))
    elif tamper=="dangling_file_symlink":
        p.unlink();p.symlink_to(p.with_name("missing.json"))
    elif tamper=="folder_symlink":
        folder=p.parent
        folder.rename(folder.with_name("real_owner"))
        folder.symlink_to(folder.with_name("real_owner"),target_is_directory=True)
    else:
        res=m.STATE/"research"
        res.rename(m.STATE/"research_real")
        res.symlink_to(m.STATE/"research_real",target_is_directory=True)
    with pytest.raises((OSError,RuntimeError)) as exc:
        m._read_bs_owned_blob(p,owner_uid=uid,allow_missing=True)
    assert not isinstance(exc.value,FileNotFoundError)


@pytest.mark.parametrize("tamper", ["file_world_writable","file_hardlink","file_wrong_uid","research_group_writable","folder_group_writable","oversized"])
def test_wrong_identity_permissions_size_fail_closed(tmp_path,tamper):
    m,p,uid=fixture(tmp_path)
    if tamper=="file_world_writable":p.chmod(0o666)
    elif tamper=="file_hardlink":os.link(p,p.with_name("copy.json"))
    elif tamper=="file_wrong_uid":uid+=1
    elif tamper=="research_group_writable":(m.STATE/"research").chmod(0o770)
    elif tamper=="folder_group_writable":p.parent.chmod(0o770)
    elif tamper=="oversized":
        with p.open("wb") as f:f.truncate(8_000_001)
    with pytest.raises(RuntimeError):
        m._read_bs_owned_blob(p,owner_uid=uid)


def test_untrusted_path_outside_root_rejected(tmp_path):
    m,p,uid=fixture(tmp_path)
    with pytest.raises(RuntimeError,match="BS_SOURCE_OUTSIDE_STATE_ROOT"):
        m._read_bs_owned_blob(tmp_path/"untrusted.json",owner_uid=uid)


def test_other_filename_and_owner_rejected(tmp_path):
    m,p,uid=fixture(tmp_path)
    with pytest.raises(RuntimeError,match="BS_SOURCE_FILENAME_UNEXPECTED"):
        m._read_bs_owned_blob(p.parent/"secrets.txt",owner_uid=uid)
    with pytest.raises(RuntimeError,match="BS_STAGE_OWNER_MISMATCH"):
        m._read_bs_owned_blob(m.STATE/"research"/"another_owner"/
                              "stage_episode_continuity_v2.jsonl",owner_uid=uid,allow_missing=True)


def test_source_uses_attenuated_fd_no_reopen_read_bytes():
    source=(Path(__file__).resolve().parents[1]/
            "scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    start=source.index("def _read_bs_owned_blob")
    end=source.index("def _unit",start)
    block=source[start:end]
    assert "os.O_NOFOLLOW" in block
    assert "dir_fd=dfd" in block
    assert "os.fstat(fd)" in block
    assert "os.read(fd,8_000_001)" in block
    assert "path.read_bytes" not in block
    assert "_read_bs_owned_blob(root/\"latest.json\")" in source
    assert "_read_bs_owned_blob(p,allow_missing=True)" in source


def test_t5_frozen_release_pin_rejects_t6_source():
    import hashlib
    import importlib.util
    r=Path(__file__).resolve().parents[1]
    f=r/"scripts/ops/spot_v4_s8_p1_v2_t5_immutable_stage_inert_20261014.py"
    spec=importlib.util.spec_from_file_location("t5_frozen_manifest",f)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    rel="scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py"
    payload=(r/rel).read_bytes()
    blob=hashlib.sha1(b"blob "+str(len(payload)).encode()+b"\0"+payload).hexdigest()
    assert blob!=m.PINNED_STAGE_V2_T4_BLOBS[rel]
