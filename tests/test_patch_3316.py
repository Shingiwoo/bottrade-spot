import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.historical import _stop_recovery_proof
from screener_v33.indicators import (
    detect_continuation_reclaim,
    structural_trade_reference,
)
from screener_v33.signals import trigger_interval_for_record


def frame(rows: int, start: float, step: float) -> pd.DataFrame:
    close = np.array(
        [start + step * i for i in range(rows)],
        dtype=float,
    )
    return pd.DataFrame({
        "open_time": pd.date_range(
            "2026-07-20T00:00:00Z",
            periods=rows,
            freq="15min",
        ),
        "open": close - 0.0001,
        "high": close + 0.0003,
        "low": close - 0.0003,
        "close": close,
        "volume": np.full(rows, 1000.0),
        "quote_volume": np.full(rows, 100000.0),
        "close_time": pd.date_range(
            "2026-07-20T00:14:59.999Z",
            periods=rows,
            freq="15min",
        ),
    })


class Patch3316Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_pullback_prefers_htf_support_and_atr_floor(self):
        dummy = frame(80, 100.0, 0.01)
        with (
            patch(
                "screener_v33.indicators.calc_ema_stack",
                side_effect=[
                    {
                        "e21": 99.5,
                        "e50": 99.0,
                    },
                    {
                        "e21": 97.0,
                        "e50": 95.0,
                    },
                ],
            ),
            patch(
                "screener_v33.indicators.find_swing_lows",
                return_value=[],
            ),
            patch(
                "screener_v33.indicators.find_swing_highs",
                return_value=[(1, 106.0), (2, 110.0)],
            ),
            patch(
                "screener_v33.indicators.calc_atr",
                return_value=2.0,
            ),
        ):
            plan = structural_trade_reference(
                entry=100.0,
                base="TEST",
                df_1h=dummy,
                df_4h=dummy,
                df_1d=dummy,
                mode="PULLBACK",
            )

        self.assertEqual(plan["support_reference"], 97.0)
        self.assertEqual(plan["support_tier"], "HTF")
        self.assertLessEqual(plan["invalid_below"], 98.0)
        self.assertGreaterEqual(
            plan["invalidation_atr_multiple"],
            1.0,
        )
        self.assertTrue(plan["complete"])
        self.assertGreaterEqual(plan["tp1_pct"], 4.0)
        self.assertGreaterEqual(plan["rr"], 2.0)

    def test_continuation_reclaim_detects_ema13_hold_hl(self):
        df15 = frame(80, 1.0, 0.001)
        # Create a lower prior window and a stronger recent HL.
        df15.loc[68:73, "low"] = [
            1.060, 1.061, 1.062, 1.063, 1.064, 1.065
        ]
        df15.loc[74:79, "low"] = [
            1.067, 1.068, 1.069, 1.070, 1.071, 1.072
        ]
        df15.loc[74:78, "high"] = [
            1.075, 1.076, 1.077, 1.078, 1.079
        ]
        df15.loc[79, "close"] = 1.081
        df15.loc[79, "high"] = 1.082
        # Prior bearish volume is larger than recent bearish volume.
        df15.loc[68:73, "open"] = df15.loc[68:73, "close"] + 0.001
        df15.loc[68:73, "quote_volume"] = 200000
        df15.loc[74:79, "open"] = df15.loc[74:79, "close"] - 0.001
        df15.loc[74:79, "quote_volume"] = 100000

        df1h = frame(80, 1.0, 0.001)
        df1h.loc[:, "high"] = 1.20

        result = detect_continuation_reclaim(
            df_15m=df15,
            df_1h=df1h,
            htf_structure="ACCUMULATION",
            htf_alignment="FULL_BULL",
            phase={
                "available": True,
                "episode_active": True,
                "phase": "ACTIVE_CONTINUATION",
                "recent_peak": 1.20,
                "bars_since_peak": 4,
                "drawdown_from_peak_pct": 2.0,
            },
        )
        self.assertTrue(result["detected"])
        self.assertEqual(result["status"], "READY_CANDIDATE")
        self.assertTrue(result["reclaimed"])
        self.assertTrue(result["higher_low"])
        self.assertGreaterEqual(
            result["ema13_hold_count"],
            result["ema13_hold_required"],
        )
        self.assertGreaterEqual(
            result["room_to_recent_high_pct"],
            4.0,
        )

    def test_continuation_reclaim_rejects_extension(self):
        df15 = frame(80, 1.0, 0.0001)
        df15.loc[79, "close"] = 1.20
        df15.loc[79, "high"] = 1.21
        df1h = frame(80, 1.0, 0.001)
        df1h.loc[:, "high"] = 1.30

        result = detect_continuation_reclaim(
            df_15m=df15,
            df_1h=df1h,
            htf_structure="UPTREND",
            htf_alignment="FULL_BULL",
        )
        self.assertFalse(result["detected"])
        self.assertIn("SEVERE_EXTENSION", result["blockers"])

    def test_continuation_uses_5m_trigger(self):
        interval = trigger_interval_for_record(
            {"best_mode": "CONTINUATION_RECLAIM"},
            "MAIN",
        )
        self.assertEqual(interval, "5m")

    def test_stop_first_then_target_is_forensic_only(self):
        ready = pd.Timestamp("2026-07-22T04:31:00Z")
        rows = pd.DataFrame({
            "open_time": [
                ready,
                ready + pd.to_timedelta(1, unit="min"),
                ready + pd.to_timedelta(2, unit="min"),
            ],
            "close_time": [
                ready + pd.to_timedelta(59, unit="s"),
                ready + pd.to_timedelta(119, unit="s"),
                ready + pd.to_timedelta(179, unit="s"),
            ],
            "high": [100.5, 101.0, 105.0],
            "low": [99.5, 97.0, 100.0],
        })
        outcome = {
            "outcome": "STOP_FIRST",
            "event_time": (
                ready + pd.to_timedelta(119, unit="s")
            ).isoformat(),
        }
        proof = _stop_recovery_proof(
            future_1m=rows,
            outcome=outcome,
            target_price=104.0,
        )
        self.assertTrue(proof["stop_then_target"])
        self.assertIsNotNone(proof["target_after_stop_time"])
        self.assertEqual(outcome["outcome"], "STOP_FIRST")


if __name__ == "__main__":
    unittest.main()
