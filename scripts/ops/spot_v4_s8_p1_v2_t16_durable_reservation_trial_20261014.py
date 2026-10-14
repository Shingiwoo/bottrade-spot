"""T16 NON-PRODUCTION durable consume-before-append trial.

A separate root-only single-writer service DOES NOT EXIST. All inputs
(including kernel peer and root reservation) remain injected *fixtures*.
No root operations, socket listener, signatures, service activation, or
trading. Single-use here means safety-first, never automatic recovery.
"""
from __future__ import annotations

from datetime import datetime
import fcntl
import hashlib
import json
import os
import stat
from typing import Any, Mapping

from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V2_LEDGER, _append_checked, _check_v2_chain, _read_ledger,
)
from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import (
    LOCK_NAME, _audit_private_store_fd,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import (
    BrokerTransactionRejected, validate_trial_broker_transaction,
)

JOURNAL = ".consumed_reservations_v1.jsonl"
MODEL = "SPOT_V4_P1_V2_ROOT_RESERVATION_CONSUMPTION_TRIAL_V1"
CONSUMED = "CONSUMED_PRE_APPEND"
MAX_JOURNAL = 1_000_000
MAX_LINE = 2048
EXPECTED_KEYS = frozenset({
    "model", "status", "reservation_sha256", "transaction_id",
    "run_id", "source_sha", "native_receipt_id", "prior_count",
    "prior_receipt_id", "consumed_at", "prev_journal_digest", "digest",
})


def _bytes(obj: Mapping[str, Any]) -> bytes:
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), allow_nan=False,
        ensure_ascii=True,
    ).encode("ascii")


def _digest(obj: Mapping[str, Any]) -> str:
    return hashlib.sha256(_bytes(obj)).hexdigest()


def _journal_rows(dirfd: int, expected_owner_uid: int) -> list[dict[str, Any]]:
    fd=-1
    try:
        fd=os.open(JOURNAL, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC,
                   dir_fd=dirfd)
        st=os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != expected_owner_uid
                or (st.st_mode & 0o777) != 0o600 or st.st_nlink != 1
                or st.st_dev != os.fstat(dirfd).st_dev
                or st.st_size > MAX_JOURNAL):
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_NOT_PRIVATE")
        # An untrusted filesystem node must never pin a root broker read.
        # Reading bounded bytes from the already-checked inode also rejects
        # concurrent/noncooperative append or truncation during inspection.
        parts=[]
        remaining=st.st_size
        while remaining:
            piece=os.read(fd,min(65_536,remaining))
            if not piece:
                raise BrokerTransactionRejected("RESERVATION_JOURNAL_SHORT_READ")
            parts.append(piece)
            remaining-=len(piece)
        raw=b"".join(parts)
        after=os.fstat(fd)
        if (after.st_dev!=st.st_dev or after.st_ino!=st.st_ino
                or after.st_size!=st.st_size
                or after.st_mtime_ns!=st.st_mtime_ns
                or after.st_ctime_ns!=st.st_ctime_ns):
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_CHANGED_DURING_READ")
    except OSError as exc:
        raise BrokerTransactionRejected("RESERVATION_JOURNAL_UNAVAILABLE") from exc
    finally:
        if fd>=0: os.close(fd)
    if raw and not raw.endswith(b"\n"):
        raise BrokerTransactionRejected("RESERVATION_JOURNAL_TRUNCATED")
    def _distinct_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        record={}
        for key,value in pairs:
            if key in record:
                raise BrokerTransactionRejected("RESERVATION_JOURNAL_DUPLICATE_FIELD")
            record[key]=value
        return record
    def _nonfinite_number(value: str) -> None:
        raise BrokerTransactionRejected("RESERVATION_JOURNAL_NONFINITE_NUMBER")
    try:
        lines=raw.splitlines()
        records=[
            json.loads(s,object_pairs_hook=_distinct_fields,
                       parse_constant=_nonfinite_number)
            for s in lines
        ]
    except (UnicodeError,ValueError) as exc:
        if isinstance(exc, BrokerTransactionRejected):
            raise
        raise BrokerTransactionRejected("RESERVATION_JOURNAL_MALFORMED") from exc
    prior=None
    seen=set()
    for row,line in zip(records,lines):
        if (not isinstance(row,dict) or frozenset(row)!=EXPECTED_KEYS
                or len(line)>MAX_LINE or row["model"]!=MODEL
                or row["status"]!=CONSUMED
                or row["prev_journal_digest"]!=prior
                or not isinstance(row["reservation_sha256"],str)
                or len(row["reservation_sha256"])!=64
                or any(c not in "0123456789abcdef" for c in row["reservation_sha256"])
                or row["reservation_sha256"] in seen
                or row["digest"]!=_digest({k:v for k,v in row.items() if k!="digest"})):
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_HASH_OR_REPLAY")
        try:
            ts=datetime.fromisoformat(row["consumed_at"].replace("Z","+00:00"))
            if ts.tzinfo is None: raise ValueError("naive")
        except (ValueError,TypeError,AttributeError) as exc:
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_TIME_INVALID") from exc
        prior=row["digest"]
        seen.add(row["reservation_sha256"])
    return records


def _append_consumed(dirfd: int, row: dict[str, Any], expected_owner_uid: int) -> None:
    payload=_bytes(row)+b"\n"
    if len(payload)>MAX_LINE:
        raise BrokerTransactionRejected("RESERVATION_JOURNAL_LINE_OVERSIZE")
    fd=-1
    try:
        fd=os.open(JOURNAL,os.O_WRONLY|os.O_APPEND|os.O_NOFOLLOW|os.O_CLOEXEC,
                   dir_fd=dirfd)
        st=os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or st.st_uid!=expected_owner_uid
                or (st.st_mode & 0o777)!=0o600 or st.st_nlink!=1
                or st.st_dev!=os.fstat(dirfd).st_dev
                or st.st_size+len(payload)>MAX_JOURNAL):
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_NOT_PRIVATE")
        # Recheck the CURRENT chain head immediately before writing; a
        # same-UID noncooperative process may ignore the cooperative flock.
        # Never turn a stale/reserved token into an attached receipt.
        before_rows=_journal_rows(dirfd,expected_owner_uid)
        actual_tail=before_rows[-1]["digest"] if before_rows else None
        if (row.get("prev_journal_digest")!=actual_tail
                or any(r["reservation_sha256"]==row.get("reservation_sha256")
                       for r in before_rows)):
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_STALE_CAS")
        if (frozenset(row)!=EXPECTED_KEYS
                or row.get("model")!=MODEL
                or row.get("status")!=CONSUMED
                or row.get("digest")!=_digest({
                    k:v for k,v in row.items() if k!="digest"
                })):
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_NEW_ROW_INVALID")
        # Same FD as append target must still be the inode just re-read.
        fdcheck=os.open(JOURNAL,os.O_RDONLY|os.O_NONBLOCK|
                        os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=dirfd)
        try:
            check=os.fstat(fdcheck)
            if (check.st_dev!=st.st_dev or check.st_ino!=st.st_ino
                    or check.st_size!=st.st_size or
                    check.st_mtime_ns!=st.st_mtime_ns or
                    check.st_ctime_ns!=st.st_ctime_ns):
                raise BrokerTransactionRejected("RESERVATION_JOURNAL_INODE_OR_SIZE_CAS")
        finally:
            os.close(fdcheck)
        written=0
        while written<len(payload):
            n=os.write(fd,payload[written:])
            if n<=0: raise OSError("RESERVATION_JOURNAL_SHORT_WRITE")
            written+=n
        os.fsync(fd)
        if os.fstat(fd).st_size != st.st_size + len(payload):
            raise BrokerTransactionRejected("RESERVATION_JOURNAL_SIZE_DRIFT")
    finally:
        if fd>=0: os.close(fd)
    os.fsync(dirfd)


def _require_lock_inode_pinned_trial(dirfd: int, lockfd: int, *, expected_uid: int) -> None:
    """Source-only gate: current lock path MUST name the FD we actually flocked.

    This is necessary against same-UID unlink/replacement, never proof of
    privileged production sole writer or a substitute for root-only storage.
    """
    held=os.fstat(lockfd)
    parent=os.fstat(dirfd)
    if (not stat.S_ISREG(held.st_mode)
            or held.st_uid != expected_uid
            or stat.S_IMODE(held.st_mode) != 0o600
            or held.st_nlink != 1 or held.st_dev != parent.st_dev):
        raise BrokerTransactionRejected("SOLE_BROKER_LOCK_FD_UNTRUSTED")
    current=-1
    try:
        current=os.open(LOCK_NAME,os.O_RDONLY|os.O_NONBLOCK|
                        os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=dirfd)
        observed=os.fstat(current)
        if (observed.st_ino != held.st_ino or observed.st_dev != held.st_dev
                or observed.st_nlink != held.st_nlink
                or observed.st_uid != held.st_uid
                or stat.S_IMODE(observed.st_mode) != 0o600):
            raise BrokerTransactionRejected("SOLE_BROKER_LOCK_INODE_REPLACED_HOLD")
    except OSError as exc:
        raise BrokerTransactionRejected("SOLE_BROKER_LOCK_PATH_UNAVAILABLE") from exc
    finally:
        if current >= 0:
            os.close(current)


def _simulate_consume_before_append(
    dirfd: int, *, request: Mapping[str, Any],
    expected_run_id: str, expected_source_sha: str,
    expected_reservation_sha256: str, reserved_at: str,
    expires_at: str, checked_at: str,
    observed_peer: Mapping[str, Any], test_owner_uid: int,
    fail_after_consumption: bool=False,
    test_expected_peer_uid: int=979,
    test_expected_peer_cgroup: str | None=None,
    test_post_fsync_callback=None,
    test_locked_g210_prior_args: Mapping[str, Any] | None=None,
) -> dict[str, Any]:
    """TEST ONLY: leave a durable consumed record before fsynced V2 append.

    Crash after consume and before append intentionally BURNS reservation;
    the recovery behavior is HOLD, never automatic retry.
    """
    _audit_private_store_fd(dirfd,expected_uid=test_owner_uid)
    lockfd=os.open(LOCK_NAME,os.O_RDWR|os.O_NOFOLLOW|os.O_CLOEXEC,
                   dir_fd=dirfd)
    try:
        try:
            fcntl.flock(lockfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise BrokerTransactionRejected("SOLE_BROKER_WRITER_BUSY") from exc
        _audit_private_store_fd(dirfd,expected_uid=test_owner_uid)
        _require_lock_inode_pinned_trial(dirfd,lockfd,expected_uid=test_owner_uid)
        rows=_read_ledger(dirfd,V2_LEDGER,required=True)
        try:
            _check_v2_chain(rows)
        except (ValueError,TypeError,KeyError) as exc:
            raise BrokerTransactionRejected("STORED_NATIVE_CHAIN_INVALID") from exc
        validated=validate_trial_broker_transaction(
            request=request,expected_run_id=expected_run_id,
            expected_source_sha=expected_source_sha,
            expected_reservation_sha256=expected_reservation_sha256,
            reserved_at=reserved_at,expires_at=expires_at,
            checked_at=checked_at,observed_peer=observed_peer,
            previous_rows=rows,
            test_expected_peer_uid=test_expected_peer_uid,
            test_expected_peer_cgroup=test_expected_peer_cgroup,
        )
        # SOURCE-ONLY integration trial: select G2.10 prior while this SAME
        # exclusive T16 lock remains held through journal consume, native
        # append/fsync and test-only readback. No separate SH-lock reader.
        # All caller parameters are synthetic and are NOT root authority.
        prior_trial=None
        if test_locked_g210_prior_args is not None:
            from scripts.ops.spot_v4_s8_p1_g210_protected_prior_reader_20261014 import (
                _select_prior, PriorLedgerRejected,
            )
            if (not isinstance(test_locked_g210_prior_args, Mapping)
                    or set(test_locked_g210_prior_args) != {
                        "symbol", "opportunity_id", "episode_index",
                        "expected_prior_receipt_id", "expected_ledger_count",
                        "expected_ledger_tail_receipt_id",
                        "current_closed_1h_at", "evaluated_at",
                    }):
                raise BrokerTransactionRejected("LOCKED_G210_TRIAL_ARGS_INVALID")
            if (test_locked_g210_prior_args["expected_ledger_count"]
                    != validated["expected_count"]
                    or test_locked_g210_prior_args["expected_ledger_tail_receipt_id"]
                    != validated["expected_tail_receipt_id"]
                    or test_locked_g210_prior_args["expected_prior_receipt_id"]
                    != validated["expected_tail_receipt_id"]
                    or test_locked_g210_prior_args["symbol"]
                    != request["native_receipt"].get("symbol")
                    or test_locked_g210_prior_args["opportunity_id"]
                    != request["native_receipt"].get("opportunity_id")):
                raise BrokerTransactionRejected("LOCKED_G210_TRIAL_TRANSACTION_SCOPE_DRIFT")
            try:
                prior_trial=_select_prior(
                    dirfd, owner_uid=test_owner_uid,
                    **dict(test_locked_g210_prior_args),
                )
            except PriorLedgerRejected as exc:
                raise BrokerTransactionRejected("LOCKED_G210_TRIAL_PRIOR_HOLD") from exc
            receipt=request["native_receipt"]
            if (prior_trial["prior_stage"].get("market_context_id")
                    != receipt.get("market_context_id")
                    or prior_trial["prior_stage"].get("stage")
                    != receipt.get("previous_stage")
                    or receipt.get("previous_episode_receipt_id")
                    != prior_trial["prior_receipt_id"]
                    or receipt.get("previous_v2_receipt_id")
                    != prior_trial["prior_receipt_id"]):
                raise BrokerTransactionRejected("LOCKED_G210_TRIAL_STAGE_CHAIN_SCOPE_DRIFT")
        _require_lock_inode_pinned_trial(dirfd,lockfd,expected_uid=test_owner_uid)
        consumed=_journal_rows(dirfd,test_owner_uid)
        if any(r["reservation_sha256"]==expected_reservation_sha256 for r in consumed):
            raise BrokerTransactionRejected("ROOT_RESERVATION_ALREADY_CONSUMED")
        row={
            "model":MODEL,"status":CONSUMED,
            "reservation_sha256":expected_reservation_sha256,
            "transaction_id":validated["transaction_id"],
            "run_id":expected_run_id,"source_sha":expected_source_sha,
            "native_receipt_id":validated["receipt_id"],
            "prior_count":validated["expected_count"],
            "prior_receipt_id":validated["expected_tail_receipt_id"],
            "consumed_at":checked_at,
            "prev_journal_digest":consumed[-1]["digest"] if consumed else None,
        }
        row["digest"]=_digest(row)
        _append_consumed(dirfd,row,test_owner_uid)
        if fail_after_consumption:
            raise BrokerTransactionRejected("SIMULATED_CRASH_AFTER_DURABLE_CONSUMPTION")
        witness=_append_checked(
            dirfd,request["native_receipt"],validated["expected_count"],
            expected_tail_receipt_id=validated["expected_tail_receipt_id"],
        )
        # TEST-ONLY post-fsync callback is executed while the EXCLUSIVE
        # native writer lock is STILL held. Any callback error after fsync
        # means AMBIGUOUS_HOLD; consumed reservation is never replayed.
        # This does not grant root signer trust to synthetic caller code.
        signed_trial=None
        if test_post_fsync_callback is not None:
            if not callable(test_post_fsync_callback):
                raise BrokerTransactionRejected("INVALID_POST_FSYNC_TRIAL_CALLBACK")
            signed_trial=test_post_fsync_callback(
                rows+[request["native_receipt"]],row,witness,
            )
        # Never emit a success after a same-UID lock-path replacement, even
        # if native append has already been fsynced. Reservation stays burned.
        _require_lock_inode_pinned_trial(dirfd,lockfd,expected_uid=test_owner_uid)
        return {
            "status":"TEST_ONLY_CONSUMED_THEN_COMMITTED",
            "transaction_id":validated["transaction_id"],
            "receipt_id":validated["receipt_id"],
            "journal_digest":row["digest"],
            "append_witness":witness,
            "trial_post_fsync_result":signed_trial,
            "locked_g210_prior_content_only":prior_trial,
            "root_signature":None,
            "run_provenance_verified":False,
            "exclusive_writer_proven":False,
            "decision_authority":"NONE","execution_effect":"NONE",
        }
    finally:
        fcntl.flock(lockfd,fcntl.LOCK_UN)
        os.close(lockfd)
