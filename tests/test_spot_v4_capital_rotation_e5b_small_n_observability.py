from __future__ import annotations

"""E5B observational metadata + frozen score/state/downstream parity."""

from copy import deepcopy
from datetime import UTC, datetime

import pytest

from screener_v33.spot_v4.capital_rotation_sector_map_v1 import build_sector_map
from screener_v33.spot_v4.capital_rotation_shadow_v1 import (
    build_shadow_snapshot,
    project_ui_files,
)

FIELDS = (
    "small_n_confidence", "effective_observed_n", "sample_coverage",
    "shrinkage_reference", "normalization_mode",
)


def _input(n: int, configured: int | None = None):
    total = n if configured is None else configured
    rows = [
        {
            "symbol": f"Q{i:03d}USDT",
            "active_at_snapshot": True,
            "history": {
                "return_30d_0": 60.0 if i < n else None,
                "return_30d_1": 0.0 if i < n else None,
                "trajectory_raw": 1.0,
            },
            "relative_strength": {"rs30_0": 5.0, "rs30_accel_raw": 1.0},
        }
        for i in range(total)
    ]
    memory = {
        "model": "FROZEN_E5B",
        "snapshot_at": "2026-10-08T00:57:00Z",
        "rows": rows,
    }
    taxonomy = {
        "taxonomy_version": "FIXTURE_PRIMARY",
        "membership_policy": "PRIMARY_ONLY",
        "sectors": {"T": {"label": "Fixture", "symbols": [r["symbol"] for r in rows]}},
    }
    return memory, taxonomy


@pytest.mark.parametrize(
    "n,expected",
    [(0, "NO_SAMPLE"), (1, "LOW_N"), (4, "PARTIAL_N"),
     (8, "REFERENCE_MET"), (30, "REFERENCE_MET"), (79, "REFERENCE_MET")],
)
def test_e5b_confidence_is_descriptive_and_does_not_reweight(n, expected):
    memory, taxonomy = _input(n)
    sector = build_sector_map(memory, taxonomy)["sectors"][0]
    assert sector["small_n_confidence"] == expected
    assert sector["effective_observed_n"] == n
    assert sector["sample_coverage"] == (1.0 if n else None)
    shrink = sector["shrinkage_reference"]
    assert shrink == {
        "reference_member_count": 8,
        "existing_coverage_factor": min(n / 8, 1),
        "breadth_component_exponent": 2,
        "other_component_exponent": 1,
        "additional_shrinkage_applied": False,
    }
    assert sector["normalization_mode"] == (
        "E4_LEGACY_SCORE_UNCHANGED_E5B_OBSERVABILITY_ONLY"
    )
    if n == 0:
        assert sector["sector_state"] == "INSUFFICIENT_COVERAGE"
        assert sector["sector_strength_score"] == 0.0
    else:
        assert sector["sector_state"] == "ROTATING"
        expected_strength = 36 * min(n / 8, 1) ** 2 + 37.5 * min(n / 8, 1)
        assert sector["sector_strength_score"] == pytest.approx(expected_strength)


def test_e5b_missing_valid_returns_are_separate_from_small_sector_size():
    memory, taxonomy = _input(4, 8)
    sector = build_sector_map(memory, taxonomy)["sectors"][0]
    assert sector["configured_member_count"] == 8
    assert sector["observed_member_count"] == 4
    assert sector["effective_observed_n"] == 4
    assert sector["sample_coverage"] == 0.5
    assert sector["small_n_confidence"] == "PARTIAL_N"
    assert sector["sector_coverage"] == 0.5


def test_e5b_zero_active_members_coverage_is_null_not_perfect():
    memory, taxonomy = _input(0, 0)
    sector = build_sector_map(memory, taxonomy)["sectors"][0]
    assert sector["sample_coverage"] is None
    assert sector["small_n_confidence"] == "NO_SAMPLE"


def test_e5b_shadow_ui_and_downstream_same_input_parity():
    memory, taxonomy = _input(4, 8)
    sector_map = build_sector_map(memory, taxonomy)
    baseline_map = deepcopy(sector_map)
    for sector in baseline_map["sectors"]:
        for name in FIELDS:
            sector.pop(name)

    args = {
        "memory_snapshot": memory,
        "live_context": {"model": "TEST", "rows": {}},
        "evaluated_at": datetime(2026, 10, 8, 0, 57, tzinfo=UTC),
    }
    before = build_shadow_snapshot(sector_map=baseline_map, **args)
    after = build_shadow_snapshot(sector_map=sector_map, **args)
    assert after["sectors"][0]["sector_strength_score"] == (
        before["sectors"][0]["sector_strength_score"]
    )
    assert after["sectors"][0]["sector_state"] == before["sectors"][0]["sector_state"]
    assert after["counts"] == before["counts"]
    assert [c.get("rotation_state") for c in before["candidates"]] == [
        c.get("rotation_state") for c in after["candidates"]
    ]
    assert [c.get("scores") for c in before["candidates"]] == [
        c.get("scores") for c in after["candidates"]
    ]
    assert [c.get("downstream") for c in before["candidates"]] == [
        c.get("downstream") for c in after["candidates"]
    ]

    projected_before = project_ui_files(before)
    projected_after = project_ui_files(after)
    for output in ("sector_map.json", "latest.json", "summary.json"):
        assert projected_after[output]["authority"] == projected_before[output]["authority"]
    sector = projected_after["sector_map.json"]["sectors"][0]
    assert all(name in sector for name in FIELDS)
    candidate = projected_after["candidates.json"]["candidates"][0]
    assert candidate["sector"]["sample_coverage"] == 0.5
    assert candidate["sector"]["small_n_confidence"] == "PARTIAL_N"
    top = projected_after["summary.json"]["top_sectors"][0]
    assert top["effective_observed_n"] == 4
    assert top["normalization_mode"].endswith("OBSERVABILITY_ONLY")
    assert [x["downstream"] for x in projected_before["candidates.json"]["candidates"]] == [
        x["downstream"] for x in projected_after["candidates.json"]["candidates"]
    ]
