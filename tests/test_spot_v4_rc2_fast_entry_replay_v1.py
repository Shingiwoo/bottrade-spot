from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_rc2_fast_entry_replay_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_rc2_fast_entry_replay_v1_test_dep", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _frame(start: datetime, count: int, step_minutes: int) -> pd.DataFrame:
    rows = []
    price = 100.0
    for idx in range(count):
        price += 0.20
        close_at = start + timedelta(minutes=(idx + 1) * step_minutes)
        rows.append(
            {
                "open_time": close_at - timedelta(minutes=step_minutes),
                "close_time": close_at,
                "open": price - 0.10,
                "high": price + 0.25,
                "low": price - 0.25,
                "close": price,
                "volume": 1000.0 + idx * 20.0,
            }
        )
    return pd.DataFrame(rows)


def _hl(price: float) -> dict[str, object]:
    return {"price": price, "higher_low": True}


def test_policy_contract_uses_bounded_1m_and_3m_windows() -> None:
    assert MOD.POLICIES["FAST_1M_HOLD4_W15"]["timeframe"] == "1m"
    assert MOD.POLICIES["FAST_1M_HOLD4_W15"]["max_after_trigger_minutes"] == 15
    assert MOD.POLICIES["FAST_3M_HOLD4_W30"]["timeframe"] == "3m"
    assert MOD.POLICIES["FAST_3M_HOLD4_W30"]["max_after_trigger_minutes"] == 30


def test_latest_structural_generation_uses_latest_usable_timestamp_not_outcome() -> None:
    ready = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    detections = [
        {
            "trigger_at": (ready - timedelta(minutes=80)).isoformat(),
            "breakout_level": 99.0,
            "higher_low": _hl(97.0),
        },
        {
            "trigger_at": (ready - timedelta(minutes=20)).isoformat(),
            "breakout_level": 101.0,
            "higher_low": _hl(99.0),
        },
        {
            "trigger_at": (ready + timedelta(minutes=5)).isoformat(),
            "breakout_level": 500.0,
            "higher_low": _hl(490.0),
        },
    ]
    chosen = MOD.latest_structural_generation_before(detections, ready_at=ready, max_age_hours=4)
    assert chosen is not None
    assert chosen["breakout_level"] == 101.0


def test_latest_structural_generation_ignores_newer_trigger_without_higher_low() -> None:
    ready = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    detections = [
        {
            "trigger_at": (ready - timedelta(minutes=25)).isoformat(),
            "breakout_level": 101.0,
            "higher_low": _hl(99.0),
        },
        {
            "trigger_at": (ready - timedelta(minutes=5)).isoformat(),
            "breakout_level": 103.0,
            "higher_low": None,
        },
    ]
    chosen = MOD.latest_structural_generation_before(detections, ready_at=ready, max_age_hours=4)
    assert chosen is not None
    assert chosen["breakout_level"] == 101.0


def test_latest_structural_generation_respects_age_bound() -> None:
    ready = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    detections = [
        {
            "trigger_at": (ready - timedelta(hours=5)).isoformat(),
            "higher_low": _hl(90.0),
        }
    ]
    assert MOD.latest_structural_generation_before(detections, ready_at=ready, max_age_hours=4) is None


def test_latest_structural_generation_requires_higher_low_evidence() -> None:
    ready = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    detections = [
        {
            "trigger_at": (ready - timedelta(minutes=15)).isoformat(),
            "breakout_level": 101.0,
            "higher_low": {},
        }
    ]
    assert MOD.latest_structural_generation_before(detections, ready_at=ready, max_age_hours=4) is None


def test_policy_window_end_never_runs_past_rc1_ready() -> None:
    trigger = datetime(2026, 8, 15, 1, 0, tzinfo=UTC)
    ready = trigger + timedelta(minutes=10)
    end = MOD.policy_window_end(trigger_at=trigger, ready_at=ready, max_after_trigger_minutes=30)
    assert end == ready


def test_fast_acceptance_probe_is_tied_to_same_trigger_window() -> None:
    start = datetime(2026, 8, 15, 0, 0, tzinfo=UTC)
    frame = _frame(start, 40, 1)
    trigger = start + timedelta(minutes=20)
    ready = start + timedelta(minutes=39)
    result = MOD.fast_acceptance_probe(
        frame,
        trigger_at=trigger,
        ready_at=ready,
        breakout_level=103.0,
        hold_bars=4,
        max_after_trigger_minutes=15,
    )
    assert result is not None
    accepted = MOD.ts(result["accepted_at"])
    assert accepted is not None
    assert trigger <= accepted <= trigger + timedelta(minutes=15)
    assert result["fresh_to_same_trigger"] is True


def test_fast_acceptance_probe_rejects_hold_outside_window() -> None:
    # Rising candles begin only after the 15-minute policy window.
    start = datetime(2026, 8, 15, 0, 0, tzinfo=UTC)
    rows = []
    for idx in range(50):
        close_at = start + timedelta(minutes=idx + 1)
        price = 100.0 if idx < 35 else 100.0 + (idx - 34) * 0.4
        rows.append(
            {
                "open_time": close_at - timedelta(minutes=1),
                "close_time": close_at,
                "open": price,
                "high": price + 0.1,
                "low": price - 0.1,
                "close": price,
                "volume": 1000.0,
            }
        )
    frame = pd.DataFrame(rows)
    trigger = start + timedelta(minutes=15)
    ready = start + timedelta(minutes=49)
    result = MOD.fast_acceptance_probe(
        frame,
        trigger_at=trigger,
        ready_at=ready,
        breakout_level=100.5,
        hold_bars=4,
        max_after_trigger_minutes=15,
    )
    assert result is None


def test_choose_earliest_qualified_ignores_future_outcome() -> None:
    early = {
        "policy": "EARLY",
        "qualified": True,
        "candidate_at": "2026-08-15T00:10:00+00:00",
        "plan": {"canonical_outcome": "STOP_FIRST"},
    }
    late = {
        "policy": "LATE",
        "qualified": True,
        "candidate_at": "2026-08-15T00:20:00+00:00",
        "plan": {"canonical_outcome": "TP1_FIRST"},
    }
    chosen = MOD.choose_earliest_qualified([late, early])
    assert chosen is not None
    assert chosen["policy"] == "EARLY"
    assert chosen["combined_selection_rule"] == "EARLIEST_QUALIFIED_TIMESTAMP_NO_OUTCOME_SELECTION"


def test_choose_earliest_qualified_skips_unqualified_earlier_row() -> None:
    rows = [
        {"policy": "EARLY_BAD", "qualified": False, "candidate_at": "2026-08-15T00:05:00+00:00"},
        {"policy": "LATER_GOOD", "qualified": True, "candidate_at": "2026-08-15T00:10:00+00:00"},
    ]
    chosen = MOD.choose_earliest_qualified(rows)
    assert chosen is not None
    assert chosen["policy"] == "LATER_GOOD"


def test_summarize_policy_rejects_observed_winner_regression() -> None:
    rows = [
        {
            "baseline": {"canonical_outcome": "TP1_FIRST"},
            "v1_classification": MOD.KEEP_RC1_WINNER_PATH,
            "fast_candidates": {
                "P": {
                    "candidate_found": True,
                    "qualified": True,
                    "plan": {"canonical_outcome": "STOP_FIRST"},
                }
            },
        }
    ]
    summary = MOD.summarize_policy(rows, "P")
    assert summary["winner_regression_stop_count"] == 1
    assert summary["research_verdict"] == "REJECT_FAST_POLICY_WINNER_REGRESSION"


def test_summarize_policy_marks_repair_conversion_promising_without_winner_regression() -> None:
    rows = [
        {
            "baseline": {"canonical_outcome": "TP1_FIRST"},
            "v1_classification": MOD.KEEP_RC1_WINNER_PATH,
            "fast_candidates": {
                "P": {
                    "candidate_found": False,
                    "qualified": False,
                }
            },
        },
        {
            "baseline": {"canonical_outcome": "STOP_FIRST"},
            "v1_classification": MOD.REPAIR_LATE_OR_TIGHT_EXECUTION,
            "fast_candidates": {
                "P": {
                    "candidate_found": True,
                    "qualified": True,
                    "plan": {"canonical_outcome": "TP1_FIRST"},
                }
            },
        },
    ]
    summary = MOD.summarize_policy(rows, "P")
    assert summary["winner_regression_stop_count"] == 0
    assert summary["repair_converted_to_tp1_count"] == 1
    assert summary["research_verdict"] == "PROMISING_REPAIR_WITHOUT_OBSERVED_WINNER_STOP_REGRESSION"


def test_combined_policy_summary_reads_combined_candidate() -> None:
    rows = [
        {
            "baseline": {"canonical_outcome": "STOP_FIRST"},
            "v1_classification": MOD.REPAIR_LATE_OR_TIGHT_EXECUTION,
            "combined_fast_candidate": {
                "candidate_found": True,
                "qualified": True,
                "plan": {"canonical_outcome": "TP1_FIRST"},
            },
        }
    ]
    summary = MOD.summarize_policy(rows, MOD.COMBINED_POLICY)
    assert summary["repair_converted_to_tp1_count"] == 1


def test_replay_requires_explicit_v1_forensic_artifact_default() -> None:
    assert str(MOD.DEFAULT_V1_REPORT) == "/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json"


def test_replay_is_explicitly_non_production() -> None:
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.STRATEGY_CHANGE == "NO"
    assert MOD.COHORT_RESET == "NO"
    assert MOD.LIVE_ORDER_CHANGE == "NO"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"
