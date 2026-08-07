import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.admission import MainAdmissionPolicy
from screener_v33.config import VERSION, EvaluationContext
from screener_v33.production_path import scan_one_symbol_production_path
from screener_v33.signals import revalidate_candidate
from scripts.replay_missed_movers_v3325 import (
    NON_SPOT_SCREENSHOT,
    SPOT_CASES,
)
from scripts.validate_zkc_zama_v3325 import validate_case


def frame(closes, *, interval_minutes, start="2026-07-22T00:00:00Z"):
    base = pd.Timestamp(start)
    rows = []
    for index, close in enumerate(closes):
        open_time = base + pd.to_timedelta(
            index * interval_minutes,
            unit="min",
        )
        rows.append({
            "open_time": open_time,
            "close_time": (
                open_time
                + pd.to_timedelta(interval_minutes, unit="min")
                - pd.to_timedelta(1, unit="ms")
            ),
            "open": close * 0.995,
            "high": close * 1.003,
            "low": close * 0.997,
            "close": close,
            "volume": 100.0,
            "quote_volume": 100.0,
            "trades": 10,
            "taker_buy_base": 60.0,
            "taker_buy_quote": 60.0,
            "ignore": 0,
        })
    return pd.DataFrame(rows)


def recovery_record():
    return {
        "schema_version": "3.3.32",
        "symbol": "MITOUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": "PULLBACK",
        "ema_4h": {"alignment": "FULL_BULL"},
        "hhll_4h": {"structure": "ACCUMULATION"},
        "pullback_trigger": {"confirmed": False},
        "trade_reference": {
            "complete": True,
            "entry_reference": 1.001,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.96,
            "targets": [{"price": 1.05, "source": "SWING_HIGH_4H"}],
            "risk_pct": 4.0959,
            "tp1_pct": 4.895,
            "rr": 1.2,
        },
    }


class Patch3325Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_mito_recovery_reclaim_can_override_post_pump_retrace(self):
        trigger = frame(
            [1.0] * 18 + [0.985, 0.99, 1.001],
            interval_minutes=5,
        )
        phase = frame(
            [0.9] * 20 + [1.0, 1.1, 1.15] + [1.0] * 8,
            interval_minutes=15,
        )
        result = revalidate_candidate(
            recovery_record(),
            {
                "lastPrice": "1.001",
                "bidPrice": "1.0005",
                "askPrice": "1.001",
            },
            trigger,
            pd.Timestamp("2026-07-22T08:00:00Z"),
            "MAIN",
            trigger_interval="5m",
            phase_frame=phase,
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        recovery = result["revalidation"]["pullback_recovery_reclaim"]
        self.assertTrue(recovery["passed"])
        self.assertEqual(
            recovery["strategy_trigger_reason"],
            "PULLBACK_5M_EMA13_RECLAIM",
        )

    def test_recovery_reclaim_is_not_global_post_pump_bypass(self):
        record = recovery_record()
        record["hhll_4h"] = {"structure": "CHOPPY"}
        trigger = frame(
            [1.0] * 18 + [0.985, 0.99, 1.001],
            interval_minutes=5,
        )
        phase = frame(
            [0.9] * 20 + [1.0, 1.1, 1.15] + [1.0] * 8,
            interval_minutes=15,
        )
        result = revalidate_candidate(
            record,
            {
                "lastPrice": "1.001",
                "bidPrice": "1.0005",
                "askPrice": "1.001",
            },
            trigger,
            pd.Timestamp("2026-07-22T08:00:00Z"),
            "MAIN",
            trigger_interval="5m",
            phase_frame=phase,
        )
        self.assertEqual(result["status"], "POST_PUMP_RETRACE")
        self.assertFalse(
            result["revalidation"]["pullback_recovery_reclaim"]["passed"]
        )

    @patch("screener_v33.production_path.analyze_coin")
    @patch("screener_v33.production_path.augment_snapshot_for_main")
    @patch("screener_v33.production_path.analyze_pump_watch")
    @patch("screener_v33.production_path.load_symbol_snapshot")
    def test_zama_can_emit_non_production_main_diagnostic_after_pump_reject(
        self,
        load_snapshot,
        analyze_pump,
        augment_snapshot,
        analyze_main,
    ):
        load_snapshot.return_value = object()
        augment_snapshot.return_value = (object(), ["15m"])
        analyze_pump.return_value = None
        analyze_main.return_value = {
            "schema_version": "3.3.32",
            "symbol": "ZAMAUSDT",
            "diagnostic_only": True,
            "status": "NO_CANDIDATE_AT_CHECKPOINT",
            "best_mode": "NONE",
            "failed_stage": "LANE_ELIGIBILITY_GATE",
            "blockers": ["CONTINUATION_MICRO_LH_NOT_RECLAIMED"],
        }
        policy = MainAdmissionPolicy(
            market_total=1,
            market_eligible=1,
            core_threshold_usdt=750_000,
            promotion_threshold_usdt=250_000,
            core_eligible=0,
            core_admitted=0,
            core_truncated=0,
            rejected_liquidity=1,
            core_symbols=(),
        )
        result = scan_one_symbol_production_path(
            client=object(),
            symbol="ZAMAUSDT",
            context=EvaluationContext(
                as_of=pd.Timestamp("2026-07-23T07:00:00Z"),
                historical=True,
            ),
            admission_policy=policy,
            core_admitted=False,
            ticker_override={
                "symbol": "ZAMAUSDT",
                "lastPrice": "0.05",
                "priceChangePercent": "3",
                "quoteVolume": "100000",
                "count": "500",
            },
            diagnostic_main_on_rejection=True,
        )
        self.assertIsNone(result["main_record"])
        self.assertIsNotNone(result["diagnostic_main_record"])
        self.assertTrue(
            result["production_path"]["diagnostic_main_evaluated"]
        )
        admission = analyze_main.call_args.kwargs["admission"]
        self.assertEqual(
            admission["source"],
            "DIAGNOSTIC_MAIN_AFTER_PROMOTION_REJECT",
        )
        self.assertFalse(admission["production_eligible"])

    def test_zama_validator_surfaces_diagnostic_continuation(self):
        record = {
            "checkpoint": "2026-07-23T07:14:59Z",
            "selected_source_lane": "MAIN_DIAGNOSTIC",
            "status": "WAIT_TRIGGER",
            "best_mode": "CONTINUATION_RECLAIM",
            "score": 72.0,
            "blocked_trade_plan_invariant": {"ok": True},
            "ready_signal_produced": False,
        }
        lines = validate_case({
            "symbol": "ZAMAUSDT",
            "peak_at": "2026-07-23T09:00:00Z",
            "records": [record],
        })
        self.assertTrue(any(
            line.startswith("PASS_ZAMA_DIAGNOSTIC_MAIN_CONTINUATION=")
            for line in lines
        ))
        self.assertTrue(any(
            line.startswith("FAIL_ZAMA_CONTINUATION_HIGHEST_PROGRESS=")
            for line in lines
        ))

    def test_screenshot_cohort_separates_spot_and_alpha_scope(self):
        self.assertEqual(len(SPOT_CASES), 9)
        self.assertEqual(len(NON_SPOT_SCREENSHOT), 7)
        self.assertIn("PUMPUSDT", SPOT_CASES)
        self.assertIn("GUNUSDT", SPOT_CASES)
        self.assertIn("LABUSDT", NON_SPOT_SCREENSHOT)
        self.assertNotIn("LABUSDT", SPOT_CASES)


if __name__ == "__main__":
    unittest.main()
