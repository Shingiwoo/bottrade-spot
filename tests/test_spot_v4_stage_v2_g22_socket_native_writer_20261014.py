"""G2.2 real AF_UNIX -> fsynced native Stage V2 under sandbox sole writer lock."""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from copy import deepcopy

import pytest

from scripts.ops.spot_v4_s8_p1_g21_afunix_broker_20261014 import _bound_sandbox_listener
from scripts.ops.spot_v4_s8_p1_g22_sandbox_native_writer_20261014 import _handle_one_native_sandbox_connection
from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import JOURNAL
from test_spot_v4_stage_v2_t16_durable_reservation_trial_20261014 import setup
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    RUN_ID, RESERVATION, BEGIN, END, CHECKED, seal,
)

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(autouse=True)
def fixture_approval_nonproduction(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)


def real_cgroup():
    parts=Path("/proc/self/cgroup").read_text().strip().splitlines()
    assert len(parts)==1 and parts[0].startswith("0::")
    return parts[0][3:]


def server_options(store,source):
    return dict(
        test_store_owner_uid=os.geteuid(),
        test_expected_peer_uid=os.geteuid(),
        test_expected_peer_gid=os.getegid(),
        test_expected_cgroup=real_cgroup(),
        test_expected_unit="spot-p1-stage-v2-"+RUN_ID.lower()+".service",
        trusted_run_id=RUN_ID,
        trusted_source_sha=source,
        trusted_reservation_sha256=RESERVATION,
        trusted_reserved_at=BEGIN,
        trusted_expires_at=END,
        trusted_checked_at=CHECKED,
    )


def send_once(store,source,request,*,crash=False,options=None):
    with tempfile.TemporaryDirectory(prefix="bs_g22_",dir="/tmp") as place:
        parent=Path(place)
        payload=parent/"packet.json"
        payload.write_bytes((json.dumps(request,sort_keys=True,separators=(",",":"))+"\n").encode())
        with _bound_sandbox_listener(parent=parent) as listener:
            fd=os.open(store,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            kw=server_options(store,source)
            if options:kw.update(options)
            kw["test_store_dirfd"]=fd
            kw["test_crash_after_consumption"]=crash
            from concurrent.futures import ThreadPoolExecutor
            try:
                with ThreadPoolExecutor(max_workers=1) as pool:
                    future=pool.submit(_handle_one_native_sandbox_connection,listener,**kw)
                    client=(
                        "import json,socket,sys;"
                        "s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);s.settimeout(3);"
                        "s.connect(sys.argv[1]);"
                        "s.sendall(open(sys.argv[2],'rb').read());"
                        "data=s.recv(8192);print(data.decode());s.close()"
                    )
                    proc=subprocess.run([sys.executable,"-c",client,
                         str(parent/"g21-broker.sock"),str(payload)],
                         capture_output=True,text=True,timeout=6)
                    assert proc.returncode==0,proc.stderr
                    result=future.result(timeout=5)
                    assert json.loads(proc.stdout)==result
            finally:
                os.close(fd)
            return result


def test_native_appended_and_fsynced_through_real_process_socket(tmp_path):
    store,source,peer,req=setup(tmp_path)
    assert len((store/"stage_episode_continuity_v2.jsonl").read_text().splitlines())==1
    result=send_once(store,source,req)
    assert result["status"]=="TEST_ONLY_NATIVE_FSYNC_COMMITTED_HOLD"
    assert result["native_fsynced"] is True
    assert result["native_receipt_id"]==req["native_receipt"]["receipt_id"]
    assert result["kernel_peer_pid"]!=os.getpid()
    assert result["same_uid_isolation_unproven"] is True
    assert result["root_writer_verified"] is False
    assert result["root_signer_enabled"] is False
    assert result["runtime_acceptance_authorized"] is False
    assert result["automatic_retry_authorized"] is False
    assert len((store/"stage_episode_continuity_v2.jsonl").read_text().splitlines())==2
    consumed=json.loads((store/JOURNAL).read_text().splitlines()[0])
    assert consumed["native_receipt_id"]==req["native_receipt"]["receipt_id"]
    assert consumed["digest"]==result["consumed_journal_digest"]


def test_real_socket_replay_same_token_is_denied(tmp_path):
    store,source,peer,req=setup(tmp_path)
    assert send_once(store,source,req)["native_fsynced"] is True
    original=(store/"stage_episode_continuity_v2.jsonl").read_bytes()
    consumed=(store/JOURNAL).read_bytes()
    ret=send_once(store,source,req)
    assert ret["status"]=="G22_FAIL_CLOSED_HOLD"
    assert "STALE_BROKER_COUNT" in ret["reason"] or "ROOT_RESERVATION_ALREADY_CONSUMED" in ret["reason"]
    assert ret["automatic_retry_authorized"] is False
    assert (store/"stage_episode_continuity_v2.jsonl").read_bytes()==original
    assert (store/JOURNAL).read_bytes()==consumed


def test_real_socket_crash_after_consumption_burns_token(tmp_path):
    store,source,peer,req=setup(tmp_path)
    old=(store/"stage_episode_continuity_v2.jsonl").read_bytes()
    first=send_once(store,source,req,crash=True)
    assert first["status"]=="G22_FAIL_CLOSED_HOLD"
    assert "SIMULATED_CRASH_AFTER_DURABLE_CONSUMPTION" in first["reason"]
    assert (store/"stage_episode_continuity_v2.jsonl").read_bytes()==old
    assert len((store/JOURNAL).read_text().splitlines())==1
    second=send_once(store,source,req)
    assert second["status"]=="G22_FAIL_CLOSED_HOLD"
    assert "ROOT_RESERVATION_ALREADY_CONSUMED" in second["reason"]
    assert (store/"stage_episode_continuity_v2.jsonl").read_bytes()==old


def test_bad_run_from_real_client_never_consumes(tmp_path):
    store,source,peer,req=setup(tmp_path)
    altered=deepcopy(req)
    altered["run_id"]="untrusted_run_different_from_owner"
    seal(altered)
    result=send_once(store,source,altered)
    assert result["status"]=="G22_FAIL_CLOSED_HOLD"
    assert "UNTRUSTED_NATIVE_FRAME_SCOPE" in result["reason"]
    assert (store/JOURNAL).read_bytes()==b""
    assert len((store/"stage_episode_continuity_v2.jsonl").read_text().splitlines())==1


def test_private_ledger_wrong_mode_rejected_before_listener_accept(tmp_path):
    store,source,peer,req=setup(tmp_path)
    ledger=store/"stage_episode_continuity_v2.jsonl"
    ledger.chmod(0o644)
    with tempfile.TemporaryDirectory(prefix="bs_g22_",dir="/tmp") as place:
        with _bound_sandbox_listener(parent=Path(place)) as listener:
            fd=os.open(store,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import SoleWriterBoundaryRejected
                with pytest.raises(SoleWriterBoundaryRejected,match="BROKER_FILE_NOT_PRIVATE"):
                    _handle_one_native_sandbox_connection(
                        listener,test_store_dirfd=fd,**server_options(store,source))
            finally:os.close(fd)


def test_non_owner_uid_claim_rejected(tmp_path):
    store,source,peer,req=setup(tmp_path)
    with tempfile.TemporaryDirectory(prefix="bs_g22_",dir="/tmp") as place:
        with _bound_sandbox_listener(parent=Path(place)) as listener:
            fd=os.open(store,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import BrokerTransactionRejected
                with pytest.raises(BrokerTransactionRejected,match="G22_SANDBOX_NONROOT_OWNER_ONLY"):
                    _handle_one_native_sandbox_connection(
                        listener,test_store_dirfd=fd,**{
                        **server_options(store,source),
                        "test_store_owner_uid":os.geteuid()+1})
            finally:os.close(fd)


def test_other_uid_client_not_accepted_from_same_uid_sandbox(tmp_path):
    store,source,peer,req=setup(tmp_path)
    from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import BrokerTransactionRejected
    with tempfile.TemporaryDirectory(prefix="bs_g22_",dir="/tmp") as place:
        with _bound_sandbox_listener(parent=Path(place)) as listener:
            fd=os.open(store,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                with pytest.raises(BrokerTransactionRejected,match="G22_CROSS_UID_REQUIRES_ROOT_REVIEW"):
                    _handle_one_native_sandbox_connection(
                        listener,test_store_dirfd=fd,**{
                        **server_options(store,source),
                        "test_expected_peer_uid":os.geteuid()+1,
                        })
            finally:os.close(fd)


def test_same_uid_process_can_bypass_file_permissions_and_isolation_stays_hold(tmp_path):
    store,source,peer,req=setup(tmp_path)
    path=store/"stage_episode_continuity_v2.jsonl"
    before=path.read_bytes()
    # Real second OS process; same kernel UID can obtain WRITE FD despite
    # 0600. This TEST intentionally shows why root separation is not proven.
    result=subprocess.run([
        sys.executable,"-c",
        "import os,sys;fd=os.open(sys.argv[1],os.O_WRONLY);os.close(fd)",
        str(path),
    ],capture_output=True,text=True,timeout=3)
    assert result.returncode==0,result.stderr
    assert path.read_bytes()==before


def test_other_writer_lock_prevents_real_socket_commit(tmp_path):
    store,source,peer,req=setup(tmp_path)
    fd=os.open(store/".root_writer.lock",os.O_RDWR|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        result=send_once(store,source,req)
        assert result["status"]=="G22_FAIL_CLOSED_HOLD"
        assert "SOLE_BROKER_WRITER_BUSY" in result["reason"]
        assert (store/JOURNAL).read_bytes()==b""
    finally:
        fcntl.flock(fd,fcntl.LOCK_UN)
        os.close(fd)


def test_ledger_symlink_rejected_before_connection(tmp_path):
    store,source,peer,req=setup(tmp_path)
    ledger=store/"stage_episode_continuity_v2.jsonl"
    elsewhere=store.parent/"foreign_ledger"
    elsewhere.write_bytes(ledger.read_bytes())
    ledger.unlink()
    ledger.symlink_to(elsewhere)
    with tempfile.TemporaryDirectory(prefix="bs_g22_",dir="/tmp") as place:
        with _bound_sandbox_listener(parent=Path(place)) as listener:
            fd=os.open(store,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
            try:
                from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import SoleWriterBoundaryRejected
                with pytest.raises(SoleWriterBoundaryRejected,match="BROKER_FILE_MISSING_OR_SYMLINK"):
                    _handle_one_native_sandbox_connection(
                        listener,test_store_dirfd=fd,**server_options(store,source))
            finally:os.close(fd)
    assert elsewhere.read_bytes()


def test_root_isolation_not_claimed_by_sandbox_source():
    src=(ROOT/"scripts/ops/spot_v4_s8_p1_g22_sandbox_native_writer_20261014.py").read_text()
    assert "G22_CROSS_UID_REQUIRES_ROOT_REVIEW" in src
    assert "root_writer_verified" in src
    assert "pidfd_held_through_trial_callback" in src
    assert "root_signer_enabled" in src
