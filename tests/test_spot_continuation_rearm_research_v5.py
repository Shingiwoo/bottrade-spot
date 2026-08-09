from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v5.py"
spec = importlib.util.spec_from_file_location("spot_continuation_rearm_research_v5_testmod", SCRIPT)
assert spec and spec.loader
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def _frame(lows, closes=None):
    closes = closes or [x + 0.02 for x in lows]
    n = len(lows)
    start = pd.Timestamp("2026-08-05T10:00:00Z")
    opens = [c - 0.005 for c in closes]
    highs = [max(o, c) + 0.01 for o, c in zip(opens, closes)]
    return pd.DataFrame({
        "open_time": [start + pd.to_timedelta(i * 5, unit="min") for i in range(n)],
        "close_time": [start + pd.to_timedelta((i + 1) * 5, unit="min") - pd.to_timedelta(1, unit="ms") for i in range(n)],
        "open": opens,
        "high": highs,
        "low": lows,
        "close": closes,
        "volume": [100.0] * n,
        "quote_volume": [1000.0] * n,
    })


def test_confirmed_swing_low_requires_right_side_bars():
    frame = _frame([1.0, 0.98, 0.90, 0.97, 1.0])
    rows = m.confirmed_swing_lows(frame, left=2, right=2)
    assert len(rows) == 1
    assert rows[0]["price"] == 0.90
    assert rows[0]["confirmed_index"] == 4


def test_unconfirmed_tail_low_is_not_returned():
    frame = _frame([1.0, 0.99, 1.0, 0.95])
    rows = m.confirmed_swing_lows(frame, left=1, right=1)
    assert all(r["pivot_index"] != 3 for r in rows)


def test_flat_plateau_is_not_unique_swing():
    frame = _frame([1.0, 0.9, 0.9, 1.0])
    assert m.confirmed_swing_lows(frame, left=1, right=1) == []


def test_close_break_after_confirmation_is_recorded():
    frame = _frame([1.0, 0.90, 1.0, 1.02, 0.89, 0.92], [1.01, 0.92, 1.01, 1.03, 0.88, 0.93])
    rows = m.confirmed_swing_lows(frame, left=1, right=1)
    first = next(r for r in rows if r["pivot_index"] == 1)
    assert first["close_broken_after_confirmation"] is True


def test_pct_risk():
    assert round(m.pct_risk(100.0, 96.0), 6) == 4.0


def test_pct_risk_rejects_invalid_geometry():
    assert m.pct_risk(100.0, 101.0) is None


def test_pre_pump_buffer_uses_max_atr_or_min_pct():
    buffer, policy = m._stop_buffer(mode="PRE_PUMP_STRUCTURE_ARMED", pivot_price=100.0, atr=1.0, config={"PRE_PUMP_MIN_STOP_ATR_MULT": 0.35, "PRE_PUMP_MIN_STOP_FROM_ENTRY_LOW_PCT": 0.20})
    assert round(buffer, 6) == 0.35
    assert "PRE_PUMP" in policy


def test_continuation_buffer_uses_configured_atr_mult():
    buffer, policy = m._stop_buffer(mode="CONTINUATION_RECLAIM", pivot_price=100.0, atr=2.0, config={"CONTINUATION_LOCAL_ATR_MULT": 0.75})
    assert round(buffer, 6) == 1.5
    assert policy == "CONTINUATION_LOCAL_ATR_BUFFER"


def test_mode_risk_cap_main():
    cfg = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}
    assert m.mode_risk_cap("PRE_PUMP_STRUCTURE_ARMED", "MAIN", cfg) == 4.0


def test_mode_risk_cap_pump_not_forced():
    cfg = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}
    assert m.mode_risk_cap("PRE_PUMP_STRUCTURE_ARMED", "PUMP", cfg) is None


def test_choose_local_stop_prefers_15m_when_both_within_cap():
    candidates = [
        {"timeframe": "5m", "priority": 1, "source": "5M", "invalid": 98.0, "risk_pct": 2.0},
        {"timeframe": "15m", "priority": 2, "source": "15M", "invalid": 97.0, "risk_pct": 3.0},
    ]
    cfg = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}
    out = m.choose_local_stop(candidates, entry=100.0, mode="PRE_PUMP_STRUCTURE_ARMED", source="MAIN", config=cfg)
    assert out["selected"]["source"] == "15M"


def test_choose_local_stop_uses_5m_when_15m_exceeds_cap():
    candidates = [
        {"timeframe": "15m", "priority": 2, "source": "15M", "invalid": 94.0, "risk_pct": 6.0},
        {"timeframe": "5m", "priority": 1, "source": "5M", "invalid": 97.5, "risk_pct": 2.5},
    ]
    cfg = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}
    out = m.choose_local_stop(candidates, entry=100.0, mode="PRE_PUMP_STRUCTURE_ARMED", source="MAIN", config=cfg)
    assert out["selected"]["source"] == "5M"


def test_choose_local_stop_fail_closed_when_all_exceed_cap():
    candidates = [{"timeframe": "15m", "priority": 2, "source": "15M", "invalid": 94.0, "risk_pct": 6.0}]
    cfg = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}
    out = m.choose_local_stop(candidates, entry=100.0, mode="PRE_PUMP_STRUCTURE_ARMED", source="MAIN", config=cfg)
    assert out["selected"] is None
    assert out["state"] == "LOCAL_STOP_OUTSIDE_RISK_CAP"


def test_choose_local_stop_reports_no_evidence():
    cfg = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}
    out = m.choose_local_stop([], entry=100.0, mode="PRE_PUMP_STRUCTURE_ARMED", source="MAIN", config=cfg)
    assert out["state"] == "LOCAL_STOP_EVIDENCE_UNAVAILABLE"


def test_local_stop_policy_is_research_specific():
    assert m.LOCAL_STOP_POLICY == "CONFIRMED_POINT_IN_TIME_LOCAL_SWING_SUPPORT"


def test_schema_and_model_are_versioned():
    assert m.SCHEMA_VERSION == "1.0.1"
    assert m.MODEL.endswith("V5_R1")


def test_compact_v4_row_discards_heavy_fields():
    row = {
        "symbol": "TUTUSDT",
        "macro_episode_id": "TUTUSDT:EP",
        "candidate_at": "2026-08-05T18:12:00+00:00",
        "source_lane": "MAIN",
        "mode": "PRE_PUMP_STRUCTURE_ARMED",
        "trigger_interval": "5m",
        "trigger": {"state": "TRIGGER_CONFIRMED", "trigger_at": "2026-08-05T18:24:59+00:00"},
        "trigger_time_geometry": {
            "state": "TRIGGER_TIME_GEOMETRY_BLOCKED",
            "entry": 0.02879,
            "fresh_structural_invalid": 0.02649,
            "fresh_local_reference": {"reference": 0.02852},
            "fresh_chase_limit_pct": 2.5,
            "room_state": "OPEN_ROOM_NO_ACTIVE_RESISTANCE",
            "smc_direction_pass": True,
            "market_guard_pass": True,
            "trigger_frame_freshness": {"passed": True},
            "setup_frame_freshness": {"passed": True},
            "plan": {"state": "COUNTERFACTUAL_NOT_READY", "risk_pct": 7.98},
            "support_resistance": {"by_timeframe": {"5m": {"zones": [1] * 1000}}},
            "smc": {"events": [1] * 1000},
        },
        "huge_parent_context": {"records": [1] * 1000},
    }
    compact = m._compact_v4_row(row)
    assert "huge_parent_context" not in compact
    assert "support_resistance" not in compact["trigger_time_geometry"]
    assert "smc" not in compact["trigger_time_geometry"]
    assert compact["trigger_time_geometry"]["entry"] == 0.02879


def test_latest_v4_report_selects_newest(tmp_path):
    root = tmp_path / "research" / "continuation_rearm_v4"
    root.mkdir(parents=True)
    old = root / "report_20260808T100000Z.json"
    new = root / "report_20260808T110000Z.json"
    old.write_text('{"model":"X_V4"}', encoding="utf-8")
    new.write_text('{"model":"X_V4"}', encoding="utf-8")
    import os, time
    os.utime(old, (time.time() - 10, time.time() - 10))
    os.utime(new, None)
    assert m._latest_v4_report(tmp_path) == new


def test_v5_r1_does_not_recursively_call_v4_build_report():
    source = SCRIPT.read_text(encoding="utf-8")
    assert "v4.build_report(" not in source
    assert "PERSISTED_V4_INPUT_COMPACT_ROWS_STREAMED_LOCAL_FRAMES" in source
