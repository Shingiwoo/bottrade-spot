from __future__ import annotations

"""E5A read-only characterization of the existing E4 small-N score.

This test suite locks the CURRENT score equation without endorsing it as
a future confidence model. E5B may add descriptive fields, but any score
weight or rank change requires a separately reviewed PR.
"""

import pytest

from screener_v33.spot_v4.capital_rotation_sector_map_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    MIN_FULL_SECTOR_MEMBERS,
    build_sector_map,
)


def _row(index: int, *, missing_current: bool = False) -> dict:
    return {
        "symbol": f"F{index:03d}USDT",
        "active_at_snapshot": True,
        "history": {
            "return_30d_0": None if missing_current else 60.0,
            "return_30d_1": None if missing_current else 0.0,
            "trajectory_raw": 1.0,
        },
        "relative_strength": {"rs30_0": 5.0, "rs30_accel_raw": 1.0},
    }


def _sector(*, observed_n: int, configured_n: int | None = None) -> dict:
    configured_n = observed_n if configured_n is None else configured_n
    rows = [_row(i, missing_current=i >= observed_n)
            for i in range(configured_n)]
    taxonomy = {
        "membership_policy": "PRIMARY_ONLY",
        "sectors": {
            "FIXTURE": {"symbols": [row["symbol"] for row in rows]},
        },
    }
    return build_sector_map(
        {"model": "E5A_FROZEN", "snapshot_at": "2026-10-08T00:57:00Z", "rows": rows},
        taxonomy,
    )["sectors"][0]


@pytest.mark.parametrize(
    ("observed_n", "coverage", "strength"),
    [(1, 0.125, 5.25), (4, 0.5, 27.75),
     (8, 1.0, 73.5), (30, 1.0, 73.5), (79, 1.0, 73.5)],
)
def test_e5a_existing_coverage_is_applied_twice_to_breadth(
    observed_n: int, coverage: float, strength: float,
) -> None:
    assert MIN_FULL_SECTOR_MEMBERS == 8
    sector = _sector(observed_n=observed_n)
    assert sector["observed_member_count"] == observed_n
    assert sector["sector_coverage"] == pytest.approx(coverage)
    assert sector["breadth_raw"] == pytest.approx(90.0)
    assert sector["breadth_score"] == pytest.approx(90.0 * coverage)
    assert sector["sector_median_rs30_percentile"] == pytest.approx(50.0)
    assert sector["breadth_acceleration_percentile"] == pytest.approx(50.0)
    assert sector["leader_density"] == pytest.approx(100.0)
    # Existing E4: (0.40 * 90 * coverage + 0.25 * 50
    #               + 0.20 * 50 + 0.15 * 100) * coverage
    assert sector["sector_strength_score"] == pytest.approx(strength)
    single_pass_comparator = 73.5 * coverage
    if observed_n < 8:
        assert sector["sector_strength_score"] < single_pass_comparator
    else:
        assert sector["sector_strength_score"] == pytest.approx(single_pass_comparator)
    assert sector["sector_state"] == "ROTATING"


def test_e5a_missing_current_samples_are_not_zero_return_observations() -> None:
    four = _sector(observed_n=4, configured_n=4)
    eight_configured_four_fresh = _sector(observed_n=4, configured_n=8)
    assert eight_configured_four_fresh["configured_member_count"] == 8
    assert eight_configured_four_fresh["observed_member_count"] == 4
    assert eight_configured_four_fresh["sector_coverage"] == pytest.approx(0.5)
    assert eight_configured_four_fresh["sector_strength_score"] == pytest.approx(
        four["sector_strength_score"]
    )
    assert eight_configured_four_fresh["sector_state"] == four["sector_state"]
    assert sum(row["historical_state"] == "UNRESOLVED"
               for row in eight_configured_four_fresh["members"]) == 4


def test_e5a_absent_observations_remain_insufficient_not_weak() -> None:
    sector = _sector(observed_n=0, configured_n=8)
    assert sector["observed_member_count"] == 0
    assert sector["sector_coverage"] == 0.0
    assert sector["sector_strength_score"] == 0.0
    assert sector["sector_state"] == "INSUFFICIENT_COVERAGE"
    assert DECISION_AUTHORITY == "NONE"
    assert EXECUTION_EFFECT == "NONE"
