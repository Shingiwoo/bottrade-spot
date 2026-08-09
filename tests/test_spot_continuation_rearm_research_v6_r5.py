from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v6_r5.py"
spec = importlib.util.spec_from_file_location(
    "spot_continuation_rearm_research_v6_r5_tested",
    SCRIPT,
)
assert spec is not None and spec.loader is not None
r5 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = r5
spec.loader.exec_module(r5)


def test_select_earliest_shadow_anchors_uses_point_in_time_first_snapshot():
    snapshots = [
        {
            "symbol": "BICOUSDT",
            "snapshot_as_of": "2026-08-05T12:00:00Z",
            "source": "MAIN",
            "status": "WATCH",
            "mode": "PRE_PUMP_STRUCTURE_ARMED",
            "price": 0.20,
            "run_dir": "/tmp/run_late",
        },
        {
            "symbol": "BICOUSDT",
            "snapshot_as_of": "2026-08-05T10:00:00Z",
            "source": "PUMP",
            "status": "TRACK",
            "mode": "PUMP_SQUEEZE",
            "price": 0.18,
            "run_dir": "/tmp/run_early",
        },
    ]
    anchors, unresolved = r5.select_earliest_shadow_anchors(
        snapshots,
        {"BICOUSDT", "HEIUSDT"},
    )
    assert unresolved == ["HEIUSDT"]
    assert anchors["BICOUSDT"]["anchor_at"] == "2026-08-05T10:00:00+00:00"
    assert anchors["BICOUSDT"]["anchor_source"] == "EARLIEST_SHADOW_SNAPSHOT"
    assert anchors["BICOUSDT"]["snapshot_source"] == "PUMP"
    assert anchors["BICOUSDT"]["anchor_quality"] == "FALLBACK_POINT_IN_TIME_SHADOW_OBSERVATION"


def test_merge_rows_replaces_same_symbol_with_fallback_but_preserves_others():
    base = [
        {"symbol": "TUTUSDT", "anchor_source": "FIRST_ARMED", "generation_count": 10},
        {"symbol": "BICOUSDT", "error": "ANCHOR_UNAVAILABLE", "generation_count": 0},
    ]
    fallback = [
        {
            "symbol": "BICOUSDT",
            "anchor_source": "EARLIEST_SHADOW_SNAPSHOT",
            "generation_count": 4,
        }
    ]
    merged = r5.merge_rows(base, fallback)
    by_symbol = {row["symbol"]: row for row in merged}
    assert by_symbol["TUTUSDT"]["anchor_source"] == "FIRST_ARMED"
    assert by_symbol["TUTUSDT"]["generation_count"] == 10
    assert by_symbol["BICOUSDT"]["anchor_source"] == "EARLIEST_SHADOW_SNAPSHOT"
    assert by_symbol["BICOUSDT"]["generation_count"] == 4


def test_build_symbol_summary_marks_mixed_anchor_quality_explicitly():
    rows = [
        {
            "symbol": "TUTUSDT",
            "anchor_at": "2026-08-05T12:00:00+00:00",
            "anchor_source": "FIRST_ARMED",
            "generation_count": 3,
            "generations": [],
        },
        {
            "symbol": "BICOUSDT",
            "anchor_at": "2026-08-05T10:00:00+00:00",
            "anchor_source": "EARLIEST_SHADOW_SNAPSHOT",
            "anchor_quality": "FALLBACK_POINT_IN_TIME_SHADOW_OBSERVATION",
            "generation_count": 2,
            "generations": [],
        },
    ]
    summary = r5.build_symbol_summary(
        {"TUTUSDT", "BICOUSDT"},
        rows,
        {"features": []},
    )
    assert summary["TUTUSDT"]["anchor_quality"] == "V1_MACRO_PROMOTION_ANCHOR"
    assert summary["BICOUSDT"]["anchor_quality"] == "FALLBACK_POINT_IN_TIME_SHADOW_OBSERVATION"
    assert summary["BICOUSDT"]["available"] is True


def test_r5_is_gap_completion_and_keeps_r4_normalized_policy():
    assert r5.FALLBACK_ANCHOR_SOURCE == "EARLIEST_SHADOW_SNAPSHOT"
    assert r5.r4.NORMALIZED_MODE == "PRE_PUMP_STRUCTURE_ARMED"
    assert r5.r4.NORMALIZED_SOURCE == "MAIN"
    assert len(r5.r4.DEFAULT_CONTROLS) == 12
