import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import CONFIG, VERSION, EvaluationContext
from screener_v33.engine import (
    partition_main_results,
    save_outputs,
)
from screener_v33.historical import (
    replay_record_to_historical_ready,
)
from screener_v33.indicators import recent_impulse_phase
from screener_v33.trigger_contracts import main_trigger_contract


def frame(
    closes,
    *,
    interval_minutes=5,
    start="2026-07-23T00:00:00Z",
):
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
                + pd.to_timedelta(
                    interval_minutes,
                    unit="min",
                )
                - pd.to_timedelta(1, unit="ms")
            ),
            "open": close * 0.995,
            "high": close * 1.002,
            "low": close * 0.998,
            "close": close,
            "volume": 100.0,
            "quote_volume": 100.0,
            "trades": 10,
            "taker_buy_base": 60.0,
            "taker_buy_quote": 60.0,
            "ignore": 0,
        })
    return pd.DataFrame(rows)


class Patch3322Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_pullback_trigger_uses_5m(self):
        self.assertEqual(
            CONFIG["TRIGGER_INTERVALS_MAIN"]["PULLBACK"],
            "5m",
        )

    def test_mito_dual_trigger_accepts_5m_ema_reclaim(self):
        closes = [1.0] * 18 + [0.985, 0.99, 1.005]
        record = {
            "schema_version": "3.3.23",
            "best_mode": "PULLBACK",
            "pullback_trigger": {
                "confirmed": False,
                "close_above_ema13": False,
            },
        }
        result = main_trigger_contract(
            record,
            frame(closes),
        )
        self.assertTrue(result["passed"])
        self.assertIn(
            result["reason"],
            {
                "PULLBACK_5M_EMA13_RECLAIM",
                "PULLBACK_5M_MICRO_LH_RECLAIM",
                "PULLBACK_5M_EMA13_ACCEPTANCE",
            },
        )

    def test_pullback_does_not_pass_without_5m_execution(self):
        closes = [1.0] * 18 + [0.99, 0.985, 0.98]
        record = {
            "schema_version": "3.3.23",
            "best_mode": "PULLBACK",
            "pullback_trigger": {"confirmed": True},
        }
        result = main_trigger_contract(
            record,
            frame(closes),
        )
        self.assertFalse(result["passed"])

    def test_zkc_episode_persists_beyond_32_bars(self):
        closes = (
            [1.0] * 20
            + [1.03, 1.08, 1.20]
            + [1.0] * 40
        )
        phase = recent_impulse_phase(
            frame(closes, interval_minutes=15)
        )
        self.assertEqual(phase["phase"], "POST_PUMP_RETRACE")
        self.assertGreater(phase["bars_since_peak"], 32)
        self.assertTrue(phase["episode_active"])

    def test_diagnostic_replay_is_explicit_artifact(self):
        record = {
            "schema_version": "3.3.23",
            "diagnostic_only": True,
            "status": "NO_CANDIDATE_AT_CHECKPOINT",
            "symbol": "ZAMAUSDT",
            "failed_stage": "LANE_ELIGIBILITY_GATE",
            "blockers": ["CONTINUATION_MICRO_LH_NOT_RECLAIMED"],
            "lane_results": {
                "CONTINUATION_RECLAIM": {
                    "eligible": False,
                    "blockers": [
                        "CONTINUATION_MICRO_LH_NOT_RECLAIMED"
                    ],
                }
            },
        }
        result = replay_record_to_historical_ready(
            client=MagicMock(),
            record=record,
            source_lane="MAIN",
            detection_at=pd.Timestamp(
                "2026-07-23T09:00:00Z"
            ),
            plan_valid_until=pd.Timestamp(
                "2026-07-23T13:00:00Z"
            ),
        )
        replay = result["historical_replay"]
        self.assertEqual(
            replay["status"],
            "NO_CANDIDATE_AT_CHECKPOINT",
        )
        self.assertTrue(replay["explicit_no_candidate"])
        self.assertEqual(
            replay["decision_artifact"]["failed_stage"],
            "LANE_ELIGIBILITY_GATE",
        )

    def test_diagnostic_does_not_pollute_main_accounting(self):
        diagnostic = {
            "diagnostic_only": True,
            "status": "NO_CANDIDATE_AT_CHECKPOINT",
        }
        sendable, risk, blocked = partition_main_results(
            [diagnostic]
        )
        self.assertEqual(sendable, [])
        self.assertEqual(risk, [])
        self.assertEqual(blocked, [])

    def test_historical_artifact_is_written_when_empty(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            save_outputs(output, [], [])
            path = (
                output
                / "hasil_historical_replay_v3_3.json"
            )
            self.assertTrue(path.exists())
            self.assertEqual(
                json.loads(path.read_text()),
                [],
            )


if __name__ == "__main__":
    unittest.main()
