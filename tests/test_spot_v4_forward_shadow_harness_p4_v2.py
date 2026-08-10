from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys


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


def test_v2_wrapper_patches_model_settlement_and_writer() -> None:
    assert MOD.v1.MODEL == "SPOT_V4_FORWARD_SHADOW_HARNESS_P4_V2"
    assert MOD.v1.settle_frozen_snapshot is MOD.settle_frozen_snapshot
    assert MOD.v1.write_frozen_snapshot is MOD.write_frozen_snapshot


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


def test_compact_summary_never_changes_production_gate(tmp_path) -> None:
    report = MOD.v1.compact_summary(
        state_dir=tmp_path,
        freeze_result=None,
        settle_result=None,
    )
    assert report["model"] == "SPOT_V4_FORWARD_SHADOW_HARNESS_P4_V2"
    assert report["production_gate_change"] == "NO"
    assert report["cohort"]["production_promotion_allowed"] is False
