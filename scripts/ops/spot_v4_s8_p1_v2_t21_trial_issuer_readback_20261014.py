"""T21 synthetic root-proof readback trial; NEVER a production issuer.

A non-root TEST HMAC (injected by a fixture) can prove *contract consistency*
between an existing native V2 ledger, durable consumed token and T13
fsync witness. It cannot prove that an authorized ROOT broker actually
appended those bytes. No root service, root secret, signer, write, socket,
approval, READY/PAPER/BE/LIVE/Telegram or Binance effect.
"""
from __future__ import annotations

from datetime import datetime
import fcntl
import hashlib
import hmac
import json
import os
import stat
from typing import Any, Mapping

from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V2_LEDGER, _check_v2_chain, _read_ledger,
)
from scripts.ops.spot_v4_s8_p1_v2_t10_root_run_proof_contract_20261014 import (
    ATTESTOR, MODEL, _bytes, _stamp, verify_root_supervisor_proof,
)
from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import (
    LOCK_NAME, _audit_private_store_fd,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import (
    BrokerTransactionRejected,
)
from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import (
    _journal_rows,
)
from scripts.ops.spot_v4_s8_p1_v2_t20_reconciliation_trial_20261014 import (
    _trial_inspect_records,
)

HEX40=set("0123456789abcdef")
HEX64=HEX40


def _hex(value: object, size: int) -> bool:
    return isinstance(value,str) and len(value)==size and set(value)<=HEX64


def _require_readback(
    dirfd: int, *,
    witness: Mapping[str, Any], native_receipt: Mapping[str, Any],
    expected_owner_uid: int,
) -> dict[str, Any]:
    """Read the actual on-disk append bytes; do not trust a witness alone."""
    fields={
        "receipt_id","prior_receipt_id","prior_count","device","inode",
        "start_offset","end_offset","payload_sha256","file_fsynced",
        "authority","execution_effect",
    }
    if not isinstance(witness, Mapping) or set(witness)!=fields:
        raise BrokerTransactionRejected("TRIAL_FSYNC_WITNESS_SCHEMA_INVALID")
    if (witness["file_fsynced"] is not True
            or witness["authority"]!="WATCH_ONLY"
            or witness["execution_effect"]!="NONE"
            or type(witness["device"]) is not int
            or type(witness["inode"]) is not int
            or type(witness["start_offset"]) is not int
            or type(witness["end_offset"]) is not int
            or type(witness["prior_count"]) is not int
            or witness["start_offset"]<0
            or witness["end_offset"]<=witness["start_offset"]
            or witness["receipt_id"]!=native_receipt.get("receipt_id")
            or not _hex(witness["payload_sha256"],64)):
        raise BrokerTransactionRejected("TRIAL_FSYNC_WITNESS_UNTRUSTED")
    fd=-1
    try:
        fd=os.open(V2_LEDGER,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,
                   dir_fd=dirfd)
        st=os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode)
                or st.st_uid!=expected_owner_uid
                or (st.st_mode&0o777)!=0o600
                or st.st_nlink!=1
                or st.st_dev!=os.fstat(dirfd).st_dev
                or st.st_dev!=witness["device"]
                or st.st_ino!=witness["inode"]
                or st.st_size!=witness["end_offset"]
                or st.st_size>8_000_000):
            raise BrokerTransactionRejected("TRIAL_FSYNC_LEDGER_FD_MISMATCH")
        length=witness["end_offset"]-witness["start_offset"]
        if not 1<=length<=16_384:
            raise BrokerTransactionRejected("TRIAL_FSYNC_PAYLOAD_LENGTH_INVALID")
        payload=os.pread(fd,length,witness["start_offset"])
        after=os.fstat(fd)
        if (len(payload)!=length or after.st_size!=st.st_size
                or after.st_ino!=st.st_ino or after.st_mtime_ns!=st.st_mtime_ns
                or hashlib.sha256(payload).hexdigest()!=witness["payload_sha256"]):
            raise BrokerTransactionRejected("TRIAL_FSYNC_READBACK_DIGEST_MISMATCH")
        canonical=(json.dumps(
            native_receipt,sort_keys=True,separators=(",",":"),allow_nan=False,
        )+"\n").encode("utf-8")
        if payload!=canonical:
            raise BrokerTransactionRejected("TRIAL_FSYNC_NONCANONICAL_NATIVE_BYTES")
        return {"payload_sha256":hashlib.sha256(payload).hexdigest(),
                "start_offset":witness["start_offset"],
                "end_offset":witness["end_offset"]}
    finally:
        if fd>=0:os.close(fd)


def _trial_issue_proof_after_readback(
    dirfd: int, *,
    test_owner_uid: int,
    test_hmac_key: bytes,
    test_expected_preexisting_rows: int,
    run_id: str, source_sha: str, reservation_sha256: str,
    reserved_at: str, signed_at: str, checked_at: str,
    observed_peer: Mapping[str, Any],
    append_witness: Mapping[str, Any],
) -> dict[str, Any]:
    """TEST ONLY; non-root lock-held readback and untrusted fixture MAC.

    To avoid accidental privilege escalation, this function REFUSES euid 0.
    Issued fixture MAC must NEVER be reused as an operational ROOT proof.
    """
    if os.geteuid()==0:
        raise BrokerTransactionRejected("TRIAL_ISSUER_REFUSES_ROOT")
    if not isinstance(test_hmac_key,bytes) or len(test_hmac_key)<32:
        raise BrokerTransactionRejected("TRIAL_HMAC_KEY_UNAVAILABLE")
    if not (_hex(source_sha,40) and _hex(reservation_sha256,64)):
        raise BrokerTransactionRejected("TRIAL_ROOT_CONTEXT_INVALID")
    if type(test_expected_preexisting_rows) is not int or test_expected_preexisting_rows<0:
        raise BrokerTransactionRejected("TRIAL_PREFIX_INVALID")
    if not isinstance(observed_peer,Mapping):
        raise BrokerTransactionRejected("TRIAL_PEER_MISSING")
    _audit_private_store_fd(dirfd,expected_uid=test_owner_uid)
    lockfd=os.open(LOCK_NAME,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,
                   dir_fd=dirfd)
    try:
        try:
            fcntl.flock(lockfd,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise BrokerTransactionRejected("TRIAL_ISSUER_WRITER_BUSY") from exc
        _audit_private_store_fd(dirfd,expected_uid=test_owner_uid)
        rows=_read_ledger(dirfd,V2_LEDGER,required=True)
        journal=_journal_rows(dirfd,test_owner_uid)
        reconciliation=_trial_inspect_records(
            rows,journal,
            trusted_preexisting_rows=test_expected_preexisting_rows,
        )
        if (len(rows)!=test_expected_preexisting_rows+1
                or len(journal)!=1
                or reconciliation["flags"]!=["OBSERVED_EXACT_RECEIPT_WATCH_ONLY"]
                or reconciliation["observed_matching_receipts"]!=1):
            raise BrokerTransactionRejected("TRIAL_PROOF_CANNOT_ATTEST_RECONCILIATION")
        row=rows[-1]
        record=journal[0]
        if (record["run_id"]!=run_id
                or record["source_sha"]!=source_sha
                or record["reservation_sha256"]!=reservation_sha256
                or record["native_receipt_id"]!=row["receipt_id"]
                or record["prior_count"]!=test_expected_preexisting_rows
                or append_witness.get("receipt_id")!=row["receipt_id"]
                or append_witness.get("prior_count")!=test_expected_preexisting_rows
                or append_witness.get("prior_receipt_id")!=record["prior_receipt_id"]
                or row.get("source_release_sha")!=source_sha):
            raise BrokerTransactionRejected("TRIAL_PROOF_RECEIPT_RESERVATION_DRIFT")
        readback=_require_readback(
            dirfd,witness=append_witness,native_receipt=row,
            expected_owner_uid=test_owner_uid,
        )
        # This is a simulated current-time constraint only; a production
        # root issuer must derive timestamps, run and peer from root context.
        try:
            reserved=_stamp(reserved_at)
            consumed=_stamp(record["consumed_at"])
            signed=_stamp(signed_at)
            checked=_stamp(checked_at)
        except (ValueError,TypeError) as exc:
            raise BrokerTransactionRejected("TRIAL_PROOF_BAD_TIMESTAMPS") from exc
        if not reserved<=consumed<=signed<=checked or (checked-reserved).total_seconds()>1200:
            raise BrokerTransactionRejected("TRIAL_PROOF_INVALID_TIME_ORDER")
        expected_unit="spot-p1-stage-v2-"+run_id.lower()+".service"
        if (observed_peer.get("attested_peer_uid")!=979
                or type(observed_peer.get("attested_peer_pid")) is not int
                or observed_peer["attested_peer_pid"]<=1
                or type(observed_peer.get("attested_peer_start_ticks")) is not int
                or observed_peer["attested_peer_start_ticks"]<=0
                or observed_peer.get("systemd_unit")!=expected_unit
                or observed_peer.get("attested_peer_cgroup")!="/system.slice/"+expected_unit):
            raise BrokerTransactionRejected("TRIAL_PROOF_PEER_MISMATCH")
        unsigned={
            "model":MODEL,"attestor":ATTESTOR,
            "run_id":run_id,"source_sha":source_sha,
            "systemd_unit":expected_unit,
            "source_executable":"/opt/bottrade-spot/releases/"+source_sha+"/venv/bin/python",
            "attested_peer_uid":observed_peer["attested_peer_uid"],
            "attested_peer_pid":observed_peer["attested_peer_pid"],
            "attested_peer_start_ticks":observed_peer["attested_peer_start_ticks"],
            "attested_peer_cgroup":observed_peer["attested_peer_cgroup"],
            "reservation_sha256":reservation_sha256,
            "reserved_at":reserved_at,"signed_at":signed_at,
            "transition_receipt_ids":[row["receipt_id"]],
            "execution_effect":"NONE","authority":"WATCH_ONLY",
            "signing_scheme":"HMAC_SHA256_ROOT_PRIVATE",
        }
        # Signer is a test fixture. The MAC is T10-schema-compatible but
        # categorically NOT root-issued or an authenticity attestation.
        packet={**unsigned,"mac_sha256":hmac.new(
            test_hmac_key,_bytes(unsigned),hashlib.sha256,
        ).hexdigest()}
        verified_ids=verify_root_supervisor_proof(
            packet=packet,root_private_key=test_hmac_key,
            run_id=run_id,source_sha=source_sha,
            reservation_sha256=reservation_sha256,
            reserved_at=reserved_at,checked_at=checked_at,
            validated_rows_before=rows[:-1],validated_rows_after=rows,
        )
        if verified_ids!=(row["receipt_id"],):
            raise BrokerTransactionRejected("TRIAL_T10_PROOF_RECEIPT_DRIFT")
        return {
            "model":"SPOT_V4_P1_STAGE_V2_T21_SYNTHETIC_PROOF_TEST_ONLY",
            "status":"SIMULATED_HMAC_SCHEMA_COMPATIBLE_WATCH_ONLY",
            "native_receipt_id":row["receipt_id"],
            "consumed_journal_digest":record["digest"],
            "readback":readback,
            "synthetic_packet":packet,
            "root_issued":False,
            "actual_peer_verified":False,
            "native_writer_attributed":False,
            "runtime_acceptance_authorized":False,
            "automatic_retry_authorized":False,
            "decision_authority":"NONE","execution_effect":"NONE",
        }
    finally:
        fcntl.flock(lockfd,fcntl.LOCK_UN)
        os.close(lockfd)
