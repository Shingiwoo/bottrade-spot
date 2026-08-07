import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.config import VERSION
from screener_v33.historical import replay_record_to_historical_ready
from screener_v33.signals import (
    revalidate_symbol_records,
    trigger_interval_for_record,
)


def candles(interval_minutes, rows):
    result = []
    for open_time, low, high, close in rows:
        open_ts = pd.Timestamp(open_time)
        result.append({
            "open_time": open_ts,
            "close_time": (
                open_ts
                + pd.to_timedelta(interval_minutes, unit="min")
                - pd.to_timedelta(1, unit="ms")
            ),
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
    return pd.DataFrame(result)


def trades(rows):
    return pd.DataFrame([
        {
            "agg_id": index + 1,
            "price": price,
            "quantity": 1.0,
            "time": pd.Timestamp(timestamp),
            "is_buyer_maker": False,
        }
        for index, (timestamp, price) in enumerate(rows)
    ])


def pump_record(lane="PUMP_SQUEEZE"):
    plan = {
        "entry_reference": 100.0,
        "entry_zone": [99.7, 100.3],
        "invalid_below": 97.0,
        "targets": [{"price": 104.0, "source": "SOURCE"}],
    }
    return {
        "schema_version": "3.3.20",
        "symbol": "TESTUSDT",
        "status": "WAIT_TRIGGER",
        "watch_lane": lane,
        "sendable": True,
        "snapshot_as_of": "2026-07-20T00:31:46Z",
        "change_24h": 2.0,
        "price": 100.0,
        "core_score": 15,
        "core_score_max": 27,
        "trade_plan": plan,
        **plan,
    }


def main_record(mode="PULLBACK"):
    plan = {
        "entry_reference": 100.0,
        "entry_zone": [99.7, 100.3],
        "invalid_below": 97.0,
        "targets": [{"price": 104.0, "source": "SOURCE"}],
        "rr": 2.5,
    }
    return {
        "schema_version": "3.3.20",
        "symbol": "TESTUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": mode,
        "score": 60.0,
        "snapshot_as_of": "2026-07-20T00:31:46Z",
        "change_24h": 2.0,
        "price": 100.0,
        "trade_reference": plan,
    }


class HistoricalClient:
    def __init__(self, frames, detection_trades=None, post_ready_trades=None):
        self.frames = frames
        self.detection_trades = (
            detection_trades if detection_trades is not None
            else pd.DataFrame()
        )
        self.post_ready_trades = (
            post_ready_trades if post_ready_trades is not None
            else pd.DataFrame()
        )
        self.kline_calls = []

    def get_klines_between_paginated(
        self,
        symbol,
        interval,
        start,
        end,
        **kwargs,
    ):
        self.kline_calls.append((interval, pd.Timestamp(start), pd.Timestamp(end)))
        return self.frames.get(interval, pd.DataFrame()).copy()

    def get_aggregate_trades_between_paginated(
        self,
        symbol,
        start,
        end,
        **kwargs,
    ):
        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        detection = pd.Timestamp("2026-07-20T00:31:46Z")
        source = (
            self.detection_trades
            if end_ts <= detection
            else self.post_ready_trades
        )
        if source.empty:
            return source.copy()
        mask = (
            (pd.to_datetime(source["time"], utc=True) >= start_ts)
            & (pd.to_datetime(source["time"], utc=True) <= end_ts)
        )
        return source[mask].copy().reset_index(drop=True)


class Patch3314Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_mode_specific_trigger_mapping(self):
        self.assertEqual(
            trigger_interval_for_record(pump_record("FAST_RELOAD"), "PUMP"),
            "1m",
        )
        self.assertEqual(
            trigger_interval_for_record(pump_record("REVERSAL_WATCH"), "PUMP"),
            "5m",
        )
        self.assertEqual(
            trigger_interval_for_record(pump_record("PUMP_SQUEEZE"), "PUMP"),
            "5m",
        )
        self.assertEqual(
            trigger_interval_for_record(main_record("PULLBACK"), "MAIN"),
            "5m",
        )
        self.assertEqual(
            trigger_interval_for_record(main_record("BREAKOUT"), "MAIN"),
            "5m",
        )
        self.assertEqual(
            trigger_interval_for_record(main_record("VOL_ANOMALY"), "MAIN"),
            "5m",
        )
        self.assertEqual(
            trigger_interval_for_record(
                main_record("INITIAL_IMPULSE_15M"),
                "MAIN",
            ),
            "5m",
        )

    def test_detection_checkpoint_uses_prior_closed_trigger(self):
        detection = pd.Timestamp("2026-07-20T00:31:46Z")
        client = HistoricalClient(
            frames={
                "5m": candles(5, [
                    ("2026-07-20T00:25:00Z", 98.5, 100.2, 100.0),
                ]),
                "1m": candles(1, [
                    ("2026-07-20T00:30:00Z", 99.8, 100.1, 100.0),
                    ("2026-07-20T00:31:00Z", 99.8, 100.5, 100.2),
                    ("2026-07-20T00:32:00Z", 100.0, 107.0, 106.5),
                ]),
            },
            detection_trades=trades([
                ("2026-07-20T00:31:40Z", 100.0),
            ]),
            post_ready_trades=trades([
                ("2026-07-20T00:31:50Z", 100.0),
                ("2026-07-20T00:31:55Z", 100.2),
            ]),
        )
        result = replay_record_to_historical_ready(
            client,
            pump_record(),
            "PUMP",
            detection,
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        replay = result["historical_replay"]
        signal = result["canonical_signal"]
        self.assertEqual(result["status"], "READY_SIGNAL")
        self.assertEqual(replay["checkpoint_kind"], "DETECTION")
        self.assertEqual(replay["ready_at"], detection.isoformat())
        self.assertEqual(replay["trigger_interval"], "5m")
        self.assertEqual(
            signal["trigger_closed_at"],
            pd.Timestamp("2026-07-20T00:29:59.999Z").isoformat(),
        )
        self.assertTrue(
            signal["historical_checkpoint"]["ready_at_equals_detection"]
        )
        self.assertTrue(signal["before_pump_complete"])

    def test_low_before_detection_does_not_invalidate_new_plan(self):
        detection = pd.Timestamp("2026-07-20T00:31:46Z")
        client = HistoricalClient(
            frames={
                "5m": candles(5, [
                    ("2026-07-20T00:25:00Z", 96.0, 100.2, 100.0),
                ]),
                "1m": candles(1, [
                    ("2026-07-20T00:30:00Z", 99.8, 100.1, 100.0),
                    ("2026-07-20T00:32:00Z", 100.0, 107.0, 106.5),
                ]),
            },
            detection_trades=trades([
                ("2026-07-20T00:31:40Z", 100.0),
            ]),
        )
        result = replay_record_to_historical_ready(
            client,
            pump_record(),
            "PUMP",
            detection,
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        self.assertEqual(
            result["historical_replay"]["checkpoint_kind"],
            "DETECTION",
        )

    def test_source_tp1_touch_does_not_block_higher_canonical_tp1(self):
        detection = pd.Timestamp("2026-07-20T00:31:46Z")
        client = HistoricalClient(
            frames={
                "5m": candles(5, [
                    ("2026-07-20T00:25:00Z", 99.0, 104.5, 100.0),
                ]),
                "1m": candles(1, [
                    ("2026-07-20T00:30:00Z", 99.8, 100.1, 100.0),
                ]),
            },
            detection_trades=trades([
                ("2026-07-20T00:31:40Z", 100.0),
            ]),
        )
        result = replay_record_to_historical_ready(
            client,
            pump_record(),
            "PUMP",
            detection,
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertEqual(result["historical_replay"]["status"], "READY_SIGNAL")
        self.assertGreater(
            result["canonical_signal"]["targets"][0]["price"],
            104.5,
        )

    def test_fast_reload_replay_uses_1m_trigger(self):
        detection = pd.Timestamp("2026-07-20T00:01:40Z")
        one_minute = candles(1, [
            ("2026-07-20T00:00:00Z", 98.8, 99.5, 99.0),
            ("2026-07-20T00:01:00Z", 99.7, 100.2, 100.0),
            ("2026-07-20T00:02:00Z", 100.0, 105.0, 104.5),
        ])
        client = HistoricalClient(
            frames={"1m": one_minute},
            detection_trades=trades([
                ("2026-07-20T00:01:35Z", 99.5),
            ]),
        )
        result = replay_record_to_historical_ready(
            client,
            pump_record("FAST_RELOAD"),
            "PUMP",
            detection,
            pd.Timestamp("2026-07-20T00:10:00Z"),
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        self.assertEqual(
            result["historical_replay"]["trigger_interval"],
            "1m",
        )
        self.assertEqual(
            result["historical_replay"]["checkpoint_kind"],
            "FUTURE",
        )

    def test_live_revalidation_fetches_distinct_mode_frames_once(self):
        client = Mock()
        client.get_ticker.return_value = {
            "symbol": "TESTUSDT",
            "lastPrice": "100",
            "bidPrice": "99.99",
            "askPrice": "100",
        }
        frame = pd.DataFrame([{
            "close": 100.0,
            "close_time": pd.Timestamp("2026-07-20T00:29:59.999Z"),
        }])
        client.get_klines.return_value = frame
        main, pump, metadata = revalidate_symbol_records(
            client,
            "TESTUSDT",
            main_record("PULLBACK"),
            pump_record("FAST_RELOAD"),
        )
        intervals = sorted(
            call.args[1]
            for call in client.get_klines.call_args_list
        )
        self.assertEqual(client.get_ticker.call_count, 1)
        self.assertEqual(intervals, ["15m", "1m", "5m"])
        self.assertEqual(metadata["trigger_frame_fetch_count"], 3)
        self.assertEqual(main["canonical_signal"]["trigger_timeframe"], "5m")
        self.assertEqual(pump["canonical_signal"]["trigger_timeframe"], "1m")

    def test_live_revalidation_deduplicates_same_interval(self):
        client = Mock()
        client.get_ticker.return_value = {
            "symbol": "TESTUSDT",
            "lastPrice": "100",
            "bidPrice": "99.99",
            "askPrice": "100",
        }
        client.get_klines.return_value = pd.DataFrame([{
            "close": 100.0,
            "close_time": pd.Timestamp("2026-07-20T00:29:59.999Z"),
        }])
        _, _, metadata = revalidate_symbol_records(
            client,
            "TESTUSDT",
            main_record("BREAKOUT"),
            pump_record("PUMP_SQUEEZE"),
        )
        # Satu fetch 5m dibagi Main/Pump, ditambah satu frame 15m phase.
        self.assertEqual(client.get_klines.call_count, 2)
        self.assertEqual(metadata["trigger_intervals"], ["5m"])
        self.assertTrue(metadata["shared_trigger_frame_fetch"])

    def test_partial_ready_minute_uses_post_ready_agg_trades(self):
        detection = pd.Timestamp("2026-07-20T00:31:46Z")
        client = HistoricalClient(
            frames={
                "5m": candles(5, [
                    ("2026-07-20T00:25:00Z", 99.0, 100.2, 100.0),
                ]),
                # Raw 1m low is below stop, but it occurred before ready_at.
                "1m": candles(1, [
                    ("2026-07-20T00:30:00Z", 99.8, 100.1, 100.0),
                    ("2026-07-20T00:31:00Z", 96.0, 101.0, 100.5),
                    ("2026-07-20T00:32:00Z", 100.4, 107.0, 106.5),
                ]),
            },
            detection_trades=trades([
                ("2026-07-20T00:31:40Z", 100.0),
            ]),
            post_ready_trades=trades([
                ("2026-07-20T00:31:50Z", 100.0),
                ("2026-07-20T00:31:55Z", 100.5),
            ]),
        )
        result = replay_record_to_historical_ready(
            client,
            pump_record(),
            "PUMP",
            detection,
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        replay = result["historical_replay"]
        self.assertEqual(
            replay["replay_outcome"]["outcome"],
            "TARGET_FIRST",
        )
        partial = replay["historical_checkpoint"][
            "partial_ready_minute_resolution"
        ]
        self.assertEqual(partial["resolution"], "AGG_TRADES_AFTER_READY")

    def test_paginated_client_supports_5m(self):
        client = BinancePublicClient(base_url="https://example.invalid")
        client._get_json = Mock(return_value=[])
        result = client.get_klines_between_paginated(
            symbol="TESTUSDT",
            interval="5m",
            start=pd.Timestamp("2026-07-20T00:00:00Z"),
            end=pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertTrue(result.empty)
        self.assertEqual(
            client._get_json.call_args.kwargs["params"]["interval"],
            "5m",
        )


    def test_validator_accepts_detection_checkpoint_parity(self):
        row = {
            "symbol": "TESTUSDT",
            "historical_replay": {
                "ready_signal_produced": True,
                "trigger_interval": "5m",
            },
            "canonical_signal": {
                "entry_reference": 100.0,
                "entry_zone": [99.7, 100.3],
                "invalid_below": 97.0,
                "targets": [{"price": 106.0}],
                "anti_chase_pass": True,
                "before_pump_complete": True,
                "severe_chase": False,
                "replay_outcome": {"outcome": "TARGET_FIRST"},
                "plan_valid_until": "2026-07-20T01:00:00Z",
                "historical_checkpoint": {
                    "checkpoint_kind": "DETECTION",
                    "ready_at_equals_detection": True,
                },
                "trigger_timeframe": "5m",
                "trigger_closed_at": "2026-07-20T00:29:59.999Z",
                "execution_provenance": "BINANCE_LAST_AGG_TRADE_AT_DETECTION",
                "ready_at": "2026-07-20T00:31:46Z",
                "detection_at": "2026-07-20T00:31:46Z",
            },
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ready.json"
            path.write_text(json.dumps([row]))
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "validate_historical_ready.py"),
                    str(path),
                ],
                text=True,
                capture_output=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(
            "PASS_HISTORICAL_READY_SIGNAL_ACCEPTANCE",
            result.stdout,
        )

    def test_validator_rejects_trigger_close_after_ready(self):
        row = {
            "symbol": "TESTUSDT",
            "historical_replay": {
                "ready_signal_produced": True,
                "trigger_interval": "5m",
            },
            "canonical_signal": {
                "entry_reference": 100.0,
                "entry_zone": [99.7, 100.3],
                "invalid_below": 97.0,
                "targets": [{"price": 106.0}],
                "anti_chase_pass": True,
                "before_pump_complete": True,
                "severe_chase": False,
                "replay_outcome": {"outcome": "TARGET_FIRST"},
                "plan_valid_until": "2026-07-20T01:00:00Z",
                "historical_checkpoint": {
                    "checkpoint_kind": "FUTURE",
                    "ready_at_equals_detection": False,
                },
                "trigger_timeframe": "5m",
                "trigger_closed_at": "2026-07-20T00:35:00Z",
                "execution_provenance": "BINANCE_TRIGGER_CANDLE_CLOSE",
                "ready_at": "2026-07-20T00:34:59Z",
                "detection_at": "2026-07-20T00:31:46Z",
            },
        }
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad.json"
            path.write_text(json.dumps([row]))
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "scripts" / "validate_historical_ready.py"),
                    str(path),
                ],
                text=True,
                capture_output=True,
            )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(
            "FAIL_TRIGGER_CLOSE_AFTER_READY",
            result.stderr,
        )

    def test_production_schema_is_current(self):
        source = (ROOT / "screener_v33" / "engine.py").read_text()
        self.assertIn('"schema_version": VERSION', source)
        self.assertNotIn('"schema_version": "3.3.13"', source)


if __name__ == "__main__":
    unittest.main()
