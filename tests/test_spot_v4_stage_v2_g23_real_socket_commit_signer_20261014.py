"""Real AF_UNIX -> consumed journal -> native fsync -> test HMAC under ONE lock."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from scripts.ops.spot_v4_s8_p1_v2_t22_committed_proof_contract_20261014 import (
    NativeCommitProofRejected,verify_trial_commit_proof_v2,
)
from test_spot_v4_stage_v2_g22_socket_native_writer_20261014 import (
    setup,send_once,server_options,real_cgroup,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    RUN_ID,RESERVATION,CHECKED,
)

KEY=b"NONROOT_G23_SYNTHETIC_TEST_KEY_ABSOLUTELY_NOT_PRODUCTION_20261014"

@pytest.fixture(autouse=True)
def _synthetic_approval_only(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args: True)


def on_disk(store):
    return [
        json.loads(x) for x in
        (store/"stage_episode_continuity_v2.jsonl").read_text().splitlines()
    ]


def test_real_client_fsynced_native_and_test_mac_signed_under_pinned_lock(tmp_path):
    store,source,peer,req=setup(tmp_path)
    result=send_once(store,source,req,
                     options={"test_server_hmac_key":KEY})
    assert result["status"]=="TEST_ONLY_NATIVE_FSYNC_COMMITTED_HOLD"
    assert result["native_fsynced"] is True
    signed=result["test_signed_commit_proof"]
    assert signed is not None
    assert signed["test_proof_verified"] is True
    assert signed["synthetic_test_key_only"] is True
    assert signed["root_signer_verified"] is False
    assert signed["runtime_acceptance_authorized"] is False
    proof=signed["test_signed_commit_proof"]
    assert proof["attested_peer_uid"]==os.geteuid()
    assert proof["attested_peer_gid"]==os.getegid()
    assert proof["attested_peer_pid"]!=os.getpid()
    assert proof["native_receipt_id"]==result["native_receipt_id"]
    assert proof["decision_authority"]=="NONE"
    assert proof["execution_effect"]=="NONE"
    assert proof["native_payload_sha256"]==signed["native_bytes_sha256"]
    records=on_disk(store)
    consumed=json.loads((store/".consumed_reservations_v1.jsonl").read_text().splitlines()[0])
    witness=dict(
        receipt_id=proof["native_receipt_id"],
        prior_receipt_id=proof["previous_native_receipt_id"],
        prior_count=proof["native_receipt_count_before"],
        payload_sha256=proof["native_payload_sha256"],
        device=proof["native_ledger_device"],
        inode=proof["native_ledger_inode"],
        start_offset=proof["native_start_offset"],
        end_offset=proof["native_end_offset"],
        file_fsynced=True,authority="WATCH_ONLY",execution_effect="NONE",
    )
    with open(store/"stage_episode_continuity_v2.jsonl","rb") as file:
        file.seek(witness["start_offset"])
        raw=file.read(witness["end_offset"]-witness["start_offset"])
    observed={
        "attested_peer_uid":proof["attested_peer_uid"],
        "attested_peer_gid":proof["attested_peer_gid"],
        "attested_peer_pid":proof["attested_peer_pid"],
        "attested_peer_start_ticks":proof["attested_peer_start_ticks"],
        "attested_peer_cgroup":proof["attested_peer_cgroup"],
        "systemd_unit":proof["systemd_unit"],
    }
    verification=verify_trial_commit_proof_v2(
        proof=proof,test_root_key=KEY,
        expected_run_id=RUN_ID,expected_release_sha=source,
        expected_reservation_sha256=RESERVATION,
        expected_checked_at=CHECKED,
        observed_peer_from_test=observed,validated_native_rows=records,
        consumed_journal_row=consumed,native_fsync_witness=witness,
        actual_native_payload_bytes=raw,
        test_expected_peer_uid=os.geteuid(),
        test_expected_peer_gid=os.getegid(),
        test_expected_peer_cgroup=real_cgroup(),
    )
    assert verification["native_receipt_id"]==result["native_receipt_id"]
    assert verification["root_issuer_authenticated"] is False
    assert verification["runtime_acceptance_authorized"] is False
    with pytest.raises(NativeCommitProofRejected,match="V2_ROOT_MAC_MISMATCH"):
        verify_trial_commit_proof_v2(
            proof=proof,test_root_key=b"WRONG_SYNTHETIC_KEY_WITH_32_BYTES_LONG",
            expected_run_id=RUN_ID,expected_release_sha=source,
            expected_reservation_sha256=RESERVATION,expected_checked_at=CHECKED,
            observed_peer_from_test=observed,validated_native_rows=records,
            consumed_journal_row=consumed,native_fsync_witness=witness,
            actual_native_payload_bytes=raw,
            test_expected_peer_uid=os.geteuid(),
            test_expected_peer_gid=os.getegid(),
            test_expected_peer_cgroup=real_cgroup(),
        )


def test_failure_after_real_fsync_before_test_signer_never_retries(tmp_path):
    store,source,peer,req=setup(tmp_path)
    bad=send_once(store,source,req,options={
        "test_server_hmac_key":KEY,
        "test_fail_after_fsync_pre_sign":True,
    })
    assert bad["status"]=="G22_FAIL_CLOSED_HOLD"
    assert "G23_SIMULATED_FAILURE_AFTER_NATIVE_FSYNC" in bad["reason"]
    assert len(on_disk(store))==2
    assert len((store/".consumed_reservations_v1.jsonl").read_text().splitlines())==1
    original=(store/"stage_episode_continuity_v2.jsonl").read_bytes()
    retry=send_once(store,source,req,options={"test_server_hmac_key":KEY})
    assert retry["status"]=="G22_FAIL_CLOSED_HOLD"
    assert retry["automatic_retry_authorized"] is False
    assert (store/"stage_episode_continuity_v2.jsonl").read_bytes()==original


def test_missing_key_never_reports_root_signer(tmp_path):
    store,source,peer,req=setup(tmp_path)
    result=send_once(store,source,req)
    assert result["test_signed_commit_proof"] is None
    assert result["root_signer_enabled"] is False
    assert result["runtime_acceptance_authorized"] is False


def test_invalid_server_test_key_post_fsync_returns_hold(tmp_path):
    store,source,peer,req=setup(tmp_path)
    result=send_once(store,source,req,
                     options={"test_server_hmac_key":b"short"})
    assert result["status"]=="G22_FAIL_CLOSED_HOLD"
    assert "G23_SYNTHETIC_KEY_UNAVAILABLE" in result["reason"]
    assert len(on_disk(store))==2


def test_root_broker_never_implicitly_enabled_by_sandbox_signature():
    root=Path(__file__).resolve().parents[1]
    signer=(root/"scripts/ops/spot_v4_s8_p1_g23_sandbox_commit_signer_20261014.py").read_text()
    natural=(root/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "G23_SANDBOX_NONROOT_ONLY" in signer
    assert "test_hmac_key" in signer
    assert "root_signer_verified" in signer
    assert "runtime_acceptance_authorized" in signer
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in natural
    assert "return 0" not in natural
