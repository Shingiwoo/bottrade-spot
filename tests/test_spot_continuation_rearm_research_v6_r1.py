from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v6_r1.py"
spec = importlib.util.spec_from_file_location("spot_continuation_rearm_research_v6_r1_tested", SCRIPT)
assert spec is not None and spec.loader is not None
v6 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = v6
spec.loader.exec_module(v6)


def _frame(interval_minutes: int, count: int, *, start: str = "2026-08-05T00:00:00Z") -> pd.DataFrame:
    begin = pd.Timestamp(start)
    rows = []
    for index in range(count):
        close = 1.0 + index * (0.001 if interval_minutes == 5 else 0.002)
        open_time = begin + pd.to_timedelta(index * interval_minutes, unit="min")
        close_time = open_time + pd.to_timedelta(interval_minutes, unit="min") - pd.to_timedelta(1, unit="ms")
        rows.append(
            {
                "open_time": open_time,
                "close_time": close_time,
                "open": close - 0.0005,
                "high": close + 0.002,
                "low": close - 0.003,
                "close": close,
                "volume": 100.0,
                "quote_volume": 1000.0,
                "taker_buy_quote": 600.0,
            }
        )
    return pd.DataFrame(rows)


def test_detect_generation_requires_fresh_hl_ema_hold_and_closed_breakout():
    frame5 = _frame(5, 50)
    frame5.loc[10, "low"] = 0.9800
    frame5.loc[20, "low"] = 0.9900
    frame5.loc[40, ["open", "high", "low", "close", "volume"]] = [1.041, 1.065, 1.039, 1.060, 220.0]
    # Start 15M history four hours earlier so EMA13 acceptance is genuinely
    # available at the 5M trigger without borrowing future candles.
    frame15 = _frame(15, 48, start="2026-08-04T20:00:00Z")
    baseline = frame5.loc[35, "close_time"].to_pydatetime()
    config = {
        "PRE_PUMP_TRIGGER_MICRO_LOOKBACK": 5,
        "PRE_PUMP_TRIGGER_VOLUME_LOOKBACK": 8,
        "PRE_PUMP_TRIGGER_VOLUME_ACCEL_MIN": 1.05,
        "PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT": 2.5,
        "PRE_PUMP_REARM_COOLDOWN_MINUTES": 30,
        "SMC_INTERNAL_PIVOT_LEFT": 2,
        "SMC_INTERNAL_PIVOT_RIGHT": 2,
    }

    generations = v6.detect_generation_triggers(
        frame5,
        frame15,
        start_at=baseline,
        config=config,
        max_generations=12,
    )

    assert generations
    first = generations[0]
    assert first["closed_candle_only"] is True
    assert first["no_lookahead"] is True
    assert first["structure_valid"] is True
    assert first["trigger_valid"] is True
    assert first["higher_low"]["higher_low"] is True
    assert first["local_chase_pct"] <= first["local_chase_limit_pct"]


def test_select_execution_support_prefers_stronger_provenance_not_tightest_stop():
    candidates = [
        {
            "source": "EMA13_15M_ACCEPTED_SUPPORT",
            "timeframe": "15m",
            "support_price": 99.0,
            "invalid_below": 98.8,
            "risk_pct": 1.2,
            "priority": v6.SUPPORT_PRIORITY["EMA13_15M_ACCEPTED_SUPPORT"],
            "acceptance_pass": True,
            "maturity_pass": True,
        },
        {
            "source": "ACCEPTED_ROLE_REVERSAL_SUPPORT",
            "timeframe": "15m",
            "support_price": 96.5,
            "invalid_below": 96.2,
            "risk_pct": 3.8,
            "priority": v6.SUPPORT_PRIORITY["ACCEPTED_ROLE_REVERSAL_SUPPORT"],
            "acceptance_pass": True,
            "maturity_pass": True,
        },
    ]
    config = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}

    result = v6.select_execution_support(
        candidates,
        mode="PRE_PUMP_STRUCTURE_ARMED",
        source_lane="MAIN",
        config=config,
    )

    assert result["state"] == "EXECUTION_SUPPORT_SELECTED"
    assert result["selected"]["source"] == "ACCEPTED_ROLE_REVERSAL_SUPPORT"
    assert result["selected"]["risk_pct"] == 3.8


def test_select_execution_support_never_relaxes_unchanged_mode_risk_cap():
    candidates = [
        {
            "source": "CONFIRMED_HIGHER_LOW_5M",
            "timeframe": "5m",
            "support_price": 95.0,
            "invalid_below": 94.9,
            "risk_pct": 5.1,
            "priority": v6.SUPPORT_PRIORITY["CONFIRMED_HIGHER_LOW_5M"],
            "acceptance_pass": True,
            "maturity_pass": True,
        }
    ]
    config = {"MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0}}

    result = v6.select_execution_support(
        candidates,
        mode="PRE_PUMP_STRUCTURE_ARMED",
        source_lane="MAIN",
        config=config,
    )

    assert result["state"] == "EXECUTION_SUPPORT_OUTSIDE_RISK_CAP"
    assert result["selected"] is None
    assert result["mode_risk_cap_pct"] == 4.0


def test_ema_support_requires_rising_closed_candle_acceptance():
    frame = _frame(15, 40)
    accepted = v6._ema_acceptance(frame, 13, hold_bars=3)
    assert accepted is not None
    assert accepted["accepted"] is True
    assert accepted["rising"] is True
    assert accepted["hold_pass"] is True

    broken = frame.copy()
    broken.loc[broken.index[-1], "close"] = 0.50
    assert v6._ema_acceptance(broken, 13, hold_bars=3) is None


def test_r1_kline_target_depth_uses_bounded_frame_without_timestamp_sentinel():
    frame = _frame(5, 8)
    signal_at = frame.loc[0, "close_time"].to_pydatetime()
    frame.loc[1, ["open", "high", "low", "close"]] = [1.000, 1.010, 0.999, 1.005]
    frame.loc[2, ["open", "high", "low", "close"]] = [1.005, 1.070, 1.003, 1.060]
    frame.loc[3, ["open", "high", "low", "close"]] = [1.060, 1.062, 0.970, 0.980]
    plan = {
        "entry_reference": 1.0,
        "entry_zone": [0.995, 1.005],
        "invalid_below": 0.98,
    }
    targets = [
        {"level": 1, "price": 1.04},
        {"level": 2, "price": 1.06},
        {"level": 3, "price": 1.08},
    ]

    replay = v6.kline_multi_target_replay(
        frame,
        signal_at=signal_at,
        plan=plan,
        targets=targets,
    )

    assert replay["highest_tp_hit"] == 2
    assert replay["mfe_pct"] >= 6.0
    assert replay["mae_pct"] <= -2.0
    assert replay["resolution"] == "5M_RANGE_TARGET_DEPTH_R1"
