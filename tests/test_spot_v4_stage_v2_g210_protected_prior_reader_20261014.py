"""G2.10 read-only prior V2 ledger: synthetic filesystem, NEVER a root proof."""
from __future__ import annotations

from copy import deepcopy
import fcntl
import json
import os
import pytest

from screener_v33.spot_v4.stage_episode_continuity_v2 import _digest
from scripts.ops.spot_v4_s8_p1_g210_protected_prior_reader_20261014 import (
    PriorLedgerRejected, read_prior_stage_test_only,
    require_root_prior_stage_readonly,
)

FIRST = "2026-10-14T10:00:00+00:00"
SECOND = "2026-10-14T11:00:00+00:00"
NOW = "2026-10-14T12:02:00+00:00"


def make_row(*, source_close=FIRST, stage="PRE_GAINER", parent=None,
             episode=1):
    state = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_MOVEMENT_OBSERVATION_V1",
        "opportunity_id": "UO-1", "symbol": "BTCUSDT",
        "market_context_id": "MC-1", "stage": stage,
        "last_source_close_time": source_close,
        "evaluated_at": source_close,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }
    row = {
        "model": "SPOT_V4_STAGE_PROVENANCE_RECEIPT_V2",
        "status": "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",
        "opportunity_id": "UO-1", "symbol": "BTCUSDT",
        "episode_index": episode, "market_context_id": "MC-1",
        "source_close_time": source_close, "evaluated_at": source_close,
        "stage_state": state, "stage": stage,
        "previous_stage": "PRE_GAINER" if parent else "UNAVAILABLE",
        "previous_v2_receipt_id": parent,
        "previous_episode_receipt_id": parent,
        "stage_carryover_authorized": False,
        "decision_authority": "NONE", "ready_mutation": False,
        "paper_mutation": False, "telegram_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }
    row["receipt_id"] = _digest(row)
    return row


def write_rows(store, rows):
    target = store / "stage_episode_continuity_v2.jsonl"
    target.write_bytes(b"".join((json.dumps(row, sort_keys=True,
                             separators=(",", ":")) + "\n").encode()
                            for row in rows))
    target.chmod(0o600)
    return target


@pytest.fixture
def setup(tmp_path):
    store = tmp_path / "root_store"
    store.mkdir(mode=0o700)
    store.chmod(0o700)
    lock = store / ".root_writer.lock"
    lock.touch(mode=0o600)
    lock.chmod(0o600)
    row = make_row()
    write_rows(store, [row])
    args = dict(test_store=store, symbol="BTCUSDT", opportunity_id="UO-1",
                episode_index=1, expected_prior_receipt_id=row["receipt_id"],
                expected_ledger_count=1,
                expected_ledger_tail_receipt_id=row["receipt_id"],
                current_closed_1h_at=SECOND, evaluated_at=NOW)
    return store, row, args


def test_positive_synthetic_prior_is_still_not_authorized(setup):
    _, row, args = setup
    out = read_prior_stage_test_only(**args)
    assert out["prior_receipt_id"] == row["receipt_id"]
    assert out["prior_stage"]["stage"] == "PRE_GAINER"
    assert out["rows_checked"] == 1
    assert out["market_issuer_authenticated"] is False
    assert out["root_writer_authorized"] is False
    assert out["runtime_acceptance_authorized"] is False


def test_nonroot_cannot_use_actual_root_reader(setup):
    with pytest.raises(PriorLedgerRejected, match="ROOT_PRIOR_READER_REQUIRED"):
        require_root_prior_stage_readonly(**{k: v for k, v in setup[2].items()
                                            if k != "test_store"})


@pytest.mark.parametrize("key,value", [
    ("symbol", "ETHUSDT"), ("opportunity_id", "OTHER"),
    ("episode_index", 2), ("expected_prior_receipt_id", "f" * 64),
])
def test_exact_episode_identity_required(setup, key, value):
    args = {**setup[2], key: value}
    with pytest.raises(PriorLedgerRejected, match="PRIOR_NOT_LATEST_EPISODE_RECEIPT"):
        read_prior_stage_test_only(**args)


def test_bool_episode_rejected(setup):
    with pytest.raises(PriorLedgerRejected, match="PRIOR_LOOKUP_IDENTITY_INVALID"):
        read_prior_stage_test_only(**{**setup[2], "episode_index": True})


def test_no_same_bar_reuse(setup):
    with pytest.raises(PriorLedgerRejected, match="PRIOR_STAGE_SOURCE_OR_CAUSAL_MISMATCH"):
        read_prior_stage_test_only(**{**setup[2], "current_closed_1h_at": FIRST,
                                     "evaluated_at": "2026-10-14T10:02:00Z"})


def test_future_prior_rejected(setup):
    with pytest.raises(PriorLedgerRejected, match="PRIOR_CURRENT_TIME_INVALID"):
        read_prior_stage_test_only(**{**setup[2], "evaluated_at": "2026-10-14T09:00:00Z"})


def test_no_rewind_to_old_episode_receipt(setup):
    store, seed, args = setup
    newer = make_row(source_close=SECOND, stage="EARLY_IGNITION",
                     parent=seed["receipt_id"])
    write_rows(store, [seed, newer])
    with pytest.raises(PriorLedgerRejected, match="PRIOR_NOT_LATEST_EPISODE_RECEIPT"):
        read_prior_stage_test_only(**{**args, "expected_ledger_count":2,
                                     "expected_ledger_tail_receipt_id":newer["receipt_id"]})
    out = read_prior_stage_test_only(**{
        **args, "expected_ledger_count":2,
        "expected_ledger_tail_receipt_id":newer["receipt_id"],
        "expected_prior_receipt_id": newer["receipt_id"],
        "current_closed_1h_at": "2026-10-14T12:00:00Z"})
    assert out["rows_checked"] == 2


def test_recomputed_tampered_row_hash_rejected(setup):
    store, row, args = setup
    forged = deepcopy(row)
    forged["stage_state"]["stage"] = "ACTIVE_MOVER"
    write_rows(store, [forged])
    with pytest.raises(PriorLedgerRejected, match="PRIOR_LEDGER_HASH_MISMATCH"):
        read_prior_stage_test_only(**args)


def test_hash_valid_but_cross_episode_chain_break_rejected(setup):
    store, row, args = setup
    bad = make_row(source_close=SECOND, stage="EARLY_IGNITION",
                   parent="f" * 64)
    write_rows(store, [row, bad])
    with pytest.raises(PriorLedgerRejected, match="PRIOR_LEDGER_CHAIN_INVALID"):
        read_prior_stage_test_only(**args)


def test_hash_valid_but_prior_state_identity_mismatch_rejected(setup):
    store, row, args = setup
    row = deepcopy(row)
    row["stage_state"]["symbol"] = "ETHUSDT"
    row["receipt_id"] = _digest({k: v for k, v in row.items() if k != "receipt_id"})
    write_rows(store, [row])
    with pytest.raises(PriorLedgerRejected, match="PRIOR_STAGE_SOURCE_OR_CAUSAL_MISMATCH"):
        read_prior_stage_test_only(**{**args, "expected_prior_receipt_id": row["receipt_id"],
                                    "expected_ledger_tail_receipt_id":row["receipt_id"]})


def test_torn_tail_rejected(setup):
    store, _, args = setup
    p = store / "stage_episode_continuity_v2.jsonl"
    p.write_bytes(p.read_bytes().rstrip(b"\n"))
    with pytest.raises(PriorLedgerRejected, match="PRIOR_LEDGER_TORN_TAIL"):
        read_prior_stage_test_only(**args)


def test_duplicate_json_keys_rejected(setup):
    store, _, args = setup
    p = store / "stage_episode_continuity_v2.jsonl"
    p.write_bytes(b'{"model":"A","model":"B"}\n')
    with pytest.raises(PriorLedgerRejected, match="PRIOR_DUPLICATE_JSON_KEY"):
        read_prior_stage_test_only(**args)


def test_mode_0644_rejected(setup):
    store, _, args = setup
    (store / "stage_episode_continuity_v2.jsonl").chmod(0o644)
    with pytest.raises((PriorLedgerRejected, ValueError)):
        read_prior_stage_test_only(**args)


def test_symlink_ledger_rejected(setup):
    store, _, args = setup
    file = store / "stage_episode_continuity_v2.jsonl"
    target = store / "other.jsonl"
    file.rename(target)
    file.symlink_to(target)
    with pytest.raises((PriorLedgerRejected, ValueError)):
        read_prior_stage_test_only(**args)


def test_lock_unavailable_busy_fails_closed(setup):
    store, _, args = setup
    fd = os.open(store / ".root_writer.lock", os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with pytest.raises(PriorLedgerRejected, match="PRIOR_LEDGER_WRITER_BUSY"):
            read_prior_stage_test_only(**args)
    finally:
        os.close(fd)

def test_wrong_global_count_or_tail_denied_even_when_episode_matches(setup):
    _, row, args = setup
    for change in ({"expected_ledger_count": 2},
                   {"expected_ledger_tail_receipt_id": "f"*64}):
        with pytest.raises(PriorLedgerRejected, match="GLOBAL_LEDGER_TAIL_DRIFT"):
            read_prior_stage_test_only(**{**args, **change})


def test_bogus_global_count_bool_rejected(setup):
    with pytest.raises(PriorLedgerRejected, match="PRIOR_LOOKUP_IDENTITY_INVALID"):
        read_prior_stage_test_only(**{**setup[2], "expected_ledger_count": True})


def test_non_hour_boundary_and_stale_close_rejected(setup):
    for close, now in (("2026-10-14T11:15:00Z", NOW),
                       (SECOND,"2026-10-14T15:15:00Z")):
        with pytest.raises(PriorLedgerRejected, match="PRIOR_CURRENT_TIME_INVALID"):
            read_prior_stage_test_only(**{**setup[2],
                "current_closed_1h_at": close, "evaluated_at": now})


def test_clean_digest_with_unauthorized_effect_rejected(setup):
    store, row, args = setup
    forged = deepcopy(row)
    forged["paper_mutation"] = True
    forged["receipt_id"] = _digest({k:v for k,v in forged.items() if k!="receipt_id"})
    write_rows(store,[forged])
    with pytest.raises(PriorLedgerRejected, match="CHAIN_INVALID"):
        read_prior_stage_test_only(**{**args,
            "expected_prior_receipt_id":forged["receipt_id"],
            "expected_ledger_tail_receipt_id":forged["receipt_id"]})


def test_g210_prior_fd_chain_to_existing_g29_stage_recompute_remains_test_only(tmp_path):
    """Single fixture links disk-read prior to G2.9; market issuer STILL unproven."""
    from test_spot_v4_unified_opportunity_stage_facts_l3_2 import (
        OPP, NOW, PAST_CLOSE, CURRENT_CLOSE, packet, pattern, gen_registry,
        bridge, prior,
    )
    from scripts.ops.spot_v4_s8_p1_g29_stage_fact_rebuild_trial_20261014 import (
        recompute_stage_fact_test_only,
    )
    old = prior("PRE_GAINER")
    seed = {
        "model": "SPOT_V4_STAGE_PROVENANCE_RECEIPT_V2",
        "status": "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",
        "opportunity_id": OPP["opportunity_id"],
        "symbol": OPP["symbol"], "episode_index": 1,
        "market_context_id": OPP["market_context_id"],
        "source_close_time": old["last_source_close_time"],
        "evaluated_at": old["evaluated_at"],
        "stage_state": old, "stage": old["stage"],
        "previous_stage": "UNAVAILABLE",
        "previous_v2_receipt_id": None,
        "previous_episode_receipt_id": None,
        "stage_carryover_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "telegram_mutation": False, "be_mutation": False,
        "live_order_change": False,
    }
    seed["receipt_id"] = _digest(seed)
    store = tmp_path / "private_fixture"
    store.mkdir(mode=0o700)
    store.chmod(0o700)
    lock = store / ".root_writer.lock"
    lock.touch(mode=0o600)
    lock.chmod(0o600)
    write_rows(store, [seed])
    stored = read_prior_stage_test_only(
        test_store=store,
        symbol=OPP["symbol"], opportunity_id=OPP["opportunity_id"],
        episode_index=1, expected_prior_receipt_id=seed["receipt_id"],
        expected_ledger_count=1,
        expected_ledger_tail_receipt_id=seed["receipt_id"],
        current_closed_1h_at=CURRENT_CLOSE.isoformat(),
        evaluated_at=NOW.isoformat(),
    )
    native = packet()
    native["timeframes"]["1h"]["pattern_evidence"]["DOUBLE_BOTTOM"] = pattern(
        "CONFIRMED", confirmed=CURRENT_CLOSE, pivot=PAST_CLOSE
    )
    generation = gen_registry()
    expected = bridge(native, current_prior=old, generation=generation)
    assert expected["status"] == "PASS_CAUSAL_STAGE_FACT_WATCH_ONLY"
    checked = recompute_stage_fact_test_only(
        proven_opportunity=deepcopy(OPP),
        proven_market_context={
            "symbol": OPP["symbol"],
            "market_context_id": OPP["market_context_id"],
        },
        proven_generation=generation["contexts"][0],
        verified_prior_stage=stored["prior_stage"],
        rebuilt_native_htf=native,
        evaluated_at=NOW.isoformat(),
        expected_stage_fact_sha256=_digest(expected),
        expected_native_sha256=_digest(native),
        synthetic_source_fixture=True,
    )
    assert checked["event_kind"] == "FIRST_RECLAIM_ACCEPTED"
    assert checked["runtime_acceptance_authorized"] is False
    assert checked["market_issuer_authenticated"] is False
    assert stored["root_commit_signed"] is False


def test_fifo_ledger_denied_without_blocking_audit(setup):
    store, _, args = setup
    ledger = store / "stage_episode_continuity_v2.jsonl"
    ledger.unlink()
    os.mkfifo(ledger, 0o600)
    with pytest.raises((PriorLedgerRejected, ValueError)):
        read_prior_stage_test_only(**args)


def test_fifo_lock_denied_without_blocking_audit(setup):
    store, _, args = setup
    lock = store / ".root_writer.lock"
    lock.unlink()
    os.mkfifo(lock, 0o600)
    with pytest.raises((PriorLedgerRejected, ValueError)):
        read_prior_stage_test_only(**args)


def test_oversize_number_of_causal_rows_denied_before_quadratic_parent_scan(setup):
    store, row, args = setup
    write_rows(store, [row] * 2049)
    with pytest.raises(PriorLedgerRejected, match="PRIOR_LEDGER_ROW_LIMIT_EXCEEDED"):
        read_prior_stage_test_only(**{**args, "expected_ledger_count":2049})
