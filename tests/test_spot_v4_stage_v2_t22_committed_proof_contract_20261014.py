"""T22 synthetic commit-proof schema and tamper tests; no root issuer."""
import hashlib
import hmac
import json
from pathlib import Path

import pytest

from scripts.ops.spot_v4_s8_p1_v2_t22_committed_proof_contract_20261014 import (
    MODEL,SCHEME,_canonical,verify_trial_commit_proof_v2,NativeCommitProofRejected,
)
from test_spot_v4_stage_v2_t16_durable_reservation_trial_20261014 import (
    setup as fixture_init, run as synthetic_commit,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    BEGIN,CHECKED,RUN_ID,RESERVATION,
)

KEY=b"T22_FAKE_TEST_KEY_DO_NOT_USE_IN_PRODUCTION_MORE_THAN_32_BYTES"
ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(autouse=True)
def synthetic_approval_only(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)

def seal(p):
    p["mac_sha256"]=hmac.new(
        KEY,_canonical({k:v for k,v in p.items() if k!="mac_sha256"}),
        hashlib.sha256,
    ).hexdigest()

def scenario(tmp_path):
    directory,sha,peer,request=fixture_init(tmp_path)
    result=synthetic_commit(directory,sha,peer,request)
    w=result["append_witness"]
    j=json.loads((directory/".consumed_reservations_v1.jsonl").read_text().splitlines()[0])
    rows=[json.loads(line) for line in
          (directory/"stage_episode_continuity_v2.jsonl").read_text().splitlines()]
    native=(json.dumps(rows[-1],sort_keys=True,separators=(",",":"))+"\n").encode()
    proof={
        "model":MODEL,"signing_scheme":SCHEME,
        "run_id":RUN_ID,"source_sha":sha,
        "reservation_sha256":RESERVATION,
        "systemd_unit":peer["systemd_unit"],
        "source_executable":"/opt/bottrade-spot/releases/"+sha+"/venv/bin/python",
        "attested_peer_uid":979,"attested_peer_gid":973,
        "attested_peer_pid":peer["attested_peer_pid"],
        "attested_peer_start_ticks":peer["attested_peer_start_ticks"],
        "attested_peer_cgroup":peer["attested_peer_cgroup"],
        "reserved_at":BEGIN,"consumed_at":CHECKED,
        "signed_at":"2026-10-13T02:03:00+00:00",
        "native_receipt_id":rows[-1]["receipt_id"],
        "previous_native_receipt_id":rows[-2]["receipt_id"],
        "native_receipt_count_before":1,
        "consumed_journal_digest":j["digest"],
        "native_payload_sha256":w["payload_sha256"],
        "native_ledger_device":w["device"],
        "native_ledger_inode":w["inode"],
        "native_start_offset":w["start_offset"],
        "native_end_offset":w["end_offset"],
        "decision_authority":"NONE","execution_effect":"NONE",
    }
    seal(proof)
    peer_for_validation={**peer,"attested_peer_gid":973}
    context={
        "test_root_key":KEY,
        "expected_run_id":RUN_ID,
        "expected_release_sha":sha,
        "expected_reservation_sha256":RESERVATION,
        "expected_checked_at":"2026-10-13T02:04:00+00:00",
        "observed_peer_from_test":peer_for_validation,
        "validated_native_rows":rows,
        "consumed_journal_row":j,
        "native_fsync_witness":w,
        "actual_native_payload_bytes":native,
    }
    return proof,context

def check(proof,context):
    return verify_trial_commit_proof_v2(proof=proof,**context)

def test_positive_consistency_is_not_root_authentication(tmp_path):
    proof,ctx=scenario(tmp_path)
    output=check(proof,ctx)
    assert output["status"]=="TEST_ONLY_CRYPTOGRAPHIC_COMMIT_CONSISTENCY"
    assert output["native_receipt_id"]==proof["native_receipt_id"]
    assert output["committed_payload_sha256"]==proof["native_payload_sha256"]
    for key in ("root_issuer_authenticated","native_producer_authenticated",
                "exclusive_root_writer_proven","runtime_acceptance_authorized",
                "automatic_retry_authorized"):
        assert output[key] is False

@pytest.mark.parametrize("field,value,reason",[
    ("reservation_sha256","9"*64,"V2_EXPECTED_SCOPE_MISMATCH"),
    ("source_sha","8"*40,"V2_EXPECTED_SCOPE_MISMATCH"),
    ("native_payload_sha256","f"*64,"V2_FSYNC_WITNESS_BINDING_MISMATCH"),
    ("consumed_journal_digest","d"*64,"V2_CONSUMED_RESERVATION_MISMATCH"),
    ("native_ledger_device",999999,"V2_FSYNC_WITNESS_BINDING_MISMATCH"),
    ("native_ledger_inode",999999,"V2_FSYNC_WITNESS_BINDING_MISMATCH"),
    ("native_start_offset",0,"V2_FSYNC_WITNESS_BINDING_MISMATCH"),
    ("native_end_offset",999999,"V2_FSYNC_WITNESS_BINDING_MISMATCH"),
    ("native_receipt_id","a"*64,"V2_NATIVE_RECEIPT_MISMATCH"),
    ("native_receipt_count_before",9,"V2_NATIVE_RECEIPT_MISMATCH"),
    ("attested_peer_uid",980,"V2_PEER_BINDING_MISMATCH"),
    ("attested_peer_gid",974,"V2_KERNEL_PEER_SCOPE_INVALID"),
    ("attested_peer_pid",1,"V2_PEER_BINDING_MISMATCH"),
    ("systemd_unit","wrong.service","V2_EXPECTED_SCOPE_MISMATCH"),
    ("signed_at","2026-10-13T01:58:00+00:00","V2_TIME_WINDOW_INVALID"),
    ("decision_authority","READY","V2_EXPECTED_SCOPE_MISMATCH"),
    ("execution_effect","ORDER","V2_EXPECTED_SCOPE_MISMATCH"),
])
def test_tampered_field_even_with_new_mac_fails(tmp_path,field,value,reason):
    proof,ctx=scenario(tmp_path)
    proof[field]=value
    seal(proof)
    with pytest.raises(NativeCommitProofRejected,match=reason):
        check(proof,ctx)

def test_other_key_does_not_verify(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["test_root_key"]=b"other_tests_only_key_not_an_operational_key_123456"
    with pytest.raises(NativeCommitProofRejected,match="V2_ROOT_MAC_MISMATCH"):
        check(proof,ctx)

def test_changed_actual_bytes_do_not_verify(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["actual_native_payload_bytes"]=b'{"different":"record"}\n'
    with pytest.raises(NativeCommitProofRejected,match="V2_NATIVE_COMMITTED_BYTES_MISMATCH"):
        check(proof,ctx)

def test_changed_consumption_digest_does_not_verify(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["consumed_journal_row"]["transaction_id"]="a"*64
    with pytest.raises(NativeCommitProofRejected,match="V2_JOURNAL_DIGEST_CHANGED"):
        check(proof,ctx)

def test_changed_native_receipt_rejected(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["validated_native_rows"][-1]["symbol"]="NONMATCHING"
    with pytest.raises(NativeCommitProofRejected,match="V2_NATIVE_CHAIN_INVALID"):
        check(proof,ctx)

def test_changed_peer_cgroup_rejected(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["observed_peer_from_test"]["attested_peer_cgroup"]="/system.slice/other.service"
    with pytest.raises(NativeCommitProofRejected,match="V2_PEER_BINDING_MISMATCH"):
        check(proof,ctx)

def test_missing_observed_peer_gid_is_denied(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["observed_peer_from_test"].pop("attested_peer_gid")
    with pytest.raises(NativeCommitProofRejected,match="V2_PEER_GROUP_MISMATCH"):
        check(proof,ctx)


def test_journal_status_drift_even_with_matching_digest_is_denied(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["consumed_journal_row"]["status"]="MALFORMED"
    with pytest.raises(NativeCommitProofRejected,match="V2_CONSUMED_RESERVATION_MISMATCH"):
        check(proof,ctx)


def test_future_signed_time_not_allowed(tmp_path):
    proof,ctx=scenario(tmp_path)
    proof["signed_at"]="2026-10-13T02:05:00+00:00"
    seal(proof)
    with pytest.raises(NativeCommitProofRejected,match="V2_TIME_WINDOW_INVALID"):
        check(proof,ctx)


def test_stale_checked_time_not_allowed(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["expected_checked_at"]="2026-10-13T02:50:00+00:00"
    with pytest.raises(NativeCommitProofRejected,match="V2_TIME_WINDOW_INVALID"):
        check(proof,ctx)


def test_missing_journal_rejected(tmp_path):
    proof,ctx=scenario(tmp_path)
    ctx["consumed_journal_row"]={}
    with pytest.raises(NativeCommitProofRejected,match="V2_CONSUMED_RESERVATION_MISMATCH"):
        check(proof,ctx)

def test_no_source_runtime_activation():
    source=(ROOT/"scripts/ops/spot_v4_s8_p1_v2_t22_committed_proof_contract_20261014.py").read_text()
    runner=(ROOT/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "socket.bind" not in source
    assert "os.fsync(" not in source
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in runner
    assert "return 0" not in runner
