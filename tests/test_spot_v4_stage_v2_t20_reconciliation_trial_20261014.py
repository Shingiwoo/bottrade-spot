"""Test-only post-crash reconciliation, NEVER root attestation."""
from __future__ import annotations

from copy import deepcopy
import fcntl
import json
import os
from pathlib import Path

import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import JOURNAL
from scripts.ops.spot_v4_s8_p1_v2_t20_reconciliation_trial_20261014 import (
    _trial_readonly_reconciliation, _trial_inspect_records,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import (
    BrokerTransactionRejected,
)
from test_spot_v4_stage_v2_t16_durable_reservation_trial_20261014 import (
    setup as setup_native, run as commit_native,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    seal, commit as t15_direct_append,
)

ROOT=Path(__file__).resolve().parents[1]
LEDGER="stage_episode_continuity_v2.jsonl"
LOCK=".root_writer.lock"


@pytest.fixture(autouse=True)
def fake_approval_only_for_synthetic_root(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)


def snapshot(root):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        return _trial_readonly_reconciliation(
            fd,test_expected_owner_uid=os.geteuid(),
            test_trusted_preexisting_rows=1,
        )
    finally:
        os.close(fd)


def mutate_journal_row(root,changes):
    p=root/JOURNAL
    obj=json.loads(p.read_text().splitlines()[0])
    obj.update(changes)
    from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import _digest as jd
    obj["digest"]=jd({k:v for k,v in obj.items() if k!="digest"})
    p.write_text(json.dumps(obj)+"\n")
    assert p.stat().st_mode & 0o077==0


def test_successfully_consumed_commit_is_observed_but_not_authorized(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    done=commit_native(root,src,peer,req)
    original_ledger=(root/LEDGER).read_bytes()
    original_journal=(root/JOURNAL).read_bytes()
    result=snapshot(root)
    assert result["status"]=="HOLD_FOR_INDEPENDENT_ROOT_REVIEW"
    assert result["flags"]==["OBSERVED_EXACT_RECEIPT_WATCH_ONLY"]
    assert result["observed_matching_receipts"]==1
    assert result["inspections"][0]["native_receipt_id"]==done["receipt_id"]
    assert result["native_rows"]==2
    assert result["unattributed_native_indices"]==[]
    assert result["requires_manual_reconciliation"] is True
    assert result["automatic_retry_authorized"] is False
    assert result["root_attestation_valid"] is False
    assert result["root_signature"] is None
    assert result["sole_writer_proven"] is False
    assert (root/LEDGER).read_bytes()==original_ledger
    assert (root/JOURNAL).read_bytes()==original_journal


def test_simulated_crash_consumed_token_but_no_receipt_is_hold(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match="SIMULATED_CRASH"):
        commit_native(root,src,peer,req,crash=True)
    result=snapshot(root)
    assert result["native_rows"]==1
    assert result["consumed_reservations"]==1
    assert result["flags"]==["HOLD_CONSUMED_RECEIPT_NOT_PRESENT"]
    assert result["inspections"][0]["automatic_retry_authorized"] is False


def test_burned_claim_followed_by_another_commit_is_still_hold(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match="SIMULATED_CRASH"):
        commit_native(root,src,peer,req,crash=True)
    # A different reservation may later commit a DIFFERENT native event.
    other=deepcopy(req)
    other["reservation_sha256"]="a"*64
    other["native_receipt"]["event_kind"]="DIFFERENT_CAUSAL_BAR"
    other["native_receipt"]["receipt_id"]=_digest({
        k:v for k,v in other["native_receipt"].items() if k!="receipt_id"
    })
    seal(other)
    from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import (
        _simulate_consume_before_append,
    )
    from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import args
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        kwargs=args(root,src,peer,other)
        kwargs["expected_reservation_sha256"]=other["reservation_sha256"]
        _simulate_consume_before_append(
            fd,test_owner_uid=os.geteuid(),**kwargs,
        )
    finally:
        os.close(fd)
    result=snapshot(root)
    assert result["observed_matching_receipts"]==1
    assert "HOLD_EXPECTED_RECEIPT_ABSENT_OR_DISPLACED" in result["flags"]
    assert "OBSERVED_EXACT_RECEIPT_WATCH_ONLY" in result["flags"]
    assert result["unattributed_native_indices"]==[]
    assert result["automatic_retry_authorized"] is False


def test_source_mismatch_in_journal_is_hold_even_when_native_id_same(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    commit_native(root,src,peer,req)
    mutate_journal_row(root,{"source_sha":"d"*40})
    res=snapshot(root)
    assert "HOLD_SOURCE_RELEASE_MISMATCH" in res["flags"]
    assert "HOLD_UNATTRIBUTED_NATIVE_RECEIPT" in res["flags"]


def test_claim_of_prior_hash_mismatch_is_hold(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    commit_native(root,src,peer,req)
    mutate_journal_row(root,{"prior_receipt_id":"b"*64})
    res=snapshot(root)
    assert "HOLD_PREVIOUS_RECEIPT_MISMATCH" in res["flags"]


def test_native_receipt_appended_without_consumed_reservation_is_hold(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    t15_direct_append(root,src,peer,req)
    res=snapshot(root)
    assert "HOLD_NO_CONSUMPTION_EVIDENCE" in res["flags"]
    assert "HOLD_UNATTRIBUTED_NATIVE_RECEIPT" in res["flags"]
    assert res["unattributed_native_indices"]==[1]


def test_corrupt_native_digest_is_not_accepted_as_observed(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    commit_native(root,src,peer,req)
    ledger=root/LEDGER
    lines=[json.loads(x) for x in ledger.read_text().splitlines()]
    lines[1]["symbol"]="TAMPERED"
    ledger.write_text("".join(json.dumps(r)+"\n" for r in lines))
    with pytest.raises(BrokerTransactionRejected,match="RECONCILE_NATIVE_LEDGER_INVALID"):
        snapshot(root)


def test_malformed_consumption_journal_is_rejected(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    commit_native(root,src,peer,req)
    p=root/JOURNAL
    p.write_bytes(p.read_bytes()[:-1])
    with pytest.raises(BrokerTransactionRejected,match="RESERVATION_JOURNAL_TRUNCATED"):
        snapshot(root)


def test_journal_duplicate_key_and_nonfinite_number_refused(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    commit_native(root,src,peer,req)
    p=root/JOURNAL
    prior=json.loads(p.read_bytes().splitlines()[0])
    legitimate=json.dumps(prior,separators=(",",":"))
    for data,reason in (
        (legitimate[:-1]+',"run_id":"INJECTED"}\n',"RESERVATION_JOURNAL_DUPLICATE_FIELD"),
        (legitimate[:-1]+',"extra_nonfinite":NaN}\n',"RESERVATION_JOURNAL_NONFINITE_NUMBER"),
    ):
        p.write_bytes(data.encode("utf-8"))
        with pytest.raises(BrokerTransactionRejected,match=reason):
            snapshot(root)


def test_two_distinct_reservations_claiming_one_native_receipt_is_hold(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    commit_native(root,src,peer,req)
    p=root/JOURNAL
    record=json.loads(p.read_text().splitlines()[0])
    from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import _digest as jd
    duplicate=deepcopy(record)
    duplicate["reservation_sha256"]="e"*64
    duplicate["transaction_id"]="f"*64
    duplicate["prev_journal_digest"]=record["digest"]
    duplicate["digest"]=jd({k:v for k,v in duplicate.items() if k!="digest"})
    with p.open("a") as f: f.write(json.dumps(duplicate)+"\n")
    output=snapshot(root)
    assert "HOLD_MULTIPLE_CLAIMS_SAME_RECEIPT" in output["flags"]
    assert output["observed_matching_receipts"]==1
    assert output["automatic_retry_authorized"] is False


def test_another_writer_holding_lock_blocks_readonly_snapshot(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    fd=os.open(root/LOCK,os.O_RDWR|os.O_NOFOLLOW)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with pytest.raises(BrokerTransactionRejected,match="BROKER_LOCK_BUSY_NO_READ"):
            snapshot(root)
    finally:
        fcntl.flock(fd,fcntl.LOCK_UN)
        os.close(fd)


def test_invalid_trial_seed_anchor_rejected(tmp_path):
    root,src,peer,req=setup_native(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match="INVALID_TRUSTED_PREFIX_FIXTURE"):
        _trial_inspect_records(
            [json.loads(x) for x in (root/LEDGER).read_text().splitlines()],
            [],trusted_preexisting_rows=True,
        )


def test_no_root_service_no_writes_and_no_stage_activation():
    script=(ROOT/"scripts/ops/spot_v4_s8_p1_v2_t20_reconciliation_trial_20261014.py").read_text()
    natural=(ROOT/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "os.O_RDONLY" in script
    assert "os.O_WRONLY" not in script
    assert "os.O_APPEND" not in script
    assert "os.O_CREAT" not in script
    assert "os.fsync(" not in script
    assert "root_attestation_valid" in script
    assert "automatic_retry_authorized" in script
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in natural
    assert "return 0" not in natural
    assert "t20_reconciliation_trial" not in natural
