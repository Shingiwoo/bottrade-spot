from __future__ import annotations

import pytest

from screener_v33.spot_v4.capital_rotation_sector_map_v1 import (
    build_membership_index,
    build_sector_map,
)


def _row(symbol: str, r0: float, r1: float, rs0: float, rs_accel: float, traj: float):
    return {
        "symbol": symbol,
        "active_at_snapshot": True,
        "history": {
            "return_30d_0": r0,
            "return_30d_1": r1,
            "trajectory_raw": traj,
        },
        "relative_strength": {
            "rs30_0": rs0,
            "rs30_accel_raw": rs_accel,
        },
    }


def _memory(rows):
    return {
        "model": "SPOT_V4_BS_CAPITAL_ROTATION_V1",
        "snapshot_at": "2026-06-30T23:59:59Z",
        "rows": rows,
    }


def _taxonomy(symbols):
    return {
        "taxonomy_version": "TEST_V1",
        "taxonomy_mode": "RETROSPECTIVE_STATIC",
        "status": "TEST",
        "source_document": "TEST",
        "exhaustive": False,
        "sectors": {"TEST": {"label": "Test", "symbols": symbols}},
    }


def test_breadth_uses_canonical_sop_v11_weights():
    rows = [
        _row("AUSDT", 110, 0, 10, 1, 1),
        _row("BUSDT", 55, 0, 9, 1, 1),
        _row("CUSDT", 35, 0, 8, 1, 1),
        _row("DUSDT", 25, 0, 7, 1, 1),
        _row("EUSDT", 15, 0, 6, 1, 1),
        _row("FUSDT", 5, 0, 5, 1, 1),
        _row("GUSDT", 0, 0, 4, 1, 1),
        _row("HUSDT", -5, 0, 3, 1, 1),
    ]
    snap = build_sector_map(_memory(rows), _taxonomy(list("ABCDEFGH")))
    sector = snap["sectors"][0]
    assert sector["breadth_10"] == 62.5
    assert sector["breadth_20"] == 50.0
    assert sector["breadth_30"] == 37.5
    assert sector["breadth_50"] == 25.0
    assert sector["breadth_100"] == 12.5
    expected = (
        0.30 * 62.5
        + 0.25 * 50.0
        + 0.20 * 37.5
        + 0.15 * 25.0
        + 0.10 * 12.5
    )
    assert sector["breadth_raw"] == expected
    assert sector["sector_coverage"] == 1.0


def test_one_vertical_coin_does_not_automatically_make_sector_broad():
    rows = [_row("AUSDT", 120, 0, 10, 1, 1)]
    rows.extend(
        _row(f"{letter}USDT", 0, 0, -1, -1, -1)
        for letter in "BCDEFGH"
    )
    snap = build_sector_map(_memory(rows), _taxonomy(list("ABCDEFGH")))
    sector = snap["sectors"][0]
    assert sector["leader_density"] == 12.5
    assert sector["breadth_20"] == 12.5
    assert sector["sector_state"] == "NARROW_OR_ISOLATED"


def test_small_sector_is_coverage_dampened():
    rows = [
        _row("AUSDT", 60, 0, 5, 1, 1),
        _row("BUSDT", 30, 0, 4, 1, 1),
    ]
    snap = build_sector_map(_memory(rows), _taxonomy(["A", "B"]))
    sector = snap["sectors"][0]
    assert sector["sector_coverage"] == 0.25
    assert sector["breadth_score"] == sector["breadth_raw"] * 0.25
    assert sector["sector_strength_score"] <= 25.0


def test_unclassified_symbols_are_explicit_not_silently_assigned():
    rows = [
        _row("AUSDT", 20, 0, 5, 1, 1),
        _row("UNKNOWNUSDT", 30, 0, 4, 1, 1),
    ]
    snap = build_sector_map(_memory(rows), _taxonomy(["A"]))
    assert snap["counts"]["active_symbols"] == 2
    assert snap["counts"]["classified_active_symbols"] == 1
    assert snap["unclassified_symbols"] == ["UNKNOWNUSDT"]
    assert snap["taxonomy_coverage_pct"] == 50.0


def test_multi_sector_membership_preserved_in_index():
    taxonomy = {
        "sectors": {
            "A": {"symbols": ["ONE"]},
            "B": {"symbols": ["ONE", "TWO"]},
        }
    }
    index = build_membership_index(taxonomy)
    assert index["ONEUSDT"] == ["A", "B"]
    assert index["TWOUSDT"] == ["B"]


def test_move_consumed_uses_robust_sector_leader_reference():
    rows = [
        _row("AUSDT", 100, 50, 10, 1, 1),
        _row("BUSDT", 50, 20, 5, 1, 1),
        _row("CUSDT", 25, 10, 3, 1, 1),
        _row("DUSDT", 10, 5, 1, 1, 1),
        _row("EUSDT", 5, 2, 0, 0, 0),
        _row("FUSDT", 0, 0, 0, 0, 0),
        _row("GUSDT", -5, 0, -1, -1, -1),
        _row("HUSDT", -10, 0, -2, -1, -1),
    ]
    snap = build_sector_map(_memory(rows), _taxonomy(list("ABCDEFGH")))
    sector = snap["sectors"][0]
    by_symbol = {row["symbol"]: row for row in sector["members"]}
    assert sector["leader_reference"] == 75.0
    assert by_symbol["AUSDT"]["move_consumed_pct"] > 70.0
    assert by_symbol["CUSDT"]["move_consumed_pct"] < 30.0


def test_non_exhaustive_taxonomy_blocks_promotion_without_faking_coverage():
    rows = [_row("AUSDT", 20, 10, 5, 1, 1), _row("BUSDT", 10, 5, 2, 1, 1)]
    taxonomy = _taxonomy(["A"])
    taxonomy["exhaustive"] = False
    snap = build_sector_map(_memory(rows), taxonomy)
    assert snap["taxonomy_coverage_state"] == "PARTIAL_EXPLICIT_UNCLASSIFIED"
    assert snap["promotion_eligible"] is False
    assert snap["promotion_blocked_reason"] == "NON_EXHAUSTIVE_TAXONOMY"
    assert snap["unclassified_symbols"] == ["BUSDT"]


def test_declared_exhaustive_is_invalidated_by_new_unclassified_active_symbol():
    rows = [
        _row("AUSDT", 20, 10, 5, 1, 1),
        _row("NEWUSDT", 10, 5, 2, 1, 1),
    ]
    taxonomy = _taxonomy(["A"])
    taxonomy["exhaustive"] = True
    snap = build_sector_map(_memory(rows), taxonomy)

    assert snap["taxonomy_declared_exhaustive"] is True
    assert snap["taxonomy_exhaustive"] is False
    assert snap["taxonomy_exhaustive_invalidated_by_unclassified"] is True
    assert snap["taxonomy_coverage_state"] == "PARTIAL_EXPLICIT_UNCLASSIFIED"
    assert snap["promotion_eligible"] is False
    assert snap["unclassified_symbols"] == ["NEWUSDT"]


def test_e1_sector_breadth_1h_4h_uses_causal_observed_members_only():
    rows = [
        _row("AUSDT", 10, 5, 1, 1, 1),
        _row("BUSDT", 20, 5, 1, 1, 1),
        _row("CUSDT", 30, 5, 1, 1, 1),
        _row("DUSDT", 40, 5, 1, 1, 1),
    ]
    umc = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.6.0",
        "rows": [
            {
                "symbol": "AUSDT",
                "observed_at": "2026-10-08T00:00:00Z",
                "causal_boundary_verified": True,
                "future_source_read": False,
                "coin_context": {"ret_1h_pct": 2.0, "ret_4h_pct": 4.0},
            },
            {
                "symbol": "BUSDT",
                "observed_at": "2026-10-08T00:00:00Z",
                "causal_boundary_verified": True,
                "future_source_read": False,
                "coin_context": {"ret_1h_pct": -1.0, "ret_4h_pct": 3.0},
            },
            {
                "symbol": "CUSDT",
                "observed_at": "2026-10-08T00:00:00Z",
                "causal_boundary_verified": True,
                "future_source_read": False,
                "coin_context": {"ret_1h_pct": 1.0, "ret_4h_pct": -2.0},
            },
            {
                "symbol": "DUSDT",
                "observed_at": "2026-10-08T00:00:00Z",
                "causal_boundary_verified": False,
                "future_source_read": False,
                "coin_context": {"ret_1h_pct": 99.0, "ret_4h_pct": 99.0},
            },
        ],
    }
    snap = build_sector_map(_memory(rows), _taxonomy(list("ABCD")), umc)
    sector = snap["sectors"][0]

    assert sector["breadth_positive_1h"] == pytest.approx(100.0 * 2 / 3)
    assert sector["breadth_positive_4h"] == pytest.approx(100.0 * 2 / 3)
    assert sector["sector_median_return_1h"] == 1.0
    assert sector["sector_median_return_4h"] == 3.0
    assert sector["observed_member_count_1h"] == 3
    assert sector["observed_member_count_4h"] == 3
    assert sector["short_horizon_coverage_1h"] == 0.75
    assert sector["short_horizon_coverage_4h"] == 0.75
    assert sector["short_horizon_used_for_sector_strength"] is False


def test_e1_missing_short_horizon_is_null_not_zero():
    rows = [_row("AUSDT", 10, 5, 1, 1, 1)]
    snap = build_sector_map(_memory(rows), _taxonomy(["A"]), None)
    sector = snap["sectors"][0]

    assert sector["breadth_positive_1h"] is None
    assert sector["breadth_positive_4h"] is None
    assert sector["sector_median_return_1h"] is None
    assert sector["sector_median_return_4h"] is None
    assert sector["observed_member_count_1h"] == 0
    assert sector["short_horizon_used_for_sector_strength"] is False


def test_e2_24h_and_7d_breadth_excludes_unobserved_and_future_rows():
    from datetime import UTC, datetime
    import pytest

    evaluated = datetime(2026, 10, 8, 0, 30, tzinfo=UTC)
    memory = _memory([
        _row("AUSDT", 10, 5, 1, 1, 1),
        _row("BUSDT", 10, 5, 1, 1, 1),
        _row("CUSDT", 10, 5, 1, 1, 1),
    ])
    sonar = {
        "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
        "rows": [
            {"symbol": "AUSDT", "last_seen_at": "2026-10-08T00:29:00Z",
             "features": {"change_24h_pct": 3.0}},
            {"symbol": "BUSDT", "last_seen_at": "2026-10-08T00:29:00Z",
             "features": {"change_24h_pct": -1.0}},
            {"symbol": "CUSDT", "last_seen_at": "2026-10-08T00:31:00Z",
             "features": {"change_24h_pct": 99.0}},
        ],
    }
    daily = {
        "model": "SPOT_V4_CAPITAL_ROTATION_DAILY_RETURN_CACHE_V1",
        "rows": {
            "AUSDT": {"source_status": "AVAILABLE", "return_7d_pct": 5.0},
            "BUSDT": {"source_status": "AVAILABLE", "return_7d_pct": -2.0},
            "CUSDT": {"source_status": "STALE_REJECTED", "return_7d_pct": None},
        },
    }
    sector = build_sector_map(
        memory, _taxonomy(["A", "B", "C"]),
        unified_sonar=sonar, daily_return_cache=daily, evaluated_at=evaluated
    )["sectors"][0]

    assert sector["breadth_positive_24h"] == 50.0
    assert sector["breadth_positive_7d"] == 50.0
    assert sector["sector_median_return_24h"] == 1.0
    assert sector["sector_median_return_7d"] == 1.5
    assert sector["observed_member_count_24h"] == 2
    assert sector["observed_member_count_7d"] == 2
    assert sector["short_horizon_coverage_24h"] == pytest.approx(2/3)
    assert sector["short_horizon_coverage_7d"] == pytest.approx(2/3)
    assert sector["short_horizon_used_for_sector_strength"] is False
