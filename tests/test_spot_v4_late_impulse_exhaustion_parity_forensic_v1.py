from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd
import pytest

from scripts import spot_v4_late_impulse_exhaustion_parity_forensic_v1 as MOD


def frame(closes: list[float], volumes: list[float] | None = None) -> pd.DataFrame:
    volumes = volumes or [100.0] * len(closes)
    base = pd.Timestamp("2026-08-06T00:00:00Z")
    rows = []
    for index, close in enumerate(closes):
        rows.append({
            "open": close * 0.999,
            "high": close * 1.002,
            "low": close * 0.998,
            "close": close,
            "volume": volumes[index],
            "close_time": base + pd.Timedelta(int(5 * (index + 1)), unit="min"),
        })
    return pd.DataFrame(rows)


def test_constants_are_research_only() -> None:
    assert MOD.READ_ONLY is True
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"
    assert MOD.THRESHOLD_CHANGE == "NO"
    assert MOD.ACTIVE_ROOM_MIN_PCT == 4.0
    assert MOD.OOS_EXPECTED == 26
    assert MOD.OOS_TARGET4_EXPECTED == 14
    assert MOD.OOS_INVALIDATION_EXPECTED == 12


def test_blocker_families_detect_existing_late_impulse_tokens() -> None:
    result = MOD.blocker_families([
        "TRIGGER_FRESHNESS:TRIGGER_DISPLACEMENT_TOO_FAR",
        "POST_PUMP_LONG_EXHAUSTION_HARD_BLOCK",
        "ROOM_BELOW_MIN:1.0<4.0",
    ])
    assert result["trigger"] is True
    assert result["freshness"] is True
    assert result["chase"] is True
    assert result["exhaustion"] is True
    assert result["late_impulse_existing"] is True
    assert result["room"] is True


def test_blocker_families_do_not_mark_plain_room_as_late_impulse() -> None:
    result = MOD.blocker_families(["ROOM_BELOW_MIN:1.0<4.0", "SMC_DIRECTION_FAILED"])
    assert result["late_impulse_existing"] is False
    assert result["room"] is True
    assert result["smc"] is True


def test_frame_diagnostics_increasing_series_has_positive_displacement() -> None:
    closes = [100.0 + index * 0.2 for index in range(90)]
    volumes = [100.0] * 89 + [300.0]
    result = MOD.frame_diagnostics(frame(closes, volumes))
    assert result["available"] is True
    assert result["closed_candle_only"] is True
    assert result["displacement_3bar_atr"] > 0
    assert result["displacement_6bar_atr"] > 0
    assert result["displacement_12bar_atr"] > 0
    assert result["volume_vs_prior20_median"] == 3.0
    assert result["diagnostic_volume_climax_ge_2_5x"] is True


def test_bars_since_last_max_counts_from_end() -> None:
    values = pd.Series([1.0, 3.0, 2.0, 1.5])
    assert MOD.bars_since_last_max(values, 4) == 2
    assert MOD.bars_since_last_max(pd.Series([1.0, 2.0, 3.0]), 3) == 0


def test_phase_parity_preserves_zero_bars_since_peak(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        MOD,
        "recent_impulse_phase",
        lambda _frame: {
            "available": True,
            "episode_active": True,
            "phase": "INITIAL_IMPULSE",
            "impulse_pct": 8.0,
            "bars_since_peak": 0,
            "drawdown_from_peak_pct": 0.0,
            "post_pump_retrace": False,
        },
    )
    result = MOD.phase_parity(frame([100.0] * 80))
    assert result["bars_since_peak"] == 0
    assert result["production_phase_fresh"] is True
    assert result["production_stale_continuation_episode"] is False


def test_phase_parity_matches_current_stale_limits(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        MOD,
        "recent_impulse_phase",
        lambda _frame: {
            "available": True,
            "episode_active": True,
            "phase": "ACTIVE_CONTINUATION",
            "impulse_pct": 10.0,
            "bars_since_peak": MOD.MAX_BARS_SINCE_PEAK + 1,
            "drawdown_from_peak_pct": 1.0,
            "post_pump_retrace": False,
        },
    )
    result = MOD.phase_parity(frame([100.0] * 80))
    assert result["production_phase_fresh"] is False
    assert result["production_stale_continuation_episode"] is True


def test_joined_oos_rows_requires_exact_identity() -> None:
    accepted = "2026-08-06T03:04:59.999000+00:00"
    score = {
        "rows": [{
            "symbol": "TUTUSDT",
            "generation_number": 3,
            "accepted_at": accepted,
            "evaluation_split": "OOS",
            "outcome_state": "TARGET4_FIRST",
            "score_components": {"ladder_momentum_score": 72.0},
        }]
    }
    ladder = {
        "rows": [{
            "symbol": "TUTUSDT",
            "generation_number": 3,
            "accepted_at": accepted,
            "source_blockers": ["ROOM_BELOW_MIN"],
            "canonical_room_at_acceptance": {"room_gate_pass": False},
        }]
    }
    result = MOD.joined_oos_rows(score, ladder)
    assert len(result) == 1
    assert result[0]["join_error"] is None
    assert result[0]["source_blockers"] == ["ROOM_BELOW_MIN"]


def test_joined_oos_rows_marks_missing_identity_fail_closed() -> None:
    score = {
        "rows": [{
            "symbol": "TUTUSDT",
            "generation_number": 3,
            "accepted_at": "2026-08-06T03:04:59.999000+00:00",
            "evaluation_split": "OOS",
            "outcome_state": "TARGET4_FIRST",
        }]
    }
    result = MOD.joined_oos_rows(score, {"rows": []})
    assert result[0]["join_error"] == "LADDER_IDENTITY_NOT_FOUND"


def parity_row(outcome: str, flagged: bool) -> dict:
    return {
        "outcome_state": outcome,
        "existing_late_impulse_parity_flag": flagged,
        "error": None,
    }


def test_gate_performance_useful_when_failures_captured_without_many_winners() -> None:
    rows = [parity_row("INVALIDATION_FIRST", True) for _ in range(6)]
    rows += [parity_row("INVALIDATION_FIRST", False) for _ in range(4)]
    rows += [parity_row("TARGET4_FIRST", False) for _ in range(9)]
    rows += [parity_row("TARGET4_FIRST", True)]
    result = MOD.gate_performance(rows)
    assert result["flag_precision_for_invalidation_pct"] > 65.0
    assert result["failure_capture_pct"] == 60.0
    assert result["winner_block_rate_pct"] == 10.0
    assert result["decision"] == "EXISTING_GATES_HAVE_USEFUL_EXHAUSTION_PARITY"


def test_gate_performance_rejects_flag_that_blocks_everything() -> None:
    rows = [parity_row("INVALIDATION_FIRST", True) for _ in range(5)]
    rows += [parity_row("TARGET4_FIRST", True) for _ in range(5)]
    result = MOD.gate_performance(rows)
    assert result["flag_precision_for_invalidation_pct"] == 50.0
    assert result["winner_block_rate_pct"] == 100.0
    assert result["decision"] == "EXISTING_GATES_INSUFFICIENT_FOR_EXHAUSTION_PARITY"


def test_load_score_report_requires_rejected_oos_source(tmp_path: Path) -> None:
    path = tmp_path / "score.json"
    payload = {
        "model": MOD.SCORE_SOURCE_MODEL,
        "summary": {
            "row_error_count": 0,
            "fetch_error_count": 0,
            "research_decision": "NOT_SUPPORTED_BY_OOS",
        },
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert MOD.load_score_report(path)["model"] == MOD.SCORE_SOURCE_MODEL
    payload["summary"]["research_decision"] = "PROMISING_FOR_LARGER_FORWARD_VALIDATION"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(RuntimeError, match="SCORE_SOURCE_NOT_REJECTED_BY_OOS"):
        MOD.load_score_report(path)


def test_load_ladder_report_rejects_errorful_source(tmp_path: Path) -> None:
    path = tmp_path / "ladder.json"
    payload = {
        "model": MOD.LADDER_SOURCE_MODEL,
        "summary": {"row_error_count": 1, "fetch_error_count": 0},
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(RuntimeError, match="LADDER_ROW_ERRORS_PRESENT"):
        MOD.load_ladder_report(path)
