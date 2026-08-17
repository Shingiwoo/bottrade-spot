from __future__ import annotations

import importlib.util
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ready_direction_quality_forensic_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_ready_direction_quality_forensic_v1_tested", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _exact_v1_rows():
    rows = [
        {"signal_id": sid, "classification": {"classification": MOD.WINNER_CLASS}}
        for sid in sorted(MOD.FROZEN_WINNER_SIGNAL_IDS)
    ]
    rows.extend(
        {"signal_id": sid, "classification": {"classification": MOD.DIRECTION_FAILURE_CLASS}}
        for sid in sorted(MOD.FROZEN_DIRECTION_FAILURE_SIGNAL_IDS)
    )
    return rows


def _bullish_frame(*, future_bad_bar: bool = False) -> tuple[pd.DataFrame, pd.Timestamp]:
    start = pd.Timestamp("2026-08-13T00:00:00Z")
    rows = []
    price = 100.0
    for i in range(30):
        open_ = price
        close = price + 1.0
        rows.append(
            {
                "close_time": start + timedelta(minutes=5 * i),
                "open": open_,
                "high": close + 0.25,
                "low": open_ - 0.25,
                "close": close,
                "volume": 100.0 + i,
            }
        )
        price = close
    ready = start + timedelta(minutes=5 * 29)
    if future_bad_bar:
        rows.append(
            {
                "close_time": ready + timedelta(minutes=5),
                "open": 200.0,
                "high": 201.0,
                "low": 40.0,
                "close": 50.0,
                "volume": 100000.0,
            }
        )
    return pd.DataFrame(rows), ready


def test_contract_is_research_only_and_live_order_unchanged():
    assert MOD.MODEL == "SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1"
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.STRATEGY_CHANGE == "NO"
    assert MOD.COHORT_RESET == "NO"
    assert MOD.LIVE_ORDER_CHANGE == "NO"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"


def test_primary_cohort_freeze_matches_exact_10_winners_and_4_direction_failures():
    selected, freeze = MOD.select_primary_cohort({"rows": _exact_v1_rows()})
    assert len(selected) == 14
    assert freeze["exact_match"] is True
    assert freeze["winner_count"] == 10
    assert freeze["direction_failure_count"] == 4


def test_primary_cohort_freeze_fails_closed_on_drift():
    rows = _exact_v1_rows()[:-1]
    with pytest.raises(RuntimeError, match="PRIMARY_COHORT_FREEZE_MISMATCH"):
        MOD.select_primary_cohort({"rows": rows})


def test_frame_features_use_only_closed_candles_at_or_before_ready():
    frame, ready = _bullish_frame(future_bad_bar=True)
    features = MOD.frame_quality_features(frame, ready_at=ready)
    assert features["available"] is True
    assert features["bullish_candle"] is True
    assert "READY_CANDLE_NOT_BULLISH" not in features["flags"]
    assert pd.Timestamp(features["last_closed_at"]) <= ready


def test_frame_features_expose_existing_direction_quality_primitives():
    frame, ready = _bullish_frame()
    features = MOD.frame_quality_features(frame, ready_at=ready)
    assert features["ema13_rising"] is True
    assert features["ema13_hold_bars"] >= 4
    assert features["return_3bar_pct"] > 0
    assert features["hl_recovery_atr"] is not None
    assert features["volume_ratio_last3_vs_prev6"] is not None
    assert features["closed_candle_only"] is True


def test_same_generation_blocker_clear_without_new_structure_is_explicit():
    ready = datetime(2026, 8, 13, 20, 30, tzinfo=UTC)
    events = [
        {
            "symbol": "GENIUSUSDT",
            "generation_id": "SG-X",
            "observed_at": (ready - timedelta(minutes=30)).isoformat(),
            "blockers": ["SMC_DIRECTION"],
            "event": "BOS",
            "breakout_level": 0.40,
        },
        {
            "symbol": "GENIUSUSDT",
            "generation_id": "SG-X",
            "observed_at": (ready - timedelta(minutes=10)).isoformat(),
            "blockers": [],
            "event": "BOS",
            "breakout_level": 0.40,
        },
    ]
    result = MOD.blocker_transition_features(
        events,
        symbol="GENIUSUSDT",
        generation_id="SG-X",
        ready_at=ready,
        current_blockers=[],
    )
    assert result["had_same_generation_blocker"] is True
    assert result["cleared_blockers"] == ["SMC_DIRECTION"]
    assert "SAME_GENERATION_BLOCKER_CLEARED" in result["flags"]
    assert "BLOCKER_CLEARED_WITHOUT_NEW_STRUCTURAL_EVIDENCE" in result["flags"]


def test_fresh_structure_after_block_prevents_without_evidence_flag():
    ready = datetime(2026, 8, 13, 20, 30, tzinfo=UTC)
    events = [
        {
            "symbol": "XUSDT",
            "generation_id": "SG-X",
            "observed_at": (ready - timedelta(minutes=30)).isoformat(),
            "blockers": ["SMC_DIRECTION"],
            "event": "BOS",
            "breakout_level": 1.0,
        },
        {
            "symbol": "XUSDT",
            "generation_id": "SG-X",
            "observed_at": (ready - timedelta(minutes=10)).isoformat(),
            "blockers": [],
            "event": "CHOCH",
            "breakout_level": 1.05,
        },
    ]
    result = MOD.blocker_transition_features(
        events,
        symbol="XUSDT",
        generation_id="SG-X",
        ready_at=ready,
        current_blockers=[],
    )
    assert result["fresh_structural_evidence_after_last_block"] is True
    assert "SAME_GENERATION_BLOCKER_CLEARED" in result["flags"]
    assert "BLOCKER_CLEARED_WITHOUT_NEW_STRUCTURAL_EVIDENCE" not in result["flags"]


def test_candidate_rule_audit_requires_transparent_flag_occurrence_and_tracks_winner_damage():
    cohort = [
        {"label": MOD.WINNER_CLASS, "flags": ["WINNER_ONLY"]},
        {"label": MOD.WINNER_CLASS, "flags": ["COMMON"]},
        {"label": MOD.DIRECTION_FAILURE_CLASS, "flags": ["X", "Y"]},
        {"label": MOD.DIRECTION_FAILURE_CLASS, "flags": ["X"]},
        {"label": MOD.DIRECTION_FAILURE_CLASS, "flags": ["X", "Y"]},
        {"label": MOD.DIRECTION_FAILURE_CLASS, "flags": ["Y", "COMMON"]},
    ]
    rules = MOD.candidate_rule_audit(cohort)
    x = next(row for row in rules if row["rule"] == ["X"])
    assert x["direction_failure_rejected"] == 3
    assert x["winner_false_rejected"] == 0
    assert x["zero_winner_false_reject"] is True
    assert MOD.research_verdict(rules) == "PROMISING_PRE_READY_DIRECTION_DISCRIMINATOR"


def test_feature_matrix_reports_counts_without_promoting_policy():
    cohort = [
        {"label": MOD.WINNER_CLASS, "flags": ["A"]},
        {"label": MOD.DIRECTION_FAILURE_CLASS, "flags": ["A", "B"]},
        {"label": MOD.DIRECTION_FAILURE_CLASS, "flags": ["B"]},
    ]
    matrix = {row["flag"]: row for row in MOD.feature_matrix(cohort)}
    assert matrix["A"]["winner_present_count"] == 1
    assert matrix["A"]["direction_failure_present_count"] == 1
    assert matrix["B"]["winner_present_count"] == 0
    assert matrix["B"]["direction_failure_present_count"] == 2


def test_fetch_frame_routes_4h_to_bounded_client_and_supported_tf_to_paginated():
    calls = []

    class FakeClient:
        def get_klines_between_paginated(self, symbol, interval, start, end, max_rows):
            calls.append(("paginated", interval, max_rows))
            return pd.DataFrame()

        def get_klines_between(self, symbol, interval, start, end, limit):
            calls.append(("bounded", interval, limit))
            return pd.DataFrame()

    start = datetime(2026, 8, 13, tzinfo=UTC)
    end = start + timedelta(hours=96)
    client = FakeClient()
    MOD._fetch_frame(client, "XUSDT", "1h", start, end)
    MOD._fetch_frame(client, "XUSDT", "4h", start, end)
    assert calls == [
        ("paginated", "1h", 10000),
        ("bounded", "4h", 1000),
    ]
