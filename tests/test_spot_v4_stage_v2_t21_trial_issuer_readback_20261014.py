"""T21 temporary-file native post-fsync readback + T10 synthetic HMAC tests."""
from __future__ import annotations

from copy import deepcopy
import fcntl
import hashlib
import os
from pathlib import Path

import pytest

from scripts.ops.spot_v4_s8_p1_v2_t21_trial_issuer_readback_20261014 import (
    _trial_issue_proof_after_readback,
)
from scripts.ops.spot_v4_s8_p1_v2_t10_root_run_proof_contract_20261014 import (
    verify_root_supervisor_proof, RunAttributionRejected,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import BrokerTransactionRejected
from test_spot_v4_stage_v2_t16_durable_reservation_trial_20261014 import (
    setup,run,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    BEGIN,END,RESERVATION,RUN_ID,
    args as original_args,
    commit as t15_direct_append,
)

KEY=b"T21_FAKE_NON_ROOT_TEST_FIXTURE_KEY_32_BYTES_AND_MORE"
SIGNED="2026-10-13T02:03:00+00:00"
CHECKED="2026-10-13T02:04:00+00:00"
ROOT=Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def allow_only_synthetic_stage(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)


def trial(root,source,peer,request,witness,**overrides):
    kw={
        "test_owner_uid":os.geteuid(),
        "test_hmac_key":KEY,
        "test_expected_preexisting_rows":1,
        "run_id":RUN_ID,"source_sha":source,
        "reservation_sha256":RESERVATION,"reserved_at":BEGIN,
        "signed_at":SIGNED,"checked_at":CHECKED,
        "observed_peer":peer,
        "append_witness":witness,
    }
    kw.update(overrides)
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        return _trial_issue_proof_after_readback(fd,**kw)
    finally:os.close(fd)


def fixture(tmp_path):
    root,source,peer,request=setup(tmp_path)
    commit=run(root,source,peer,request)
    return root,source,peer,request,commit["append_witness"]


def test_exact_consumed_and_fsynced_readback_matches_t10_schema(tmp_path):
    root,source,peer,request,witness=fixture(tmp_path)
    before=(root/"stage_episode_continuity_v2.jsonl").read_bytes()
    result=trial(root,source,peer,request,witness)
    assert result["status"]=="SIMULATED_HMAC_SCHEMA_COMPATIBLE_WATCH_ONLY"
    assert result["native_receipt_id"]==witness["receipt_id"]
    assert result["readback"]["payload_sha256"]==witness["payload_sha256"]
    assert result["synthetic_packet"]["transition_receipt_ids"]==[witness["receipt_id"]]
    assert result["root_issued"] is False
    assert result["native_writer_attributed"] is False
    assert result["actual_peer_verified"] is False
    assert result["runtime_acceptance_authorized"] is False
    assert result["automatic_retry_authorized"] is False
    assert result["decision_authority"]=="NONE"
    assert (root/"stage_episode_continuity_v2.jsonl").read_bytes()==before


def test_wrong_hmac_key_fails_existing_contract_even_if_packet_matches_native(tmp_path):
    root,source,peer,request,witness=fixture(tmp_path)
    result=trial(root,source,peer,request,witness)
    with pytest.raises(RunAttributionRejected,match="ROOT_MAC_MISMATCH"):
        verify_root_supervisor_proof(
            packet=result["synthetic_packet"],
            root_private_key=b"wrong key fake test secret 32 bytes long",
            run_id=RUN_ID,source_sha=source,reservation_sha256=RESERVATION,
            reserved_at=BEGIN,checked_at=CHECKED,
            validated_rows_before=[
                __import__("json").loads(x) for x in
                (root/"stage_episode_continuity_v2.jsonl").read_text().splitlines()[:1]
            ],
            validated_rows_after=[
                __import__("json").loads(x) for x in
                (root/"stage_episode_continuity_v2.jsonl").read_text().splitlines()
            ],
        )


@pytest.mark.parametrize("field,value,error",[
    ("reservation_sha256","b"*64,"TRIAL_PROOF_RECEIPT_RESERVATION_DRIFT"),
    ("source_sha","b"*40,"TRIAL_PROOF_RECEIPT_RESERVATION_DRIFT"),
    ("test_expected_preexisting_rows",0,"TRIAL_PROOF_CANNOT_ATTEST_RECONCILIATION"),
    ("test_hmac_key",b"too-short","TRIAL_HMAC_KEY_UNAVAILABLE"),
    ("signed_at","2026-10-13T01:55:00+00:00","TRIAL_PROOF_INVALID_TIME_ORDER"),
])
def test_untrusted_root_context_drift_denied(tmp_path,field,value,error):
    root,source,peer,request,witness=fixture(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match=error):
        trial(root,source,peer,request,witness,**{field:value})


@pytest.mark.parametrize("field,value,error",[
    ("receipt_id","f"*64,"TRIAL_PROOF_RECEIPT_RESERVATION_DRIFT"),
    ("payload_sha256","d"*64,"TRIAL_FSYNC_READBACK_DIGEST_MISMATCH"),
    ("inode",9_999_999,"TRIAL_FSYNC_LEDGER_FD_MISMATCH"),
    ("file_fsynced",False,"TRIAL_FSYNC_WITNESS_UNTRUSTED"),
    ("end_offset",500_000,"TRIAL_FSYNC_LEDGER_FD_MISMATCH"),
])
def test_caller_controlled_fsync_witness_mismatch_denied(tmp_path,field,value,error):
    root,source,peer,request,witness=fixture(tmp_path)
    altered=deepcopy(witness)
    altered[field]=value
    with pytest.raises(BrokerTransactionRejected,match=error):
        trial(root,source,peer,request,altered)


def test_reserialized_noncanonical_disk_row_cannot_be_attested(tmp_path):
    import json
    root,source,peer,request,witness=fixture(tmp_path)
    p=root/"stage_episode_continuity_v2.jsonl"
    rows=[json.loads(x) for x in p.read_text().splitlines()]
    prefix=(json.dumps(rows[0],sort_keys=True,separators=(",",":"))+"\n").encode()
    # JSON is semantically equal, but final row is NOT the byte-identical
    # canonical serialized receipt written by the trusted native writer.
    changed=(json.dumps(rows[1],sort_keys=False,separators=(",", ": "))+"\n").encode()
    p.write_bytes(prefix+changed)
    tampered=deepcopy(witness)
    tampered["start_offset"]=len(prefix)
    tampered["end_offset"]=len(prefix)+len(changed)
    tampered["payload_sha256"]=hashlib.sha256(changed).hexdigest()
    with pytest.raises(BrokerTransactionRejected,match="TRIAL_FSYNC_NONCANONICAL_NATIVE_BYTES"):
        trial(root,source,peer,request,tampered)


def test_unattributed_native_append_without_consumption_denied(tmp_path):
    root,source,peer,request=setup(tmp_path)
    witness=t15_direct_append(root,source,peer,request)["append_witness"]
    with pytest.raises(BrokerTransactionRejected,match="TRIAL_PROOF_CANNOT_ATTEST_RECONCILIATION"):
        trial(root,source,peer,request,witness)


def test_burned_token_without_receipt_denied(tmp_path):
    root,source,peer,request=setup(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match="SIMULATED_CRASH"):
        run(root,source,peer,request,crash=True)
    bogus={
        "receipt_id":request["native_receipt"]["receipt_id"],
        "prior_receipt_id":request["expected_tail_receipt_id"],
        "prior_count":1,
    }
    with pytest.raises(BrokerTransactionRejected,match="TRIAL_PROOF_CANNOT_ATTEST_RECONCILIATION"):
        trial(root,source,peer,request,bogus)


def test_writer_lock_contested_denied_without_readback(tmp_path):
    root,source,peer,request,witness=fixture(tmp_path)
    fd=os.open(root/".root_writer.lock",os.O_RDWR|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with pytest.raises(BrokerTransactionRejected,match="TRIAL_ISSUER_WRITER_BUSY"):
            trial(root,source,peer,request,witness)
    finally:
        fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)


def test_wrong_peer_cgroup_denied(tmp_path):
    root,source,peer,request,witness=fixture(tmp_path)
    bad=deepcopy(peer)
    bad["attested_peer_cgroup"]="/system.slice/not-stage.service"
    with pytest.raises(BrokerTransactionRejected,match="TRIAL_PROOF_PEER_MISMATCH"):
        trial(root,source,bad,request,witness)


def test_no_root_issuer_no_private_prod_secret_no_runtime_activation():
    from inspect import signature
    code=(ROOT/"scripts/ops/spot_v4_s8_p1_v2_t21_trial_issuer_readback_20261014.py").read_text()
    natural=(ROOT/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "TRIAL_ISSUER_REFUSES_ROOT" in code
    assert "SIMULATED_HMAC_SCHEMA_COMPATIBLE_WATCH_ONLY" in code
    assert "os.O_WRONLY" not in code
    assert "os.O_APPEND" not in code
    assert "os.fsync(" not in code
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in natural
    assert "return 0" not in natural
    assert "t21_trial_issuer_readback" not in natural
