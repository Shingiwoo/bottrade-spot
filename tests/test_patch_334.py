import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.config import VERSION
from screener_v33.strategies import check_pullback


class Patch334Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_paginated_fetch_is_client_method(self):
        self.assertTrue(
            hasattr(BinancePublicClient, "get_klines_between_paginated")
        )
        self.assertTrue(
            callable(BinancePublicClient.get_klines_between_paginated)
        )

    def test_paginated_fetch_executes_on_instance(self):
        client = BinancePublicClient(
            base_url="https://example.invalid"
        )
        base = pd.Timestamp("2026-07-17T00:00:00Z")
        raw = []
        for index in range(2):
            open_time = base + pd.to_timedelta(int(index), unit="h")
            open_ms = int(open_time.timestamp() * 1000)
            close_ms = open_ms + 3_599_999
            raw.append([
                open_ms,
                "1.0", "1.2", "0.9", "1.1", "100",
                close_ms,
                "110", 10, "55", "60.5", "0",
            ])

        client._get_json = Mock(side_effect=[raw, []])
        result = client.get_klines_between_paginated(
            symbol="ERAUSDT",
            interval="1h",
            start=base,
            end=base + pd.to_timedelta(3, unit="h"),
        )

        self.assertEqual(len(result), 2)
        self.assertEqual(client._get_json.call_count, 2)
        self.assertEqual(
            result["open_time"].iloc[0],
            pd.Timestamp("2026-07-17T00:00:00Z"),
        )

    def test_unconfirmed_bearish_pullback_is_risk(self):
        features = {
            "rsi_1d": 55.0,
            "rsi_4h": 55.0,
            "stoch_1h": 10.0,
            "stoch_15m": 12.0,
            "pullback_trigger": {
                "confirmed": False,
                "previous_k": 8.0,
            },
            "hhll_4h": {
                "structure": "CHOPPY",
                "score_bonus": 0,
            },
            "quote_volume": 10_000_000,
            "ema_4h": {
                "alignment": "BULL_PARTIAL",
            },
            "vwap": {
                "vwap_signal": "ABOVE",
            },
            "cvd": {
                "cvd_signal": "BEARISH_DIVERGENCE",
            },
            "obv": {
                "accumulation": False,
                "obv_trend": "BULLISH",
                "divergence": None,
                "obv_signal": "TREND_CONFIRMED",
            },
        }

        result = check_pullback(features)

        self.assertTrue(result["eligible"])
        self.assertEqual(
            result["status"],
            "WAIT_TRIGGER_RISK",
        )
        self.assertIn(
            "BEARISH_DIVERGENCE",
            result["risk_flags"],
        )


if __name__ == "__main__":
    unittest.main()
