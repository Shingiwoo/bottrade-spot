from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def load_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_armed_miss_generation_rearm_replay_v1_r2.py"
    spec = importlib.util.spec_from_file_location("spot_v4_armed_miss_replay_r2_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def evaluated_fixture():
    return {
        "trigger_at": "2026-08-08T07:00:00+00:00",
        "entry_reference": 100.0,
        "breakout_level": 99.5,
        "local_chase_pct": 0.5,
        "local_chase_limit_pct": 2.5,
        "volume_accel": 1.5,
        "volume_accel_min": 1.05,
        "trigger_valid": True,
        "structure_valid": True,
        "support_resistance": {
            "room_state": "PASS",
            "room_gate_pass": True,
            "nearest_resistance_room_pct": 5.5,
            "minimum_room_pct": 4.0,
        },
        "execution_support": {
            "mode_risk_cap_pct": 4.0,
            "selected": {
                "source": "CONFIRMED_HIGHER_LOW_15M",
                "timeframe": "15m",
                "risk_pct": 2.0,
                "priority": 55,
                "maturity_pass": True,
            },
        },
        "research_plan": {
            "risk_pct": 2.0,
            "rr_tp1": 2.0,
            "tp1": 104.0,
        },
        "smc": {
            "production_confluence": True,
            "structure_score": 72.0,
            "execution_readiness_score": 68.0,
            "ready_direction_gate": {"passed": True},
        },
    }


def decision_fixture():
    return {
        "acceptance": {
            "ema13_hold_5m": 4,
            "ema13_hold_15m": 6,
            "opposing_volume_contracting": True,
        },
        "room_recompute": {"recomputed": True},
    }


def test_ex_ante_features_compute_normalized_headroom() -> None:
    mod = load_module()
    out = mod.ex_ante_features(evaluated_fixture(), decision_fixture())
    assert out["schema_version"] == mod.FEATURE_SCHEMA
    assert out["local_chase_headroom_pct"] == 2.0
    assert out["volume_accel_ratio_to_min"] == round(1.5 / 1.05, 6)
    assert out["risk_fraction_of_cap"] == 0.5
    assert out["risk_cap_headroom_pct"] == 2.0
    assert out["room_headroom_pct"] == 1.5
    assert out["ema13_hold_15m"] == 6


def test_ex_ante_features_preserve_smc_support_and_rr() -> None:
    mod = load_module()
    out = mod.ex_ante_features(evaluated_fixture(), decision_fixture())
    assert out["support_source"] == "CONFIRMED_HIGHER_LOW_15M"
    assert out["support_timeframe"] == "15m"
    assert out["rr_tp1"] == 2.0
    assert out["smc_structure_score"] == 72.0
    assert out["smc_execution_readiness_score"] == 68.0
    assert out["smc_direction_pass"] is True


def test_open_room_does_not_fabricate_numeric_room_feature() -> None:
    mod = load_module()
    row = evaluated_fixture()
    row["support_resistance"] = {
        "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
        "room_gate_pass": True,
        "nearest_resistance_room_pct": None,
        "minimum_room_pct": 4.0,
    }
    out = mod.ex_ante_features(row, decision_fixture())
    assert out["open_room_no_active_resistance"] is True
    assert out["room_pct"] is None
    assert out["room_headroom_pct"] is None
