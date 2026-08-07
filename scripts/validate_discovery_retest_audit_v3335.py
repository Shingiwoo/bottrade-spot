#!/usr/bin/env python3
from __future__ import annotations

import tempfile
from pathlib import Path
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from screener_v33.config import CONFIG, VERSION
from screener_v33.forward_high_mover import read_forward_rows, update_forward_high_mover_tracker
from screener_v33.leader_rotation import build_leader_rotation_candidates
from screener_v33.premium_retest import assess_premium_retest_confirmation
from screener_v33.pre_pump_structure import evaluate_pre_pump_structure
from screener_v33.signals import revalidate_candidate


def ticker(symbol: str, change: float, volume: float, last: float = 1.0, high: float = 1.02) -> dict:
    return {
        "symbol": symbol, "lastPrice": str(last), "highPrice": str(high),
        "lowPrice": "0.9", "priceChangePercent": str(change),
        "quoteVolume": str(volume), "market_universe_eligible": True,
    }


def frame() -> pd.DataFrame:
    start = pd.Timestamp("2026-08-05T00:00:00Z")
    rows = []
    for index in range(30):
        base = 0.96 + index * 0.0015
        rows.append({
            "open": base, "high": base + 0.002, "low": base - 0.002,
            "close": base + 0.0008, "quote_volume": 100.0,
            "close_time": start + pd.Timedelta(minutes=5 * index),
        })
    rows[26].update({"open": 1.004, "high": 1.006, "low": 0.995, "close": 0.998, "quote_volume": 260.0})
    rows[27].update({"open": 1.000, "high": 1.006, "low": 0.999, "close": 1.004, "quote_volume": 90.0})
    rows[28].update({"open": 1.004, "high": 1.017, "low": 1.002, "close": 1.015, "quote_volume": 130.0})
    rows[29].update({"open": 1.014, "high": 1.023, "low": 1.008, "close": 1.021, "quote_volume": 190.0})
    return pd.DataFrame(rows)


def validate_leader_rotation() -> None:
    rows = [ticker("TOPUSDT", 22, 9_000_000), ticker("EARLYUSDT", 1.2, 2_000_000, 1.01, 1.03)]
    persistence = {"EARLYUSDT": {"consecutive_scans": 2, "price_return_since_previous_scan_pct": 0.85, "change_acceleration_pp": 0.55}}
    old = CONFIG["LEADER_ROTATION_SOURCE_QUOTAS"]
    try:
        CONFIG["LEADER_ROTATION_SOURCE_QUOTAS"] = {
            "SCAN_ACCELERATION": 1, "EARLY_MOMENTUM": 0, "TOP_GAINER": 1,
            "VOLUME_ROTATION": 0, "NEAR_24H_HIGH": 0, "REVERSAL": 0,
        }
        result = build_leader_rotation_candidates(rows, persistence, max_candidates=2)
    finally:
        CONFIG["LEADER_ROTATION_SOURCE_QUOTAS"] = old
    assert {row["symbol"] for row in result["candidates"]} == {"TOPUSDT", "EARLYUSDT"}
    early = next(row for row in result["candidates"] if row["symbol"] == "EARLYUSDT")
    assert early["_leader_rotation"]["primary_source"] == "SCAN_ACCELERATION"


def validate_retest() -> None:
    full = frame()
    pending = full.copy()
    pending.loc[27, ["open", "high", "low", "close"]] = [0.999, 1.001, 0.997, 0.9995]
    one_candle = assess_premium_retest_confirmation(
        pending.iloc[:-1], retest_required=True,
        retest_zone={"bottom": 0.995, "top": 1.0},
    )
    assert not one_candle["passed"] and one_candle["stage"] == "ARMED"
    confirmed = assess_premium_retest_confirmation(
        full, retest_required=True,
        retest_zone={"bottom": 0.995, "top": 1.0},
    )
    assert confirmed["passed"] and confirmed["stage"] == "CONFIRMED"

    smc = {
        "available": True,
        "execution_readiness_score": 4,
        "ready_direction_gate": {"passed": True},
        "setup_structure": {
            "fresh_bullish_choch_then_bos": True, "bias": "BULLISH",
            "last_event": {"direction": "BULLISH", "kind": "BOS", "level": 1.0},
        },
        "internal_execution": {"last_event": {"direction": "BULLISH", "kind": "BOS", "level": 1.0}},
        "dealing_range": {"zone": "PREMIUM"},
    }
    snr = {
        "available": True,
        "nearest_support": {"bottom": 0.98, "top": 0.99, "maturity_pass": True},
        "nearest_support_candidate": {"bottom": 0.98, "top": 0.99, "maturity_pass": True},
        "nearest_resistance": {"bottom": 1.08, "top": 1.09},
        "nearest_resistance_room_pct": 5.88, "room_gate_pass": True,
        "support_maturity_gate_pass": True,
    }
    pre = evaluate_pre_pump_structure(
        current_price=1.02,
        features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}},
        smc=smc, support_resistance=snr,
    )
    assert pre["status"] == "ARMED"


def validate_null_room() -> None:
    validated = pd.Timestamp("2026-08-05T04:00:00Z")
    candles = frame()
    candles["close_time"] = [validated - pd.Timedelta(minutes=5 * (len(candles) - index)) for index in range(len(candles))]
    candles.loc[candles.index[-1], ["open", "high", "low", "close"]] = [1.005, 1.015, 1.002, 1.01]
    live = {
        "symbol": "NULLROOMUSDT", "lastPrice": "1.01", "bidPrice": "1.0095", "askPrice": "1.01",
        "bidQty": "1000", "askQty": "1000", "closeTime": int(validated.timestamp() * 1000),
        "_market_guard_required": True, "exchange_status": "TRADING",
        "is_spot_trading_allowed": True, "quote_asset": "USDT", "order_types": ["MARKET", "LIMIT"],
    }
    record = {
        "schema_version": VERSION, "symbol": "NULLROOMUSDT", "status": "ARMED", "sendable": True,
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED", "pre_pump_structure": {"retest_required": True},
        "trade_reference": {"entry_zone": [0.99, 1.02], "invalid_below": 0.98, "entry_reference": 1.0, "targets": [{"price": 1.06}]},
    }
    snr = {
        "available": True,
        "nearest_support": {"bottom": 0.985, "top": 0.99, "timeframe": "5m"},
        "nearest_support_candidate": {"bottom": 0.985, "top": 0.99, "timeframe": "5m"},
        "support_maturity_gate_pass": True,
        "nearest_resistance": None, "nearest_resistance_room_pct": None,
        "room_gate_pass": False, "minimum_room_pct": 4.0,
        "by_timeframe": {"5m": {"atr": 0.001}},
    }
    with (
        patch("screener_v33.signals.main_trigger_contract", return_value={"passed": True, "reason": "PREMIUM_RETEST_TWO_STAGE_CONFIRMED", "evidence": {"retest_accepted": True}}),
        patch("screener_v33.signals.extract_smc_confluence", return_value={"ready_direction_gate": {"passed": True}}),
        patch("screener_v33.signals.extract_support_resistance", return_value=snr),
        patch("screener_v33.signals.merge_support_resistance", return_value=dict(snr)),
    ):
        result = revalidate_candidate(record, live, candles, validated, "MAIN", trigger_interval="5m", phase_frame=candles)
    assert result["status"] == "WAIT_ROOM_REVALIDATION"
    assert result["snr_room_block"]["reason"] == "CANONICAL_ROOM_UNAVAILABLE"


def validate_forward_denominator() -> None:
    old_checkpoint = CONFIG["FORWARD_AUDIT_CHECKPOINT_MINUTES"]
    old_horizon = CONFIG["FORWARD_AUDIT_HORIZON_HOURS"]
    try:
        CONFIG["FORWARD_AUDIT_CHECKPOINT_MINUTES"] = 15
        CONFIG["FORWARD_AUDIT_HORIZON_HOURS"] = 0.5
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "forward.json"
            t0 = pd.Timestamp("2026-08-05T00:00:00Z")
            watch = [{"symbol": "MOVEUSDT", "status": "WAIT_TRIGGER", "best_mode": "PRE_PUMP_STRUCTURE_ARMED"}]
            update_forward_high_mover_tracker([ticker("MOVEUSDT", 1, 2_000_000, 1.0)], watch, [], observed_at=t0, path=path)
            update_forward_high_mover_tracker([ticker("MOVEUSDT", 5, 2_000_000, 1.05)], watch, [], observed_at=t0 + pd.Timedelta(minutes=15), path=path)
            update_forward_high_mover_tracker([ticker("MOVEUSDT", 9, 2_000_000, 1.09)], watch, [], observed_at=t0 + pd.Timedelta(minutes=30), path=path)
            rows = read_forward_rows(state_path=path, include_active=True)
    finally:
        CONFIG["FORWARD_AUDIT_CHECKPOINT_MINUTES"] = old_checkpoint
        CONFIG["FORWARD_AUDIT_HORIZON_HOURS"] = old_horizon
    resolved = [row for row in rows if row.get("status") == "RESOLVED"]
    assert resolved and resolved[0]["classification"] == "WATCH_BEFORE_4PCT"


def main() -> int:
    assert VERSION == "3.3.35"
    validate_leader_rotation()
    print("LEADER_ROTATION_EARLY_DISCOVERY=PASS")
    validate_retest()
    print("PREMIUM_ONE_CANDLE_READY=BLOCKED")
    print("PREMIUM_TWO_STAGE_RETEST=PASS")
    validate_null_room()
    print("NULL_ROOM_READY=BLOCKED")
    validate_forward_denominator()
    print("FORWARD_HIGH_MOVER_DENOMINATOR=PASS")
    print("EXECUTOR_ENABLED=NO")
    print("PASS_DISCOVERY_RETEST_AUDIT_V3335")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
