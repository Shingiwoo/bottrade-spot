from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "entry_p0_v2",
    ROOT / "research/spot_v4_entry_plan_quality_p0_replay_v2.py",
)
MOD = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MOD)


def _frame(rows):
    base = pd.Timestamp("2026-09-17T17:00:00Z")
    payload = []
    for i, (o, h, l, c, v) in enumerate(rows):
        open_time = base + pd.to_timedelta(i, unit="min")
        payload.append(
            {
                "open_time": open_time,
                "close_time": open_time + pd.to_timedelta(1, unit="min") - pd.to_timedelta(1, unit="ms"),
                "open": o,
                "high": h,
                "low": l,
                "close": c,
                "volume": v,
            }
        )
    return MOD._prepare(pd.DataFrame(payload))


def test_native_internal_pair_requires_fresh_5m_sequence():
    signal = {
        "structure_provenance": {
            "channels": [
                {
                    "channel": "internal_execution",
                    "timeframe": "5m",
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_choch": {"event_at": "2026-09-17T17:14:59.999Z", "level": 0.02004},
                    "bullish_bos_after_choch": {"event_at": "2026-09-17T17:39:59.999Z", "level": 0.02022},
                }
            ]
        }
    }
    pair = MOD._native_internal_pair(signal)
    assert pair is not None
    assert pair[2] < pair[3]


def test_precision_hl_uses_confirmed_5_5_pivots():
    rows = []
    prices = [
        10.0, 10.1, 10.2, 10.4, 10.6, 10.3, 10.1, 9.9, 10.0, 10.2, 10.4,
        10.6, 10.8, 10.7, 10.5, 10.3, 10.2, 10.35, 10.55, 10.75, 10.9,
        10.7, 10.55, 10.45, 10.5, 10.7, 10.9, 11.0, 10.9, 10.8,
    ]
    for value in prices:
        rows.append((value, value + 0.05, value - 0.05, value, 100.0))
    hls = MOD._precision_hls(_frame(rows))
    assert hls
    assert all(float(hls[i].price) > 0 for i in range(len(hls)))


def test_build_plan_never_backdates_entry():
    frame = _frame([(10, 10.1, 9.9, 10.0, 100.0)] * 30)
    cutoff = MOD._ts(frame.iloc[20]["close_time"])
    hl = SimpleNamespace(
        price=9.95,
        time=str(frame.iloc[12]["close_time"]),
        confirmed_at=str(frame.iloc[17]["close_time"]),
    )

    class Client:
        def get_klines_between(self, *args, **kwargs):
            return frame.copy()

    plan = MOD._build_plan_from_hl(
        Client(),
        symbol="TESTUSDT",
        precision_hl=hl,
        frame1=frame,
        execution_after=cutoff,
        archetype="TEST",
    )
    assert plan is not None
    assert MOD._ts(plan["entry_at"]) > cutoff
    assert plan["execution_invalid"] < plan["entry_price"]


def test_safety_contract_has_no_execution_authority():
    assert MOD.SAFETY["execution_effect"] == "NONE"
    assert MOD.SAFETY["ready_mutation"] is False
    assert MOD.SAFETY["paper_execution_mutation"] is False
    assert MOD.SAFETY["live_order_change"] is False
    assert MOD.SAFETY["selection_uses_outcome"] is False
    assert MOD.SAFETY["entry_backdating_allowed"] is False


def test_evaluate_signal_fails_closed_before_outcome_horizon_elapsed():
    signal = {
        "signal_id": "MSP-TEST-INCOMPLETE-HORIZON",
        "symbol": "TESTUSDT",
        "decision_at": "2026-09-18T00:00:00Z",
        "targets": [{"level": 1, "price": 11.0}],
    }

    class NoMarketDataExpected:
        def get_klines_between(self, *args, **kwargs):
            raise AssertionError("market data must not be requested for incomplete horizon")

    row = MOD.evaluate_signal(
        signal,
        NoMarketDataExpected(),
        observed_at=MOD._ts("2026-09-18T23:59:59Z"),
    )
    assert row["integrity"] == "FAIL"
    assert row["errors"] == ["OUTCOME_HORIZON_INCOMPLETE"]
    assert row["closed_candle_guard"] is True


def test_evaluate_signal_horizon_boundary_is_allowed():
    signal = {
        "signal_id": "MSP-TEST-COMPLETE-HORIZON",
        "symbol": "TESTUSDT",
        "decision_at": "2026-09-18T00:00:00Z",
        "targets": [{"level": 1, "price": 11.0}],
    }

    class EmptyMarketData:
        def get_klines_between(self, *args, **kwargs):
            return pd.DataFrame()

    row = MOD.evaluate_signal(
        signal,
        EmptyMarketData(),
        observed_at=MOD._ts("2026-09-19T00:00:00Z"),
    )
    assert row["integrity"] == "FAIL"
    assert row["errors"] == ["KLINE_5M_FRAME_EMPTY"]
