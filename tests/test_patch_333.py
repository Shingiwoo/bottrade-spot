import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.config import EXCLUDED_BASE_ASSETS, VERSION
from screener_v33.engine import (
    partition_main_results,
    partition_pump_results,
    resolve_watch_plan_adaptive,
)
from screener_v33.strategies import check_pullback, check_vol_anomaly


class Patch333Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_asset_taxonomy_excludes_observed_false_positives(self):
        self.assertIn("USD1", EXCLUDED_BASE_ASSETS)
        self.assertIn("XUSD", EXCLUDED_BASE_ASSETS)
        self.assertIn("PAXG", EXCLUDED_BASE_ASSETS)

    def test_pullback_bearish_cvd_cannot_be_ready(self):
        features = {
            "rsi_1d": 55.0,
            "rsi_4h": 55.0,
            "stoch_1h": 10.0,
            "stoch_15m": 12.0,
            "pullback_trigger": {"confirmed": True, "previous_k": 8.0},
            "hhll_4h": {"structure": "UPTREND_WEAK", "score_bonus": 1},
            "quote_volume": 10_000_000,
            "ema_4h": {"alignment": "FULL_BULL"},
            "vwap": {"vwap_signal": "ABOVE"},
            "cvd": {"cvd_signal": "BEARISH_DIVERGENCE"},
            "obv": {
                "accumulation": False,
                "obv_trend": "BULLISH",
                "divergence": None,
                "obv_signal": "TREND_CONFIRMED",
            },
        }
        result = check_pullback(features)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["status"], "WAIT_TRIGGER_RISK")
        self.assertIn("BEARISH_DIVERGENCE", result["risk_flags"])

    def test_vol_anomaly_rejects_full_bear_dump(self):
        features = {
            "rsi_1d": 50.0,
            "rsi_4h": 40.0,
            "change_24h": -28.27,
            "ema_4h": {"alignment": "FULL_BEAR"},
            "volume_4h": {
                "vol_ratio": 3.0,
                "vol_confirmed": True,
                "consecutive_spikes": 2,
            },
            "quote_volume": 5_000_000,
            "hhll_4h": {"structure": "ACCUMULATION"},
            "cvd": {"cvd_signal": "NEUTRAL"},
            "obv": {
                "divergence": None,
                "obv_signal": "TREND_CONFIRMED",
                "accumulation": False,
                "obv_trend": "BULLISH",
            },
        }
        result = check_vol_anomaly(features)
        self.assertFalse(result["eligible"])
        self.assertIn("SEVERE_24H_DUMP", result["blockers"])
        self.assertIn("EMA_4H_FULL_BEAR", result["blockers"])

    def test_partition_main_blocks_rr(self):
        sendable, risk, blocked = partition_main_results([
            {"status": "WAIT_TRIGGER"},
            {"status": "WAIT_TRIGGER_RISK"},
            {"status": "BLOCKED_RR"},
        ])
        self.assertEqual(len(sendable), 1)
        self.assertEqual(len(risk), 1)
        self.assertEqual(len(blocked), 1)

    def test_partition_pump_risk_not_sendable(self):
        sendable, risk = partition_pump_results([
            {"sendable": True},
            {"sendable": False},
        ])
        self.assertEqual(len(sendable), 1)
        self.assertEqual(len(risk), 1)

    def test_kline_cache_reuses_larger_frame(self):
        client = BinancePublicClient(base_url="https://example.invalid")
        raw = []
        base = pd.Timestamp("2026-07-01T00:00:00Z")
        for i in range(262):
            open_ms = int((base + pd.to_timedelta(int(i), unit="h")).timestamp() * 1000)
            close_ms = open_ms + 3_599_999
            raw.append([
                open_ms, "1", "2", "0.5", "1.5", "10",
                close_ms, "15", 1, "5", "7.5", "0",
            ])
        client._get_json = Mock(return_value=raw)
        as_of = base + pd.to_timedelta(300, unit="h")
        first = client.get_klines("BTCUSDT", "1h", 260, as_of)
        second = client.get_klines("BTCUSDT", "1h", 160, as_of)
        self.assertEqual(len(first), 260)
        self.assertEqual(len(second), 160)
        self.assertEqual(client._get_json.call_count, 1)

    def test_adaptive_replay_descends_from_1h_to_15m(self):
        ambiguous = pd.DataFrame([{
            "high": 140.0, "low": 90.0,
            "close_time": pd.Timestamp("2026-07-17T01:00:00Z"),
        }])
        resolved = pd.DataFrame([
            {
                "high": 106.0, "low": 101.0,
                "close_time": pd.Timestamp("2026-07-17T00:15:00Z"),
            },
            {
                "high": 137.0, "low": 104.0,
                "close_time": pd.Timestamp("2026-07-17T00:30:00Z"),
            },
        ])
        fake = Mock()
        fake.get_klines_between_paginated.side_effect = [ambiguous, resolved]
        result = resolve_watch_plan_adaptive(
            client=fake,
            symbol="ERAUSDT",
            start=pd.Timestamp("2026-07-17T00:00:00Z"),
            end=pd.Timestamp("2026-07-18T00:00:00Z"),
            entry_price=105.0,
            stop_price=99.75,
            target_price=136.5,
        )
        self.assertEqual(result["outcome"], "TARGET_FIRST")
        self.assertEqual(result["resolution"], "15m")


if __name__ == "__main__":
    unittest.main()
