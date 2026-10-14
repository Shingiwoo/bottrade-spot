"""G2.3 integrated post-fsync native commit MAC, SANDBOX ONLY.

This is a real native on-disk readback, canonical receipt and journal checked
under the G2.2 EXCLUSIVE lock while original peer pidfd is still pinned.

KEY IS AN UNPRIVILEGED TEST FIXTURE and peer UID IS NOT 979 here.
An accepted reply does NOT authenticate the root issuer or authorize Stage.
No signer daemon, root store, key file, production service or order.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
from typing import Any,Mapping

from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import V2_LEDGER
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import BrokerTransactionRejected
from scripts.ops.spot_v4_s8_p1_v2_t21_trial_issuer_readback_20261014 import _require_readback
from scripts.ops.spot_v4_s8_p1_v2_t22_committed_proof_contract_20261014 import (
    MODEL,SCHEME,_canonical,verify_trial_commit_proof_v2,
)


def signed_test_commit_while_locked(
    dirfd:int, *,
    test_owner_uid:int,
    test_hmac_key:bytes,
    trusted_run_id:str,
    trusted_source_sha:str,
    trusted_reservation_sha256:str,
    trusted_reserved_at:str,
    trusted_checked_at:str,
    kernel_observed_peer:Mapping[str,Any],
    test_expected_peer_gid:int,
    test_expected_peer_cgroup:str,
    validated_rows:list[dict[str,Any]],
    consumed:Mapping[str,Any],
    native_fsync_witness:Mapping[str,Any],
    test_fail_pre_sign:bool=False,
) -> dict[str,Any]:
    if os.geteuid()==0 or os.geteuid()!=test_owner_uid:
        raise BrokerTransactionRejected("G23_SANDBOX_NONROOT_ONLY")
    if not isinstance(test_hmac_key,bytes) or len(test_hmac_key)<32:
        raise BrokerTransactionRejected("G23_SYNTHETIC_KEY_UNAVAILABLE")
    if test_fail_pre_sign:
        # Caller must treat this as AMBIGUOUS (native receipt ALREADY fsynced).
        raise BrokerTransactionRejected("G23_SIMULATED_FAILURE_AFTER_NATIVE_FSYNC")
    if not isinstance(kernel_observed_peer,Mapping):
        raise BrokerTransactionRejected("G23_MISSING_KERNEL_PEER")
    if (not isinstance(validated_rows,list) or len(validated_rows)<2
            or not isinstance(consumed,Mapping)
            or not isinstance(native_fsync_witness,Mapping)):
        raise BrokerTransactionRejected("G23_MISSING_NATIVE_CAUSAL_PROOF")
    row=validated_rows[-1]
    _require_readback(
        dirfd,witness=native_fsync_witness,native_receipt=row,
        expected_owner_uid=test_owner_uid,
    )
    fd=os.open(V2_LEDGER,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,
               dir_fd=dirfd)
    try:
        begin=native_fsync_witness["start_offset"]
        end=native_fsync_witness["end_offset"]
        payload=os.pread(fd,end-begin,begin)
    finally:
        os.close(fd)
    unsigned={
        "model":MODEL,"signing_scheme":SCHEME,
        "run_id":trusted_run_id,"source_sha":trusted_source_sha,
        "reservation_sha256":trusted_reservation_sha256,
        "systemd_unit":kernel_observed_peer["systemd_unit"],
        "source_executable":"/opt/bottrade-spot/releases/"+trusted_source_sha+"/venv/bin/python",
        "attested_peer_uid":kernel_observed_peer["attested_peer_uid"],
        "attested_peer_gid":test_expected_peer_gid,
        "attested_peer_pid":kernel_observed_peer["attested_peer_pid"],
        "attested_peer_start_ticks":kernel_observed_peer["attested_peer_start_ticks"],
        "attested_peer_cgroup":kernel_observed_peer["attested_peer_cgroup"],
        "reserved_at":trusted_reserved_at,"consumed_at":consumed["consumed_at"],
        "signed_at":trusted_checked_at,
        "native_receipt_id":row["receipt_id"],
        "previous_native_receipt_id":consumed["prior_receipt_id"],
        "native_receipt_count_before":consumed["prior_count"],
        "consumed_journal_digest":consumed["digest"],
        "native_payload_sha256":native_fsync_witness["payload_sha256"],
        "native_ledger_device":native_fsync_witness["device"],
        "native_ledger_inode":native_fsync_witness["inode"],
        "native_start_offset":begin,"native_end_offset":end,
        "decision_authority":"NONE","execution_effect":"NONE",
    }
    packet={**unsigned,"mac_sha256":hmac.new(
        test_hmac_key,_canonical(unsigned),hashlib.sha256,
    ).hexdigest()}
    observed={
        **kernel_observed_peer,
        "attested_peer_gid":test_expected_peer_gid,
    }
    check=verify_trial_commit_proof_v2(
        proof=packet,test_root_key=test_hmac_key,
        expected_run_id=trusted_run_id,
        expected_release_sha=trusted_source_sha,
        expected_reservation_sha256=trusted_reservation_sha256,
        expected_checked_at=trusted_checked_at,
        observed_peer_from_test=observed,
        validated_native_rows=validated_rows,
        consumed_journal_row=consumed,
        native_fsync_witness=native_fsync_witness,
        actual_native_payload_bytes=payload,
        test_expected_peer_uid=test_owner_uid,
        test_expected_peer_gid=test_expected_peer_gid,
        test_expected_peer_cgroup=test_expected_peer_cgroup,
    )
    if check["native_receipt_id"]!=row["receipt_id"]:
        raise BrokerTransactionRejected("G23_TRIAL_PROOF_CONTRACT_DRIFT")
    return {
        "test_hmac_sha256":packet["mac_sha256"],
        "test_signed_commit_proof":packet,
        "native_receipt_id":row["receipt_id"],
        "native_bytes_sha256":hashlib.sha256(payload).hexdigest(),
        "test_proof_verified":True,
        "synthetic_test_key_only":True,
        "root_signer_verified":False,
        "root_provenance_verified":False,
        "runtime_acceptance_authorized":False,
        "automatic_retry_authorized":False,
    }
