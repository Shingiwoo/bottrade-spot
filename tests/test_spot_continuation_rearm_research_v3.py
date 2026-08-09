from __future__ import annotations

import importlib.util
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pandas as pd

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v3.py"
spec = importlib.util.spec_from_file_location("spot_cont_rearm_v3", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


CONFIG = {
    "TRIGGER_INTERVALS_MAIN": {
        "CONTINUATION_RECLAIM": "15m",
        "INITIAL_IMPULSE_15M": "15m",
        "PRE_PUMP_STRUCTURE_ARMED": "5m",
    },
    "TRIGGER_INTERVALS_PUMP": {"PUMP_SQUEEZE": "5m"},
    "HISTORICAL_TRIGGER_DEFAULT_INTERVAL": "5m",
    "PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT": 2.5,
    "MAIN_MODE_RISK_MAX_PCT": {
        "CONTINUATION_RECLAIM": 5.0,
        "INITIAL_IMPULSE_15M": 4.0,
    },
    "MAIN_MODE_TP1_MAX_PCT": {
        "CONTINUATION_RECLAIM": 15.0,
        "INITIAL_IMPULSE_15M": 12.0,
    },
    "PUMP_TP1_MIN_PCT": 4.0,
    "PUMP_MIN_RR": 2.0,
    "PUMP_TP1_MAX_PCT": 12.0,
    "TP1_MAX_PCT": 12.0,
    "ENTRY_ZONE_PCT": 0.30,
}


def test_infer_existing_main_mode_is_preserved():
    mode, source = mod.infer_rearm_mode({"best_mode": "CONTINUATION_RECLAIM"}, "MAIN")
    assert mode == "CONTINUATION_RECLAIM"
    assert source == "CANONICAL_MAIN_MODE"


def test_infer_initial_impulse_from_feature_snapshot():
    mode, source = mod.infer_rearm_mode({
        "best_mode": "NONE",
        "feature_snapshot": {"initial_impulse_15m": {"detected": True}},
    }, "MAIN")
    assert mode == "INITIAL_IMPULSE_15M"
    assert source == "RECONSTRUCTED_FROM_FEATURE_INITIAL_IMPULSE"


def test_reconstructed_feature_is_copied_to_top_level_contract_record():
    rec = {
        "best_mode": "NONE",
        "feature_snapshot": {"continuation_reclaim": {"detected": True, "micro_lh": 1.0}},
    }
    got = mod.record_for_mode(rec, "CONTINUATION_RECLAIM", "MAIN")
    assert got["best_mode"] == "CONTINUATION_RECLAIM"
    assert got["continuation_reclaim"]["micro_lh"] == 1.0


def test_trigger_interval_uses_lane_mapping():
    assert mod.trigger_interval("CONTINUATION_RECLAIM", "MAIN", CONFIG) == "15m"
    assert mod.trigger_interval("PUMP_SQUEEZE", "PUMP", CONFIG) == "5m"


def test_research_plan_accepts_open_room_and_safe_local_chase():
    got = mod.build_research_plan(
        entry=1.01,
        invalid=0.98,
        mode="CONTINUATION_RECLAIM",
        source="MAIN",
        config=CONFIG,
        local_reference=1.0,
        local_max_chase_pct=2.5,
        room_state="OPEN_ROOM_NO_ACTIVE_RESISTANCE",
        support_mature=True,
        smc_direction_pass=True,
        market_guard_pass=True,
        market_freshness_pass=True,
    )
    assert got["state"] == "COUNTERFACTUAL_READY"
    assert got["tp1"] > got["entry_reference"]
    assert got["rr_tp1"] >= 2.0


def test_research_plan_blocks_excessive_local_chase():
    got = mod.build_research_plan(
        entry=1.04,
        invalid=0.99,
        mode="CONTINUATION_RECLAIM",
        source="MAIN",
        config=CONFIG,
        local_reference=1.0,
        local_max_chase_pct=2.5,
        room_state="PASS",
        support_mature=True,
        smc_direction_pass=True,
        market_guard_pass=True,
        market_freshness_pass=True,
    )
    assert got["state"] == "COUNTERFACTUAL_NOT_READY"
    assert "LOCAL_CHASE_EXCEEDED" in got["failures"]


def test_research_plan_keeps_room_fail_as_hard_failure():
    got = mod.build_research_plan(
        entry=1.01, invalid=0.98, mode="CONTINUATION_RECLAIM", source="MAIN",
        config=CONFIG, local_reference=1.0, local_max_chase_pct=2.5,
        room_state="FAIL", support_mature=True, smc_direction_pass=True,
        market_guard_pass=True, market_freshness_pass=True,
    )
    assert "ROOM_NOT_OPEN" in got["failures"]


def test_research_plan_requires_structural_invalidation():
    got = mod.build_research_plan(
        entry=1.01, invalid=None, mode="CONTINUATION_RECLAIM", source="MAIN",
        config=CONFIG, local_reference=1.0, local_max_chase_pct=2.5,
        room_state="PASS", support_mature=True, smc_direction_pass=True,
        market_guard_pass=True, market_freshness_pass=True,
    )
    assert "STRUCTURAL_INVALIDATION_INVALID" in got["failures"]


def test_fill_proxy_prefers_bar_open_inside_zone():
    price, reason = mod.fill_proxy_from_bar(
        {"open": 1.001, "low": 0.998, "high": 1.02},
        1.0, 0.997, 1.003,
    )
    assert price == 1.001
    assert reason == "BAR_OPEN_IN_ENTRY_ZONE"


def test_fill_proxy_uses_entry_reference_if_traded():
    price, reason = mod.fill_proxy_from_bar(
        {"open": 1.01, "low": 0.999, "high": 1.02},
        1.0, 0.997, 1.003,
    )
    assert price == 1.0
    assert reason == "ENTRY_REFERENCE_TRADED"


def test_ordered_trade_prices_resolve_tp_first():
    state, ts = mod.resolve_order_from_prices(
        [(1, 1.00), (2, 1.02), (3, 1.05), (4, 0.95)],
        start_index=0, tp1=1.04, stop=0.97,
    )
    assert state == "TP1_FIRST"
    assert ts == 3


def test_ordered_trade_prices_resolve_stop_first():
    state, ts = mod.resolve_order_from_prices(
        [(1, 1.00), (2, 0.96), (3, 1.05)],
        start_index=0, tp1=1.04, stop=0.97,
    )
    assert state == "STOP_FIRST"
    assert ts == 2


def _frame(start: datetime, closes: list[float], lows: list[float]):
    rows = []
    for i, (close, low) in enumerate(zip(closes, lows)):
        open_time = pd.Timestamp(start + timedelta(minutes=5 * i))
        close_time = open_time + pd.to_timedelta(5, unit="min") - pd.to_timedelta(1, unit="ms")
        rows.append({
            "open_time": open_time,
            "close_time": close_time,
            "open": close - 0.01,
            "high": close + 0.02,
            "low": low,
            "close": close,
            "quote_volume": 1000.0,
        })
    return pd.DataFrame(rows)


def test_scan_lane_trigger_confirms_first_passing_closed_candle():
    start = datetime(2026, 8, 5, 10, 0, tzinfo=UTC)
    frame = _frame(start, [1.0, 1.01, 1.03, 1.06], [0.99, 1.0, 1.01, 1.04])
    candidate = start + timedelta(minutes=5)

    def contract(record, history):
        close = float(history["close"].iloc[-1])
        return {"passed": close >= 1.05, "reason": "TEST", "evidence": {"latest_close": close}}

    got = mod.scan_lane_trigger(
        frame=frame,
        candidate_at=candidate,
        wait_until=start + timedelta(hours=1),
        invalid=0.95,
        record={}, source="MAIN", contract_fn=contract,
    )
    assert got["state"] == "TRIGGER_CONFIRMED"
    assert got["trigger_price"] == 1.06


def test_scan_lane_trigger_stops_on_invalidation_before_trigger():
    start = datetime(2026, 8, 5, 10, 0, tzinfo=UTC)
    frame = _frame(start, [1.0, 1.01, 1.03], [0.99, 0.94, 1.0])
    candidate = start

    def contract(record, history):
        close = float(history["close"].iloc[-1])
        return {"passed": close >= 1.03, "reason": "WOULD_PASS", "evidence": {"latest_close": close}}

    got = mod.scan_lane_trigger(
        frame=frame,
        candidate_at=candidate,
        wait_until=start + timedelta(hours=1),
        invalid=0.95,
        record={}, source="MAIN", contract_fn=contract,
    )
    assert got["state"] == "INVALIDATED_BEFORE_TRIGGER"
