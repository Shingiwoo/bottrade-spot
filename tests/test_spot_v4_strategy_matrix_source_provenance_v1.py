from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

BUILDER_PATH = ROOT / "research" / "spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.py"
spec = importlib.util.spec_from_file_location("p2_v3_1_dataset_for_parity", BUILDER_PATH)
BUILDER = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = BUILDER
spec.loader.exec_module(BUILDER)

from screener_v33.spot_v4 import strategy_matrix_shadow as MATRIX


def _facts_from_frozen_row(row: dict) -> dict:
    early = row["early_entry"]["features"]
    macro = row.get("macro_context") or {}
    rs = macro.get("relative_strength") or {}
    btc = macro.get("btc") or {}
    usdt = macro.get("usdt_d") or {}
    return {
        "detection_id": row["detection_id"],
        "symbol": row["symbol"],
        "detection_at": row["decision_anchor_at"],
        "observer_detection_age_min": early.get("observer_detection_age_min"),
        "fill_move_pct": early.get("fill_move_from_checkpoint_pct"),
        "ema5_hold": early.get("ema13_hold_5m_closed"),
        "ema15_hold": early.get("ema13_hold_15m_closed"),
        "higher_low_5m": early.get("higher_low_5m_proxy"),
        "above_ema13_5m": early.get("latest_closed_5m_above_ema13"),
        "dist_ema13_5m_pct": early.get("cp_dist_ema13_5m_pct"),
        "vs_prev1h_high_pct": early.get("cp_vs_prev1h_high_pct"),
        "vs_prev4h_high_pct": early.get("cp_vs_prev4h_high_pct"),
        "macro_available": bool(macro),
        "macro_regime": macro.get("macro_regime"),
        "btc_stress_state": btc.get("btc_stress_state"),
        "coin_ret_15m_pct": rs.get("coin_ret_15m_pct"),
        "coin_ret_1h_pct": rs.get("coin_ret_1h_pct"),
        "coin_ret_4h_pct": rs.get("coin_ret_4h_pct"),
        "rs_15m_vs_btc_pp": rs.get("coin_vs_btc_15m_pct_points"),
        "rs_1h_vs_btc_pp": rs.get("coin_vs_btc_1h_pct_points"),
        "rs_4h_vs_btc_pp": rs.get("coin_vs_btc_4h_pct_points"),
        "usdt_d_delta_1h_pp": usdt.get("delta_1h_pct_points"),
        "usdt_d_delta_4h_pp": usdt.get("delta_4h_pct_points"),
    }


def test_restored_git_matrix_source_matches_pinned_runtime_hash():
    import hashlib

    path = ROOT / "screener_v33" / "spot_v4" / "strategy_matrix_shadow.py"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == BUILDER.MATRIX_POLICY_RUNTIME_SHA256


def test_restored_git_matrix_source_matches_frozen_dataset_cells():
    fixture = (
        ROOT
        / "research"
        / "fixtures"
        / "spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json"
    )
    data = json.loads(fixture.read_text())
    detections = [row for row in data["rows"] if row["cluster_type"] == "DETECTION"]

    assert tuple(MATRIX.MATRIX_CELLS) == tuple(BUILDER.MATRIX_CELLS)
    assert dict(MATRIX.UNDER_SPECIFIED_CELLS) == dict(BUILDER.UNDER_SPECIFIED_CELLS)

    # Full 794-row parity is cheap and proves the Git-restored source reproduces
    # the exact cell ownership inputs frozen in V3.1.
    for row in detections:
        facts = _facts_from_frozen_row(row)
        actual = MATRIX.evaluate_matrix(facts)
        matched = sorted(cell for cell, result in actual.items() if result["matched"])
        assert matched == row["matrix"]["matched_cells"], row["detection_id"]
