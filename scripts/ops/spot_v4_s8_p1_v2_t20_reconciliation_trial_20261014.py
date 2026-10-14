"""T20 read-only trial reconciliation for consumed reservation vs native V2.

This is NOT a production root broker, auto-retry, root issuer, or proof of
native receipt's producer. The entire private-state audit is TEST ONLY.
It never creates/opens files for writing, alters READY, or calls an exchange.
"""
from __future__ import annotations

import fcntl
import os
from typing import Any

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import (
    V2_LEDGER, _check_v2_chain, _read_ledger,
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

MODEL = "SPOT_V4_P1_STAGE_V2_ROOT_TRIAL_RECONCILIATION_V1"


def _trial_inspect_records(
    ledger: list[dict[str, Any]],
    journal: list[dict[str, Any]],
    *,
    trusted_preexisting_rows: int,
) -> dict[str, Any]:
    """Pure, synthetic fixture classification. Never authorize recovery.

    trusted_preexisting_rows is a TEST-ONLY external anchor, NOT a user-
    supplied production bypass: the root broker must verify any seed by an
    independently authenticated exact receipt hash/owner state.
    """
    if (type(trusted_preexisting_rows) is not int
            or not 0 <= trusted_preexisting_rows <= len(ledger)):
        raise BrokerTransactionRejected("INVALID_TRUSTED_PREFIX_FIXTURE")
    if any(not isinstance(r,dict) for r in ledger):
        raise BrokerTransactionRejected("INVALID_LEDGER_ROWS")
    if any(not isinstance(r,dict) for r in journal):
        raise BrokerTransactionRejected("INVALID_JOURNAL_ROWS")
    try:
        _check_v2_chain(ledger)
    except (ValueError,TypeError,KeyError) as exc:
        raise BrokerTransactionRejected("RECONCILE_NATIVE_CHAIN_INVALID") from exc
    for r in ledger:
        if (not isinstance(r.get("receipt_id"),str)
                or r["receipt_id"] != _digest({
                    k:v for k,v in r.items() if k!="receipt_id"
                })):
            raise BrokerTransactionRejected("RECONCILE_NATIVE_DIGEST_INVALID")
    used_ids=set()
    matched=set()
    inspections=[]
    for j in journal:
        token=j.get("reservation_sha256")
        native_id=j.get("native_receipt_id")
        tx=j.get("transaction_id")
        old_count=j.get("prior_count")
        prev_id=j.get("prior_receipt_id")
        release=j.get("source_sha")
        run=j.get("run_id")
        if (not isinstance(token,str) or len(token)!=64
                or not isinstance(tx,str) or len(tx)!=64
                or not isinstance(native_id,str) or len(native_id)!=64
                or not isinstance(release,str) or len(release)!=40
                or not isinstance(run,str) or not run
                or type(old_count) is not int or old_count<0
                or (old_count==0)!=(prev_id is None)):
            raise BrokerTransactionRejected("RECONCILE_INVALID_JOURNAL_IDENTITY")
        if token in used_ids:
            raise BrokerTransactionRejected("RECONCILE_DUPLICATE_RESERVATION")
        used_ids.add(token)
        if old_count<trusted_preexisting_rows:
            state="HOLD_CLAIM_BEFORE_TRUSTED_SEED"
        elif old_count>len(ledger):
            state="HOLD_CLAIM_BEYOND_LEDGER"
        elif old_count==len(ledger):
            state="HOLD_CONSUMED_RECEIPT_NOT_PRESENT"
        else:
            candidate=ledger[old_count]
            preceding=ledger[old_count-1]["receipt_id"] if old_count else None
            if preceding!=prev_id:
                state="HOLD_PREVIOUS_RECEIPT_MISMATCH"
            elif candidate["receipt_id"]!=native_id:
                # May have been a burned reservation then a different
                # transaction committed at this same count; never retry.
                state="HOLD_EXPECTED_RECEIPT_ABSENT_OR_DISPLACED"
            elif candidate.get("source_release_sha")!=release:
                state="HOLD_SOURCE_RELEASE_MISMATCH"
            elif old_count in matched:
                state="HOLD_MULTIPLE_CLAIMS_SAME_RECEIPT"
            else:
                state="OBSERVED_EXACT_RECEIPT_WATCH_ONLY"
                matched.add(old_count)
        inspections.append({
            "reservation_sha256":token,
            "transaction_id":tx,
            "native_receipt_id":native_id,
            "state":state,
            "count_before":old_count,
            "automatic_retry_authorized":False,
        })
    extra_indices=[
        n for n in range(trusted_preexisting_rows,len(ledger))
        if n not in matched
    ]
    flags={x["state"] for x in inspections}
    if extra_indices:
        flags.add("HOLD_UNATTRIBUTED_NATIVE_RECEIPT")
    if not inspections:
        flags.add("HOLD_NO_CONSUMPTION_EVIDENCE")
    return {
        "model":MODEL,
        "status":"HOLD_FOR_INDEPENDENT_ROOT_REVIEW",
        "trial_readonly":True,
        "native_rows":len(ledger),
        "consumed_reservations":len(journal),
        "trusted_preexisting_rows_trial_only":trusted_preexisting_rows,
        "observed_matching_receipts":len(matched),
        "unattributed_native_indices":extra_indices,
        "flags":sorted(flags),
        "inspections":inspections,
        "root_attestation_valid":False,
        "sole_writer_proven":False,
        "root_signature":None,
        "requires_manual_reconciliation":True,
        "automatic_retry_authorized":False,
        "ready_mutation":False,"paper_mutation":False,
        "telegram_mutation":False,"be_mutation":False,
        "live_order_change":False,
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }


def _trial_readonly_reconciliation(
    dirfd: int, *, test_expected_owner_uid: int,
    test_trusted_preexisting_rows: int,
) -> dict[str, Any]:
    """Read actual private temporary ledger/journal while a SHARED lock held.

    This does not expose a root production entrypoint and does not create
    ledger/journal files. Current BS-owned Stage ledger remains separate.
    """
    _audit_private_store_fd(dirfd,expected_uid=test_expected_owner_uid)
    lockfd=os.open(
        LOCK_NAME,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC,
        dir_fd=dirfd,
    )
    try:
        try:
            fcntl.flock(lockfd,fcntl.LOCK_SH|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise BrokerTransactionRejected("BROKER_LOCK_BUSY_NO_READ") from exc
        _audit_private_store_fd(dirfd,expected_uid=test_expected_owner_uid)
        try:
            ledger=_read_ledger(dirfd,V2_LEDGER,required=True)
        except (ValueError,TypeError,KeyError) as exc:
            raise BrokerTransactionRejected("RECONCILE_NATIVE_LEDGER_INVALID") from exc
        journal=_journal_rows(dirfd,test_expected_owner_uid)
        result=_trial_inspect_records(
            ledger,journal,
            trusted_preexisting_rows=test_trusted_preexisting_rows,
        )
        result["inspect_dirfd_read_only"]=True
        return result
    finally:
        fcntl.flock(lockfd,fcntl.LOCK_UN)
        os.close(lockfd)
