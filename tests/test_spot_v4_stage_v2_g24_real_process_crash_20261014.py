"""G2.4 REAL subprocess broker hard exits, permanent consumed-token recovery HOLD.

No root, no trading activation. os._exit is performed in a separate forked
sandbox broker process ONLY; these are not exceptions pretending to be crashes.
"""
from __future__ import annotations

import json
import multiprocessing as mp
import os
from pathlib import Path
import socket
import subprocess
import sys
from copy import deepcopy

import pytest

from scripts.ops.spot_v4_s8_p1_g21_afunix_broker_20261014 import _bound_sandbox_listener
from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import JOURNAL
from test_spot_v4_stage_v2_g22_socket_native_writer_20261014 import (
    setup,send_once,server_options,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import seal

LEDGER="stage_episode_continuity_v2.jsonl"
CRASH_CODE=86


@pytest.fixture(autouse=True)
def synthetic_approval_only(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)


def _separate_broker_process(
    listener_fd:int,dirpath:str,params:dict,checkpoint:str,
) -> None:
    """Runs exclusively as a child process; exits abruptly at checkpoint."""
    import scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 as t16
    import scripts.ops.spot_v4_s8_p1_g23_sandbox_commit_signer_20261014 as signer
    from scripts.ops.spot_v4_s8_p1_g22_sandbox_native_writer_20261014 import (
        _handle_one_native_sandbox_connection,
    )
    if checkpoint in ("BEFORE_CONSUME","AFTER_CONSUME"):
        original=t16._append_consumed
        def kill_on_consume(*a,**kw):
            if checkpoint=="BEFORE_CONSUME":
                os._exit(CRASH_CODE)
            original(*a,**kw)
            os._exit(CRASH_CODE)
        t16._append_consumed=kill_on_consume
    elif checkpoint=="AFTER_NATIVE_FSYNC":
        original=t16._append_checked
        def kill_on_fsync(*a,**kw):
            original(*a,**kw)
            os._exit(CRASH_CODE)
        t16._append_checked=kill_on_fsync
    elif checkpoint=="AFTER_TEST_SIGNATURE":
        original=signer.signed_test_commit_while_locked
        def kill_on_sign(*a,**kw):
            original(*a,**kw)
            os._exit(CRASH_CODE)
        signer.signed_test_commit_while_locked=kill_on_sign
    else:
        raise RuntimeError("UNKNOWN_TEST_ONLY_CHECKPOINT")
    # Reconstruct inherited socket FD in the forked server, not a mock.
    ls=socket.socket(fileno=listener_fd)
    # The inherited FD is nonblocking because parent set a timeout; the
    # reconstructed Python socket must restore its own timeout metadata.
    ls.settimeout(3)
    dfd=os.open(dirpath,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        _handle_one_native_sandbox_connection(
            ls,test_store_dirfd=dfd,**params,
        )
    finally:
        os.close(dfd)
        ls.close()


def crashed_server(store,source,request,checkpoint,tmp_path):
    parent=tmp_path/"s"
    parent.mkdir(mode=0o700)
    with _bound_sandbox_listener(parent=parent) as listener:
        options=server_options(store,source)
        options["test_server_hmac_key"]=(
            b"G24_SYNTHETIC_TEST_SIGNING_KEY_FOR_ONLY_20261014"
        )
        fork=mp.get_context("fork")
        worker=fork.Process(target=_separate_broker_process,args=(
            listener.fileno(),str(store),options,checkpoint,
        ))
        worker.start()
        payload=tmp_path/"frame.json"
        payload.write_bytes(
            (json.dumps(request,sort_keys=True,separators=(",",":"))+"\n").encode()
        )
        cmd=(
            "import socket,sys;"
            "s=socket.socket(socket.AF_UNIX,socket.SOCK_SEQPACKET);s.settimeout(3);"
            "s.connect(sys.argv[1]);"
            "s.sendall(open(sys.argv[2],'rb').read());"
            "data=s.recv(8192);print(data.decode());s.close()"
        )
        try:
            client=subprocess.run(
                [sys.executable,"-c",cmd,str(parent/"g21-broker.sock"),str(payload)],
                capture_output=True,text=True,timeout=5,
            )
            worker.join(timeout=5)
            assert not worker.is_alive()
            assert worker.exitcode==CRASH_CODE,(
                checkpoint,worker.exitcode,client.stderr,
            )
            # A hard death is not a failclosed JSON acknowledgment.
            assert client.returncode==0,client.stderr
            assert client.stdout.strip()==""
        finally:
            if worker.is_alive():
                worker.kill()
                worker.join(timeout=3)


@pytest.mark.parametrize("checkpoint,expected_ledger,expected_journal",[
    ("BEFORE_CONSUME",1,0),
    ("AFTER_CONSUME",1,1),
    ("AFTER_NATIVE_FSYNC",2,1),
    ("AFTER_TEST_SIGNATURE",2,1),
])
def test_real_broker_death_and_restart_is_at_most_once(
    tmp_path,checkpoint,expected_ledger,expected_journal,
):
    store,source,peer,req=setup(tmp_path)
    crashed_server(store,source,req,checkpoint,tmp_path)
    ledger=(store/LEDGER).read_bytes()
    journal=(store/JOURNAL).read_bytes()
    assert len(ledger.splitlines())==expected_ledger
    assert len(journal.splitlines())==expected_journal
    # Fresh broker/server code and client connection, same durable state.
    retry=send_once(store,source,req)
    if checkpoint=="BEFORE_CONSUME":
        assert retry["status"]=="TEST_ONLY_NATIVE_FSYNC_COMMITTED_HOLD"
        assert len((store/LEDGER).read_bytes().splitlines())==2
        assert len((store/JOURNAL).read_bytes().splitlines())==1
    else:
        assert retry["status"]=="G22_FAIL_CLOSED_HOLD"
        assert retry["automatic_retry_authorized"] is False
        assert (store/LEDGER).read_bytes()==ledger
        assert (store/JOURNAL).read_bytes()==journal


def test_replay_with_new_transaction_after_consumed_crash_refused(tmp_path):
    store,source,peer,req=setup(tmp_path)
    crashed_server(store,source,req,"AFTER_CONSUME",tmp_path)
    attacker=deepcopy(req)
    attacker["native_receipt"]["event_kind"]="REPLAY_RENAMED_CANDLE"
    from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
    attacker["native_receipt"]["receipt_id"]=_digest({
        k:v for k,v in attacker["native_receipt"].items() if k!="receipt_id"
    })
    seal(attacker)
    retry=send_once(store,source,attacker)
    assert retry["status"]=="G22_FAIL_CLOSED_HOLD"
    assert retry["automatic_retry_authorized"] is False
    assert len((store/LEDGER).read_bytes().splitlines())==1


def test_real_socket_future_candle_is_rejected_without_journal(tmp_path):
    store,source,peer,req=setup(tmp_path)
    attacker=deepcopy(req)
    # Candle ending AFTER evaluated_at must not generate native receipt.
    attacker["native_receipt"]["source_close_time"]="2026-10-13T03:00:00+00:00"
    from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
    attacker["native_receipt"]["receipt_id"]=_digest({
        k:v for k,v in attacker["native_receipt"].items() if k!="receipt_id"
    })
    seal(attacker)
    output=send_once(store,source,attacker)
    assert output["status"]=="G22_FAIL_CLOSED_HOLD"
    assert len((store/LEDGER).read_bytes().splitlines())==1
    assert (store/JOURNAL).read_bytes()==b""


@pytest.mark.parametrize("checkpoint,expected_state",[
    ("BEFORE_CONSUME","HOLD_NO_CONSUMPTION_EVIDENCE"),
    ("AFTER_CONSUME","HOLD_CONSUMED_RECEIPT_NOT_PRESENT"),
    ("AFTER_NATIVE_FSYNC","OBSERVED_EXACT_RECEIPT_WATCH_ONLY"),
    ("AFTER_TEST_SIGNATURE","OBSERVED_EXACT_RECEIPT_WATCH_ONLY"),
])
def test_root_style_readonly_reconciliation_after_actual_process_death(
    tmp_path,checkpoint,expected_state,
):
    from scripts.ops.spot_v4_s8_p1_v2_t20_reconciliation_trial_20261014 import (
        _trial_readonly_reconciliation,
    )
    store,source,peer,req=setup(tmp_path)
    crashed_server(store,source,req,checkpoint,tmp_path)
    dirfd=os.open(store,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        result=_trial_readonly_reconciliation(
            dirfd,test_expected_owner_uid=os.geteuid(),
            test_trusted_preexisting_rows=1,
        )
    finally:
        os.close(dirfd)
    assert expected_state in result["flags"]
    assert result["status"]=="HOLD_FOR_INDEPENDENT_ROOT_REVIEW"
    assert result["automatic_retry_authorized"] is False
    assert result["root_attestation_valid"] is False


def test_torn_native_ledger_after_crash_fails_closed_on_restart(tmp_path):
    store,source,peer,req=setup(tmp_path)
    crashed_server(store,source,req,"AFTER_NATIVE_FSYNC",tmp_path)
    ledger=store/LEDGER
    with ledger.open("ab") as f:
        f.write(b'{"incomplete":"power-loss"')
        f.flush()
        os.fsync(f.fileno())
    original=ledger.read_bytes()
    try:
        result=send_once(store,source,req)
    except (ValueError,OSError):
        # Transport may fail closed before returning JSON if malformed
        # native ledger aborts outside the modeled handler scope.
        result=None
    if result is not None:
        assert result["status"]=="G22_FAIL_CLOSED_HOLD"
    assert ledger.read_bytes()==original
    assert len((store/JOURNAL).read_bytes().splitlines())==1


def test_forged_source_symbol_after_rehash_rejected_before_journal(tmp_path):
    store,source,peer,req=setup(tmp_path)
    attacker=deepcopy(req)
    attacker["native_receipt"]["symbol"]="FAKEUSDT"
    from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
    attacker["native_receipt"]["receipt_id"]=_digest({
        k:v for k,v in attacker["native_receipt"].items() if k!="receipt_id"
    })
    seal(attacker)
    output=send_once(store,source,attacker)
    assert output["status"]=="G22_FAIL_CLOSED_HOLD"
    assert len((store/LEDGER).read_bytes().splitlines())==1
    assert (store/JOURNAL).read_bytes()==b""


def test_backward_closed_bar_with_correct_hash_still_rejected(tmp_path):
    store,source,peer,req=setup(tmp_path)
    prior=json.loads((store/LEDGER).read_text().splitlines()[0])
    attacker=deepcopy(req)
    attacker["native_receipt"]["source_close_time"]=prior["source_close_time"]
    from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
    attacker["native_receipt"]["receipt_id"]=_digest({
        k:v for k,v in attacker["native_receipt"].items() if k!="receipt_id"
    })
    seal(attacker)
    output=send_once(store,source,attacker)
    assert output["status"]=="G22_FAIL_CLOSED_HOLD"
    assert len((store/LEDGER).read_bytes().splitlines())==1
    assert (store/JOURNAL).read_bytes()==b""
