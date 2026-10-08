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


def _e3_umc(symbol, *, rs1, rs4, coin_cutoff="2026-10-08T00:54:59Z",
            btc_cutoff="2026-10-08T00:54:59Z", observed="2026-10-08T00:56:20Z"):
    return {
        "symbol": symbol,
        "observed_at": observed,
        "market_data_as_of": "2026-10-08T00:56:00Z",
        "causal_boundary_verified": True,
        "future_source_read": False,
        "source_cutoffs": {
            "coin_closed_bar_cutoff_at": coin_cutoff,
            "btc_closed_bar_cutoff_at": btc_cutoff,
        },
        "relative_strength": {
            "coin_vs_btc_1h_pct_points": rs1,
            "coin_vs_btc_4h_pct_points": rs4,
        },
    }


def test_e3_uses_paired_causal_rs_and_rejects_unmatched_btc_cutoff():
    from datetime import UTC, datetime

    memory = _memory([
        _row("AUSDT", 10, 5, 1, 1, 1),
        _row("BUSDT", 10, 5, 1, 1, 1),
        _row("CUSDT", 10, 5, 1, 1, 1),
    ])
    umc = {"model": "UMC", "contexts": [
        _e3_umc("AUSDT", rs1=3.0, rs4=7.0),
        _e3_umc("BUSDT", rs1=-1.0, rs4=1.0),
        _e3_umc(
            "CUSDT", rs1=80.0, rs4=80.0,
            btc_cutoff="2026-10-08T00:39:59Z",
        ),
    ]}
    snap = build_sector_map(
        memory, _taxonomy(["A", "B", "C"]),
        unified_market_context=umc,
        evaluated_at=datetime(2026, 10, 8, 0, 57, tzinfo=UTC),
    )
    sec = snap["sectors"][0]
    assert sec["sector_excess_vs_btc_1h"] == 1.0
    assert sec["sector_excess_vs_btc_4h"] == 4.0
    assert sec["excess_matched_member_count_1h"] == 2
    assert sec["excess_matched_member_count_4h"] == 2
    assert sec["sector_excess_vs_btc_24h"] is None
    assert sec["sector_excess_vs_btc_7d"] is None
    assert sec["sector_strength_score"] == build_sector_map(
        memory, _taxonomy(["A", "B", "C"])
    )["sectors"][0]["sector_strength_score"]


def test_e3_rejects_future_and_stale_rs_rows():
    from datetime import UTC, datetime

    memory = _memory([_row("AUSDT", 10, 5, 1, 1, 1)])
    future = _e3_umc(
        "AUSDT", rs1=9.0, rs4=9.0,
        observed="2026-10-08T00:59:00Z",
    )
    stale = _e3_umc(
        "AUSDT", rs1=7.0, rs4=7.0,
        observed="2026-10-08T00:30:00Z",
    )
    for source in (future, stale):
        sec = build_sector_map(
            memory, _taxonomy(["A"]),
            unified_market_context={"contexts": [source]},
            evaluated_at=datetime(2026, 10, 8, 0, 57, tzinfo=UTC),
        )["sectors"][0]
        assert sec["sector_excess_vs_btc_1h"] is None
        assert sec["sector_excess_vs_btc_4h"] is None


def test_e3_24h_7d_require_matching_btc_in_same_source():
    from datetime import UTC, datetime

    memory = _memory([
        _row("AUSDT", 10, 5, 1, 1, 1),
        _row("BUSDT", 10, 5, 1, 1, 1),
    ])
    def sonar(symbols):
        return {"model": "SONAR", "rows": [
            {"symbol": sym, "last_seen_at": "2026-10-08T00:56:00Z",
             "features": {"change_24h_pct": value}}
            for sym, value in symbols.items()
        ]}
    daily = {"rows": {
        "AUSDT": {"source_status": "AVAILABLE", "return_7d_pct": 12.0},
        "BUSDT": {"source_status": "AVAILABLE", "return_7d_pct": 4.0},
        "BTCUSDT": {"source_status": "AVAILABLE", "return_7d_pct": 3.0},
    }}
    now = datetime(2026, 10, 8, 0, 57, tzinfo=UTC)
    sec = build_sector_map(
        memory, _taxonomy(["A", "B"]),
        unified_sonar=sonar({"AUSDT": 6, "BUSDT": 2, "BTCUSDT": 1}),
        daily_return_cache=daily, evaluated_at=now,
    )["sectors"][0]
    assert sec["sector_excess_vs_btc_24h"] == 3.0
    assert sec["sector_excess_vs_btc_7d"] == 5.0
    assert sec["excess_matched_member_count_24h"] == 2
    assert sec["excess_matched_member_count_7d"] == 2

    missing_btc = build_sector_map(
        memory, _taxonomy(["A", "B"]),
        unified_sonar=sonar({"AUSDT": 6, "BUSDT": 2}),
        daily_return_cache={"rows": {
            **daily["rows"],
            "BTCUSDT": {
                "source_status": "STALE_REJECTED",
                "return_7d_pct": None,
            },
        }},
        evaluated_at=now,
    )["sectors"][0]
    assert missing_btc["sector_excess_vs_btc_24h"] is None
    assert missing_btc["sector_excess_vs_btc_7d"] is None
    assert missing_btc["sector_median_return_24h"] == 4.0
    assert missing_btc["sector_median_return_7d"] == 8.0


def test_e4_alt_universe_benchmark_uses_active_primary_nonanchor_members():
    from datetime import UTC, datetime
    from screener_v33.spot_v4.capital_rotation_sector_map_v1 import build_sector_map

    rows = [
        _row("AUSDT", 20, 5, 1, 1, 1),
        _row("BUSDT", 10, 5, 1, 1, 1),
        _row("CUSDT", 5, 5, 1, 1, 1),
    ]
    taxonomy = {
        "taxonomy_version": "T10_FIXTURE",
        "membership_policy": "PRIMARY_ONLY",
        "sectors": {
            "FOCUS": {"symbols": ["A", "B"]},
            "OTHER": {"symbols": ["C"]},
        },
    }
    umc_rows = []
    values = {
        "AUSDT": (3.0, 7.0, 2.0, 1.0),
        "BUSDT": (1.0, 3.0, -1.0, 2.0),
        "CUSDT": (-2.0, -1.0, 3.0, -4.0),
    }
    for symbol, (rs1, rs4, ret1, ret4) in values.items():
        row = _e3_umc(symbol, rs1=rs1, rs4=rs4)
        row["relative_strength"].update({
            "coin_ret_1h_pct": ret1,
            "coin_ret_4h_pct": ret4,
        })
        umc_rows.append(row)

    sonar = {
        "model": "SONAR",
        "rows": [
            {
                "symbol": symbol,
                "last_seen_at": "2026-10-08T00:56:00Z",
                "features": {"change_24h_pct": value},
            }
            for symbol, value in {
                "AUSDT": 10.0, "BUSDT": 2.0, "CUSDT": -2.0,
                "BTCUSDT": 99.0,
            }.items()
        ],
    }
    daily = {"model": "DAILY", "rows": {
        symbol: {"source_status": "AVAILABLE", "return_7d_pct": value}
        for symbol, value in {
            "AUSDT": 30.0, "BUSDT": 6.0, "CUSDT": -10.0,
            "BTCUSDT": 100.0,
        }.items()
    }}
    snapshot = build_sector_map(
        _memory(rows), taxonomy,
        unified_market_context={"contexts": umc_rows},
        unified_sonar=sonar,
        daily_return_cache=daily,
        evaluated_at=datetime(2026, 10, 8, 0, 57, tzinfo=UTC),
    )
    sector = next(s for s in snapshot["sectors"] if s["sector_id"] == "FOCUS")
    excess = sector["sector_excess_vs_alt_universe"]
    assert excess["1h"] == 1.0
    assert excess["4h"] == 2.0
    assert excess["24h"] == 4.0
    assert excess["7d"] == 12.0
    assert sector["breadth_velocity"] == -50.0
    assert sector["breadth_velocity_member_count"] == 2
    assert sector["alt_universe_matched_member_counts"] == {
        "1h": 2, "4h": 2, "24h": 2, "7d": 2,
    }
    reference = snapshot["alt_universe_benchmark"]
    assert reference["eligible_active_primary_members"] == 3
    assert reference["self_inclusive"] is True
    assert all(reference["per_horizon"][h]["observed_member_count"] == 3
               for h in ("1h", "4h", "24h", "7d"))
    assert reference["per_horizon"]["1h"]["median"] == 1.0
    assert reference["per_horizon"]["4h"]["median"] == 3.0
    assert reference["per_horizon"]["24h"]["median"] == 2.0
    assert reference["per_horizon"]["7d"]["median"] == 6.0


def test_e4_alt_universe_missing_and_cutoff_mismatch_remain_null():
    from datetime import UTC, datetime

    rows = [_row("AUSDT", 10, 5, 1, 1, 1),
            _row("BUSDT", 10, 5, 1, 1, 1)]
    taxonomy = _taxonomy(["A", "B"])
    context = _e3_umc(
        "AUSDT", rs1=2.0, rs4=3.0,
        btc_cutoff="2026-10-08T00:39:59Z",
    )
    snap = build_sector_map(
        _memory(rows), taxonomy,
        unified_market_context={"contexts": [context]},
        evaluated_at=datetime(2026, 10, 8, 0, 57, tzinfo=UTC),
    )
    sector = snap["sectors"][0]
    assert sector["sector_excess_vs_alt_universe"] == {
        "1h": None, "4h": None, "24h": None, "7d": None
    }
    assert sector["breadth_velocity"] is None
    assert sector["breadth_velocity_member_count"] == 0
    assert snap["alt_universe_benchmark"]["per_horizon"]["1h"]["median"] is None


def test_e4_alt_universe_uses_single_matched_cutoff_cohort():
    from datetime import UTC, datetime

    rows = [_row("AUSDT", 10, 5, 1, 1, 1),
            _row("BUSDT", 10, 5, 1, 1, 1),
            _row("CUSDT", 10, 5, 1, 1, 1)]
    source = []
    for symbol, val, cutoff in (
        ("AUSDT", 1.0, "2026-10-08T00:54:59Z"),
        ("BUSDT", 3.0, "2026-10-08T00:54:59Z"),
        ("CUSDT", 99.0, "2026-10-08T00:49:59Z"),
    ):
        source.append(_e3_umc(symbol, rs1=val, rs4=val,
            coin_cutoff=cutoff, btc_cutoff=cutoff))
    snap = build_sector_map(
        _memory(rows), _taxonomy(["A", "B", "C"]),
        unified_market_context={"contexts": source},
        evaluated_at=datetime(2026, 10, 8, 0, 57, tzinfo=UTC),
    )
    reference = snap["alt_universe_benchmark"]["per_horizon"]["1h"]
    assert reference["observed_member_count"] == 2
    assert reference["median"] == 2.0
    assert snap["sectors"][0]["alt_universe_matched_member_counts"]["1h"] == 2
    assert snap["sectors"][0]["sector_excess_vs_alt_universe"]["1h"] == 0.0
