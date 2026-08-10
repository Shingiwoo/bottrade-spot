from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
from pathlib import Path
import sys

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_forward_shadow_collector_p4_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_forward_shadow_collector_p4_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

NOW = datetime(2026, 8, 10, 14, 10, tzinfo=UTC)
CUTOVER = datetime(2026, 8, 10, 14, 0, 17, tzinfo=UTC)


def _dirs(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    target = tmp_path / "target"
    shadow = tmp_path / "shadow"
    state = tmp_path / "state"
    target.mkdir()
    shadow.mkdir()
    state.mkdir()
    cutover = state / "CUTOVER_AT"
    cutover.write_text("2026-08-10T14:00:17Z\n", encoding="utf-8")
    return target, shadow, state, cutover


def _patch_success(monkeypatch, *, created: int = 0, settlement_errors: int = 0):
    monkeypatch.setattr(
        MOD.ADAPTER,
        "build_feed",
        lambda **kwargs: {
            "ready_file_count": 1,
            "eligible_ready_file_count": 1,
            "scanned_record_count": 1,
            "canonical_forward_ready_count": 1 if created else 0,
            "rejected_reason_counts": {},
            "rows": [{"signal_id": "SIG-1"}] if created else [],
        },
    )
    monkeypatch.setattr(
        MOD.HARNESS.v1,
        "freeze_feed",
        lambda **kwargs: {
            "feed_row_count": 1 if created else 0,
            "frozen_created_count": created,
            "frozen_duplicate_count": 0,
            "freeze_rejected_count": 0,
            "frozen_snapshot_ids": ["P4F-X"] if created else [],
            "rejected": [],
        },
    )
    settle_calls = []

    def fake_settle(**kwargs):
        settle_calls.append(kwargs)
        return {
            "frozen_snapshot_count": created,
            "settlement_written_count": created,
            "settlement_skipped_finalized_count": 0,
            "settlement_error_count": settlement_errors,
            "errors": [{"error": "TEST"}] if settlement_errors else [],
        }

    monkeypatch.setattr(MOD.HARNESS, "settle_all_v2", fake_settle)
    monkeypatch.setattr(
        MOD.HARNESS.v1,
        "compact_summary",
        lambda **kwargs: {
            "cohort": {
                "finalized_scored_snapshot_count": 0,
                "decision": "FORWARD_EVIDENCE_COLLECTION_CONTINUE",
                "production_promotion_allowed": False,
            }
        },
    )
    return settle_calls


def test_cutover_lock_is_created_and_immutable(tmp_path) -> None:
    state = tmp_path / "state"
    state.mkdir()
    first = MOD._lock_cutover(state, CUTOVER, observed_at=NOW)
    second = MOD._lock_cutover(state, CUTOVER, observed_at=NOW)
    assert first["cutover_at"] == CUTOVER.isoformat()
    assert second["cutover_at"] == CUTOVER.isoformat()

    changed = datetime(2026, 8, 10, 14, 1, tzinfo=UTC)
    with pytest.raises(RuntimeError, match="CUTOVER_IMMUTABILITY_VIOLATION"):
        MOD._lock_cutover(state, changed, observed_at=NOW)


def test_settlement_due_on_first_cycle_new_snapshot_and_elapsed_interval() -> None:
    due, reason = MOD._settlement_due(
        previous_status={},
        observed_at=NOW,
        interval_minutes=15,
        newly_frozen=0,
    )
    assert due is True
    assert reason == "NO_PREVIOUS_COLLECTOR_STATUS"

    due, reason = MOD._settlement_due(
        previous_status={"last_settlement_attempt_at": NOW.isoformat()},
        observed_at=NOW,
        interval_minutes=15,
        newly_frozen=1,
    )
    assert due is True
    assert reason == "NEW_FROZEN_SNAPSHOT"

    due, reason = MOD._settlement_due(
        previous_status={"last_settlement_attempt_at": "2026-08-10T13:54:00+00:00"},
        observed_at=NOW,
        interval_minutes=15,
        newly_frozen=0,
    )
    assert due is True
    assert reason == "SETTLEMENT_INTERVAL_ELAPSED"


def test_cycle_freezes_each_run_but_defers_market_settlement_inside_interval(tmp_path, monkeypatch) -> None:
    target, shadow, state, cutover = _dirs(tmp_path)
    calls = _patch_success(monkeypatch, created=0)
    (state / "collector_status.json").write_text(
        '{"last_settlement_attempt_at":"2026-08-10T14:05:00+00:00"}\n',
        encoding="utf-8",
    )

    rc, status = MOD.run_cycle(
        target=target,
        shadow_root=shadow,
        state_dir=state,
        cutover_file=cutover,
        observed_at=NOW,
        settlement_interval_minutes=15,
    )
    assert rc == 0
    assert status["cycle_status"] == "PASS"
    assert status["settlement_due"] is False
    assert status["settlement_due_reason"] == "SETTLEMENT_INTERVAL_NOT_DUE"
    assert status["freeze"]["freeze_rejected_count"] == 0
    assert calls == []
    assert (state / "ready_feed.json").is_file()
    assert (state / "adapter_summary.json").is_file()
    assert (state / "latest_summary.json").is_file()
    assert (state / "collector_status.json").is_file()


def test_new_snapshot_forces_immediate_settlement(tmp_path, monkeypatch) -> None:
    target, shadow, state, cutover = _dirs(tmp_path)
    calls = _patch_success(monkeypatch, created=1)
    (state / "collector_status.json").write_text(
        '{"last_settlement_attempt_at":"2026-08-10T14:09:00+00:00"}\n',
        encoding="utf-8",
    )

    rc, status = MOD.run_cycle(
        target=target,
        shadow_root=shadow,
        state_dir=state,
        cutover_file=cutover,
        observed_at=NOW,
        settlement_interval_minutes=15,
    )
    assert rc == 0
    assert status["settlement_due"] is True
    assert status["settlement_due_reason"] == "NEW_FROZEN_SNAPSHOT"
    assert len(calls) == 1
    assert calls[0]["as_of"] == NOW


def test_settlement_error_makes_cycle_nonzero_without_production_change(tmp_path, monkeypatch) -> None:
    target, shadow, state, cutover = _dirs(tmp_path)
    _patch_success(monkeypatch, created=1, settlement_errors=1)

    rc, status = MOD.run_cycle(
        target=target,
        shadow_root=shadow,
        state_dir=state,
        cutover_file=cutover,
        observed_at=NOW,
    )
    assert rc == 2
    assert status["cycle_status"] == "ERROR"
    assert status["settle"]["settlement_error_count"] == 1
    assert status["production_gate_change"] == "NO"


def test_freeze_rejection_makes_cycle_nonzero(tmp_path, monkeypatch) -> None:
    target, shadow, state, cutover = _dirs(tmp_path)
    _patch_success(monkeypatch, created=0)
    monkeypatch.setattr(
        MOD.HARNESS.v1,
        "freeze_feed",
        lambda **kwargs: {
            "feed_row_count": 1,
            "frozen_created_count": 0,
            "frozen_duplicate_count": 0,
            "freeze_rejected_count": 1,
            "frozen_snapshot_ids": [],
            "rejected": [{"reason": "TEST_REJECT"}],
        },
    )

    rc, status = MOD.run_cycle(
        target=target,
        shadow_root=shadow,
        state_dir=state,
        cutover_file=cutover,
        observed_at=NOW,
    )
    assert rc == 2
    assert status["cycle_status"] == "ERROR"
    assert status["freeze"]["freeze_rejected_count"] == 1
    assert status["production_gate_change"] == "NO"
