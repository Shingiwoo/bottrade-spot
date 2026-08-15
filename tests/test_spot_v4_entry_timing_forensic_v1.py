from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_entry_timing_forensic_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_entry_timing_forensic_v1_test_dep", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _frame(start: datetime, minutes: int, step_minutes: int = 1) -> pd.DataFrame:
    rows = []
    price = 100.0
    for idx in range(minutes):
        price += 0.2
        at = start + timedelta(minutes=(idx + 1) * step_minutes)
        rows.append(
            {
                "open_time": at - timedelta(minutes=step_minutes),
                "close_time": at,
                "open": price - 0.1,
                "high": price + 0.2,
                "low": price - 0.2,
                "close": price,
                "volume": 1000 + idx,
            }
        )
    return pd.DataFrame(rows)


def test_tp1_first_is_preserved_control() -> None:
    result = MOD.classify_signal(
        canonical_outcome="TP1_FIRST",
        post_stop_tp1_hit=False,
        post_stop_mfe_pct=None,
    )
    assert result["classification"] == MOD.KEEP_RC1_WINNER_PATH
    assert result["recommended_action"] == "PRESERVE_AS_CONTROL"


def test_stop_then_original_tp1_is_execution_repair_candidate() -> None:
    result = MOD.classify_signal(
        canonical_outcome="STOP_FIRST",
        post_stop_tp1_hit=True,
        post_stop_mfe_pct=7.0,
        post_stop_window_complete=False,
    )
    assert result["classification"] == MOD.REPAIR_LATE_OR_TIGHT_EXECUTION
    assert "ORIGINAL_TP1_REACHED_AFTER_STOP" in result["reason_codes"]


def test_incomplete_stop_window_cannot_be_called_direction_failure() -> None:
    result = MOD.classify_signal(
        canonical_outcome="STOP_FIRST",
        post_stop_tp1_hit=False,
        post_stop_mfe_pct=0.1,
        post_stop_window_complete=False,
        direction_recovery_floor_pct=2.0,
    )
    assert result["classification"] == MOD.UNRESOLVED_DIRECTION_OR_EXECUTION
    assert "POST_STOP_WINDOW_INCOMPLETE" in result["reason_codes"]


def test_stop_without_recovery_is_direction_failure_candidate_only_after_complete_window() -> None:
    result = MOD.classify_signal(
        canonical_outcome="STOP_FIRST",
        post_stop_tp1_hit=False,
        post_stop_mfe_pct=0.7,
        post_stop_window_complete=True,
        direction_recovery_floor_pct=2.0,
    )
    assert result["classification"] == MOD.DIRECTION_FAILURE_CANDIDATE
    assert "BOUNDED_WINDOW_COMPLETE" in result["reason_codes"]
    assert result["recommended_action"] == "REQUIRE_PRE_ENTRY_DIRECTION_REJECTION_ANALYSIS"


def test_partial_recovery_does_not_get_forced_into_wrong_direction() -> None:
    result = MOD.classify_signal(
        canonical_outcome="STOP_FIRST",
        post_stop_tp1_hit=False,
        post_stop_mfe_pct=2.5,
        post_stop_window_complete=True,
        direction_recovery_floor_pct=2.0,
    )
    assert result["classification"] == MOD.UNRESOLVED_DIRECTION_OR_EXECUTION


def test_first_ema13_hold4_requires_four_bars_after_anchor_and_rising_ema() -> None:
    start = datetime(2026, 8, 14, 0, 0, tzinfo=UTC)
    frame = _frame(start, 30, 1)
    anchor = start + timedelta(minutes=15)
    ready = start + timedelta(minutes=29)
    result = MOD.first_ema13_hold4(frame, start_at=anchor, end_at=ready)
    assert result is not None
    assert result["hold_bars"] >= 4
    assert result["ema13_rising"] is True
    accepted = MOD._ts(result["accepted_at"])
    assert accepted is not None
    assert accepted >= anchor + timedelta(minutes=3)
    assert accepted <= ready


def test_latest_structure_event_ignores_ready_and_picks_latest_prior_structure() -> None:
    ready = datetime(2026, 8, 14, 12, 0, tzinfo=UTC)
    events = [
        {
            "symbol": "ATOMUSDT",
            "state": "V4_WATCH",
            "trigger_at": (ready - timedelta(minutes=30)).isoformat(),
        },
        {
            "symbol": "ATOMUSDT",
            "state": "V4_ARMED",
            "trigger_at": (ready - timedelta(minutes=10)).isoformat(),
        },
        {
            "symbol": "ATOMUSDT",
            "state": "V4_SHADOW_READY",
            "trigger_at": ready.isoformat(),
        },
    ]
    result = MOD.latest_structure_event_before(
        events,
        symbol="ATOMUSDT",
        ready_at=ready,
        max_age_hours=4,
    )
    assert result is not None
    assert result["state"] == "V4_ARMED"


def test_price_touch_and_post_stop_mfe_are_bounded() -> None:
    start = datetime(2026, 8, 14, 0, 0, tzinfo=UTC)
    frame = _frame(start, 20, 5)
    touch = MOD.first_price_touch(
        frame,
        price=102.0,
        start_at=start,
        end_at=start + timedelta(hours=2),
    )
    mfe = MOD.max_high_pct(
        frame,
        entry=100.0,
        start_at=start,
        end_at=start + timedelta(hours=2),
    )
    assert touch is not None
    assert mfe is not None and mfe > 0


def test_open_signal_remains_outside_direction_decision() -> None:
    result = MOD.classify_signal(
        canonical_outcome="WINDOW_OPEN",
        post_stop_tp1_hit=False,
        post_stop_mfe_pct=None,
    )
    assert result["classification"] == MOD.OPEN_NO_DECISION
