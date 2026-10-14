"""Root-only sole-writer storage preflight: synthetic paths only, never stage."""
from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import pytest

REPO=Path(__file__).resolve().parents[1]
SCRIPT=REPO/"scripts/ops/spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014.py"
def load():
    spec=spec_from_file_location("t14_sole_writer_preflight", SCRIPT)
    m=module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

M=load()

def fixtures(tmp_path):
    p=tmp_path/"isolated_broker"
    p.mkdir(mode=0o700)
    p.chmod(0o700)
    for name in (M.LEDGER_NAME,M.LOCK_NAME):
        f=p/name
        f.write_bytes(b"")
        f.chmod(0o600)
    return p

def read(p, *, owner=None):
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        return M._audit_private_store_fd(fd,expected_uid=os.geteuid() if owner is None else owner)
    finally:
        os.close(fd)

def denies(p,code,*,owner=None):
    with pytest.raises(M.SoleWriterBoundaryRejected,match=code):
        read(p,owner=owner)

def test_complete_private_storage_is_only_a_prerequisite(tmp_path):
    p=fixtures(tmp_path)
    r=read(p)
    assert r["status"]=="ROOT_STORAGE_PREREQUISITE_ONLY"
    assert r["broker_store_owner_uid"]==os.geteuid()
    assert r["ledger_inode"]==(p/M.LEDGER_NAME).stat().st_ino
    for key in ("root_signer_enabled","run_provenance_verified",
                "exclusive_writer_proven","receipt_append_authorized",
                "ready_mutation","paper_mutation","telegram_mutation",
                "be_mutation","live_order_change"):
        assert r[key] is False
    assert r["decision_authority"]=="NONE" and r["execution_effect"]=="NONE"


@pytest.mark.parametrize("name,chmod",[
    ("dir",0o755),("dir",0o770),("dir",0o777),("dir",0o500),
    (M.LEDGER_NAME,0o644),(M.LEDGER_NAME,0o660),
    (M.LEDGER_NAME,0o400),(M.LEDGER_NAME,0o700),
    (M.LOCK_NAME,0o664),(M.LOCK_NAME,0o646),
    (M.LOCK_NAME,0o400),
])
def test_any_owner_other_or_group_permission_breaks_isolation(tmp_path,name,chmod):
    p=fixtures(tmp_path)
    (p if name=="dir" else p/name).chmod(chmod)
    denies(p,"NOT_TRUSTED_ROOT_DIRECTORY" if name=="dir" else "BROKER_FILE_NOT_PRIVATE")


@pytest.mark.parametrize("name", [M.LEDGER_NAME,M.LOCK_NAME])
def test_missing_root_owned_protected_artifact_fails(tmp_path,name):
    p=fixtures(tmp_path)
    (p/name).unlink()
    denies(p,"BROKER_FILE_MISSING_OR_SYMLINK")


@pytest.mark.parametrize("name", [M.LEDGER_NAME,M.LOCK_NAME])
def test_symlink_root_owned_artifact_fails_without_touching_target(tmp_path,name):
    p=fixtures(tmp_path)
    f=p/name
    f.unlink()
    victim=tmp_path/"do_not_write.txt"
    victim.write_text("IMMUTABLE")
    f.symlink_to(victim)
    denies(p,"BROKER_FILE_MISSING_OR_SYMLINK")
    assert victim.read_text()=="IMMUTABLE"


@pytest.mark.parametrize("name", [M.LEDGER_NAME,M.LOCK_NAME])
def test_hardlinked_file_is_rejected(tmp_path,name):
    p=fixtures(tmp_path)
    os.link(p/name,tmp_path/"alias.bin")
    denies(p,"BROKER_FILE_NOT_PRIVATE")


@pytest.mark.parametrize("name", [M.LEDGER_NAME,M.LOCK_NAME])
def test_root_files_must_be_regular_not_directories(tmp_path,name):
    p=fixtures(tmp_path)
    (p/name).unlink()
    (p/name).mkdir()
    denies(p,"BROKER_FILE_NOT_PRIVATE")


def test_oversized_root_only_ledger_and_lock_are_rejected(tmp_path):
    p=fixtures(tmp_path)
    with (p/M.LEDGER_NAME).open("wb") as f:
        f.truncate(M.MAX_LEDGER_BYTES+1)
    denies(p,"BROKER_FILE_NOT_PRIVATE")
    (p/M.LEDGER_NAME).write_bytes(b"")
    with (p/M.LOCK_NAME).open("wb") as f:
        f.truncate(4097)
    denies(p,"BROKER_FILE_NOT_PRIVATE")


def test_different_owner_is_denied_even_if_private(tmp_path):
    p=fixtures(tmp_path)
    alt = os.geteuid()+1 if os.geteuid()!=65535 else 999
    denies(p,"NOT_TRUSTED_ROOT_DIRECTORY",owner=alt)


@pytest.mark.parametrize("bad_uid",[None,"root",True,-1])
def test_bad_internal_expected_owner_is_denied(tmp_path,bad_uid):
    p=fixtures(tmp_path)
    if bad_uid is None:
        bad_uid=None
    fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        with pytest.raises(M.SoleWriterBoundaryRejected,match="BAD_EXPECTED_UID"):
            M._audit_private_store_fd(fd,expected_uid=bad_uid)
    finally:
        os.close(fd)


def test_real_public_root_gate_rejects_unprivileged_agent_without_mutation():
    assert os.geteuid()!=0, "Test MUST run as unprivileged QA agent"
    with pytest.raises(M.SoleWriterBoundaryRejected,match="ROOT_SUPERVISOR_NOT_RUNNING"):
        M.require_root_only_store_preflight()


def test_public_root_only_gate_has_no_injected_path_or_uid():
    from inspect import signature
    assert not signature(M.require_root_only_store_preflight).parameters
    assert str(M.STORE_ROOT)=="/var/lib/bottrade-spot-s8/stage_v2_root_writer_v1"
    assert M.BS_UID==979
    assert "root_writer" in str(M.STORE_ROOT)
    assert "systemctl" not in SCRIPT.read_text()
    assert "subprocess" not in SCRIPT.read_text()
    assert "hmac.new" not in SCRIPT.read_text()


def test_current_bs_direct_owner_not_a_root_broker_or_natural_acceptance():
    owner=(REPO/"screener_v33/spot_v4/stage_episode_owner_ledger_v2.py").read_text()
    natural=(REPO/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "os.write(fd, payload[written:])" in owner
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in natural
    assert "return 0" not in natural
    assert "spot_v4_s8_p1_v2_t14_sole_writer_storage_gate" not in owner
    assert "spot_v4_s8_p1_v2_t14_sole_writer_storage_gate" not in natural
