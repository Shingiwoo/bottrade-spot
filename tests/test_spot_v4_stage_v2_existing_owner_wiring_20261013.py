"""P1.1-WIRE-01: exact existing owner V1 -> protected V2 handoff (source-only)."""
from __future__ import annotations

from copy import deepcopy
from datetime import timedelta
from multiprocessing import get_context
from pathlib import Path
from types import SimpleNamespace
import json
import os

import pytest

import scripts.spot_v4_unified_opportunity_v1 as owner
import screener_v33.spot_v4.stage_episode_transition_writer_v2 as writer
from screener_v33.spot_v4.stage_episode_owner_ledger_v2 import V2_LEDGER, _check_v2_chain
from test_spot_v4_l3_stage_provenance_existing_owner_writer_v1 import prepare
from test_spot_v4_l3_stage_provenance_owner_receipt_v1 import NOW
from test_spot_v4_stage_episode_transition_writer_v2_20261013 import (
    setup, setup_source, third, args as transition_args,
)

RELEASE = "a" * 40


def protected_legacy(tmp_path, monkeypatch):
    args = prepare(tmp_path, monkeypatch)
    for p in (args.state_root, *args.state_root.parent.glob("spot_v4_unified_*")):
        p.chmod(0o700)
        for latest in p.glob("latest.json"):
            latest.chmod(0o600)
    # The lightweight legacy fixture predates the V2 contract and omits
    # first_seen_at. The actual Unified Registry supplies that immutable ID.
    source = args.state_root / "latest.json"
    obj = json.loads(source.read_text())
    obj["opportunities"][0]["first_seen_at"] = (
        NOW - timedelta(minutes=30)).isoformat()
    source.write_text(json.dumps(obj))
    source.chmod(0o600)
    from screener_v33.spot_v4.unified_invalidation_research_v1 import (
        _snapshot_id as invalidation_id,
    )
    phase_path = args.state_root.parent / (
        "spot_v4_unified_invalidation_research_v1/latest.json")
    generation_path = args.state_root.parent / (
        "spot_v4_unified_generation_requalification_v1/latest.json")
    phase = json.loads(phase_path.read_text())
    inv = invalidation_id(obj["opportunities"][0]["opportunity_id"],
                          phase["contexts"][0]["market_context_id"])
    phase["contexts"][0]["invalidation_research_id"] = inv
    phase_path.write_text(json.dumps(phase))
    generation = json.loads(generation_path.read_text())
    generation["contexts"][0]["invalidation_research_id"] = inv
    generation_path.write_text(json.dumps(generation))
    args.stage_v2_source_release_sha = RELEASE
    return args


def readrows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_inert_without_marker_no_v2_ledger(tmp_path, monkeypatch, capsys):
    args = protected_legacy(tmp_path, monkeypatch)
    monkeypatch.setattr(writer, "_operator_approved", lambda *a: False)
    assert owner._record_stage_receipts(args, _test_evaluated_at=NOW + timedelta(seconds=10)) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["receipts_appended"] == 1 and "stage_v2_watch" not in status
    assert not (args.state_root / V2_LEDGER).exists()


def test_native_same_cycle_owner_v1_fsync_then_v2_seed(tmp_path, monkeypatch, capsys):
    args = protected_legacy(tmp_path, monkeypatch)
    monkeypatch.setattr(writer, "_operator_approved", lambda *a: True)
    real_seed = owner._dispatch_stage_v2_after_owner_unlock
    owner_fd_was_unlocked = []
    import fcntl
    def verify_unlocked(**kw):
        fd = os.open(kw["root"] / ".stage_provenance.lock", os.O_RDWR)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            owner_fd_was_unlocked.append(True)
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)
        return real_seed(**kw)
    monkeypatch.setattr(owner, "_dispatch_stage_v2_after_owner_unlock", verify_unlocked)
    assert owner._record_stage_receipts(args, _test_evaluated_at=NOW + timedelta(seconds=10)) == 0
    status = json.loads(capsys.readouterr().out)
    assert owner_fd_was_unlocked == [True]
    assert status["receipts_appended"] == 1
    assert status["stage_v2_watch"].get("seed_appended") == 1, status["stage_v2_watch"]["reasons"]
    ledger = args.state_root / V2_LEDGER
    data = readrows(ledger)
    _check_v2_chain(data)
    assert [r["stage_state"]["stage"] for r in data] == ["PRE_GAINER"]
    assert ledger.stat().st_mode & 0o077 == 0
    assert data[0]["ready_mutation"] is data[0]["paper_mutation"] is False
    assert data[0]["be_mutation"] is data[0]["live_order_change"] is False


def test_crash_after_v1_fsync_then_retry_v2_without_duplicate(tmp_path, monkeypatch, capsys):
    args = protected_legacy(tmp_path, monkeypatch)
    monkeypatch.setattr(writer, "_operator_approved", lambda *a: True)
    original = owner._dispatch_stage_v2_after_owner_unlock
    def fail_after_v1(**kw):
        assert (kw["root"] / "stage_provenance_receipts.jsonl").exists()
        raise RuntimeError("INJECTED_POST_V1_FSYNC_ADAPTER_CRASH")
    monkeypatch.setattr(owner, "_dispatch_stage_v2_after_owner_unlock", fail_after_v1)
    assert owner._record_stage_receipts(args, _test_evaluated_at=NOW + timedelta(seconds=10)) == 0
    first = (args.state_root / "stage_provenance_receipts.jsonl").read_bytes()
    status = json.loads(capsys.readouterr().out)
    assert status["stage_v2_watch"]["status"] == "WAIT_V2_HANDOFF_FAIL_CLOSED"
    assert not (args.state_root / V2_LEDGER).exists()
    monkeypatch.setattr(owner, "_dispatch_stage_v2_after_owner_unlock", original)
    assert owner._record_stage_receipts(args, _test_evaluated_at=NOW + timedelta(seconds=10)) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["receipts_appended"] == 0
    assert result["stage_v2_watch"].get("seed_appended") == 1, result["stage_v2_watch"]["reasons"]
    assert len(readrows(args.state_root / V2_LEDGER)) == 1
    assert (args.state_root / "stage_provenance_receipts.jsonl").read_bytes() == first
    assert owner._record_stage_receipts(args, _test_evaluated_at=NOW + timedelta(seconds=10)) == 0
    capsys.readouterr()
    assert len(readrows(args.state_root / V2_LEDGER)) == 1


def test_snapshot_drift_after_v1_unlock_blocks_v2_seed(tmp_path, monkeypatch, capsys):
    args = protected_legacy(tmp_path, monkeypatch)
    monkeypatch.setattr(writer, "_operator_approved", lambda *a: True)
    original = owner._dispatch_stage_v2_after_owner_unlock
    def mutate(**kw):
        path = kw["root"].parent / "spot_v4_unified_market_context_v1" / "latest.json"
        snap = json.loads(path.read_text())
        snap["contexts"][0]["market_data_as_of"] = "2026-10-13T11:11:11+00:00"
        path.write_text(json.dumps(snap))
        return original(**kw)
    monkeypatch.setattr(owner, "_dispatch_stage_v2_after_owner_unlock", mutate)
    assert owner._record_stage_receipts(args, _test_evaluated_at=NOW + timedelta(seconds=10)) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["receipts_appended"] == 1
    assert status["stage_v2_watch"].get("seed_appended") == 0, status
    assert status["stage_v2_watch"]["transition_appended"] == 0
    assert not (args.state_root / V2_LEDGER).exists()


def test_root_approval_revoked_at_v2_boundary(tmp_path, monkeypatch, capsys):
    args = protected_legacy(tmp_path, monkeypatch)
    calls = [0]
    def approval(*a):
        calls[0] += 1
        return calls[0] == 1
    monkeypatch.setattr(writer, "_operator_approved", approval)
    assert owner._record_stage_receipts(args, _test_evaluated_at=NOW + timedelta(seconds=10)) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["receipts_appended"] == 1
    assert status["stage_v2_watch"]["seed_appended"] == 0
    assert status["stage_v2_watch"]["transition_appended"] == 0
    assert not (args.state_root / V2_LEDGER).exists()


def _worker(root, packet, output):
    import screener_v33.spot_v4.stage_episode_transition_writer_v2 as w
    w._operator_approved = lambda *a: True
    try:
        output.put(owner._dispatch_stage_v2_after_owner_unlock(
            root=root, release_sha=packet["source_release_sha"],
            evaluated_at=packet["evaluated_at"],
            handoffs=[{
                "opportunity": packet["opportunity"],
                "market_context": packet["market_context"],
                "phase3": packet["phase3"],
                "generation": packet["generation"],
                "native_htf": packet["native_htf"],
                "native_close": packet["current_closed_1h_at"],
                "v1_receipt_id": None, "v1_evaluated_at": None,
            }],
        ))
    except Exception as exc:
        output.put({"error": type(exc).__name__ + ":" + str(exc)})


def test_two_process_owner_dispatch_same_bar_exactly_once(tmp_path, monkeypatch):
    monkeypatch.setattr(writer, "_operator_approved", lambda *a: True)
    root, packet = setup(tmp_path, monkeypatch)
    ctx = get_context("fork")
    q = ctx.Queue()
    processes = [ctx.Process(target=_worker, args=(root, packet, q)) for _ in range(2)]
    for proc in processes:
        proc.start()
    for proc in processes:
        proc.join(8)
        if proc.is_alive():
            proc.kill()
        assert proc.exitcode == 0, "deadlock or child crash"
    results = [q.get(timeout=2) for _ in processes]
    assert not any("error" in r for r in results), results
    assert sum(r["transition_appended"] for r in results) == 1
    assert [r["stage_state"]["stage"] for r in readrows(root / V2_LEDGER)] == ["PRE_GAINER", "EARLY_IGNITION"]
    packet2 = third()
    setup_source(root, packet2)
    result = owner._dispatch_stage_v2_after_owner_unlock(
        root=root, release_sha=packet2["source_release_sha"],
        evaluated_at=packet2["evaluated_at"],
        handoffs=[{
            "opportunity": packet2["opportunity"],
            "market_context": packet2["market_context"],
            "phase3": packet2["phase3"], "generation": packet2["generation"],
            "native_htf": packet2["native_htf"],
            "native_close": packet2["current_closed_1h_at"],
            "v1_receipt_id": None, "v1_evaluated_at": None,
        }])
    assert result["transition_appended"] == 1, result
    records = readrows(root / V2_LEDGER)
    _check_v2_chain(records)
    assert [r["stage_state"]["stage"] for r in records] == ["PRE_GAINER", "EARLY_IGNITION", "ACTIVE_MOVER"]


def test_stage_child_remains_55_seconds_and_market_uds_owned():
    src = (Path(__file__).resolve().parents[1] / "scripts" /
           "spot_v4_strategy_matrix_shadow_v1.py").read_text()
    start = src.index("def _run_unified_opportunity_stage_receipt_sidecar")
    child = src[start:src.index("\ndef ", start + 4)]
    assert "timeout=55" in child
    assert "--stage-receipts-only" in child
    # The opt-in switch exists only behind exact release + root marker.
    # Default S8 scheduling still has no Stage V2 activation variable.
    assert '"--stage-receipts-only"]' in child
    assert "approved_sha=_stage_v2_exact_release_opt_in(app_root)" in child
    assert 'if approved_sha else []' in child
    handoff = (Path(__file__).resolve().parents[1] / "scripts" /
               "spot_v4_unified_opportunity_v1.py").read_text()
    assert "BinancePublicClient()" in handoff
    assert "build_native_htf_structure(" in handoff
    assert "_dispatch_stage_v2_after_owner_unlock" in handoff
