import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.historical import _window_maturity
from screener_v33.signals import (
    _canonical_targets,
    _plan_from_record,
    revalidate_candidate,
)
from screener_v33.strategies import check_continuation_reclaim


def continuation_record() -> dict:
    return {
        "schema_version": "3.3.20",
        "symbol": "TESTUSDT",
        "best_mode": "CONTINUATION_RECLAIM",
        "status": "WAIT_TRIGGER",
        "change_24h": 3.0,
        "continuation_reclaim": {
            "micro_lh": 1.01,
            "reclaimed": False,
        },
        "trade_reference": {
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.97,
            "targets": [
                {"price": 1.08, "source": "STRUCTURE"},
                {"price": 1.12, "source": "STRUCTURE"},
                {"price": 1.16, "source": "STRUCTURE"},
            ],
        },
    }


class Patch3317Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_continuation_plan_uses_micro_lh(self):
        zone, invalid, targets, trigger = _plan_from_record(
            continuation_record()
        )
        self.assertEqual(trigger, 1.01)
        self.assertLess(zone[0], 1.01)
        self.assertGreater(zone[1], 1.01)
        self.assertEqual(invalid, 0.97)
        self.assertEqual(len(targets), 3)

    def test_continuation_cannot_ready_below_micro_lh(self):
        record = continuation_record()
        frame = pd.DataFrame([{
            "close": 1.005,
            "close_time": pd.Timestamp(
                "2026-07-23T06:04:59.999Z"
            ),
        }])
        result = revalidate_candidate(
            record=record,
            ticker={
                "lastPrice": "1.005",
                "bidPrice": "1.004",
                "askPrice": "1.005",
            },
            trigger_frame=frame,
            validated_at=pd.Timestamp(
                "2026-07-23T06:05:10Z"
            ),
            source_lane="MAIN",
            trigger_interval="5m",
        )
        self.assertEqual(result["status"], "WAIT_TRIGGER")
        self.assertFalse(
            result["revalidation"]["checks"][
                "continuation_reclaim_confirmed"
            ]
        )
        self.assertEqual(
            result["revalidation"]["entry_trigger"],
            1.01,
        )

    def test_continuation_ready_after_closed_micro_lh_reclaim(self):
        record = continuation_record()
        frame = pd.DataFrame([{
            "close": 1.012,
            "close_time": pd.Timestamp(
                "2026-07-23T06:04:59.999Z"
            ),
        }])
        result = revalidate_candidate(
            record=record,
            ticker={
                "lastPrice": "1.012",
                "bidPrice": "1.011",
                "askPrice": "1.012",
            },
            trigger_frame=frame,
            validated_at=pd.Timestamp(
                "2026-07-23T06:05:10Z"
            ),
            source_lane="MAIN",
            trigger_interval="5m",
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        self.assertTrue(
            result["revalidation"]["checks"][
                "continuation_reclaim_confirmed"
            ]
        )

    def test_quality_gate_blocks_pump_like_weak_flow(self):
        features = {
            "continuation_reclaim": {
                "detected": True,
                "status": "READY_CANDIDATE",
                "ema13_hold_count": 6,
                "ema13_hold_required": 4,
                "ema13_rising": True,
                "higher_low": True,
                "sell_volume_contracting": True,
                "sell_volume_ratio": 0.5,
                "room_to_recent_high_pct": 6.0,
                "reclaimed": True,
            },
            "obv": {"obv_signal": "SELL_PRESSURE"},
            "volume_4h": {"vol_trend": "DECREASING"},
            "ema_1h": {"alignment": "MIXED"},
            "ema_4h": {"alignment": "MIXED"},
            "hhll_4h": {"structure": "ACCUMULATION"},
        }
        result = check_continuation_reclaim(features)
        self.assertEqual(result["status"], "WAIT_TRIGGER_RISK")
        self.assertIn("OBV_SELL_PRESSURE", result["risk_flags"])
        self.assertIn(
            "DECREASING_VOLUME_WITH_WEAK_1H_EMA",
            result["risk_flags"],
        )

    def test_main_risk_cap_rejects_wide_continuation(self):
        record = continuation_record()
        targets = _canonical_targets(
            entry=1.01,
            invalid=0.95,
            existing_targets=record["trade_reference"]["targets"],
            record=record,
            source_lane="MAIN",
        )
        self.assertEqual(targets, [])

    def test_targets_are_strictly_ascending(self):
        record = continuation_record()
        record["trade_reference"]["targets"] = [
            {"price": 1.08, "source": "A"},
            {"price": 1.08, "source": "A_DUP"},
            {"price": 1.12, "source": "B"},
        ]
        targets = _canonical_targets(
            entry=1.01,
            invalid=0.98,
            existing_targets=record["trade_reference"]["targets"],
            record=record,
            source_lane="MAIN",
        )
        self.assertEqual(len(targets), 3)
        prices = [item["price"] for item in targets]
        self.assertTrue(prices[0] < prices[1] < prices[2])

    def test_incomplete_window_is_pending(self):
        maturity = _window_maturity(
            requested_end=pd.Timestamp(
                "2026-07-24T05:21:28Z"
            ),
            available_end=pd.Timestamp(
                "2026-07-23T06:00:00Z"
            ),
        )
        self.assertFalse(maturity["complete"])
        self.assertEqual(
            maturity["status"],
            "PENDING_INCOMPLETE_WINDOW",
        )
        self.assertGreater(maturity["remaining_seconds"], 0)

    def test_validator_returns_three_for_pending(self):
        row = {
            "symbol": "PENDINGUSDT",
            "historical_replay": {
                "ready_signal_produced": True,
            },
            "canonical_signal": {
                "entry_zone": [0.99, 1.01],
                "entry_reference": 1.0,
                "invalid_below": 0.97,
                "targets": [{"price": 1.04}],
                "anti_chase_pass": True,
                "before_pump_complete": None,
                "severe_chase": False,
                "replay_outcome": {
                    "outcome": "PENDING_INCOMPLETE_WINDOW",
                },
                "plan_valid_until": "2026-07-24T00:00:00Z",
                "historical_checkpoint": {
                    "checkpoint_kind": "FUTURE",
                },
                "trigger_timeframe": "5m",
                "trigger_closed_at": "2026-07-23T00:00:00Z",
                "ready_at": "2026-07-23T00:00:01Z",
                "execution_provenance": "TEST",
                "replay_window": {"complete": False},
            },
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "pending.json"
            path.write_text(json.dumps([row]))
            result = subprocess.run(
                [
                    sys.executable,
                    str(
                        ROOT
                        / "scripts"
                        / "validate_historical_ready.py"
                    ),
                    str(path),
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
            )
        self.assertEqual(result.returncode, 3)
        self.assertIn("PENDING_WINDOW_COUNT=1", result.stdout)


if __name__ == "__main__":
    unittest.main()
