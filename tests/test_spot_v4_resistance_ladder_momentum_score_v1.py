from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

import pandas as pd
import pytest

from scripts import spot_v4_resistance_ladder_momentum_score_v1 as MOD


def frame(closes: list[float], volumes: list[float] | None = None) -> pd.DataFrame:
    if volumes is None:
        volumes = [100.0] * len(closes)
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


def row(symbol: str, accepted_at: str, label: int, score: float) -> dict:
    return {
        "symbol": symbol,
        "accepted_at": accepted_at,
        "target4_label": label,
        "binary_outcome_resolved": True,
        "error": None,
        "score_components": {
            "ladder_momentum_score": score,
            "resistance_burden_index": 0.5,
            "predecision_clearance_capacity_index": 0.5,
        },
    }


def test_constants_are_research_only() -> None:
    assert MOD.READ_ONLY is True
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"
    assert MOD.THRESHOLD_CHANGE == "NO"
    assert MOD.ACTIVE_ROOM_MIN_PCT == 4.0
    assert MOD.CANONICAL_TIMEFRAMES == ("5m", "15m", "1h", "4h")
    assert MOD.CONTEXT_TIMEFRAMES == ("6h", "8h", "12h", "1d", "1w")


def test_burden_index_is_monotonic_against_score() -> None:
    low_burden = {key: 0.1 for key in MOD.BURDEN_DENOMINATORS}
    high_burden = {key: 0.9 for key in MOD.BURDEN_DENOMINATORS}
    capacity = {key: 0.6 for key in MOD.CAPACITY_COMPONENTS}
    low = MOD.score_components(low_burden, capacity)
    high = MOD.score_components(high_burden, capacity)
    assert low["resistance_burden_index"] < high["resistance_burden_index"]
    assert low["ladder_momentum_score"] > high["ladder_momentum_score"]


def test_capacity_index_is_monotonic_against_score() -> None:
    burden = {key: 0.5 for key in MOD.BURDEN_DENOMINATORS}
    low_capacity = {key: 0.1 for key in MOD.CAPACITY_COMPONENTS}
    high_capacity = {key: 0.9 for key in MOD.CAPACITY_COMPONENTS}
    low = MOD.score_components(burden, low_capacity)
    high = MOD.score_components(burden, high_capacity)
    assert low["predecision_clearance_capacity_index"] < high["predecision_clearance_capacity_index"]
    assert low["ladder_momentum_score"] < high["ladder_momentum_score"]


def test_score_formula_equal_capacity_and_burden_is_50() -> None:
    burden = {key: 0.4 for key in MOD.BURDEN_DENOMINATORS}
    capacity = {key: 0.4 for key in MOD.CAPACITY_COMPONENTS}
    score = MOD.score_components(burden, capacity)
    assert score["capacity_minus_burden"] == 0.0
    assert score["ladder_momentum_score"] == 50.0


def test_burden_components_use_fixed_denominators_and_clip() -> None:
    features = {
        "raw_zone_count_within_4pct": 20,
        "cluster_count_within_4pct": 2.5,
        "overlap_excess_zone_count": 4,
        "max_strength": 50,
        "htf_zone_count": 3,
        "multi_timeframe_cluster_count": 2,
    }
    result = MOD.burden_components(features)
    assert result["raw_zone_count_within_4pct"] == 1.0
    assert result["cluster_count_within_4pct"] == 0.5
    assert result["max_strength"] == 0.5


def test_capacity_components_reward_predecision_clearance_and_momentum() -> None:
    clearance = {
        "zone_clearance_ratio": 0.75,
        "cluster_clearance_ratio": 0.5,
        "clearance_velocity_zones_per_hour": 1.0,
    }
    momentum = {
        "ema13_hold_ratio_last6": 1.0,
        "positive_close_ratio_last6": 0.8,
        "displacement_3bar_atr": 1.0,
        "displacement_6bar_atr": 1.5,
        "volume_accel_vs_prior8_median": 1.4,
    }
    result = MOD.capacity_components(clearance, momentum)
    assert result["pre_zone_clearance_ratio"] == 0.75
    assert result["pre_cluster_clearance_ratio"] == 0.5
    assert result["pre_clearance_velocity_component"] == 0.5
    assert result["displacement_3bar_atr_component"] == 0.5
    assert result["displacement_6bar_atr_component"] == 0.5
    assert result["volume_accel_component"] == 0.5


def test_momentum_features_increasing_series_has_positive_displacement() -> None:
    closes = [100.0 + index * 0.2 for index in range(80)]
    volumes = [100.0] * 72 + [90, 95, 100, 105, 110, 120, 130, 160]
    result = MOD.momentum_features(frame(closes, volumes))
    assert result["available"] is True
    assert result["closed_candle_only"] is True
    assert result["ema13_hold_ratio_last6"] == 1.0
    assert result["positive_close_ratio_last6"] == 1.0
    assert result["displacement_3bar_atr"] > 0
    assert result["displacement_6bar_atr"] > 0
    assert result["volume_accel_vs_prior8_median"] > 1.0


def test_momentum_features_fail_closed_on_short_frame() -> None:
    result = MOD.momentum_features(frame([100.0] * 10))
    assert result["available"] is False
    assert result["reason"].startswith("INSUFFICIENT_5M_BARS")


def test_predecision_clearance_window_ends_exactly_at_acceptance(monkeypatch: pytest.MonkeyPatch) -> None:
    accepted = datetime(2026, 8, 6, 12, 0, tzinfo=timezone.utc)
    captured: dict[str, object] = {}

    def fake_fetch_snapshot(client, *, symbol, at, timeframes):
        captured["snapshot_at"] = at
        return (
            {tf: {"zones": []} for tf in timeframes},
            {"5m": frame([100.0] * 80), "15m": frame([100.0] * 80), "1h": frame([100.0] * 80), "4h": frame([100.0] * 80)},
            [],
        )

    def fake_replay(zones, clusters, future_frames, *, accepted_at, end_at):
        captured["replay_start"] = accepted_at
        captured["replay_end"] = end_at
        return {
            "broken_zone_count": 0,
            "cleared_cluster_count": 0,
            "zone_clearance_ratio": 0.0,
            "cluster_clearance_ratio": 0.0,
            "clearance_velocity_zones_per_hour": 0.0,
            "first_break_at": None,
            "last_break_at": None,
        }

    monkeypatch.setattr(MOD.ladder, "fetch_snapshot", fake_fetch_snapshot)
    monkeypatch.setattr(MOD.ladder, "active_resistance_zones_within_band", lambda *args, **kwargs: [])
    monkeypatch.setattr(MOD.ladder, "cluster_resistance_zones", lambda *args, **kwargs: [])
    monkeypatch.setattr(MOD.ladder, "replay_initial_ladder_clearance", fake_replay)

    decision_frames = {tf: frame([100.0] * 80) for tf in MOD.CANONICAL_TIMEFRAMES}
    result = MOD.predecision_clearance(
        object(),
        symbol="TESTUSDT",
        accepted_at=accepted,
        decision_frames=decision_frames,
        lookback_minutes=120,
    )
    expected_start = accepted - pd.Timedelta(120, unit="min")
    assert result["available"] is True
    assert captured["snapshot_at"] == expected_start
    assert captured["replay_start"] == expected_start
    assert captured["replay_end"] == accepted
    assert result["uses_only_data_at_or_before_acceptance"] is True


def test_per_symbol_split_is_chronological_and_has_oos_when_possible() -> None:
    rows = [
        row("A", "2026-08-06T00:00:00+00:00", 1, 60),
        row("A", "2026-08-06T01:00:00+00:00", 0, 50),
        row("A", "2026-08-06T02:00:00+00:00", 1, 70),
        row("A", "2026-08-06T03:00:00+00:00", 1, 80),
        row("B", "2026-08-07T00:00:00+00:00", 0, 30),
        row("B", "2026-08-07T01:00:00+00:00", 1, 65),
    ]
    meta = MOD.assign_per_symbol_chronological_split(rows, calibration_fraction=0.70)
    a = sorted([r for r in rows if r["symbol"] == "A"], key=lambda r: r["accepted_at"])
    b = sorted([r for r in rows if r["symbol"] == "B"], key=lambda r: r["accepted_at"])
    assert [r["evaluation_split"] for r in a] == ["CALIBRATION", "CALIBRATION", "CALIBRATION", "OOS"]
    assert [r["evaluation_split"] for r in b] == ["CALIBRATION", "OOS"]
    assert meta["A"]["oos_count"] == 1
    assert meta["B"]["oos_count"] == 1


def test_single_resolved_row_is_calibration_only() -> None:
    rows = [row("LA", "2026-08-06T00:00:00+00:00", 1, 70)]
    meta = MOD.assign_per_symbol_chronological_split(rows, calibration_fraction=0.70)
    assert rows[0]["evaluation_split"] == "CALIBRATION"
    assert meta["LA"]["oos_count"] == 0


def test_auc_pairwise_perfect_and_inverted() -> None:
    perfect = [
        row("A", "2026-08-06T00:00:00+00:00", 0, 10),
        row("A", "2026-08-06T01:00:00+00:00", 0, 20),
        row("B", "2026-08-06T02:00:00+00:00", 1, 80),
        row("B", "2026-08-06T03:00:00+00:00", 1, 90),
    ]
    assert MOD.auc_pairwise(perfect, "ladder_momentum_score") == 1.0
    for item in perfect:
        item["score_components"]["ladder_momentum_score"] = 100 - item["score_components"]["ladder_momentum_score"]
    assert MOD.auc_pairwise(perfect, "ladder_momentum_score") == 0.0


def test_binary_metrics_threshold_includes_zero_score() -> None:
    rows = [
        row("A", "2026-08-06T00:00:00+00:00", 1, 0.0),
        row("B", "2026-08-06T01:00:00+00:00", 0, 0.0),
    ]
    result = MOD.binary_metrics(rows, threshold=0.0)
    assert result["selected_count"] == 2
    assert result["precision_pct"] == 50.0


def test_calibration_threshold_does_not_require_or_reference_oos() -> None:
    calibration = []
    for index in range(10):
        calibration.append(row("A", f"2026-08-06T{index:02d}:00:00+00:00", 1 if index >= 4 else 0, 40 + index * 5))
    result = MOD.calibrate_threshold(calibration)
    assert result["available"] is True
    assert result["oos_data_used_for_threshold_selection"] is False
    assert result["minimum_selected"] >= MOD.MIN_CALIBRATION_SELECTED


def test_unresolved_outcome_excluded_from_binary_metrics() -> None:
    resolved = row("A", "2026-08-06T00:00:00+00:00", 1, 70)
    unresolved = row("B", "2026-08-06T01:00:00+00:00", 0, 80)
    unresolved["target4_label"] = None
    unresolved["binary_outcome_resolved"] = False
    result = MOD.binary_metrics([resolved, unresolved])
    assert result["resolved_count"] == 1
    assert result["target4_count"] == 1


def test_load_source_requires_point_in_time_contract(tmp_path: Path) -> None:
    path = tmp_path / "source.json"
    payload = {
        "model": MOD.SOURCE_MODEL,
        "summary": {"fetch_error_count": 0, "row_error_count": 0},
        "methodology": {
            "initial_features_are_point_in_time": True,
            "no_lookahead_for_initial_ladder": True,
        },
        "rows": [],
    }
    path.write_text(json.dumps(payload), encoding="utf-8")
    assert MOD.load_source(path)["model"] == MOD.SOURCE_MODEL
    payload["methodology"]["initial_features_are_point_in_time"] = False
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(RuntimeError, match="SOURCE_INITIAL_FEATURES_NOT_POINT_IN_TIME"):
        MOD.load_source(path)
