from __future__ import annotations

from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import sys

import pandas as pd


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_forward_shadow_harness_p4_v2.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_forward_shadow_harness_p4_v2_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def ready_record() -> dict:
    return {
        "symbol": "ZBTUSDT",
        "signal_id": 9901,
        "generation_id": "GEN-P4-CLI-1",
        "canonical_ready": True,
        "status": "READY_SIGNAL",
        "trigger_at": "2026-08-10T10:00:00+00:00",
        "entry_reference": 100.0,
        "entry_zone": [99.7, 100.3],
        "invalid_below": 98.0,
        "tp1": 104.0,
        "best_mode": "CONTINUATION_RECLAIM",
        "structure_valid": True,
        "trigger_valid": True,
        "atr_15m_pct": 1.0,
        "support_resistance": {
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "nearest_resistance": None,
            "by_timeframe": {},
        },
    }


def frozen_record() -> dict:
    snapshot = MOD.v1.freeze_ready_snapshot(ready_record(), frozen_at="2026-08-10T10:01:00+00:00")
    assert snapshot["valid"] is True
    return snapshot


def test_v2_wrapper_patches_model_settlement_writer_and_scheduler() -> None:
    assert MOD.v1.MODEL == "SPOT_V4_FORWARD_SHADOW_HARNESS_P4_V2"
    assert MOD.v1.settle_frozen_snapshot is MOD.settle_frozen_snapshot
    assert MOD.v1.write_frozen_snapshot is MOD.write_frozen_snapshot
    assert MOD.v1.settle_all is MOD.settle_all_v2


def test_ready_feed_supports_object_list_and_jsonl(tmp_path) -> None:
    row = ready_record()
    object_path = tmp_path / "object.json"
    object_path.write_text(json.dumps(row), encoding="utf-8")
    assert len(MOD.v1.load_ready_feed(object_path)) == 1

    list_path = tmp_path / "list.json"
    list_path.write_text(json.dumps([row, {**row, "signal_id": 9902, "generation_id": "G2"}]), encoding="utf-8")
    assert len(MOD.v1.load_ready_feed(list_path)) == 2

    jsonl_path = tmp_path / "feed.jsonl"
    jsonl_path.write_text(json.dumps(row) + "\n" + json.dumps({**row, "signal_id": 9903, "generation_id": "G3"}) + "\n", encoding="utf-8")
    assert len(MOD.v1.load_ready_feed(jsonl_path)) == 2


def test_freeze_feed_is_idempotent_across_repeated_run_once(tmp_path) -> None:
    feed = tmp_path / "ready.json"
    feed.write_text(json.dumps(ready_record()), encoding="utf-8")
    state = tmp_path / "state"
    first = MOD.v1.freeze_feed(
        feed_path=feed,
        state_dir=state,
        tp1_fraction=0.50,
        fee_rate=0.001,
        extension_cap_pct=150.0,
    )
    second = MOD.v1.freeze_feed(
        feed_path=feed,
        state_dir=state,
        tp1_fraction=0.50,
        fee_rate=0.001,
        extension_cap_pct=150.0,
    )
    assert first["frozen_created_count"] == 1
    assert second["frozen_created_count"] == 0
    assert second["frozen_duplicate_count"] == 1
    assert second["freeze_rejected_count"] == 0


def test_settle_scheduler_skips_finalized_scored_snapshots(monkeypatch, tmp_path) -> None:
    snap = frozen_record()
    monkeypatch.setattr(MOD.v1, "load_frozen_snapshots", lambda _state: [snap])
    monkeypatch.setattr(
        MOD.v1,
        "load_settlements",
        lambda _state: [{"snapshot_id": snap["snapshot_id"], "finalized": True, "scored": True}],
    )

    class NoFetchClient:
        def get_klines_between_paginated(self, *args, **kwargs):
            raise AssertionError("finalized snapshot must not fetch klines")

    monkeypatch.setattr(MOD.v1, "_load_client", lambda _target: NoFetchClient())
    result = MOD.settle_all_v2(
        target=tmp_path,
        state_dir=tmp_path,
        as_of=datetime(2026, 8, 20, tzinfo=UTC),
        horizon_hours=168,
    )
    assert result["settlement_written_count"] == 0
    assert result["settlement_skipped_finalized_count"] == 1
    assert result["settlement_error_count"] == 0


def test_settle_scheduler_bounds_active_fetch_to_snapshot_horizon(monkeypatch, tmp_path) -> None:
    snap = frozen_record()
    monkeypatch.setattr(MOD.v1, "load_frozen_snapshots", lambda _state: [snap])
    monkeypatch.setattr(MOD.v1, "load_settlements", lambda _state: [])
    calls = []

    class FakeClient:
        def get_klines_between_paginated(self, symbol, interval, start, end, max_rows):
            calls.append((symbol, interval, start, end, max_rows))
            return pd.DataFrame()

    monkeypatch.setattr(MOD.v1, "_load_client", lambda _target: FakeClient())
    written = []
    monkeypatch.setattr(MOD.v1, "write_settlement", lambda _state, settlement: written.append(settlement))
    result = MOD.settle_all_v2(
        target=tmp_path,
        state_dir=tmp_path,
        as_of=datetime(2026, 9, 20, tzinfo=UTC),
        horizon_hours=168,
    )
    assert result["settlement_written_count"] == 1
    assert result["settlement_error_count"] == 0
    assert len(calls) == 1
    symbol, interval, start, end, max_rows = calls[0]
    assert symbol == "ZBTUSDT"
    assert interval == "5m"
    assert max_rows == 2500
    assert end == datetime(2026, 8, 17, 10, 0, tzinfo=UTC)
    assert start == datetime(2026, 8, 10, 9, 55, tzinfo=UTC)
    assert written[0]["horizon_complete"] is True


def test_compact_summary_never_changes_production_gate(tmp_path) -> None:
    report = MOD.v1.compact_summary(
        state_dir=tmp_path,
        freeze_result=None,
        settle_result=None,
    )
    assert report["model"] == "SPOT_V4_FORWARD_SHADOW_HARNESS_P4_V2"
    assert report["production_gate_change"] == "NO"
    assert report["cohort"]["production_promotion_allowed"] is False
