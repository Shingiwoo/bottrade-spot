from __future__ import annotations

from datetime import datetime, timedelta, timezone
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "research" / "spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_score.py"
spec = importlib.util.spec_from_file_location("eplr_bridge_score", SCRIPT)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)

UTC = timezone.utc
START = datetime(2026, 9, 20, 0, 0, tzinfo=UTC)


def plan(entry_type="PENDING_RETEST"):
    return {
        "entry_plan_id": "EPLR-test",
        "detection_id": "DET-test",
        "signal_id": "MSP-SO-test",
        "symbol": "TESTUSDT",
        "lane": "FAST",
        "matrix_cell": "FAST_MOMENTUM",
        "planner_admissible": True,
        "entry_plan_state": "WAITING_FOR_FILL",
        "entry_type": entry_type,
        "plan_sha256": "a" * 64,
        "planner_file_sha256": "b" * 64,
        "plan_frozen_at": START.isoformat(),
        "entry_reference": 100.0,
        "entry_zone_low": 100.0,
        "entry_zone_high": 100.0,
        "max_entry_ceiling": 100.0,
        "invalidation_price": 95.0,
        "targets": [{"price": 110.0}],
    }


def bar(minutes, op, high, low, close=None):
    opened = START + timedelta(minutes=minutes)
    closed = opened + timedelta(minutes=5) - timedelta(milliseconds=1)
    return {
        "open_time": opened,
        "close_time": closed,
        "open": op,
        "high": high,
        "low": low,
        "close": op if close is None else close,
    }


def settle(p, bars, hours=24):
    return MOD.settle_plan(
        p,
        bars,
        observed_at=START + timedelta(hours=hours),
        horizon_hours=24,
    )


def test_pending_invalidation_before_entry_is_terminal_unfilled():
    got = settle(plan(), [bar(5, 97, 99, 94)])
    assert got["state"] == "INVALIDATED_UNFILLED"
    assert got["filled"] is False
    assert got["resolved"] is True


def test_entry_and_invalidation_same_bar_is_ambiguous():
    got = settle(plan(), [bar(5, 101, 102, 94)])
    assert got["state"] == "AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR"
    assert got["filled"] is False
    assert got["resolved"] is False


def test_fill_bar_cannot_resolve_tp_or_stop_then_tp1_next_bar():
    got = settle(
        plan(),
        [
            bar(5, 101, 112, 99),  # fill + TP1 on fill bar: excluded
            bar(10, 102, 111, 101),
        ],
    )
    assert got["state"] == "TP1_FIRST"
    assert got["filled"] is True
    assert got["fill_at"] == MOD.iso(bar(5, 101, 112, 99)["close_time"])
    assert got["event_at"] == MOD.iso(bar(10, 102, 111, 101)["close_time"])


def test_stop_first_after_fill():
    got = settle(
        plan(),
        [
            bar(5, 100, 102, 99),
            bar(10, 99, 103, 94),
        ],
    )
    assert got["state"] == "STOP_FIRST"
    assert got["resolved"] is True


def test_tp1_and_stop_same_post_fill_bar_is_ambiguous():
    got = settle(
        plan(),
        [
            bar(5, 100, 101, 99),
            bar(10, 100, 111, 94),
        ],
    )
    assert got["state"] == "AMBIGUOUS_TP1_STOP_SAME_BAR"
    assert got["resolved"] is False


def test_current_price_can_fill_on_first_observation_below_ceiling():
    got = settle(
        plan("CURRENT_PRICE"),
        [
            bar(5, 99, 99.5, 98),
            bar(10, 101, 111, 100),
        ],
    )
    assert got["filled"] is True
    assert got["fill_price"] == 99.0
    assert got["state"] == "TP1_FIRST"


def test_no_fill_horizon_is_not_resolved_loss():
    got = settle(plan(), [bar(5, 105, 106, 104)], hours=24)
    assert got["state"] == "NO_FILL_HORIZON"
    assert got["filled"] is False
    assert got["resolved"] is False


def test_open_horizon_remains_open():
    got = settle(plan(), [bar(5, 105, 106, 104)], hours=2)
    assert got["state"] == "NO_FILL_YET"
    assert got["horizon_complete"] is False


def test_bars_at_or_before_plan_are_excluded():
    got = settle(
        plan(),
        [
            bar(0, 100, 111, 94),
            bar(5, 105, 106, 104),
        ],
    )
    assert got["state"] == "NO_FILL_HORIZON"


def test_preregister_pin_is_fixed():
    assert MOD.PREREG_COMMIT == "38a7b161954b22451e9a21182acc30238930e0a8"
    assert len(MOD.EXPECTED_PREREG_FILE_SHA) == 64
    assert len(MOD.EXPECTED_PREREG_DATASET_SHA) == 64


def test_frozen_score_fixture_closes_exact_eplr_bridge():
    import hashlib
    import json

    frozen = ROOT / "research" / "fixtures" / "spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_score.json"
    data = json.loads(frozen.read_text())
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == (
        "fb20b4133c31d929cc6b18904923e4067605aaf2a501e19194a3f75463c37f64"
    )
    assert data["dataset_sha256"] == (
        "4996e33294fcd573fbb548d5bc94d178d4f7825ba32c4fdec889ddc4d92da160"
    )
    assert data["observed_at"] == "2026-09-20T04:56:18Z"
    assert data["summary"]["exact_eplr_identity_coverage"] == "37/37"
    assert data["summary"]["market_fetch_error_count"] == 0
    assert data["summary"]["legacy_epl_outcome_reuse"] is False
    assert data["summary"]["detection_movement_outcome_reuse"] is False
    assert data["summary"]["promotion_authorized"] is False


def test_frozen_admissible_summary_is_separate_from_diagnostics():
    import json

    frozen = ROOT / "research" / "fixtures" / "spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_score.json"
    data = json.loads(frozen.read_text())
    admitted = data["summary"]["planner_admissible"]
    diagnostic = data["summary"]["diagnostic_only"]
    assert admitted["row_count"] == 10
    assert admitted["state_counts"] == {
        "AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR": 1,
        "STOP_FIRST": 5,
        "TP1_FIRST": 4,
    }
    assert admitted["decisive_count"] == 9
    assert admitted["tp1_first_rate_pct_decisive"] == 44.444444
    assert diagnostic["row_count"] == 27
    assert diagnostic["tp1_first_count"] == 6
    assert diagnostic["stop_first_count"] == 12


def test_frozen_rows_preserve_unique_exact_eplr_identity():
    import json

    frozen = ROOT / "research" / "fixtures" / "spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_score.json"
    data = json.loads(frozen.read_text())
    ids = [row["entry_plan_id"] for row in data["rows"]]
    assert len(ids) == len(set(ids)) == 37
    assert all(value.startswith("EPLR-") for value in ids)
    assert all(row["outcome_authority"] == MOD.OUTCOME_AUTHORITY for row in data["rows"])
