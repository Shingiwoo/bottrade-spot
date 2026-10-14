"""G2.10 prior selection under the SAME T16 exclusive lock (nonroot trial).

No root authority: fixture-seeded prior, injected test peer, no production
approval/issuer/socket/signature. A successful test is NOT P1 acceptance.
"""
from __future__ import annotations

from copy import deepcopy
import fcntl
import json
import os
import subprocess
import sys

import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import V2_LEDGER
from test_spot_v4_stage_v2_t16_durable_reservation_trial_20261014 import (
    setup, rows as journal_rows,
)
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    args as t15_args, CHECKED, seal,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import (
    BrokerTransactionRejected,
)
from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import (
    _simulate_consume_before_append,
)


@pytest.fixture(autouse=True)
def _synthetic_prior_seed_only(monkeypatch):
    """The existing T15 fixture needs fixture approval; never operational."""
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer, "_operator_approved", lambda *args: True)


def root_args(root, request):
    old = json.loads((root / V2_LEDGER).read_text().splitlines()[0])
    return {
        "symbol": old["symbol"],
        "opportunity_id": old["opportunity_id"],
        "episode_index": old["episode_index"],
        "expected_prior_receipt_id": old["receipt_id"],
        "expected_ledger_count": 1,
        "expected_ledger_tail_receipt_id": old["receipt_id"],
        "current_closed_1h_at": request["native_receipt"]["source_close_time"],
        "evaluated_at": CHECKED,
    }


def trial(root, source, peer, request, *, prior=None, crash=False, post=None):
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        return _simulate_consume_before_append(
            fd, test_owner_uid=os.geteuid(),
            fail_after_consumption=crash,
            test_locked_g210_prior_args=prior,
            test_post_fsync_callback=post,
            **t15_args(root, source, peer, request),
        )
    finally:
        os.close(fd)


def test_actual_g210_prior_read_occurs_inside_exclusive_t16_transaction(tmp_path):
    root, source, peer, request = setup(tmp_path)
    before = (root / V2_LEDGER).read_bytes()
    prior = root_args(root, request)
    result = trial(root, source, peer, request, prior=prior)
    assert result["status"] == "TEST_ONLY_CONSUMED_THEN_COMMITTED"
    selected = result["locked_g210_prior_content_only"]
    assert selected["status"] == "PRIOR_STAGE_SOURCE_CHAIN_READ_ONLY"
    assert selected["prior_receipt_id"] == prior["expected_prior_receipt_id"]
    assert selected["verified_ledger_tail_receipt_id"] == prior["expected_ledger_tail_receipt_id"]
    assert selected["root_commit_signed"] is False
    assert selected["root_writer_authorized"] is False
    assert result["root_signature"] is None
    assert result["run_provenance_verified"] is False
    assert result["exclusive_writer_proven"] is False
    assert len(journal_rows(root)) == 1
    assert len((root / V2_LEDGER).read_bytes()) > len(before)


@pytest.mark.parametrize("change", [
    lambda a: a.update({"expected_ledger_count": 2}),
    lambda a: a.update({"expected_prior_receipt_id": "f" * 64}),
    lambda a: a.update({"expected_ledger_tail_receipt_id": "f" * 64}),
    lambda a: a.update({"episode_index": 2}),
    lambda a: a.update({"symbol": "ETHUSDT"}),
    lambda a: a.update({"opportunity_id": "OTHER"}),
    lambda a: a.update({"current_closed_1h_at": "2026-10-13T01:00:00Z"}),
    lambda a: a.update({"evaluated_at": "2026-10-13T09:00:00Z"}),
])
def test_wrong_prior_scope_rejected_before_token_consumption(tmp_path, change):
    root, source, peer, request = setup(tmp_path)
    prior = root_args(root, request)
    change(prior)
    ledger_before = (root / V2_LEDGER).read_bytes()
    journal_before = journal_rows(root)
    with pytest.raises(BrokerTransactionRejected, match="LOCKED_G210_TRIAL_"):
        trial(root, source, peer, request, prior=prior)
    assert (root / V2_LEDGER).read_bytes() == ledger_before
    assert journal_rows(root) == journal_before


@pytest.mark.parametrize("field", [
    "market_context_id", "previous_stage", "previous_episode_receipt_id",
    "previous_v2_receipt_id",
])
def test_native_receipt_stage_chain_cannot_change_after_locked_prior(tmp_path, field):
    root, source, peer, request = setup(tmp_path)
    prior = root_args(root, request)
    before = (root / V2_LEDGER).read_bytes()
    request["native_receipt"][field] = (
        "EVIL" if field in ("market_context_id", "previous_stage") else "f" * 64
    )
    request["native_receipt"]["receipt_id"] = _digest({
        k: v for k, v in request["native_receipt"].items() if k != "receipt_id"
    })
    seal(request)
    with pytest.raises(BrokerTransactionRejected):
        trial(root, source, peer, request, prior=prior)
    assert (root / V2_LEDGER).read_bytes() == before
    assert journal_rows(root) == []


def test_consumed_token_cannot_retry_after_crash_under_same_exclusive_lock(tmp_path):
    root, source, peer, request = setup(tmp_path)
    prior = root_args(root, request)
    baseline = (root / V2_LEDGER).read_bytes()
    with pytest.raises(BrokerTransactionRejected, match="SIMULATED_CRASH"):
        trial(root, source, peer, request, prior=prior, crash=True)
    assert (root / V2_LEDGER).read_bytes() == baseline
    assert len(journal_rows(root)) == 1
    with pytest.raises(BrokerTransactionRejected, match="ROOT_RESERVATION_ALREADY_CONSUMED"):
        trial(root, source, peer, request, prior=prior)
    assert (root / V2_LEDGER).read_bytes() == baseline
    assert len(journal_rows(root)) == 1


def test_shared_ledger_reader_denied_during_locked_post_fsync_callback(tmp_path):
    root, source, peer, request = setup(tmp_path)
    prior = root_args(root, request)
    result_state = []

    def callback(new_rows, consumed, witness):
        assert witness["file_fsynced"] is True
        # Flock across a DIFFERENT process, not a second FD on this
        # Python process (which would be a misleading concurrency test).
        child = subprocess.run(
            [sys.executable, "-c", (
                "import fcntl,os,sys\n"
                "f=os.open(sys.argv[1],os.O_RDONLY)\n"
                "try: fcntl.flock(f,fcntl.LOCK_SH|fcntl.LOCK_NB)\n"
                "except BlockingIOError: sys.exit(47)\n"
                "sys.exit(0)\n"
            ), str(root / ".root_writer.lock")],
            capture_output=True, text=True, timeout=4,
        )
        result_state.append(child.returncode)
        if child.returncode != 47:
            raise AssertionError("EXCLUSIVE_LOCK_NOT_HELD_THROUGH_POST_FSYNC")
        return {"status": "TEST_ONLY_LOCK_HELD_DURING_READBACK",
                "root_signing_authority": False}

    result = trial(root, source, peer, request, prior=prior, post=callback)
    assert result_state == [47]
    assert result["trial_post_fsync_result"]["root_signing_authority"] is False
    assert result["root_signature"] is None
    assert len(journal_rows(root)) == 1


def test_missing_prior_explicitly_does_not_seed_genesis(tmp_path):
    root, source, peer, request = setup(tmp_path)
    before = (root / V2_LEDGER).read_bytes()
    bad = root_args(root, request)
    bad["expected_ledger_count"] = 0
    with pytest.raises(BrokerTransactionRejected):
        trial(root, source, peer, request, prior=bad)
    assert (root / V2_LEDGER).read_bytes() == before
    assert journal_rows(root) == []


def test_untrusted_g210_result_never_claims_root_signed_receipt(tmp_path):
    root, source, peer, request = setup(tmp_path)
    r = trial(root, source, peer, request, prior=root_args(root, request))
    assert r["locked_g210_prior_content_only"]["market_issuer_authenticated"] is False
    assert r["locked_g210_prior_content_only"]["root_commit_signed"] is False
    assert r["root_signature"] is None
    assert r["decision_authority"] == "NONE"
    assert r["execution_effect"] == "NONE"


def test_lock_fd_identity_replacement_is_rejected_even_with_valid_new_mode(tmp_path):
    from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import (
        _require_lock_inode_pinned_trial,
    )
    root, source, peer, request = setup(tmp_path)
    df=os.open(root, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    fd=os.open(root / ".root_writer.lock",os.O_RDWR|os.O_NOFOLLOW)
    try:
        old=root/".prior_writer_lock"
        (root/".root_writer.lock").rename(old)
        (root/".root_writer.lock").write_bytes(b"")
        (root/".root_writer.lock").chmod(0o600)
        with pytest.raises(BrokerTransactionRejected,match="LOCK_INODE_REPLACED_HOLD"):
            _require_lock_inode_pinned_trial(df,fd,expected_uid=os.geteuid())
    finally:
        os.close(fd)
        os.close(df)


def test_lock_replacement_during_post_fsync_denies_success_and_burns_token(tmp_path):
    root, source, peer, request = setup(tmp_path)
    prior = root_args(root, request)

    def displace_lock(new_rows, consumed, witness):
        assert witness["file_fsynced"] is True
        original=root/".root_writer.lock"
        original.rename(root/".old_lock")
        original.write_bytes(b"")
        original.chmod(0o600)
        return {"fake_root_attestation":True}

    with pytest.raises(BrokerTransactionRejected,match="LOCK_INODE_REPLACED_HOLD"):
        trial(root,source,peer,request,prior=prior,post=displace_lock)
    assert len(journal_rows(root))==1
    assert len((root / V2_LEDGER).read_text().splitlines())==2
    # A different lock inode is now at the published path; trial MUST NOT
    # re-use a consumed reservation, including after a simulated process exit.
    before_retry=(root / V2_LEDGER).read_bytes()
    with pytest.raises(BrokerTransactionRejected,
                       match="STALE_BROKER_COUNT|ROOT_RESERVATION_ALREADY_CONSUMED"):
        trial(root,source,peer,request,prior=prior)
    assert (root / V2_LEDGER).read_bytes()==before_retry
    assert len(journal_rows(root))==1
