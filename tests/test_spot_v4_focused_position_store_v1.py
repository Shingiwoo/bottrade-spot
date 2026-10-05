from __future__ import annotations

import json
from pathlib import Path

import pytest

from spot_v4_web.focused_position_store import (
    FocusedPositionStore,
    FocusedPositionValidationError,
    MAX_ACTIVE_FOCUSED_POSITIONS,
)


def _manual(symbol: str = "DYMUSDT") -> dict:
    return {
        "position_type": "ACTIVE_MANUAL_POSITION",
        "symbol": symbol,
        "actual_entry": 0.02057,
        "entry_at": "2026-10-05T00:52:00+07:00",
        "mode": "HOLD",
        "quantity": 1000,
        "initial_invalidation": 0.01940,
        "targets": [0.02200, 0.02450, 0.02700],
        "note": "manual entry",
        "manual_tag": "operator",
        "linked_opportunity_id": "UO-test",
        "linked_generation_id": "UG-test",
        "linked_signal_id": None,
        "linked_plan_hash": "abcdef0123456789",
    }


def test_valid_manual_position_is_accepted_with_frozen_authority(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add(_manual())

    assert row["focused_position_id"].startswith("FP-")
    assert row["symbol"] == "DYMUSDT"
    assert row["position_type"] == "ACTIVE_MANUAL_POSITION"
    assert row["status"] == "ACTIVE"
    assert row["actual_entry"] == pytest.approx(0.02057)
    assert row["mode"] == "HOLD"
    assert row["decision_authority"] == "NONE_CANONICAL"
    assert row["execution_effect"] == "NONE"
    assert row["canonical_ready"] is False
    for key in (
        "automatic_promotion",
        "ready_mutation",
        "paper_mutation",
        "canonical_telegram_signal_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert row[key] is False

    active = store.read_active()
    assert [item["focused_position_id"] for item in active] == [row["focused_position_id"]]

    registry = json.loads((tmp_path / "registry.json").read_text(encoding="utf-8"))
    assert registry["decision_authority"] == "MANUAL_ADVISORY"
    assert registry["execution_effect"] == "NONE"
    assert registry["status"] == "ACTIVE"


@pytest.mark.parametrize(
    ("patch", "error"),
    [
        ({"symbol": "DYM"}, "SYMBOL_INVALID"),
        ({"actual_entry": 0}, "ACTUAL_ENTRY_INVALID"),
        ({"mode": "DAYTRADE"}, "MODE_INVALID"),
        ({"initial_invalidation": 0.021}, "INVALIDATION_MUST_BE_BELOW_ENTRY"),
        ({"targets": [0.0245, 0.022]}, "TARGET_GEOMETRY_INVALID"),
        ({"targets": [0.0200]}, "TARGET_MUST_BE_ABOVE_ENTRY"),
        ({"shell": "rm -rf /"}, "POSITION_UNKNOWN_KEY_shell"),
    ],
)
def test_strict_manual_validation_rejects_invalid_input(tmp_path: Path, patch: dict, error: str):
    raw = _manual()
    raw.update(patch)
    with pytest.raises(FocusedPositionValidationError, match=error):
        FocusedPositionStore(tmp_path).add(raw)


def test_duplicate_active_symbol_is_rejected(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    first = store.add(_manual())
    assert first["symbol"] == "DYMUSDT"

    duplicate = _manual()
    duplicate["actual_entry"] = 0.02080
    with pytest.raises(FocusedPositionValidationError, match="DUPLICATE_ACTIVE_SYMBOL"):
        store.add(duplicate)

    assert len(store.read_active()) == 1
    assert len(store.read_history()) == 1


def test_watch_only_accepts_symbol_without_trade_truth(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add(
        {
            "position_type": "WATCH_ONLY",
            "symbol": "ONEUSDT",
            "note": "monitor opportunity only",
        }
    )

    assert row["position_type"] == "WATCH_ONLY"
    assert row["actual_entry"] is None
    assert row["entry_at"] is None
    assert row["mode"] is None
    assert row["targets"] == []

    with pytest.raises(FocusedPositionValidationError, match="WATCH_ONLY_ACTUAL_ENTRY_NOT_ALLOWED"):
        store.add(
            {
                "position_type": "WATCH_ONLY",
                "symbol": "SYNUSDT",
                "actual_entry": 0.10,
            }
        )

    with pytest.raises(FocusedPositionValidationError, match="WATCH_ONLY_QUANTITY_NOT_ALLOWED"):
        store.add(
            {
                "position_type": "WATCH_ONLY",
                "symbol": "SYNUSDT",
                "quantity": 100,
            }
        )


def test_state_survives_store_restart(tmp_path: Path):
    first_store = FocusedPositionStore(tmp_path)
    row = first_store.add(_manual("ARBUSDT"))

    second_store = FocusedPositionStore(tmp_path)
    restored = second_store.get(row["focused_position_id"])

    assert restored == row
    assert second_store.read_active()[0]["symbol"] == "ARBUSDT"


def test_stop_monitoring_preserves_history_and_allows_new_symbol_episode(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add(_manual())

    stopped = store.stop_monitoring(
        row["focused_position_id"],
        {
            "manual_close_price": 0.02240,
            "manual_close_at": "2026-10-05T04:30:00+07:00",
            "close_note": "manual close",
        },
    )

    assert stopped["status"] == "STOPPED"
    assert stopped["manual_close_price"] == pytest.approx(0.02240)
    assert store.read_active() == []
    assert len(store.read_all()) == 1

    history = store.read_history(row["focused_position_id"])
    assert [item["action"] for item in history] == ["ADD", "STOP_MONITORING"]
    assert history[0]["snapshot"]["status"] == "ACTIVE"
    assert history[1]["snapshot"]["status"] == "STOPPED"

    second = _manual()
    second["actual_entry"] = 0.02110
    second["initial_invalidation"] = 0.01990
    second["targets"] = [0.0225, 0.0250]
    new_row = store.add(second)
    assert new_row["focused_position_id"] != row["focused_position_id"]
    assert len(store.read_active()) == 1


def test_entry_correction_writes_explicit_audit_event(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add(_manual())

    edited = store.edit_metadata(
        row["focused_position_id"],
        {
            "actual_entry": 0.02080,
            "initial_invalidation": 0.01950,
            "targets": [0.02220, 0.02480, 0.02750],
            "note": "corrected fill",
        },
    )

    assert edited["actual_entry"] == pytest.approx(0.02080)
    events = store.read_events(row["focused_position_id"])
    assert [event["action"] for event in events] == ["ADD", "EDIT_METADATA"]
    edit = events[-1]
    assert edit["changes"]["actual_entry"]["old"] == pytest.approx(0.02057)
    assert edit["changes"]["actual_entry"]["new"] == pytest.approx(0.02080)
    assert edit["ready_mutation"] is False
    assert edit["paper_mutation"] is False
    assert edit["be_mutation"] is False
    assert edit["live_order_change"] is False

    history = store.read_history(row["focused_position_id"])
    assert history[-1]["snapshot"]["actual_entry"] == pytest.approx(0.02080)

    audit = json.loads((tmp_path / "audit.json").read_text(encoding="utf-8"))
    assert audit["event_count"] == 2
    assert audit["history_count"] == 2
    assert audit["last_event"]["action"] == "EDIT_METADATA"


def test_entry_correction_revalidates_existing_trade_geometry(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add(_manual())

    with pytest.raises(FocusedPositionValidationError, match="INVALIDATION_MUST_BE_BELOW_ENTRY"):
        store.edit_metadata(row["focused_position_id"], {"actual_entry": 0.0190})

    persisted = store.get(row["focused_position_id"])
    assert persisted["actual_entry"] == pytest.approx(0.02057)
    assert len(store.read_history(row["focused_position_id"])) == 1


def test_watch_only_edit_is_metadata_only(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add({"position_type": "WATCH_ONLY", "symbol": "ONEUSDT"})

    edited = store.edit_metadata(row["focused_position_id"], {"note": "keep watching"})
    assert edited["note"] == "keep watching"

    with pytest.raises(FocusedPositionValidationError, match="WATCH_ONLY_TRADE_METADATA_EDIT_NOT_ALLOWED"):
        store.edit_metadata(row["focused_position_id"], {"mode": "HOLD"})


def test_active_capacity_is_bounded_at_twelve(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    for index in range(MAX_ACTIVE_FOCUSED_POSITIONS):
        store.add(
            {
                "position_type": "WATCH_ONLY",
                "symbol": f"C{index:02d}USDT",
            }
        )

    with pytest.raises(FocusedPositionValidationError, match="ACTIVE_FOCUSED_POSITION_LIMIT_REACHED"):
        store.add({"position_type": "WATCH_ONLY", "symbol": "OVERUSDT"})

    assert len(store.read_active()) == MAX_ACTIVE_FOCUSED_POSITIONS


def test_persistence_artifacts_are_valid_and_atomic_temp_files_are_cleaned(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add(_manual("NMRUSDT"))
    store.edit_metadata(row["focused_position_id"], {"note": "updated"})

    for name in ("registry.json", "latest.json", "audit.json"):
        payload = json.loads((tmp_path / name).read_text(encoding="utf-8"))
        assert isinstance(payload, dict)

    for name in ("events.jsonl", "history.jsonl"):
        lines = (tmp_path / name).read_text(encoding="utf-8").splitlines()
        assert lines
        for line in lines:
            assert isinstance(json.loads(line), dict)

    assert list(tmp_path.glob(".*.tmp")) == []
    assert (tmp_path / ".registry.lock").exists()


def test_stop_is_non_destructive_and_cannot_repeat(tmp_path: Path):
    store = FocusedPositionStore(tmp_path)
    row = store.add(_manual("LINEAUSDT"))
    store.stop_monitoring(row["focused_position_id"])

    with pytest.raises(FocusedPositionValidationError, match="FOCUSED_POSITION_NOT_ACTIVE"):
        store.stop_monitoring(row["focused_position_id"])

    all_rows = store.read_all()
    assert len(all_rows) == 1
    assert all_rows[0]["status"] == "STOPPED"
    assert len(store.read_history(row["focused_position_id"])) == 2
