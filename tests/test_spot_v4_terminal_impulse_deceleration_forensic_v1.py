from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from scripts import spot_v4_terminal_impulse_deceleration_forensic_v1 as MOD


def synthetic_frame(*, slope: float = 0.2, volume_last: float = 250.0) -> pd.DataFrame:
    base = pd.Timestamp("2026-08-18T00:00:00Z")
    rows = []
    for index in range(100):
        close = 100.0 + index * slope
        rows.append({
            "open": close - 0.05,
            "high": close + 0.20,
            "low": close - 0.20,
            "close": close,
            "volume": volume_last if index == 99 else 100.0,
            "close_time": base + pd.Timedelta(int(5 * (index + 1)), unit="min"),
        })
    return pd.DataFrame(rows)


def row(symbol: str, outcome: str, **features: float) -> dict:
    return {
        "symbol": symbol,
        "outcome_state": outcome,
        "features": features,
    }


def test_constants_are_research_only() -> None:
    assert MOD.READ_ONLY is True
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"
    assert MOD.THRESHOLD_CHANGE == "NO"
    assert MOD.ACTIVE_ROOM_MIN_PCT == 4.0
    assert MOD.VOLUME_CLIMAX_DIAGNOSTIC_MULT == 2.5
    assert MOD.DISCOVERY_EXPECTED == 26
    assert MOD.ALL_RESOLVED_EXPECTED == 92


def test_feature_directions_are_frozen_before_evaluation() -> None:
    assert MOD.FEATURE_SPECS["displacement_12bar_atr"] == "HIGHER_FAILURE_RISK"
    assert MOD.FEATURE_SPECS["ratio_3_to_12"] == "LOWER_FAILURE_RISK"
    assert MOD.FEATURE_SPECS["ratio_6_to_12"] == "LOWER_FAILURE_RISK"
    assert MOD.FEATURE_SPECS["gap_12_minus_6"] == "HIGHER_FAILURE_RISK"
    assert MOD.FEATURE_SPECS["volume_vs_prior20_median"] == "HIGHER_FAILURE_RISK"
    assert MOD.FEATURE_SPECS["interaction_long_impulse_x_decel6_x_volume_median"] == "HIGHER_FAILURE_RISK"


def test_deceleration_feature_math() -> None:
    result = MOD.derive_deceleration_features(
        displacement_3bar_atr=1.5,
        displacement_6bar_atr=2.0,
        displacement_12bar_atr=4.0,
        volume_vs_prior20_median=3.0,
        volume_vs_prior20_mean=2.5,
    )
    assert result["positive_long_impulse_for_ratio"] is True
    assert result["ratio_3_to_12"] == 0.375
    assert result["ratio_6_to_12"] == 0.5
    assert result["gap_12_minus_3"] == 2.5
    assert result["gap_12_minus_6"] == 2.0
    assert result["deceleration_fraction_6_vs_12"] == 0.5
    assert result["volume_climax_ge_2_5x"] is True
    assert result["interaction_long_impulse_x_volume_median"] == 12.0
    assert result["interaction_decel6_x_volume_median"] == 1.5
    assert result["interaction_long_impulse_x_decel6_x_volume_median"] == 6.0


def test_ratio_is_unavailable_without_positive_long_impulse() -> None:
    result = MOD.derive_deceleration_features(
        displacement_3bar_atr=1.0,
        displacement_6bar_atr=1.0,
        displacement_12bar_atr=0.0,
        volume_vs_prior20_median=3.0,
        volume_vs_prior20_mean=3.0,
    )
    assert result["positive_long_impulse_for_ratio"] is False
    assert result["ratio_3_to_12"] is None
    assert result["ratio_6_to_12"] is None
    assert result["interaction_decel6_x_volume_median"] is None
    assert result["interaction_long_impulse_x_decel6_x_volume_median"] is None


def test_terminal_interaction_increases_with_deceleration_and_volume() -> None:
    healthy = MOD.derive_deceleration_features(
        displacement_3bar_atr=3.0,
        displacement_6bar_atr=3.6,
        displacement_12bar_atr=4.0,
        volume_vs_prior20_median=1.2,
        volume_vs_prior20_mean=1.1,
    )
    terminal = MOD.derive_deceleration_features(
        displacement_3bar_atr=1.5,
        displacement_6bar_atr=2.0,
        displacement_12bar_atr=4.0,
        volume_vs_prior20_median=3.0,
        volume_vs_prior20_mean=2.8,
    )
    assert terminal["ratio_6_to_12"] < healthy["ratio_6_to_12"]
    assert terminal["interaction_long_impulse_x_decel6_x_volume_median"] > healthy["interaction_long_impulse_x_decel6_x_volume_median"]


def test_point_in_time_features_reconstruct_volume_mean_and_median() -> None:
    result = MOD.point_in_time_features(synthetic_frame(volume_last=300.0))
    assert result["available"] is True
    assert result["closed_candle_only"] is True
    assert result["volume_vs_prior20_median"] == 3.0
    assert result["volume_vs_prior20_mean"] == 3.0
    assert result["volume_climax_ge_2_5x"] is True
    assert result["displacement_12bar_atr"] > 0


def test_point_in_time_features_fail_closed_on_short_frame() -> None:
    short = synthetic_frame().head(20)
    result = MOD.point_in_time_features(short)
    assert result["available"] is False
    assert result["reason"].startswith("INSUFFICIENT_5M_BARS")


def test_risk_oriented_auc_perfect_for_higher_failure_feature() -> None:
    rows = [
        row("A", "TARGET4_FIRST", x=1.0),
        row("B", "TARGET4_FIRST", x=2.0),
        row("C", "INVALIDATION_FIRST", x=8.0),
        row("D", "INVALIDATION_FIRST", x=9.0),
    ]
    result = MOD.risk_oriented_auc(rows, "x", "HIGHER_FAILURE_RISK")
    assert result["available"] is True
    assert result["risk_oriented_auc"] == 1.0
    assert result["cliffs_delta_risk_oriented"] == 1.0


def test_risk_oriented_auc_perfect_for_lower_failure_feature() -> None:
    rows = [
        row("A", "TARGET4_FIRST", x=8.0),
        row("B", "TARGET4_FIRST", x=9.0),
        row("C", "INVALIDATION_FIRST", x=1.0),
        row("D", "INVALIDATION_FIRST", x=2.0),
    ]
    result = MOD.risk_oriented_auc(rows, "x", "LOWER_FAILURE_RISK")
    assert result["risk_oriented_auc"] == 1.0


def test_leave_one_symbol_out_reports_stability() -> None:
    rows = [
        row("A", "TARGET4_FIRST", x=1.0),
        row("A", "INVALIDATION_FIRST", x=8.0),
        row("B", "TARGET4_FIRST", x=2.0),
        row("B", "INVALIDATION_FIRST", x=9.0),
        row("C", "TARGET4_FIRST", x=3.0),
        row("C", "INVALIDATION_FIRST", x=10.0),
    ]
    result = MOD.leave_one_symbol_out(rows, "x", "HIGHER_FAILURE_RISK")
    assert result["available"] is True
    assert result["evaluation_count"] == 3
    assert result["auc_min"] == 1.0
    assert result["auc_median"] == 1.0
    assert result["auc_max"] == 1.0


def test_volume_climax_uses_only_frozen_2_5x_threshold() -> None:
    rows = [
        row("A", "TARGET4_FIRST", volume_climax_ge_2_5x=False),
        row("B", "TARGET4_FIRST", volume_climax_ge_2_5x=False),
        row("C", "INVALIDATION_FIRST", volume_climax_ge_2_5x=True),
        row("D", "INVALIDATION_FIRST", volume_climax_ge_2_5x=True),
    ]
    result = MOD.volume_climax_contingency(rows)
    assert result["diagnostic_threshold"] == 2.5
    assert result["flagged_count"] == 2
    assert result["flagged_failure_count"] == 2
    assert result["flagged_winner_count"] == 0
    assert result["precision_for_invalidation_pct"] == 100.0
    assert result["failure_capture_pct"] == 100.0
    assert result["winner_block_rate_pct"] == 0.0


def test_directional_discovery_check_requires_predeclared_directions() -> None:
    winner_features = {
        "displacement_12bar_atr": 3.0,
        "ratio_3_to_12": 0.8,
        "ratio_6_to_12": 1.0,
        "gap_12_minus_3": 0.6,
        "gap_12_minus_6": 0.0,
        "volume_vs_prior20_median": 1.2,
        "volume_vs_prior20_mean": 1.1,
        "interaction_long_impulse_x_volume_median": 3.6,
        "interaction_decel6_x_volume_median": 0.0,
        "interaction_long_impulse_x_decel6_x_volume_median": 0.0,
    }
    failure_features = {
        "displacement_12bar_atr": 4.0,
        "ratio_3_to_12": 0.4,
        "ratio_6_to_12": 0.5,
        "gap_12_minus_3": 2.4,
        "gap_12_minus_6": 2.0,
        "volume_vs_prior20_median": 3.0,
        "volume_vs_prior20_mean": 2.8,
        "interaction_long_impulse_x_volume_median": 12.0,
        "interaction_decel6_x_volume_median": 1.5,
        "interaction_long_impulse_x_decel6_x_volume_median": 6.0,
    }
    rows = [
        row("W1", "TARGET4_FIRST", **winner_features),
        row("W2", "TARGET4_FIRST", **winner_features),
        row("F1", "INVALIDATION_FIRST", **failure_features),
        row("F2", "INVALIDATION_FIRST", **failure_features),
    ]
    result = MOD.directional_discovery_check(rows)
    assert result["evaluable_count"] == 4
    assert result["passed_count"] == 4
    assert result["all_predeclared_directions_hold"] is True


def test_load_parity_requires_rejected_existing_gate_decision(tmp_path: Path) -> None:
    path = tmp_path / "parity.json"
    payload = {
        "model": MOD.PARITY_SOURCE_MODEL,
        "summary": {
            "row_error_count": 0,
            "fetch_error_count": 0,
            "research_decision": "EXISTING_GATES_INSUFFICIENT_FOR_EXHAUSTION_PARITY",
            "input_oos_generation_count": 26,
        },
        "rows": [],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert MOD.load_parity_report(path)["model"] == MOD.PARITY_SOURCE_MODEL
    payload["summary"]["research_decision"] = "OTHER"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(RuntimeError, match="PARITY_SOURCE_DECISION_MISMATCH"):
        MOD.load_parity_report(path)


def test_load_ladder_requires_clean_source(tmp_path: Path) -> None:
    path = tmp_path / "ladder.json"
    payload = {
        "model": MOD.LADDER_SOURCE_MODEL,
        "summary": {"row_error_count": 0, "fetch_error_count": 0},
        "rows": [],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert MOD.load_ladder_report(path)["model"] == MOD.LADDER_SOURCE_MODEL
    payload["summary"]["fetch_error_count"] = 1
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(RuntimeError, match="LADDER_FETCH_ERRORS_PRESENT"):
        MOD.load_ladder_report(path)
