import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.historical import (
    historical_replay_summary,
    replay_record_to_historical_ready,
)


def frame(rows, minutes=5):
    data = []
    for open_time, low, high, close in rows:
        open_ts = pd.Timestamp(open_time)
        data.append({
            "open_time": open_ts,
            "close_time": open_ts + pd.to_timedelta(minutes, unit="min") - pd.to_timedelta(1, unit="ms"),
            "open": close,
            "high": high,
            "low": low,
            "close": close,
            "volume": 1.0,
            "quote_volume": 1.0,
            "trades": 1,
            "taker_buy_base": 0.5,
            "taker_buy_quote": 0.5,
            "ignore": 0,
        })
    return pd.DataFrame(data)


def minute_frame(rows):
    data = []
    for open_time, low, high, close in rows:
        open_ts = pd.Timestamp(open_time)
        data.append({
            "open_time": open_ts,
            "close_time": open_ts + pd.to_timedelta(1, unit="min") - pd.to_timedelta(1, unit="ms"),
            "open": close,
            "high": high,
            "low": low,
            "close": close,
            "volume": 1.0,
            "quote_volume": 1.0,
            "trades": 1,
            "taker_buy_base": 0.5,
            "taker_buy_quote": 0.5,
            "ignore": 0,
        })
    return pd.DataFrame(data)


def record(source="PUMP"):
    base = {
        "schema_version": "3.3.20",
        "symbol": "TESTUSDT",
        "status": "WAIT_TRIGGER",
        "snapshot_as_of": "2026-07-20T00:00:00Z",
        "change_24h": 2.0,
    }
    plan = {
        "entry_reference": 100.0,
        "entry_zone": [99.7, 100.3],
        "invalid_below": 97.0,
        "targets": [{"price": 104.0, "source": "SOURCE"}],
    }
    if source == "MAIN":
        base.update({
            "best_mode": "PULLBACK",
            "score": 60.0,
            "trade_reference": {**plan, "rr": 2.5},
        })
    else:
        base.update({
            "watch_lane": "PUMP_SQUEEZE",
            "sendable": True,
            "core_score": 15,
            "core_score_max": 27,
            "trade_plan": plan,
            **plan,
        })
    return base


class ReplayClient:
    def __init__(self, trigger, minute, trades=None):
        self.trigger = trigger
        self.minute = minute
        self.trades = trades if trades is not None else pd.DataFrame()

    def get_klines_between_paginated(self, symbol, interval, start, end, **kwargs):
        if interval in {"5m", "15m"}:
            return self.trigger.copy()
        if interval == "1m":
            return self.minute.copy()
        raise AssertionError(interval)

    def get_aggregate_trades_between_paginated(self, **kwargs):
        return self.trades.copy()


class Patch3313Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_historical_wait_trigger_produces_ready_and_target_first(self):
        trigger = frame([
            ("2026-07-20T00:00:00Z", 98.0, 99.5, 99.0),
            ("2026-07-20T00:15:00Z", 99.0, 100.2, 100.0),
        ])
        minute = minute_frame([
            ("2026-07-20T00:30:00Z", 99.9, 101.0, 100.5),
            ("2026-07-20T00:31:00Z", 100.5, 106.5, 106.0),
            ("2026-07-20T00:32:00Z", 105.8, 107.0, 106.8),
        ])
        result = replay_record_to_historical_ready(
            ReplayClient(trigger, minute),
            record(),
            "PUMP",
            pd.Timestamp("2026-07-19T23:59:59Z"),
            pd.Timestamp("2026-07-20T04:00:00Z"),
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        replay = result["historical_replay"]
        self.assertTrue(replay["ready_signal_produced"])
        self.assertTrue(replay["before_pump_complete"])
        self.assertFalse(replay["severe_chase"])
        self.assertEqual(replay["replay_outcome"]["outcome"], "TARGET_FIRST")
        signal = result["canonical_signal"]
        self.assertTrue(signal["historical"])
        self.assertTrue(signal["before_pump_complete"])
        self.assertEqual(signal["entry_fill_policy"], "TRIGGER_CANDLE_CLOSE")
        self.assertEqual(signal["plan_ttl_policy"], "CLI_REPLAY_HOURS")

    def test_main_record_can_produce_historical_ready(self):
        trigger = frame([
            ("2026-07-20T00:00:00Z", 99.0, 100.2, 100.0),
        ], minutes=15)
        minute = minute_frame([
            ("2026-07-20T00:15:00Z", 99.9, 104.2, 104.0),
        ])
        result = replay_record_to_historical_ready(
            ReplayClient(trigger, minute),
            record("MAIN"),
            "MAIN",
            pd.Timestamp("2026-07-19T23:59:59Z"),
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        self.assertEqual(result["canonical_signal"]["lane"], "PULLBACK")

    def test_invalidation_before_ready_is_terminal(self):
        trigger = frame([
            ("2026-07-20T00:00:00Z", 96.5, 100.1, 100.0),
        ])
        result = replay_record_to_historical_ready(
            ReplayClient(trigger, pd.DataFrame()),
            record(),
            "PUMP",
            pd.Timestamp("2026-07-19T23:59:59Z"),
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertNotEqual(result.get("status"), "READY_SIGNAL")
        self.assertEqual(result["historical_replay"]["status"], "INVALID_BEFORE_READY")
        self.assertFalse(result["historical_replay"]["ready_signal_produced"])

    def test_chase_waits_for_retest_then_ready(self):
        trigger = frame([
            ("2026-07-20T00:00:00Z", 99.0, 102.0, 101.0),
            ("2026-07-20T00:15:00Z", 99.8, 100.2, 100.0),
        ])
        minute = minute_frame([
            ("2026-07-20T00:30:00Z", 100.0, 104.2, 104.0),
        ])
        result = replay_record_to_historical_ready(
            ReplayClient(trigger, minute),
            record(),
            "PUMP",
            pd.Timestamp("2026-07-19T23:59:59Z"),
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        replay = result["historical_replay"]
        self.assertEqual(result["status"], "READY_SIGNAL")
        self.assertTrue(replay["chase_avoided"])
        self.assertFalse(replay["severe_chase"])

    def test_pump_completed_before_ready_produces_no_ready(self):
        trigger = frame([
            ("2026-07-20T00:00:00Z", 99.0, 105.0, 101.0),
        ])
        result = replay_record_to_historical_ready(
            ReplayClient(trigger, pd.DataFrame()),
            record(),
            "PUMP",
            pd.Timestamp("2026-07-19T23:59:59Z"),
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertEqual(
            result["historical_replay"]["status"],
            "PUMP_COMPLETED_BEFORE_READY",
        )
        self.assertFalse(result["historical_replay"]["ready_signal_produced"])

    def test_incomplete_no_ready_window_is_pending(self):
        trigger = frame([
            ("2026-07-20T00:00:00Z", 98.0, 99.0, 98.5),
        ])
        result = replay_record_to_historical_ready(
            ReplayClient(trigger, pd.DataFrame()),
            record(),
            "PUMP",
            pd.Timestamp("2026-07-19T23:59:59Z"),
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        replay = result["historical_replay"]
        self.assertEqual(
            replay["status"],
            "PENDING_INCOMPLETE_WINDOW",
        )
        self.assertTrue(replay["pending"])
        self.assertFalse(replay["replay_window"]["complete"])

    def test_incomplete_ready_window_is_pending(self):
        trigger = frame([
            ("2026-07-20T00:00:00Z", 99.0, 100.1, 100.0),
        ])
        minute = minute_frame([
            ("2026-07-20T00:15:00Z", 99.8, 103.0, 102.0),
        ])
        result = replay_record_to_historical_ready(
            ReplayClient(trigger, minute),
            record(),
            "PUMP",
            pd.Timestamp("2026-07-19T23:59:59Z"),
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        replay = result["historical_replay"]
        self.assertIsNone(replay["before_pump_complete"])
        self.assertEqual(
            replay["replay_outcome"]["outcome"],
            "PENDING_INCOMPLETE_WINDOW",
        )
        self.assertTrue(replay["pending"])
        self.assertFalse(replay["replay_window"]["complete"])

    def test_summary_counts_ready_before_pump_and_no_chase(self):
        ready = record()
        ready["historical_replay"] = {
            "status": "READY_SIGNAL",
            "ready_signal_produced": True,
            "before_pump_complete": True,
            "severe_chase": False,
            "replay_outcome": {"outcome": "TARGET_FIRST"},
        }
        expired = record()
        expired["historical_replay"] = {
            "status": "EXPIRED_NO_READY",
            "ready_signal_produced": False,
            "before_pump_complete": False,
            "severe_chase": False,
            "replay_outcome": None,
        }
        summary = historical_replay_summary([], [ready, expired])
        self.assertEqual(summary["ready_signal_count"], 1)
        self.assertEqual(summary["before_pump_complete_count"], 1)
        self.assertEqual(summary["no_severe_chase_count"], 1)
        self.assertEqual(summary["outcomes"]["TARGET_FIRST"], 1)

    def test_production_schema_is_current(self):
        source = (ROOT / "screener_v33" / "engine.py").read_text()
        self.assertIn('"schema_version": VERSION', source)
        self.assertNotIn('"schema_version": "3.3.12"', source)


if __name__ == "__main__":
    unittest.main()
