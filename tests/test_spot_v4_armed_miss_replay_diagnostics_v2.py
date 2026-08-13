from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def load_module():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_armed_miss_replay_diagnostics_v2.py"
    spec = importlib.util.spec_from_file_location("spot_v4_armed_miss_diag_v2_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def feature(**updates):
    row = {
        "schema_version": "SPOT_V4_ARMED_MISS_EX_ANTE_FEATURES_V2",
        "local_chase_pct": 0.6,
        "local_chase_limit_pct": 2.5,
        "local_chase_headroom_pct": 1.9,
        "volume_accel_ratio_to_min": 1.3,
        "risk_pct": 1.8,
        "mode_risk_cap_pct": 4.0,
        "risk_fraction_of_cap": 0.45,
        "rr_tp1": 2.2,
        "room_state": "PASS",
        "room_headroom_pct": 1.2,
        "open_room_no_active_resistance": False,
        "support_source": "CONFIRMED_HIGHER_LOW_15M",
        "support_timeframe": "15m",
        "smc_structure_score": 70.0,
        "smc_execution_readiness_score": 65.0,
        "smc_direction_pass": True,
        "opposing_volume_contracting": True,
    }
    row.update(updates)
    return row


def symbol(symbol: str, outcome: str, *, features=None, number: int = 2):
    gid = f"SG-{symbol}"
    return {
        "symbol": symbol,
        "anchor_at": "2026-08-08T06:00:00+00:00",
        "primary_candidate": {
            "generation_id": gid,
            "generation_number": number,
            "candidate_at": "2026-08-08T07:00:00+00:00",
            "candidate_before_first_4": True,
            "ordered_tp1_replay": {"state": outcome},
        },
        "generations": [
            {
                "generation_id": gid,
                "ex_ante_features": feature() if features is None else features,
            }
        ],
    }


def report(rows):
    return {
        "model": "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1",
        "symbols": rows,
    }


def test_candidate_rows_join_primary_generation_features() -> None:
    mod = load_module()
    rows = mod.candidate_rows(report([symbol("AAAUSDT", "TP1_FIRST")]))
    assert len(rows) == 1
    assert rows[0]["feature_available"] is True
    assert rows[0]["risk_fraction_of_cap"] == 0.45
    assert rows[0]["smc_execution_readiness_score"] == 65.0
    assert rows[0]["delay_from_anchor_minutes"] == 60.0


def test_candidate_rows_fail_closed_on_wrong_feature_schema() -> None:
    mod = load_module()
    bad = feature(schema_version="WRONG")
    try:
        mod.candidate_rows(report([symbol("AAAUSDT", "TP1_FIRST", features=bad)]))
    except RuntimeError as exc:
        assert "FEATURE_SCHEMA_MISMATCH" in str(exc)
    else:
        raise AssertionError("expected feature schema mismatch")


def test_rule_sweep_never_claims_promotion_evidence() -> None:
    mod = load_module()
    rows = mod.candidate_rows(report([
        symbol("AUSDT", "TP1_FIRST"),
        symbol("BUSDT", "TP1_FIRST"),
        symbol("CUSDT", "TP1_FIRST"),
        symbol("DUSDT", "TP1_FIRST"),
        symbol("EUSDT", "TP1_FIRST"),
        symbol("FUSDT", "STOP_FIRST"),
        symbol("GUSDT", "STOP_FIRST"),
        symbol("HUSDT", "STOP_FIRST"),
    ]))
    sweep = mod.rule_sweep(rows)
    all_featured = next(row for row in sweep if row["rule"] == "ALL_FEATURED")
    assert all_featured["resolved"] == 8
    assert all_featured["tp1_rate_pct"] == 62.5
    assert all_featured["same_cohort_precision_floor_met"] is True
    assert all_featured["promotion_evidence"] is False


def test_build_report_marks_hindsight_first4_as_non_rule_input() -> None:
    mod = load_module()
    out = mod.build_report(report([symbol("AAAUSDT", "TP1_FIRST")]))
    assert out["safety"]["hindsight_first_4_used_as_rule"] is False
    assert out["production_gate_change"] == "NO"
    assert out["methodology"]["rule_sweep_status"] == "EXPLORATORY_NOT_INDEPENDENT_NOT_PROMOTION_EVIDENCE"
