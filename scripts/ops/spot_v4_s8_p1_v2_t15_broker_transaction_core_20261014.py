"""T15 broker append CORE SIMULATOR: source-only, NEVER a deployable broker.

Performs an fd-scoped native V2 append in a synthetic private store under
exclusive broker lock, with strict per-run transaction and peer evidence
contracts. This code does NOT obtain kernel peer credentials or root issued
run reservations: injectable inputs must NOT be treated as authentication.

Production must instead use root-owned T14 store, true T12 socket-origin
SO_PEERPIDFD + peer identities, a root-issued single-use reservation and
independently reviewed systemd/UID isolation. Until then, no public root
entrypoint, socket listener, key signing or T9 natural-once acceptance.
"""
from __future__ import annotations

from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
import re
from typing import Any, Mapping

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V2_LEDGER, _append_checked, _check_v2_chain, _read_ledger,
)
from scripts.ops.spot_v4_s8_p1_v2_t14_sole_writer_storage_gate_20261014 import (
    LOCK_NAME, _audit_private_store_fd,
)

MODEL = "SPOT_V4_P1_STAGE_V2_BROKER_APPEND_TRANSACTION_V1"
RUN = re.compile(r"[A-Za-z0-9_-]{16,48}\Z")
HEX40 = re.compile(r"[a-f0-9]{40}\Z")
HEX64 = re.compile(r"[a-f0-9]{64}\Z")
FIELDS = frozenset({
    "model", "transaction_id", "run_id", "source_sha",
    "reservation_sha256", "expected_count", "expected_tail_receipt_id",
    "native_receipt", "authority", "execution_effect",
})
PEER_FIELDS = frozenset({
    "attested_peer_uid", "attested_peer_pid", "attested_peer_start_ticks",
    "attested_peer_cgroup", "systemd_unit",
})


class BrokerTransactionRejected(ValueError):
    """Trial transaction lacks native chain, replay or source contracts."""


def _time(value: object) -> datetime:
    if not isinstance(value, str) or len(value) > 40:
        raise BrokerTransactionRejected("BAD_TRANSACTION_TIMESTAMP")
    try:
        t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise BrokerTransactionRejected("BAD_TRANSACTION_TIMESTAMP") from exc
    if t.tzinfo is None:
        raise BrokerTransactionRejected("NAIVE_TRANSACTION_TIMESTAMP")
    return t.astimezone(timezone.utc)


def _serialized(obj: Mapping[str, Any]) -> bytes:
    try:
        result = json.dumps(
            obj, sort_keys=True, separators=(",", ":"), allow_nan=False,
            ensure_ascii=True,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeError) as exc:
        raise BrokerTransactionRejected("INVALID_TRANSACTION_JSON") from exc
    if len(result) > 200_000:
        raise BrokerTransactionRejected("TRANSACTION_TOO_LARGE")
    return result


def transaction_id_for(request_without_id: Mapping[str, Any]) -> str:
    """Content-derived id, not a root-issued authorization token."""
    return hashlib.sha256(_serialized(request_without_id)).hexdigest()


def validate_trial_broker_transaction(
    *,
    request: Mapping[str, Any],
    expected_run_id: str, expected_source_sha: str,
    expected_reservation_sha256: str, reserved_at: str,
    expires_at: str, checked_at: str,
    observed_peer: Mapping[str, Any],
    previous_rows: list[dict[str, Any]],
    test_expected_peer_uid: int = 979,
    test_expected_peer_cgroup: str | None = None,
) -> dict[str, Any]:
    """Pure contract validation, NOT proof of observed-peer authenticity."""
    if not isinstance(request, Mapping) or frozenset(request) != FIELDS:
        raise BrokerTransactionRejected("REQUEST_SCHEMA_DRIFT")
    if not (isinstance(expected_run_id, str) and RUN.fullmatch(expected_run_id)
            and isinstance(expected_source_sha, str)
            and HEX40.fullmatch(expected_source_sha)
            and isinstance(expected_reservation_sha256, str)
            and HEX64.fullmatch(expected_reservation_sha256)):
        raise BrokerTransactionRejected("INVALID_ROOT_CONTEXT")
    if (request["model"] != MODEL
            or request["run_id"] != expected_run_id
            or request["source_sha"] != expected_source_sha
            or request["reservation_sha256"] != expected_reservation_sha256
            or request["authority"] != "WATCH_ONLY"
            or request["execution_effect"] != "NONE"):
        raise BrokerTransactionRejected("ROOT_CONTEXT_MISMATCH")
    tid=request["transaction_id"]
    if not isinstance(tid,str) or not HEX64.fullmatch(tid):
        raise BrokerTransactionRejected("INVALID_TRANSACTION_ID")
    if tid != transaction_id_for({k:v for k,v in request.items() if k!="transaction_id"}):
        raise BrokerTransactionRejected("TRANSACTION_DIGEST_MISMATCH")
    if not isinstance(observed_peer, Mapping) or frozenset(observed_peer) != PEER_FIELDS:
        raise BrokerTransactionRejected("PEER_SCHEMA_DRIFT")
    unit="spot-p1-stage-v2-"+expected_run_id.lower()+".service"
    expected_cgroup=(
        "/system.slice/"+unit if test_expected_peer_cgroup is None
        else test_expected_peer_cgroup
    )
    if (not isinstance(expected_cgroup,str)
            or not expected_cgroup.startswith("/")):
        raise BrokerTransactionRejected("INVALID_TEST_PEER_CGROUP")
    if type(test_expected_peer_uid) is not int or not 0 < test_expected_peer_uid < 65536:
        raise BrokerTransactionRejected("INVALID_TEST_PEER_UID")
    if (observed_peer["attested_peer_uid"] != test_expected_peer_uid
            or type(observed_peer["attested_peer_uid"]) is not int
            or type(observed_peer["attested_peer_pid"]) is not int
            or observed_peer["attested_peer_pid"] <= 1
            or type(observed_peer["attested_peer_start_ticks"]) is not int
            or observed_peer["attested_peer_start_ticks"] <= 0
            or observed_peer["systemd_unit"] != unit
            or observed_peer["attested_peer_cgroup"] != expected_cgroup):
        raise BrokerTransactionRejected("PEER_IDENTITY_SCOPE_MISMATCH")
    reserved,expires,checked=map(_time,(reserved_at,expires_at,checked_at))
    if (not reserved <= checked <= expires
            or not 0 < (expires-reserved).total_seconds() <= 1200):
        raise BrokerTransactionRejected("RESERVATION_EXPIRED_OR_UNBOUNDED")
    count=request["expected_count"]
    if type(count) is not int or count < 0 or len(previous_rows) != count:
        raise BrokerTransactionRejected("STALE_BROKER_COUNT")
    tail=previous_rows[-1]["receipt_id"] if previous_rows else None
    if request["expected_tail_receipt_id"] != tail:
        raise BrokerTransactionRejected("STALE_BROKER_TAIL")
    receipt=request["native_receipt"]
    if not isinstance(receipt,dict):
        raise BrokerTransactionRejected("BAD_NATIVE_RECEIPT")
    if (receipt.get("source_release_sha") != expected_source_sha
            or receipt.get("previous_v2_receipt_id") != tail
            or receipt.get("decision_authority") != "NONE"
            or receipt.get("stage_carryover_authorized") is not False
            or receipt.get("receipt_id") in {r.get("receipt_id") for r in previous_rows}
            or any(receipt.get(key) is not False for key in (
                "ready_mutation", "paper_mutation", "telegram_mutation",
                "be_mutation", "live_order_change",
            ))):
        raise BrokerTransactionRejected("NATIVE_RECEIPT_SCOPE_OR_REPLAY")
    if (not isinstance(receipt.get("receipt_id"), str)
            or receipt["receipt_id"] != _digest({
                k:v for k,v in receipt.items() if k != "receipt_id"
            })):
        raise BrokerTransactionRejected("NATIVE_RECEIPT_DIGEST_MISMATCH")
    at=_time(receipt.get("evaluated_at"))
    if not reserved <= at <= checked:
        raise BrokerTransactionRejected("NATIVE_RECEIPT_OUTSIDE_RUN_WINDOW")
    # Causal input must already be a CLOSED candle at evaluation, never a
    # future value included only because its receipt hash was recomputed.
    # This is necessary but not sufficient: the real broker must separately
    # verify the candle's owner/symbol/interval from trusted BS source.
    closed_at=_time(receipt.get("source_close_time"))
    if closed_at>at or closed_at>checked:
        raise BrokerTransactionRejected("NATIVE_SOURCE_CLOSE_AFTER_EVALUATION")
    # Core native chain validation checks all prior episodes, receipt parent,
    # fsynced-bar causality, WATCH state and hash-chained identifiers.
    try:
        _check_v2_chain(previous_rows + [receipt])
    except (ValueError,KeyError,TypeError) as exc:
        raise BrokerTransactionRejected("NATIVE_CHAIN_REJECTED") from exc
    return {
        "transaction_id":tid,
        "receipt_id":receipt["receipt_id"],
        "run_id":expected_run_id,
        "expected_count":count,
        "expected_tail_receipt_id":tail,
        "authority":"WATCH_ONLY",
        "exclusive_writer_proven":False,
        "run_provenance_verified":False,
    }


def _simulate_locked_broker_append(
    dirfd: int, *,
    request: Mapping[str, Any],
    expected_run_id: str, expected_source_sha: str,
    expected_reservation_sha256: str, reserved_at: str,
    expires_at: str, checked_at: str,
    observed_peer: Mapping[str, Any],
    test_owner_uid: int,
) -> dict[str, Any]:
    """INTERNAL TEST HARNESS. Assumes a trusted dirfd and INJECTED peer context.

    Not exported as a privileged/root broker; MUST NOT be called as proof in
    a natural one-shot. Its sole purpose is to exercise the commit path with
    real private temporary files and show crash-retry denial.
    """
    _audit_private_store_fd(dirfd, expected_uid=test_owner_uid)
    lockfd=os.open(LOCK_NAME, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC,
                   dir_fd=dirfd)
    try:
        try:
            fcntl.flock(lockfd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise BrokerTransactionRejected("SOLE_BROKER_WRITER_BUSY") from exc
        # Never trust a pre-lock audit; race-check the protected fd inside.
        _audit_private_store_fd(dirfd, expected_uid=test_owner_uid)
        rows=_read_ledger(dirfd,V2_LEDGER,required=True)
        try:
            _check_v2_chain(rows)
        except (ValueError,TypeError,KeyError) as exc:
            raise BrokerTransactionRejected("STORED_BROKER_LEDGER_INVALID") from exc
        pre=validate_trial_broker_transaction(
            request=request,expected_run_id=expected_run_id,
            expected_source_sha=expected_source_sha,
            expected_reservation_sha256=expected_reservation_sha256,
            reserved_at=reserved_at,expires_at=expires_at,
            checked_at=checked_at,observed_peer=observed_peer,
            previous_rows=rows,
        )
        witness=_append_checked(
            dirfd,request["native_receipt"],request["expected_count"],
            expected_tail_receipt_id=request["expected_tail_receipt_id"],
        )
        # This output is UNSIGNED & NON-AUTHORITATIVE. A separate root service
        # must later bind actual kernel peer and atomic append/fsync outcome.
        return {
            "status":"TEST_ONLY_COMMITTED_NATIVE_V2",
            "transaction_id":pre["transaction_id"],
            "run_id":pre["run_id"],
            "receipt_id":pre["receipt_id"],
            "append_witness":witness,
            "root_signature":None,
            "run_provenance_verified":False,
            "exclusive_writer_proven":False,
            "decision_authority":"NONE",
            "execution_effect":"NONE",
        }
    finally:
        fcntl.flock(lockfd,fcntl.LOCK_UN)
        os.close(lockfd)
