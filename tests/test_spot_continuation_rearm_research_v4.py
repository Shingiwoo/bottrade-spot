from __future__ import annotations

import importlib.util
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_continuation_rearm_research_v4.py"
spec = importlib.util.spec_from_file_location("spot_continuation_rearm_research_v4", SCRIPT)
assert spec and spec.loader
v4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v4)


def _frame(start: datetime, closes: list[float], lows: list[float] | None = None, highs: list[float] | None = None):
    lows = lows or [x * 0.99 for x in closes]
    highs = highs or [x * 1.01 for x in closes]
    rows = []
    for i, close in enumerate(closes):
        open_time = pd.Timestamp(start) + pd.to_timedelta(i * 5, unit="min")
        close_time = open_time + pd.to_timedelta(5, unit="min") - pd.to_timedelta(1, unit="ms")
        rows.append({
            "open_time": open_time,
            "close_time": close_time,
            "open": close * 0.995,
            "high": highs[i],
            "low": lows[i],
            "close": close,
            "volume": 100.0 + i,
            "quote_volume": 1000.0 + i,
            "taker_buy_quote": 600.0 + i,
        })
    return pd.DataFrame(rows)


def test_classify_vol_anomaly_is_unsupported_by_design():
    result = v4.classify_unsupported_mode({"best_mode": "VOL_ANOMALY"}, "MAIN")
    assert result["class"] == "UNSUPPORTED_BY_DESIGN"
    assert result["reason"] == "VOL_ANOMALY_HAS_NO_EXECUTION_TRIGGER"


def test_classify_unknown_with_single_continuation_evidence_is_reconstructable():
    record = {
        "best_mode": "NONE",
        "feature_snapshot": {"continuation_reclaim": {"micro_lh": 1.02, "status": "WAIT_TRIGGER"}},
    }
    result = v4.classify_unsupported_mode(record, "MAIN")
    assert result["class"] == "RECONSTRUCTABLE_CONTINUATION"
    assert result["mode"] == "CONTINUATION_RECLAIM"


def test_classify_unknown_without_owner_is_insufficient():
    result = v4.classify_unsupported_mode({"best_mode": "NONE"}, "MAIN")
    assert result["class"] == "INSUFFICIENT_MODE_EVIDENCE"


def test_classify_multiple_candidate_modes_remains_fail_closed():
    record = {
        "best_mode": "NONE",
        "feature_snapshot": {
            "continuation_reclaim": {"micro_lh": 1.02},
            "initial_impulse_15m": {"trigger_reference": 1.01},
        },
    }
    result = v4.classify_unsupported_mode(record, "MAIN")
    assert result["class"] == "INSUFFICIENT_MODE_EVIDENCE"
    assert result["reason"] == "MULTIPLE_REARM_MODE_CANDIDATES"


def test_old_invalidation_touch_is_diagnostic():
    start = datetime(2026, 8, 5, 10, 0, tzinfo=UTC)
    frame = _frame(start, [1.0, 1.01, 1.02], lows=[0.99, 0.94, 1.0])
    result = v4._old_invalidation_touch(
        frame,
        start,
        frame.iloc[-1]["close_time"].to_pydatetime(),
        0.95,
    )
    assert result["touched"] is True
    assert result["reason"] == "OLD_STRUCTURAL_INVALIDATION_TOUCHED"


def test_trigger_scan_does_not_use_old_invalidation_as_hard_stop():
    start = datetime(2026, 8, 5, 10, 0, tzinfo=UTC)
    frame = _frame(start, [1.0, 1.01, 1.03], lows=[0.99, 0.94, 1.0])

    def contract(record, history):
        return {
            "passed": len(history) >= 3,
            "reason": "TEST_TRIGGER",
            "evidence": {"latest_close": float(history["close"].iloc[-1])},
        }

    result = v4._trigger_contract_scan(
        frame=frame,
        candidate_at=start,
        wait_until=frame.iloc[-1]["close_time"].to_pydatetime(),
        record={},
        contract_fn=contract,
    )
    assert result["state"] == "TRIGGER_CONFIRMED"


def test_fresh_local_reference_prefers_trigger_time_micro_high():
    start = datetime(2026, 8, 5, 10, 0, tzinfo=UTC)
    frame = _frame(start, [1.0, 1.01, 1.02, 1.05], highs=[1.01, 1.02, 1.03, 1.06])

    def calc_ema(series, period):
        return pd.Series([0.99, 1.0, 1.01, 1.02])

    result = v4._fresh_local_reference(
        mode="PRE_PUMP_STRUCTURE_ARMED",
        contract={"evidence": {"latest_close": 1.05, "trigger_reference": 0.95}},
        history=frame,
        config={"PRE_PUMP_TRIGGER_MICRO_LOOKBACK": 3, "EMA_FAST": 13},
        calc_ema=calc_ema,
    )
    assert result["source"] == "TRIGGER_TIME_PRIOR_MICRO_HIGH"
    assert abs(result["reference"] - 1.03) < 1e-9
    assert result["legacy_reference"] == 0.95


def test_fresh_local_reference_pullback_can_use_ema13():
    start = datetime(2026, 8, 5, 10, 0, tzinfo=UTC)
    frame = _frame(start, [1.0, 1.01, 1.02, 1.03])

    def calc_ema(series, period):
        return pd.Series([0.99, 1.0, 1.01, 1.015])

    result = v4._fresh_local_reference(
        mode="PULLBACK",
        contract={"evidence": {"latest_close": 1.03, "ema_reclaim": True}},
        history=frame,
        config={"EMA_FAST": 13},
        calc_ema=calc_ema,
    )
    assert result["source"] == "TRIGGER_TIME_EMA13"
    assert abs(result["reference"] - 1.015) < 1e-9


def test_room_state_open_when_no_active_resistance():
    assert v4._room_state({"room_gate_pass": True, "nearest_resistance": None}) == "OPEN_ROOM_NO_ACTIVE_RESISTANCE"


def test_room_state_fail_when_gate_fails():
    assert v4._room_state({"room_gate_pass": False, "nearest_resistance": {"bottom": 1.1}}) == "FAIL"


def test_synth_context_record_recomputes_1h_and_4h():
    frame = _frame(datetime(2026, 8, 1, tzinfo=UTC), [1.0, 1.01, 1.02, 1.03])
    frames = {"1h": frame, "4h": frame}

    def ema_stack(x):
        return {"alignment": "FULL_BULL"}

    def hhll(x):
        return {"structure": "UPTREND"}

    result = v4._synth_context_record({"ema_1h": {"alignment": "MIXED"}}, frames, ema_stack, hhll)
    assert result["ema_1h"]["alignment"] == "FULL_BULL"
    assert result["hhll_4h"]["structure"] == "UPTREND"


def test_chase_limit_uses_existing_config_without_relaxation():
    config = {
        "PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT": 2.5,
        "MAIN_CONTINUATION_EXTENSION_MAX_PCT": 3.0,
        "INITIAL_IMPULSE_EXTENSION_MAX_PCT": 3.0,
    }
    assert v4._chase_limit("PRE_PUMP_STRUCTURE_ARMED", "MAIN", config, {}) == 2.5
    assert v4._chase_limit("CONTINUATION_RECLAIM", "MAIN", config, {}) == 3.0


def test_mode_for_scan_preserves_fail_closed_unsupported_design():
    mode, classification = v4._mode_for_scan({"best_mode": "VOL_ANOMALY"}, "MAIN")
    assert mode is None
    assert classification["class"] == "UNSUPPORTED_BY_DESIGN"


def test_build_trigger_time_geometry_uses_fresh_snr_invalid_not_candidate_invalid(monkeypatch):
    start = datetime(2026, 8, 5, 10, 0, tzinfo=UTC)
    frame = _frame(start, [1.0 + i * 0.001 for i in range(20)])

    class Client:
        def get_klines(self, symbol, tf, limit, as_of=None):
            return frame.copy()

    def fake_snr(frames, entry_reference=None):
        return {
            "room_gate_pass": True,
            "nearest_resistance": None,
            "nearest_resistance_room_pct": None,
            "support_maturity_gate_pass": True,
            "structural_invalid": 0.99,
        }

    def fake_smc(record, execution, setup):
        return {"ready_direction_gate": {"passed": True}}

    def fake_fresh(frame, interval, as_of):
        return {"passed": True, "reason": "FRESH_CLOSED_CANDLE"}

    def calc_ema(series, period):
        return pd.Series([0.995 + i * 0.001 for i in range(len(series))])

    core = {
        "CONFIG": {
            "PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT": 2.5,
            "MAIN_MODE_RISK_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 4.0},
            "MAIN_MODE_TP1_MAX_PCT": {"PRE_PUMP_STRUCTURE_ARMED": 15.0},
            "PUMP_TP1_MIN_PCT": 4.0,
            "PUMP_MIN_RR": 2.0,
            "TP1_MAX_PCT": 12.0,
            "ENTRY_ZONE_PCT": 0.30,
            "PRE_PUMP_TRIGGER_MICRO_LOOKBACK": 5,
            "EMA_FAST": 13,
        },
        "calc_ema": calc_ema,
        "calc_ema_stack": lambda f: {"alignment": "FULL_BULL"},
        "detect_hhll": lambda f: {"structure": "UPTREND"},
        "extract_support_resistance": fake_snr,
        "extract_smc_confluence": fake_smc,
        "evaluate_frame_freshness": fake_fresh,
    }
    trigger = {
        "trigger_at": frame.iloc[-1]["close_time"].isoformat(),
        "trigger_price": 1.019,
        "contract": {"evidence": {"latest_close": 1.019, "trigger_reference": 0.90, "micro_high": 1.018}},
    }
    result = v4.build_trigger_time_geometry(
        client=Client(),
        symbol="TESTUSDT",
        trigger=trigger,
        trigger_interval="5m",
        mode="PRE_PUMP_STRUCTURE_ARMED",
        source="MAIN",
        original_record={"ema_1h": {}, "ema_4h": {}},
        candidate_snapshot={"structural_invalid": 0.80, "market_guard_pass": True},
        core=core,
    )
    assert result["plan"]["invalid_below"] == 0.99
    assert result["fresh_local_reference"]["reference"] > 0.90
    assert result["fresh_local_reference"]["source"].startswith("TRIGGER_TIME_")
    assert result["plan"]["state"] == "COUNTERFACTUAL_READY"


def test_print_compact_contains_v4_contract_lines(capsys):
    v4.print_compact({
        "input_summary": {},
        "unsupported_mode_classification": {},
        "trigger_time_reconstruction": {},
        "ordered_replay": {},
        "tut_positive_control": {},
    })
    out = capsys.readouterr().out
    assert "SPOT_CONTINUATION_REARM_RESEARCH_V4" in out
    assert "GEOMETRY_POLICY=TRIGGER_TIME_POINT_IN_TIME" in out
    assert "READY_CREATION_CHANGED=NO" in out
