from __future__ import annotations

import unittest
import numpy as np
import pandas as pd

from screener_v33.admission import MainAdmissionPolicy, evaluate_pump_to_main_promotion
from screener_v33.indicators import structural_trade_reference
from screener_v33.support_resistance import recompute_support_resistance
from screener_v33.spot_v4.multi_strategy_paper import (
    STRATEGY_EXECUTION_POLICIES,
    build_macro_scalp_execution_plan,
)
from screener_v33.spot_v4.promotion import _room_valid


def frame(n=100, start=100.0, step=0.03, freq="1h"):
    times = pd.date_range("2026-09-01", periods=n, freq=freq, tz="UTC")
    close = np.array([start + i * step for i in range(n)], dtype=float)
    return pd.DataFrame({
        "open_time": times,
        "close_time": times + pd.to_timedelta(pd.Timedelta(freq)) - pd.to_timedelta(1, unit="ms"),
        "open": close - 0.01,
        "high": close + 0.06,
        "low": close - 0.06,
        "close": close,
        "volume": np.full(n, 1000.0),
        "quote_volume": np.full(n, 100000.0),
    })


def zones(res_bottom=10.2, res_top=10.3):
    return {
        "15m": {
            "atr": 0.05,
            "zones": [
                {
                    "state": "ACTIVE", "direction": "SUPPORT", "maturity_pass": True,
                    "bottom": 9.5, "top": 9.7, "strength_score": 20.0,
                    "timeframe": "15m", "base_price": 9.6,
                },
                {
                    "state": "ACTIVE", "direction": "RESISTANCE", "maturity_pass": True,
                    "bottom": res_bottom, "top": res_top, "strength_score": 20.0,
                    "timeframe": "15m", "base_price": (res_bottom + res_top) / 2.0,
                },
            ],
        }
    }


class TP1RoomDecouplingV1Tests(unittest.TestCase):
    def test_low_resistance_room_is_diagnostic_not_hard_gate(self):
        sr = recompute_support_resistance(zones(), entry_reference=10.0)
        self.assertAlmostEqual(sr["nearest_resistance_room_pct"], 2.0, places=6)
        self.assertFalse(sr["room_threshold_pass"])
        self.assertTrue(sr["room_gate_pass"])
        self.assertFalse(sr["room_distance_hard_gate"])
        self.assertEqual(sr["room_gate_policy"], "INSIDE_ACTIVE_RESISTANCE_ONLY")

    def test_inside_active_resistance_remains_hard_block(self):
        sr = recompute_support_resistance(zones(), entry_reference=10.25)
        self.assertTrue(sr["inside_active_resistance"])
        self.assertFalse(sr["room_gate_pass"])
        self.assertEqual(sr["room_gate_policy"], "INSIDE_ACTIVE_RESISTANCE_ONLY")

    def test_structural_trade_reference_keeps_tp1_min_4_without_room4_gate(self):
        f1 = frame(freq="1h")
        f4 = frame(freq="4h")
        fd = frame(freq="1d")
        sr = {
            "available": True,
            "nearest_support": {
                "base_price": 9.9, "bottom": 9.85, "top": 9.95,
                "timeframe": "15m", "maturity_pass": True,
            },
            "nearest_resistance": {
                "bottom": 10.1, "top": 10.2, "timeframe": "15m", "zone_id": "15m:R",
            },
            "nearest_resistance_room_pct": 1.0,
            "room_gate_pass": True,
            "room_threshold_pass": False,
            "inside_active_resistance": False,
            "structural_invalid": 9.8,
            "by_timeframe": {"15m": {"atr": 0.05}},
        }
        plan = structural_trade_reference(
            entry=10.0, base="TEST", df_1h=f1, df_4h=f4, df_1d=fd,
            df_15m=f1.tail(60), mode="PULLBACK", support_resistance=sr,
        )
        self.assertNotIn("NEAREST_RESISTANCE_ROOM_BELOW_MIN", plan["plan_blockers"])
        self.assertNotIn("INSIDE_ACTIVE_RESISTANCE", plan["plan_blockers"])
        self.assertGreaterEqual(plan["tp1_pct"] + 1e-9, 4.0)
        self.assertFalse(plan["room_distance_hard_gate"])
        self.assertTrue(plan["nearest_resistance_before_tp1"])
        self.assertTrue(plan["complete"], plan["plan_blockers"])

    def test_structural_trade_reference_blocks_inside_resistance(self):
        f1 = frame(freq="1h")
        f4 = frame(freq="4h")
        fd = frame(freq="1d")
        sr = {
            "available": True,
            "nearest_support": {
                "base_price": 9.9, "bottom": 9.85, "top": 9.95,
                "timeframe": "15m", "maturity_pass": True,
            },
            "nearest_resistance": {"bottom": 9.99, "top": 10.05, "timeframe": "15m"},
            "nearest_resistance_room_pct": 0.0,
            "room_gate_pass": False,
            "inside_active_resistance": True,
            "structural_invalid": 9.8,
            "by_timeframe": {"15m": {"atr": 0.05}},
        }
        plan = structural_trade_reference(
            entry=10.0, base="TEST", df_1h=f1, df_4h=f4, df_1d=fd,
            df_15m=f1.tail(60), mode="PULLBACK", support_resistance=sr,
        )
        self.assertIn("INSIDE_ACTIVE_RESISTANCE", plan["plan_blockers"])
        self.assertFalse(plan["complete"])

    def _macro_geometry(self, *, inside=False, room=1.0):
        return {
            "entry": 10.0,
            "fresh_structural_invalid": 9.8,
            "fresh_local_chase_pct": 0.5,
            "market_guard_pass": True,
            "smc_direction_pass": True,
            "trigger_frame_freshness": {"passed": True},
            "setup_frame_freshness": {"passed": True},
            "smc": {
                "setup_structure": {
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_choch": {"level": 9.7},
                    "bullish_bos_after_choch": {"level": 9.8},
                }
            },
            "support_resistance": {
                "structural_invalid": 9.8,
                "support_maturity_gate_pass": True,
                "nearest_resistance": {"bottom": 10.1, "top": 10.2},
                "nearest_resistance_room_pct": room,
                "inside_active_resistance": inside,
            },
        }

    def test_macro_scalp_tp1_min_is_4_and_low_room_does_not_block(self):
        self.assertEqual(STRATEGY_EXECUTION_POLICIES["MACRO_SCALP_V1"]["min_tp1_edge_pct"], 4.0)
        plan = build_macro_scalp_execution_plan(self._macro_geometry())
        self.assertEqual(plan["state"], "MACRO_SCALP_POLICY_READY", plan["failures"])
        self.assertGreaterEqual(plan["required_tp1_edge_pct"] + 1e-9, 4.0)
        self.assertAlmostEqual((plan["tp1"] / plan["entry_reference"] - 1) * 100.0, 4.0, places=6)
        self.assertNotIn("SCALP_ROOM_BELOW_REQUIRED_TP1", plan["failures"])
        self.assertNotIn("SCALP_ROOM_UNAVAILABLE", plan["failures"])
        self.assertFalse(plan["room_distance_hard_gate"])
        self.assertTrue(plan["nearest_resistance_before_tp1"])

    def test_macro_scalp_inside_resistance_still_blocks(self):
        plan = build_macro_scalp_execution_plan(self._macro_geometry(inside=True, room=0.0))
        self.assertIn("SCALP_INSIDE_ACTIVE_RESISTANCE", plan["failures"])
        self.assertEqual(plan["state"], "MACRO_SCALP_POLICY_BLOCKED")

    def test_admission_four_percent_is_tp1_distance_not_resistance_room(self):
        policy = MainAdmissionPolicy(1, 1, 0.0, 1.0, 1, 1, 0, 0, ("TESTUSDT",))
        ticker = {
            "symbol": "TESTUSDT", "quoteVolume": "1000000", "count": "1000",
            "bidPrice": "9.99", "askPrice": "10.00", "lastPrice": "10.0",
            "priceChangePercent": "1",
        }
        base = {
            "sendable": True, "status": "WAIT_TRIGGER", "watch_lane": "FAST_RELOAD",
            "entry_reference": 10.0, "entry_zone": [9.9, 10.05], "invalid_below": 9.5,
        }
        fail = dict(base, targets=[{"price": 10.399}])
        result_fail = evaluate_pump_to_main_promotion(ticker, fail, policy)
        self.assertIn("PROMOTION_TP1_BELOW_MINIMUM", result_fail["reasons"])
        ok = dict(base, targets=[{"price": 10.4}])
        result_ok = evaluate_pump_to_main_promotion(ticker, ok, policy)
        self.assertNotIn("PROMOTION_TP1_BELOW_MINIMUM", result_ok["reasons"])
        self.assertAlmostEqual(result_ok["admission"]["promotion_tp1_distance_pct"], 4.0, places=6)

    def test_promotion_low_legacy_room_false_is_not_safety_block(self):
        row = {
            "support_resistance": {
                "room_gate_pass": False,
                "nearest_resistance_room_pct": 1.0,
                "inside_active_resistance": False,
            },
            "research_plan": {"failures": ["NEAREST_RESISTANCE_ROOM_BELOW_MIN"]},
        }
        self.assertTrue(_room_valid(row))
        row["support_resistance"]["inside_active_resistance"] = True
        self.assertFalse(_room_valid(row))


if __name__ == "__main__":
    unittest.main()
