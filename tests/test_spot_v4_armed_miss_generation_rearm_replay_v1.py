from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_armed_miss_generation_rearm_replay_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_armed_miss_generation_rearm_replay_v1_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def source_row(symbol: str = "TUTUSDT", **updates):
    row = {
        "symbol": symbol,
        "classification": MOD.ARMED_CLASSIFICATION,
        "ready_ever": False,
        "representative_stage_at": "2026-08-08T06:30:00+00:00",
        "representative_first_4pct_at": "2026-08-08T07:30:00+00:00",
        "representative_observation_id": f"{symbol}:20260808T0600Z",
        "max_forward_return_pct": 80.0,
    }
    row.update(updates)
    return row


def evaluated_open_room(**updates):
    row = {
        "trigger_at": "2026-08-08T07:00:00+00:00",
        "entry_reference": 1.0,
        "breakout_level": 0.99,
        "local_chase_pct": 1.0,
        "local_chase_limit_pct": 2.5,
        "volume_accel": 1.3,
        "volume_accel_min": 1.05,
        "higher_low": {"price": 0.96, "higher_low": True},
        "structure_valid": True,
        "trigger_valid": True,
        "support_resistance": {
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "room_gate_pass": True,
            "nearest_resistance_room_pct": None,
            "minimum_room_pct": 4.0,
        },
        "execution_support": {
            "selected": {
                "source": "CONFIRMED_HIGHER_LOW_5M",
                "invalid_below": 0.95,
                "maturity_pass": True,
                "within_mode_risk_cap": True,
            }
        },
        "smc": {"ready_direction_gate": {"passed": True}},
        "research_plan": {"state": "COUNTERFACTUAL_READY", "tp1": 1.05},
        "strategy_ready_executable_shadow": True,
        "ordered_tp1_replay": {"state": "TP1_FIRST"},
    }
    row.update(updates)
    return row


def acceptance():
    return {
        "accepted_at": "2026-08-08T07:00:00+00:00",
        "acceptance": {
            "accepted_for_rearm_shadow": True,
            "continuation_trigger": True,
            "ema13_hold_5m": 4,
            "ema13_hold_15m": 0,
            "opposing_volume_contracting": True,
        },
        "hold_5m": {"bars": 4, "rising": True, "accepted": True},
        "hold_15m": {"bars": 0, "rising": False, "accepted": False},
        "opposing_volume": {"contracting": True},
    }


def test_select_armed_miss_rows_filters_and_sorts() -> None:
    report = {
        "symbols": [
            source_row("ZBTUSDT"),
            {"symbol": "ACTUSDT", "classification": "READY_BEFORE_4", "ready_ever": True},
            source_row("DODOUSDT"),
        ]
    }
    rows = MOD.select_armed_miss_rows(report)
    assert [row["symbol"] for row in rows] == ["DODOUSDT", "ZBTUSDT"]


def test_select_armed_miss_rows_fails_closed_on_ready_contradiction() -> None:
    report = {"symbols": [source_row(ready_ever=True)]}
    with pytest.raises(RuntimeError, match="ARMED_MISS_ALREADY_READY:TUTUSDT"):
        MOD.select_armed_miss_rows(report)


def test_open_room_uses_existing_minimum_as_explicit_v2_policy_adapter() -> None:
    room = MOD._room_for_rearm(evaluated_open_room())
    assert room["room_valid"] is True
    assert room["open_room_no_active_resistance"] is True
    assert room["open_room_policy_equivalent_proxy_used"] is True
    assert room["room_pct"] == 4.0
    assert room["minimum_room_pct"] == 4.0


def test_build_rearm_current_maps_closed_candle_acceptance_and_safety_gates() -> None:
    current = MOD.build_rearm_current(
        evaluated_open_room(),
        generation_id="SG-new",
        acceptance=acceptance(),
    )
    assert current["generation_id"] == "SG-new"
    assert current["fresh_structure"] is True
    assert current["fresh_base"] is True
    assert current["ema13_hold_5m"] == 4
    assert current["opposing_volume_contracting"] is True
    assert current["trigger_valid"] is True
    assert current["room_valid"] is True
    assert current["room_pct"] == 4.0
    assert current["support_valid"] is True
    assert current["support_mature"] is True
    assert current["risk_valid"] is True
    assert current["stop_safety_valid"] is True
    assert current["smc_valid"] is True
    assert current["chase_valid"] is True
    assert current["cvd_replay_exact"] is False


def test_candidate_before_first_4_is_point_in_time() -> None:
    assert MOD.candidate_before_first_4(
        "2026-08-08T07:00:00+00:00",
        "2026-08-08T07:30:00+00:00",
    ) is True
    assert MOD.candidate_before_first_4(
        "2026-08-08T08:00:00+00:00",
        "2026-08-08T07:30:00+00:00",
    ) is False


def test_summary_uses_one_primary_candidate_per_symbol_and_resolved_tp1_stop_only() -> None:
    rows = []
    for index in range(6):
        rows.append({
            "symbol": f"TP{index}USDT",
            "primary_candidate": {
                "candidate_before_first_4": True,
                "ordered_tp1_replay": {"state": "TP1_FIRST"},
            },
        })
    for index in range(4):
        rows.append({
            "symbol": f"SL{index}USDT",
            "primary_candidate": {
                "candidate_before_first_4": index < 2,
                "ordered_tp1_replay": {"state": "STOP_FIRST"},
            },
        })
    rows.append({"symbol": "NONEUSDT", "primary_candidate": None})

    summary = MOD.summarize_symbol_rows(rows)
    assert summary["input_symbol_count"] == 11
    assert summary["recovered_symbol_count"] == 10
    assert summary["no_recovery_symbol_count"] == 1
    assert summary["resolved_tp1_stop_count"] == 10
    assert summary["tp1_first_count"] == 6
    assert summary["stop_first_count"] == 4
    assert summary["canonical_tp1_rate_pct"] == 60.0
    assert summary["candidate_before_first_4_count"] == 8
    assert summary["candidate_after_first_4_count"] == 2
    assert summary["historical_quality_read"] == "HISTORICAL_PRECISION_FLOOR_MET"
    assert summary["historical_comparison_verdict"] == "PROMISING_HISTORICAL_POSITIVE_CONTROL"


def test_summary_does_not_treat_unresolved_as_stop() -> None:
    rows = [
        {
            "symbol": "AUSDT",
            "primary_candidate": {
                "candidate_before_first_4": True,
                "ordered_tp1_replay": {"state": "NO_FILL"},
            },
        },
        {
            "symbol": "BUSDT",
            "primary_candidate": {
                "candidate_before_first_4": True,
                "ordered_tp1_replay": {"state": "TP1_FIRST"},
            },
        },
    ]
    summary = MOD.summarize_symbol_rows(rows)
    assert summary["resolved_tp1_stop_count"] == 1
    assert summary["tp1_first_count"] == 1
    assert summary["stop_first_count"] == 0
    assert summary["canonical_tp1_rate_pct"] == 100.0
    assert summary["historical_quality_read"] == "INSUFFICIENT_RESOLVED_SAMPLE"
