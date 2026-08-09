from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from screener_v33.config import CONFIG, VERSION
from screener_v33.forward_high_mover import (
    read_forward_rows,
    summarize_forward_rows,
    update_forward_high_mover_tracker,
)
from screener_v33.leader_rotation import build_leader_rotation_candidates
from screener_v33.premium_retest import assess_premium_retest_confirmation
from screener_v33.pre_pump_structure import evaluate_pre_pump_structure
from screener_v33.signals import revalidate_candidate


def ticker(symbol: str, change: float, volume: float, *, last: float = 1.0, high: float = 1.02):
    return {
        "symbol": symbol,
        "lastPrice": str(last),
        "highPrice": str(high),
        "lowPrice": "0.9",
        "priceChangePercent": str(change),
        "quoteVolume": str(volume),
        "market_universe_eligible": True,
    }


def premium_frame() -> pd.DataFrame:
    rows = []
    start = pd.Timestamp("2026-08-05T00:00:00Z")
    for index in range(30):
        base = 0.96 + index * 0.0015
        rows.append({
            "open": base,
            "high": base + 0.002,
            "low": base - 0.002,
            "close": base + 0.0008,
            "quote_volume": 100.0,
            "close_time": start + pd.to_timedelta(5 * index, unit="min"),
        })
    # Touch with bearish participation.
    rows[26].update({
        "open": 1.004,
        "high": 1.006,
        "low": 0.995,
        "close": 0.998,
        "quote_volume": 260.0,
    })
    # Recovery context, acceptance, then a distinct hold candle.
    rows[27].update({
        "open": 1.000,
        "high": 1.006,
        "low": 0.999,
        "close": 1.004,
        "quote_volume": 90.0,
    })
    rows[28].update({
        "open": 1.004,
        "high": 1.017,
        "low": 1.002,
        "close": 1.015,
        "quote_volume": 130.0,
    })
    rows[29].update({
        "open": 1.014,
        "high": 1.023,
        "low": 1.008,
        "close": 1.021,
        "quote_volume": 190.0,
    })
    return pd.DataFrame(rows)


class Patch3335DiscoveryRetestAuditTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_leader_rotation_includes_early_acceleration_before_top_gainer(self):
        rows = [
            ticker("TOPUSDT", 22.0, 9_000_000),
            ticker("EARLYUSDT", 1.2, 2_000_000, last=1.01, high=1.03),
            ticker("FLATUSDT", 0.1, 8_000_000),
        ]
        persistence = {
            "EARLYUSDT": {
                "consecutive_scans": 2,
                "price_return_since_previous_scan_pct": 0.85,
                "change_acceleration_pp": 0.55,
            }
        }
        old_quotas = CONFIG["LEADER_ROTATION_SOURCE_QUOTAS"]
        try:
            CONFIG["LEADER_ROTATION_SOURCE_QUOTAS"] = {
                "SCAN_ACCELERATION": 1,
                "EARLY_MOMENTUM": 0,
                "TOP_GAINER": 1,
                "VOLUME_ROTATION": 0,
                "NEAR_24H_HIGH": 0,
                "REVERSAL": 0,
            }
            result = build_leader_rotation_candidates(
                rows, persistence, max_candidates=2
            )
        finally:
            CONFIG["LEADER_ROTATION_SOURCE_QUOTAS"] = old_quotas
        symbols = {row["symbol"] for row in result["candidates"]}
        self.assertEqual(symbols, {"EARLYUSDT", "TOPUSDT"})
        early = next(row for row in result["candidates"] if row["symbol"] == "EARLYUSDT")
        self.assertEqual(
            early["_leader_rotation"]["primary_source"],
            "SCAN_ACCELERATION",
        )

    def test_premium_retest_requires_later_hold_candle(self):
        frame = premium_frame()
        pending_frame = frame.copy()
        pending_frame.loc[27, ["open", "high", "low", "close"]] = [
            0.999, 1.001, 0.997, 0.9995
        ]
        pending = assess_premium_retest_confirmation(
            pending_frame.iloc[:-1],
            retest_required=True,
            retest_zone={"bottom": 0.995, "top": 1.000},
        )
        self.assertFalse(pending["passed"])
        self.assertEqual(pending["stage"], "ARMED")

        confirmed = assess_premium_retest_confirmation(
            frame,
            retest_required=True,
            retest_zone={"bottom": 0.995, "top": 1.000},
        )
        self.assertTrue(confirmed["passed"])
        self.assertEqual(confirmed["stage"], "CONFIRMED")
        self.assertTrue(confirmed["higher_low"])
        self.assertTrue(confirmed["sell_volume_contracting"])
        self.assertTrue(confirmed["buy_volume_reacceleration"])

    def test_premium_pre_pump_is_armed_not_ready(self):
        smc = {
            "available": True,
            "execution_readiness_score": 4,
            "ready_direction_gate": {"passed": True},
            "setup_structure": {
                "fresh_bullish_choch_then_bos": True,
                "bias": "BULLISH",
                "last_event": {"direction": "BULLISH", "kind": "BOS", "level": 1.0},
            },
            "internal_execution": {"last_event": {"direction": "BULLISH", "kind": "BOS", "level": 1.0}},
            "dealing_range": {"zone": "PREMIUM"},
        }
        support = {
            "available": True,
            "nearest_support": {"bottom": 0.98, "top": 0.99, "mature": True},
            "nearest_support_candidate": {"bottom": 0.98, "top": 0.99, "mature": True},
            "nearest_resistance": {"bottom": 1.08, "top": 1.09},
            "nearest_resistance_room_pct": 5.88,
            "room_gate_pass": True,
            "support_maturity_gate_pass": True,
        }
        result = evaluate_pre_pump_structure(
            current_price=1.02,
            features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}},
            smc=smc,
            support_resistance=support,
        )
        self.assertEqual(result["status"], "ARMED")
        self.assertIn("PREMIUM_ZONE_TWO_STAGE_RETEST_REQUIRED", result["blockers"])

    def test_live_pre_pump_null_room_is_fail_closed(self):
        validated = pd.Timestamp("2026-08-05T04:00:00Z")
        frame = premium_frame().copy()
        frame["close_time"] = [
            validated - pd.to_timedelta(5 * (len(frame) - index), unit="min")
            for index in range(len(frame))
        ]
        frame.loc[frame.index[-1], ["open", "high", "low", "close"]] = [
            1.005, 1.015, 1.002, 1.01
        ]
        ticker_row = {
            "symbol": "NULLROOMUSDT",
            "lastPrice": "1.01",
            "bidPrice": "1.0095",
            "askPrice": "1.01",
            "bidQty": "1000",
            "askQty": "1000",
            "closeTime": int(validated.timestamp() * 1000),
            "_market_guard_required": True,
            "exchange_status": "TRADING",
            "is_spot_trading_allowed": True,
            "quote_asset": "USDT",
            "order_types": ["MARKET", "LIMIT"],
        }
        record = {
            "schema_version": "3.3.35",
            "symbol": "NULLROOMUSDT",
            "status": "ARMED",
            "sendable": True,
            "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
            "pre_pump_structure": {"retest_required": True},
            "trade_reference": {
                "entry_zone": [0.99, 1.02],
                "invalid_below": 0.98,
                "entry_reference": 1.0,
                "targets": [{"price": 1.06, "source": "TEST"}],
            },
        }
        snr = {
            "available": True,
            "nearest_support": {"bottom": 0.985, "top": 0.99, "timeframe": "5m"},
            "nearest_support_candidate": {"bottom": 0.985, "top": 0.99, "timeframe": "5m"},
            "support_maturity_gate_pass": True,
            "nearest_resistance": None,
            "nearest_resistance_room_pct": None,
            "room_gate_pass": False,
            "minimum_room_pct": 4.0,
            "by_timeframe": {"5m": {"atr": 0.001}},
        }
        with (
            patch("screener_v33.signals.main_trigger_contract", return_value={
                "passed": True,
                "reason": "PREMIUM_RETEST_TWO_STAGE_CONFIRMED",
                "evidence": {"retest_accepted": True},
            }),
            patch("screener_v33.signals.extract_smc_confluence", return_value={
                "ready_direction_gate": {"passed": True},
            }),
            patch("screener_v33.signals.extract_support_resistance", return_value=snr),
            patch("screener_v33.signals.merge_support_resistance", return_value=dict(snr)),
        ):
            result = revalidate_candidate(
                record,
                ticker_row,
                frame,
                validated,
                "MAIN",
                trigger_interval="5m",
                phase_frame=frame,
            )
        self.assertEqual(result["status"], "WAIT_ROOM_REVALIDATION")
        self.assertFalse(result["sendable"])
        self.assertEqual(
            result["snr_room_block"]["reason"],
            "CANONICAL_ROOM_UNAVAILABLE",
        )

    def test_forward_tracker_measures_watch_before_high_mover(self):
        old_checkpoint = CONFIG["FORWARD_AUDIT_CHECKPOINT_MINUTES"]
        old_horizon = CONFIG["FORWARD_AUDIT_HORIZON_HOURS"]
        try:
            CONFIG["FORWARD_AUDIT_CHECKPOINT_MINUTES"] = 15
            CONFIG["FORWARD_AUDIT_HORIZON_HOURS"] = 0.5
            with tempfile.TemporaryDirectory() as temp:
                state = Path(temp) / "forward.json"
                t0 = pd.Timestamp("2026-08-05T00:00:00Z")
                candidate = [{
                    "symbol": "MOVEUSDT",
                    "status": "WAIT_TRIGGER",
                    "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
                }]
                update_forward_high_mover_tracker(
                    [ticker("MOVEUSDT", 1.0, 2_000_000, last=1.00)],
                    candidate, [], observed_at=t0, path=state,
                )
                update_forward_high_mover_tracker(
                    [ticker("MOVEUSDT", 5.0, 2_000_000, last=1.05)],
                    candidate, [], observed_at=t0 + pd.to_timedelta(15, unit="min"), path=state,
                )
                update_forward_high_mover_tracker(
                    [ticker("MOVEUSDT", 9.0, 2_000_000, last=1.09)],
                    candidate, [], observed_at=t0 + pd.to_timedelta(30, unit="min"), path=state,
                )
                rows = read_forward_rows(state_path=state, include_active=True)
        finally:
            CONFIG["FORWARD_AUDIT_CHECKPOINT_MINUTES"] = old_checkpoint
            CONFIG["FORWARD_AUDIT_HORIZON_HOURS"] = old_horizon
        resolved = [row for row in rows if row.get("status") == "RESOLVED"]
        self.assertTrue(resolved)
        first = min(resolved, key=lambda row: row["checkpoint_at"])
        self.assertEqual(first["classification"], "WATCH_BEFORE_4PCT")
        summary = summarize_forward_rows(rows)
        self.assertGreaterEqual(summary["high_mover_8pct_count"], 1)
        self.assertGreaterEqual(summary["watch_before_4pct_count"], 1)

    def test_shadow_compact_record_excludes_full_arrays(self):
        import importlib.util

        script = Path(__file__).resolve().parents[1] / "scripts" / "shadow_acceptance_v3335.py"
        spec = importlib.util.spec_from_file_location("shadow3335", script)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        compact = module.compact_run_record({
            "started_at": "a",
            "completed_at": "b",
            "exit_code": 0,
            "candidate_funnel": {"candidate_total": 1},
            "main_sendable": [{"huge": True}],
            "ready": [{"huge": True}],
            "metrics": {"forward_high_mover": {"active_count": 10}},
        })
        self.assertNotIn("main_sendable", compact)
        self.assertNotIn("ready", compact)
        self.assertEqual(compact["forward_high_mover"]["active_count"], 10)


if __name__ == "__main__":
    unittest.main()
