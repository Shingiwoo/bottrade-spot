import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.indicators import structural_trade_reference
from screener_v33.strategies import check_pullback
from screener_v33.trade_plan import derive_plan_blockers
from screener_v33.trigger_contracts import pump_trigger_contract
from scripts.replay_missed_movers_v3326 import (
    _first_candidate_at,
    _first_ready_at,
    build_adaptive_checkpoints,
    locate_first_expansion,
)
from scripts.validate_quality_cohort_v3326 import (
    negative_rejected,
    positive_pass,
)


def trigger_frame(*, strong: bool) -> pd.DataFrame:
    rows = 30
    closes = np.linspace(1.0, 1.01, rows)
    if strong:
        closes[-1] = 1.03
    else:
        closes[-1] = 1.0105
    base = pd.Timestamp("2026-07-24T00:00:00Z")
    data = []
    for index, close in enumerate(closes):
        open_time = base + pd.to_timedelta(index * 5, unit="min")
        latest = index == rows - 1
        open_price = close * (0.995 if latest else 1.0)
        high = close * (1.001 if latest else 1.002)
        quote_volume = 220.0 if latest and strong else (70.0 if latest else 100.0)
        data.append({
            "open_time": open_time,
            "close_time": open_time + pd.to_timedelta(5, unit="min") - pd.to_timedelta(1, unit="ms"),
            "open": open_price,
            "high": high,
            "low": close * 0.998,
            "close": close,
            "volume": quote_volume,
            "quote_volume": quote_volume,
        })
    return pd.DataFrame(data)


def pullback_features() -> dict:
    return {
        "rsi_1d": 55.0,
        "rsi_4h": 50.0,
        "stoch_1h": 20.0,
        "stoch_15m": 15.0,
        "pullback_trigger": {"confirmed": True, "previous_k": 10.0},
        "hhll_4h": {"structure": "CHOPPY", "score_bonus": 0.0},
        "quote_volume": 5_000_000.0,
        "ema_4h": {"alignment": "FULL_BULL"},
        "volume_4h": {"vol_trend": "DECREASING"},
        "vwap": {"vwap_signal": "PULLBACK_TO_VWAP"},
        "cvd": {"cvd_signal": "NEUTRAL"},
        "obv": {
            "accumulation": False,
            "obv_trend": "BULLISH",
            "divergence": "NONE",
            "obv_signal": "TREND_CONFIRMED",
        },
    }


class Patch3326Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_pump_squeeze_requires_owned_execution_trigger(self):
        record = {
            "schema_version": "3.3.32",
            "watch_lane": "PUMP_SQUEEZE",
        }
        result = pump_trigger_contract(record, trigger_frame(strong=False))
        self.assertFalse(result["passed"])
        self.assertNotEqual(result["reason"], "PUMP_TRIGGER_CONTRACT_UNCHANGED")

    def test_pump_squeeze_accepts_fresh_break_with_volume(self):
        record = {
            "schema_version": "3.3.32",
            "watch_lane": "PUMP_SQUEEZE",
        }
        result = pump_trigger_contract(record, trigger_frame(strong=True))
        self.assertTrue(result["passed"])
        self.assertTrue(result["evidence"]["micro_break"])
        self.assertTrue(result["evidence"]["volume_pass"])

    def test_fast_reload_keeps_strong_pattern_path(self):
        record = {
            "schema_version": "3.3.32",
            "watch_lane": "FAST_RELOAD",
            "fast_reload": {
                "detected": True,
                "volume_acceleration": 2.2,
            },
        }
        result = pump_trigger_contract(record, trigger_frame(strong=True))
        self.assertTrue(result["passed"])
        self.assertTrue(result["evidence"]["pattern_pass"])

    def test_choppy_decreasing_pullback_is_risk_not_ready(self):
        result = check_pullback(pullback_features())
        self.assertTrue(result["eligible"])
        self.assertEqual(result["status"], "WAIT_TRIGGER_RISK")
        self.assertIn(
            "CHOPPY_HTF_WITH_DECREASING_VOLUME",
            result["risk_flags"],
        )

    def test_continuation_prefers_local_execution_support(self):
        rows = 80
        base = pd.Timestamp("2026-07-20T00:00:00Z")
        df = pd.DataFrame({
            "open_time": pd.date_range(base, periods=rows, freq="15min"),
            "close_time": pd.date_range(base + pd.to_timedelta(15, unit="min") - pd.to_timedelta(1, unit="ms"), periods=rows, freq="15min"),
            "open": np.linspace(98.5, 99.6, rows),
            "high": np.linspace(98.8, 99.9, rows),
            "low": np.linspace(98.2, 99.3, rows),
            "close": np.linspace(98.6, 99.7, rows),
            "quote_volume": np.full(rows, 100_000.0),
        })
        with (
            patch(
                "screener_v33.indicators.calc_ema_stack",
                side_effect=[
                    {"e21": 96.0, "e50": 94.0},
                    {"e21": 90.0, "e50": 88.0},
                ],
            ),
            patch(
                "screener_v33.indicators.find_swing_lows",
                side_effect=[[], [], [(70, 99.2)]],
            ),
            patch(
                "screener_v33.indicators.find_swing_highs",
                return_value=[(1, 108.0), (2, 112.0)],
            ),
            patch("screener_v33.indicators.calc_atr", return_value=0.5),
        ):
            plan = structural_trade_reference(
                entry=100.0,
                base="TEST",
                df_1h=df,
                df_4h=df,
                df_1d=df,
                df_15m=df,
                mode="CONTINUATION_RECLAIM",
            )
        self.assertEqual(plan["support_tier"], "EXECUTION")
        self.assertEqual(
            plan["invalidation_policy"],
            "LOCAL_CONTINUATION_SUPPORT_WITH_ATR_FLOOR",
        )
        self.assertLessEqual(plan["risk_pct"], plan["risk_cap_pct"])
        self.assertTrue(plan["complete"])

    def test_low_rr_has_explicit_blocker(self):
        blockers = derive_plan_blockers({
            "complete": False,
            "entry_reference": 100.0,
            "entry_zone": [99.7, 100.3],
            "invalid_below": 97.0,
            "targets": [{"price": 103.0}],
            "rr": 1.0,
        })
        self.assertIn("REWARD_RISK_BELOW_MIN", blockers)
        self.assertNotIn("TRADE_PLAN_INCOMPLETE_UNCLASSIFIED", blockers)

    def test_missing_exact_evidence_does_not_clobber_previous_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            sentinel_dir = Path(tmp) / "acceptance_v3326_ZKC_ZAMA"
            sentinel_dir.mkdir()
            sentinel = sentinel_dir / "sentinel.txt"
            sentinel.write_text("keep", encoding="utf-8")
            env = os.environ.copy()
            env["ADMISSION_EVIDENCE_V3326"] = "/missing/evidence.json"
            result = subprocess.run(
                ["bash", str(ROOT / "scripts/replay_zkc_zama_v3326.sh")],
                cwd=tmp,
                env=env,
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 10)
            self.assertTrue(sentinel.is_file())
            self.assertIn("FAIL_ADMISSION_EVIDENCE_FILE_MISSING", result.stderr)

    def test_adaptive_sweep_brackets_first_expansion(self):
        rows = []
        base = pd.Timestamp("2026-07-23T12:00:00Z")
        for index in range(120):
            open_time = base + pd.to_timedelta(index * 5, unit="min")
            close = 1.0 if index < 70 else 1.0 + (index - 69) * 0.0015
            rows.append({
                "open_time": open_time,
                "close_time": open_time + pd.to_timedelta(5, unit="min") - pd.to_timedelta(1, unit="ms"),
                "open": close,
                "high": close * 1.001,
                "low": close * 0.999,
                "close": close,
            })
        frame = pd.DataFrame(rows)
        screenshot_at = pd.Timestamp(frame.iloc[-1]["close_time"])
        expansion = locate_first_expansion(frame, screenshot_at=screenshot_at)
        self.assertTrue(expansion["threshold_reached"])
        checkpoints = build_adaptive_checkpoints(
            expansion,
            history_start=pd.Timestamp(frame.iloc[0]["close_time"]),
            screenshot_at=screenshot_at,
        )
        touch = pd.Timestamp(expansion["first_threshold_touch_at"])
        self.assertGreaterEqual(len(checkpoints), 4)
        self.assertTrue(any(value < touch for value in checkpoints))
        self.assertTrue(any(value >= touch for value in checkpoints))

    def test_adaptive_summary_separates_candidate_and_ready_status(self):
        checkpoints = [{
            "checkpoint": "2026-07-24T00:04:59.999000+00:00",
            "main_diagnostic": {
                "status": "WAIT_TRIGGER",
                "historical_replay": {
                    "status": "PUMP_COMPLETED_BEFORE_READY",
                },
                "canonical_signal": {},
            },
            "pump_diagnostic": {
                "status": "WAIT_TRIGGER",
                "historical_replay": {
                    "status": "READY_SIGNAL",
                },
                "canonical_signal": {
                    "ready_at": "2026-07-24T00:19:59.999000+00:00",
                },
            },
        }]
        self.assertEqual(
            _first_candidate_at(
                checkpoints,
                lane="MAIN",
                statuses={"WAIT_TRIGGER"},
            ),
            "2026-07-24T00:04:59.999000+00:00",
        )
        self.assertEqual(
            _first_ready_at(checkpoints, lane="PUMP"),
            "2026-07-24T00:19:59.999000+00:00",
        )

    def test_quality_cohort_distinguishes_positive_and_negative_controls(self):
        positive = [{
            "status": "READY_SIGNAL",
            "canonical_signal": {
                "before_pump_complete": True,
                "severe_chase": False,
                "replay_outcome": {"outcome": "TARGET_FIRST"},
            },
        }]
        negative = [{"status": "PUMP_COMPLETED_BEFORE_READY"}]
        self.assertTrue(positive_pass(positive))
        self.assertTrue(negative_rejected(negative))
        self.assertFalse(negative_rejected(positive))


if __name__ == "__main__":
    unittest.main()
