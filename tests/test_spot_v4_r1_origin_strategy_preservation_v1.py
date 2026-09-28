from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_r1_origin_strategy_preservation_v1.py"
spec = importlib.util.spec_from_file_location("r1_origin", P)
assert spec and spec.loader
M = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = M
spec.loader.exec_module(M)


def _source_row():
    return {
        "symbol": "AAAUSDT",
        "source_stages": [
            "FRESH_ROTATION_FLOW_ADMITTED",
            "EARLY_SPOT_EXPANSION",
        ],
        "source_payloads": {
            "FRESH_ROTATION_FLOW_ADMITTED": {
                "symbol": "AAAUSDT",
                "flow_state": "BUILDING",
                "flow_admission_count": 3,
                "taker_buy_ratio_1h": 0.61,
                "volume_accel_1h": 1.8,
                "volume_accel_4h": 2.2,
                "quote_volume_24h": 1200000.0,
                "score_liquidity": 2.0,
            },
            "EARLY_SPOT_EXPANSION": {
                "symbol": "AAAUSDT",
                "quote_volume_24h": 1200000.0,
            },
        },
    }


def _facts():
    return {
        "symbol": "AAAUSDT",
        "rs_15m_vs_btc_pp": None,
        "rs_1h_vs_btc_pp": 2.5,
        "rs_4h_vs_btc_pp": 4.1,
        "btc_ret_1h_pct": -0.4,
        "btc_ret_4h_pct": -1.2,
        "btc_stress_state": None,
        "macro_regime": None,
        "usdt_d_delta_1h_pp": None,
        "usdt_d_delta_4h_pp": None,
    }


def _split_rows():
    out = {}
    for cell in M.REVIEWABLE_CELLS:
        out[cell] = {
            "pattern_match": cell == "FAST_BREAKOUT",
            "overlay_pass": cell == "FAST_BREAKOUT",
            "full_match": cell == "FAST_BREAKOUT",
            "pattern_completeness": "MEANINGFUL_EXISTING_TECHNICAL_RULES",
        }
    return out


def _matrix_rows():
    return {
        cell: {
            "cell": cell,
            "state": "MATCH" if cell == "FAST_BREAKOUT" else "NO_MATCH",
            "matched": cell == "FAST_BREAKOUT",
            "reasons": [],
        }
        for cell in M.REVIEWABLE_CELLS
    }


def test_source_union_preserves_pre_admission_and_rejected_sources():
    fresh = {
        "candidate_pool": [{"symbol": "AAAUSDT"}],
        "early_spot_expansion_candidates": [{"symbol": "BBBUSDT"}],
        "funnel_evidence": {
            "flow_rejections": [
                {"symbol": "CCCUSDT"},
                {"symbol": "AAAUSDT"},
            ]
        },
    }
    rows = M.source_union(fresh)
    assert set(rows) == {"AAAUSDT", "BBBUSDT", "CCCUSDT"}
    assert set(rows["AAAUSDT"]["source_stages"]) == {
        "FRESH_ROTATION_FLOW_ADMITTED",
        "FRESH_ROTATION_FLOW_REJECTED",
    }


def test_selection_overlays_keep_rs_flow_liquidity_and_explicit_missing_context():
    overlays = M.build_selection_overlays(_source_row(), _facts())
    assert overlays["relative_strength_vs_btc"]["rs_1h_pp"] == 2.5
    assert overlays["flow"]["status"] == "AVAILABLE"
    assert overlays["flow"]["flow_admission_count"] == 3
    assert overlays["liquidity"]["quote_volume_24h"] == 1200000.0
    assert overlays["btc_context"]["return_1h_pct"] == -0.4
    assert overlays["market_regime"]["status"] == "UNAVAILABLE_AT_ORIGIN_SNAPSHOT"
    assert overlays["usdt_d_context"]["status"] == "UNAVAILABLE_AT_ORIGIN_SNAPSHOT"


def test_origin_record_contains_frozen_r1_contract():
    captured = datetime(2026, 9, 28, 0, 0, tzinfo=UTC)
    record = M.make_origin_record(
        symbol="AAAUSDT",
        matched_cells=["FAST_BREAKOUT"],
        captured_at=captured,
        snapshot_id="FRESH:2026-09-28T00:00:00Z:abc",
        snapshot_sha256="a" * 64,
        source_row=_source_row(),
        facts=_facts(),
        feature_meta={
            "status": "PASS",
            "closed_bar_cutoff_5m": "2026-09-27T23:59:59.999000+00:00",
            "closed_bar_cutoff_15m": "2026-09-27T23:59:59.999000+00:00",
            "closed_bar_cutoff_1h": "2026-09-27T23:59:59.999000+00:00",
            "closed_bar_cutoff_4h": "2026-09-27T23:59:59.999000+00:00",
        },
        split_rows=_split_rows(),
        matrix_rows=_matrix_rows(),
    )

    assert record["origin_strategy_matches"] == ["FAST_BREAKOUT"]
    assert record["origin_strategy_families"] == ["BREAKOUT"]
    assert record["origin_strategy_first_seen_at"] == "2026-09-28T00:00:00Z"
    assert record["origin_strategy_last_valid_at"] == "2026-09-28T06:00:00Z"
    assert record["origin_strategy_evidence"][0]["strategy"] == "BREAKOUT"
    assert record["origin_pattern_snapshot"]["facts_sha256"]
    assert record["origin_matrix_snapshot"]["matched_cells"] == ["FAST_BREAKOUT"]
    assert record["source_snapshot_id"]
    assert record["source_snapshot_sha256"] == "a" * 64
    assert record["closed_bar_cutoff"] == "2026-09-27T23:59:59.999000Z"
    assert record["future_source_read"] is False
    assert record["outcome_source_read"] is False
    assert record["entry_state_strategy"] is None


def test_regression_later_pullback_never_overwrites_breakout_origin():
    captured = datetime(2026, 9, 28, 0, 0, tzinfo=UTC)
    record = M.make_origin_record(
        symbol="AAAUSDT",
        matched_cells=["FAST_BREAKOUT"],
        captured_at=captured,
        snapshot_id="snap",
        snapshot_sha256="b" * 64,
        source_row=_source_row(),
        facts=_facts(),
        feature_meta={
            "closed_bar_cutoff_5m": "2026-09-27T23:59:59.999000+00:00"
        },
        split_rows=_split_rows(),
        matrix_rows=_matrix_rows(),
    )

    later = M.attach_entry_state(
        record,
        entry_state_strategy="PULLBACK",
        observed_at="2026-09-28T01:00:00Z",
    )

    assert record["origin_strategy_matches"] == ["FAST_BREAKOUT"]
    assert later["origin_strategy_matches"] == ["FAST_BREAKOUT"]
    assert later["origin_strategy_families"] == ["BREAKOUT"]
    assert later["entry_state_strategy"] == "PULLBACK"


def test_r1_has_no_trading_authority_or_outcome_feedback():
    assert M.DECISION_AUTHORITY == "NONE"
    assert M.EXECUTION_EFFECT == "NONE"
    assert all(value is False for value in M.MUTATION_CONTRACT.values())


def test_momentum_remains_under_specified_after_rs_split():
    assert M.UNDER_SPECIFIED_PATTERN == {
        "FAST_MOMENTUM",
        "MEDIUM_MOMENTUM",
        "SWING_MOMENTUM",
    }
