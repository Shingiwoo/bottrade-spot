import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import EvaluationContext, VERSION
from screener_v33.engine import (
    ready_signals,
    resolve_watch_plan_adaptive,
    run_full_scan,
)
from screener_v33.signals import revalidate_candidate
from screener_v33.snapshot import (
    load_symbol_snapshot,
    required_intervals,
)


def trigger_frame(close: float) -> pd.DataFrame:
    return pd.DataFrame([{
        "open_time": pd.Timestamp("2026-07-22T01:30:00Z"),
        "close_time": pd.Timestamp("2026-07-22T01:44:59.999Z"),
        "open": close * 0.99,
        "high": close * 1.01,
        "low": close * 0.99,
        "close": close,
        "volume": 1.0,
        "quote_volume": 1.0,
        "trades": 1,
        "taker_buy_base": 0.5,
        "taker_buy_quote": 0.5,
        "ignore": 0,
    }])


def pump_record(status: str = "WAIT_TRIGGER") -> dict:
    return {
        "schema_version": "3.3.20",
        "symbol": "TESTUSDT",
        "status": status,
        "watch_lane": "FAST_RELOAD",
        "sendable": True,
        "watchlist_only": True,
        "snapshot_as_of": "2026-07-22T01:00:00Z",
        "change_24h": 3.0,
        "entry_reference": 1.0,
        "entry_zone": [0.997, 1.003],
        "invalid_below": 0.97,
        "targets": [{"price": 1.04, "source": "SOURCE"}],
        "trade_plan": {
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.97,
            "targets": [{"price": 1.04, "source": "SOURCE"}],
        },
        "risk_flags": [],
    }


class Patch338Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_snapshot_union_fetches_each_interval_once(self):
        requirements = required_intervals(True, True)
        self.assertEqual(
            requirements,
            {
                "1d": 260,
                "4h": 260,
                "1h": 260,
                "15m": 160,
                "1w": 52,
            },
        )
        fake = Mock()
        fake.get_klines.side_effect = lambda *args: pd.DataFrame()
        snapshot = load_symbol_snapshot(
            fake,
            "TESTUSDT",
            {"symbol": "TESTUSDT"},
            EvaluationContext.live(),
            True,
            True,
        )
        self.assertEqual(fake.get_klines.call_count, 5)
        self.assertEqual(set(snapshot.frames), set(requirements))

    def test_wait_trigger_promotes_to_ready_signal(self):
        record = revalidate_candidate(
            pump_record(),
            {
                "lastPrice": "1.0",
                "bidPrice": "0.9998",
                "askPrice": "1.0",
            },
            trigger_frame(1.001),
            pd.Timestamp("2026-07-22T01:50:00Z"),
            "PUMP",
        )
        self.assertEqual(record["status"], "READY_SIGNAL")
        signal = record["canonical_signal"]
        self.assertGreaterEqual(signal["tp1_pct"], 4.0)
        self.assertGreaterEqual(signal["rr"], 2.0)
        self.assertTrue(signal["anti_chase_pass"])
        self.assertTrue(signal["entry_zone"])
        self.assertLess(signal["invalid_below"], signal["entry_reference"])
        self.assertTrue(signal["targets"])

    def test_no_closed_trigger_remains_wait_trigger(self):
        record = revalidate_candidate(
            pump_record(),
            {
                "lastPrice": "0.999",
                "bidPrice": "0.9989",
                "askPrice": "0.999",
            },
            trigger_frame(0.999),
            pd.Timestamp("2026-07-22T01:50:00Z"),
            "PUMP",
        )
        self.assertEqual(record["status"], "WAIT_TRIGGER")
        self.assertNotIn("canonical_signal", record)

    def test_live_chase_is_rejected(self):
        record = revalidate_candidate(
            pump_record(),
            {
                "lastPrice": "1.02",
                "bidPrice": "1.019",
                "askPrice": "1.02",
            },
            trigger_frame(1.01),
            pd.Timestamp("2026-07-22T01:50:00Z"),
            "PUMP",
        )
        self.assertEqual(record["status"], "AVOID_CHASE")
        self.assertFalse(record["sendable"])

    def test_ready_signal_collection(self):
        record = revalidate_candidate(
            pump_record(),
            {
                "lastPrice": "1.0",
                "bidPrice": "0.9998",
                "askPrice": "1.0",
            },
            trigger_frame(1.001),
            pd.Timestamp("2026-07-22T01:50:00Z"),
            "PUMP",
        )
        self.assertEqual(ready_signals([], [record]), [record])

    def test_invalid_before_fill_cannot_resurrect(self):
        future = pd.DataFrame([
            {
                "open_time": pd.Timestamp("2026-07-17T00:00:00Z"),
                "close_time": pd.Timestamp("2026-07-17T00:59:59Z"),
                "high": 0.076,
                "low": 0.069,
            },
            {
                "open_time": pd.Timestamp("2026-07-21T00:00:00Z"),
                "close_time": pd.Timestamp("2026-07-21T00:59:59Z"),
                "high": 0.08,
                "low": 0.075,
            },
        ])
        fake = Mock()
        fake.get_klines_between_paginated.return_value = future
        result = resolve_watch_plan_adaptive(
            fake,
            "ERAUSDT",
            pd.Timestamp("2026-07-16T23:59:59Z"),
            pd.Timestamp("2026-07-22T00:00:00Z"),
            0.077595,
            0.07371525,
            0.1008735,
        )
        self.assertEqual(result["outcome"], "INVALID_BEFORE_FILL")
        self.assertIsNone(result["entry_time"])

    def test_incremental_scan_writes_progress(self):
        tickers = [{
            "symbol": "TESTUSDT",
            "lastPrice": "1",
            "highPrice": "1.1",
            "lowPrice": "0.9",
            "quoteVolume": "3000000",
            "priceChangePercent": "2",
        }]
        fake = Mock()
        fake.get_all_tickers.return_value = tickers
        snapshot = Mock()
        with tempfile.TemporaryDirectory() as temp:
            with (
                patch(
                    "screener_v33.engine.load_symbol_snapshot",
                    return_value=snapshot,
                ),
                patch(
                    "screener_v33.engine.analyze_coin",
                    return_value=None,
                ),
                patch(
                    "screener_v33.engine.analyze_pump_watch",
                    return_value={
                        "symbol": "TESTUSDT",
                        "core_score": 10,
                        "sendable": True,
                        "status": "WAIT_TRIGGER",
                    },
                ),
            ):
                _, pump = run_full_scan(
                    fake,
                    EvaluationContext.live(),
                    run_main=True,
                    run_pump=True,
                    max_symbols=1,
                    max_pump_symbols=1,
                    max_workers=1,
                    output_dir=Path(temp),
                    stream_revalidate=False,
                )
            self.assertEqual(len(pump), 1)
            progress = json.loads(
                (Path(temp) / "scan_progress_v3_3.json").read_text()
            )
            self.assertEqual(progress["completed"], 1)
            self.assertEqual(progress["total"], 1)


if __name__ == "__main__":
    unittest.main()
