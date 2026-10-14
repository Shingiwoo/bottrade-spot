"""Synthetic root-style append path with durable consume-before-append replay guard."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path

import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from test_spot_v4_stage_v2_t15_broker_transaction_core_20261014 import (
    fixture as t15_fixture, args as t15_args, seal,
)
from scripts.ops.spot_v4_s8_p1_v2_t15_broker_transaction_core_20261014 import BrokerTransactionRejected
from scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 import (
    JOURNAL, _journal_rows, _simulate_consume_before_append,
)

REPO=Path(__file__).resolve().parents[1]

@pytest.fixture(autouse=True)
def _only_synthetic_marker(monkeypatch):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
    monkeypatch.setattr(writer,"_operator_approved",lambda *args:True)


def setup(tmp_path):
    root,source,peer,request=t15_fixture(tmp_path)
    f=root/JOURNAL
    f.write_bytes(b"")
    f.chmod(0o600)
    return root,source,peer,request


def run(root,source,peer,request,*,crash=False):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        return _simulate_consume_before_append(
            fd,test_owner_uid=os.geteuid(),fail_after_consumption=crash,
            **t15_args(root,source,peer,request)
        )
    finally:
        os.close(fd)


def rows(root):
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        return _journal_rows(fd,os.geteuid())
    finally:
        os.close(fd)


def test_consumes_reservation_before_exact_native_append(tmp_path):
    root,source,peer,request=setup(tmp_path)
    out=run(root,source,peer,request)
    assert out["status"]=="TEST_ONLY_CONSUMED_THEN_COMMITTED"
    assert out["root_signature"] is None
    assert out["run_provenance_verified"] is False
    assert out["exclusive_writer_proven"] is False
    assert len((root/"stage_episode_continuity_v2.jsonl").read_text().splitlines())==2
    journal=rows(root)
    assert len(journal)==1
    assert journal[0]["status"]=="CONSUMED_PRE_APPEND"
    assert journal[0]["reservation_sha256"]==request["reservation_sha256"]
    assert journal[0]["transaction_id"]==request["transaction_id"]
    assert out["journal_digest"]==journal[0]["digest"]
    assert out["append_witness"]["file_fsynced"] is True


def test_failure_after_durable_consume_cannot_retry_after_restart(tmp_path):
    root,source,peer,request=setup(tmp_path)
    ledger=root/"stage_episode_continuity_v2.jsonl"
    before=ledger.read_bytes()
    with pytest.raises(BrokerTransactionRejected,match="SIMULATED_CRASH"):
        run(root,source,peer,request,crash=True)
    assert ledger.read_bytes()==before
    assert len(rows(root))==1
    journal_before=(root/JOURNAL).read_bytes()
    with pytest.raises(BrokerTransactionRejected,match="ROOT_RESERVATION_ALREADY_CONSUMED"):
        run(root,source,peer,request)
    assert (root/JOURNAL).read_bytes()==journal_before
    assert ledger.read_bytes()==before


def test_new_transaction_id_reusing_same_reservation_is_rejected(tmp_path):
    root,source,peer,request=setup(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match="SIMULATED_CRASH"):
        run(root,source,peer,request,crash=True)
    altered=deepcopy(request)
    altered["native_receipt"]["event_kind"]="DIFFERENT_1H_CLOSED_BAR"
    altered["native_receipt"]["receipt_id"]=_digest({
        k:v for k,v in altered["native_receipt"].items() if k!="receipt_id"
    })
    seal(altered)
    assert altered["transaction_id"]!=request["transaction_id"]
    with pytest.raises(BrokerTransactionRejected,match="ROOT_RESERVATION_ALREADY_CONSUMED"):
        run(root,source,peer,altered)


def test_missing_or_unsafe_journal_denies_before_ledger_write(tmp_path):
    root,source,peer,request=setup(tmp_path)
    f=root/JOURNAL
    f.unlink()
    with pytest.raises(BrokerTransactionRejected,match="RESERVATION_JOURNAL_UNAVAILABLE"):
        run(root,source,peer,request)
    f.write_bytes(b"")
    f.chmod(0o644)
    with pytest.raises(BrokerTransactionRejected,match="RESERVATION_JOURNAL_NOT_PRIVATE"):
        run(root,source,peer,request)
    assert len((root/"stage_episode_continuity_v2.jsonl").read_text().splitlines())==1


def test_journal_symlink_denied_and_target_unchanged(tmp_path):
    root,source,peer,request=setup(tmp_path)
    (root/JOURNAL).unlink()
    target=tmp_path/"private-dont-touch.txt"
    target.write_text("UNCHANGED")
    (root/JOURNAL).symlink_to(target)
    with pytest.raises(BrokerTransactionRejected,match="RESERVATION_JOURNAL_UNAVAILABLE"):
        run(root,source,peer,request)
    assert target.read_text()=="UNCHANGED"


def test_corrupt_journal_digest_denies_with_no_new_write(tmp_path):
    root,source,peer,request=setup(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match="SIMULATED_CRASH"):
        run(root,source,peer,request,crash=True)
    raw=json.loads((root/JOURNAL).read_text().splitlines()[0])
    raw["run_id"]="FORGED_RUN"
    (root/JOURNAL).write_text(json.dumps(raw)+"\n")
    assert (root/JOURNAL).stat().st_mode & 0o077 == 0
    with pytest.raises(BrokerTransactionRejected,match="RESERVATION_JOURNAL_HASH_OR_REPLAY"):
        run(root,source,peer,request)


def test_truncated_journal_never_authorizes_retry(tmp_path):
    root,source,peer,request=setup(tmp_path)
    with pytest.raises(BrokerTransactionRejected,match="SIMULATED_CRASH"):
        run(root,source,peer,request,crash=True)
    p=root/JOURNAL
    p.write_bytes(p.read_bytes().rstrip(b"\n"))
    with pytest.raises(BrokerTransactionRejected,match="RESERVATION_JOURNAL_TRUNCATED"):
        run(root,source,peer,request)


def test_journal_hardlink_denied(tmp_path):
    root,source,peer,request=setup(tmp_path)
    os.link(root/JOURNAL,tmp_path/"alias")
    with pytest.raises(BrokerTransactionRejected,match="RESERVATION_JOURNAL_NOT_PRIVATE"):
        run(root,source,peer,request)


def test_source_not_installed_and_t9_remains_no_success():
    src=(REPO/"scripts/ops/spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014.py").read_text()
    natural=(REPO/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert "def _simulate_consume_before_append" in src
    assert "os.fsync(fd)" in src
    assert "os.fsync(dirfd)" in src
    assert "root_signature" in src
    assert "run_provenance_verified" in src
    assert "hmac.new" not in src
    assert "socket.bind" not in src
    assert "UNATTRIBUTED_V2_TRANSITION_WATCH_ONLY" in natural
    assert "return 0" not in natural
    assert "spot_v4_s8_p1_v2_t16_durable_reservation_trial" not in natural


def test_fifo_reservation_journal_rejected_without_waiting_for_writer(tmp_path):
    root, source, peer, request = setup(tmp_path)
    (root/JOURNAL).unlink()
    os.mkfifo(root/JOURNAL, 0o600)
    with pytest.raises(BrokerTransactionRejected, match="RESERVATION_JOURNAL_NOT_PRIVATE"):
        run(root, source, peer, request)
    assert len((root/"stage_episode_continuity_v2.jsonl").read_text().splitlines()) == 1


def test_durable_journal_modified_during_read_denied(tmp_path, monkeypatch):
    import scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 as journal
    root, source, peer, request = setup(tmp_path)
    with pytest.raises(BrokerTransactionRejected, match="SIMULATED_CRASH"):
        run(root, source, peer, request, crash=True)
    path=root/JOURNAL
    original=os.read
    mutated=False

    def concurrent_append(fd, n):
        nonlocal mutated
        data=original(fd, n)
        if not mutated and os.readlink(f"/proc/self/fd/{fd}") == str(path):
            mutated=True
            # A rogue writer bypassing broker flock extends the same inode.
            with path.open("ab") as out:
                out.write(b"UNTRUSTED_APPEND")
        return data

    monkeypatch.setattr(journal.os, "read", concurrent_append)
    with pytest.raises(BrokerTransactionRejected, match="RESERVATION_JOURNAL_CHANGED_DURING_READ"):
        rows(root)
    assert mutated


def test_fifo_journal_cannot_leak_success_to_reconciliation(tmp_path):
    from scripts.ops.spot_v4_s8_p1_v2_t20_reconciliation_trial_20261014 import (
        _trial_readonly_reconciliation,
    )
    root, source, peer, request = setup(tmp_path)
    (root/JOURNAL).unlink()
    os.mkfifo(root/JOURNAL, 0o600)
    fd=os.open(root, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        with pytest.raises(BrokerTransactionRejected, match="RESERVATION_JOURNAL_NOT_PRIVATE"):
            _trial_readonly_reconciliation(
                fd, test_expected_owner_uid=os.geteuid(),
                test_trusted_preexisting_rows=1,
            )
    finally:
        os.close(fd)


def test_stale_reservation_journal_tail_cas_rejected_before_write(tmp_path):
    import scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 as journal
    root, source, peer, request = setup(tmp_path)
    with pytest.raises(BrokerTransactionRejected, match="SIMULATED_CRASH"):
        run(root, source, peer, request, crash=True)
    snapshot=(root/JOURNAL).read_bytes()
    fd=os.open(root, os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        with pytest.raises(BrokerTransactionRejected, match="RESERVATION_JOURNAL_STALE_CAS"):
            journal._append_consumed(fd, {
                "prev_journal_digest":None, "reservation_sha256":"b"*64,
            }, os.geteuid())
    finally:
        os.close(fd)
    assert (root/JOURNAL).read_bytes()==snapshot


def test_replaced_journal_inode_during_cas_denied(tmp_path,monkeypatch):
    import scripts.ops.spot_v4_s8_p1_v2_t16_durable_reservation_trial_20261014 as journal
    root, source, peer, request = setup(tmp_path)
    with pytest.raises(BrokerTransactionRejected, match="SIMULATED_CRASH"):
        run(root, source, peer, request, crash=True)
    source_row=json.loads((root/JOURNAL).read_text())
    proposed=dict(source_row)
    proposed["reservation_sha256"]="b"*64
    proposed["prev_journal_digest"]=source_row["digest"]
    proposed["digest"]=journal._digest({k:v for k,v in proposed.items() if k!="digest"})
    original=journal._journal_rows
    exchanged=False

    def replace_after_read(dirfd, owner_uid):
        nonlocal exchanged
        got=original(dirfd,owner_uid)
        path=root/JOURNAL
        alternate=root/".new_journal"
        alternate.write_bytes(path.read_bytes())
        alternate.chmod(0o600)
        os.replace(alternate,path)
        exchanged=True
        return got

    monkeypatch.setattr(journal,"_journal_rows",replace_after_read)
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        with pytest.raises(BrokerTransactionRejected, match="RESERVATION_JOURNAL_INODE_OR_SIZE_CAS"):
            journal._append_consumed(fd, proposed, os.geteuid())
    finally:
        os.close(fd)
    assert exchanged
    assert len((root/JOURNAL).read_text().splitlines())==1
