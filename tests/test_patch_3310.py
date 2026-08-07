import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.config import (
    BENCHMARK_PROXY_ASSETS,
    EXCLUDED_BASE_ASSETS,
    VERSION,
)
from screener_v33.signals import revalidate_candidate


def trigger_frame(close: float) -> pd.DataFrame:
    return pd.DataFrame([{
        "open_time": pd.Timestamp("2026-07-22T02:30:00Z"),
        "close_time": pd.Timestamp("2026-07-22T02:44:59.999Z"),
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


class Patch3310Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_wbtc_is_benchmark_proxy_and_excluded(self):
        self.assertIn("WBTC", BENCHMARK_PROXY_ASSETS)
        self.assertIn("WBTC", EXCLUDED_BASE_ASSETS)

    def test_client_filters_wbtcusdt_before_any_lane(self):
        client = BinancePublicClient(
            base_url="https://example.invalid"
        )
        now_ms = int(pd.Timestamp.now(tz="UTC").timestamp() * 1000)
        client._get_json = Mock(side_effect=[
            {
                "symbols": [
                    {
                        "symbol": "WBTCUSDT",
                        "status": "TRADING",
                        "baseAsset": "WBTC",
                        "quoteAsset": "USDT",
                        "isSpotTradingAllowed": True,
                        "orderTypes": ["LIMIT", "MARKET"],
                    },
                    {
                        "symbol": "MIRAUSDT",
                        "status": "TRADING",
                        "baseAsset": "MIRA",
                        "quoteAsset": "USDT",
                        "isSpotTradingAllowed": True,
                        "orderTypes": ["LIMIT", "MARKET"],
                    },
                ]
            },
            [
                {
                    "symbol": "WBTCUSDT",
                    "lastPrice": "66000",
                    "quoteVolume": "5000000",
                    "priceChangePercent": "2",
                    "bidPrice": "65999",
                    "askPrice": "66000",
                    "bidQty": "1",
                    "askQty": "1",
                    "closeTime": now_ms,
                },
                {
                    "symbol": "MIRAUSDT",
                    "lastPrice": "0.04",
                    "quoteVolume": "500000",
                    "priceChangePercent": "2",
                    "bidPrice": "0.0399",
                    "askPrice": "0.04",
                    "bidQty": "100",
                    "askQty": "100",
                    "closeTime": now_ms,
                },
            ],
        ])

        rows = client.get_all_tickers("USDT")
        symbols = {row["symbol"] for row in rows}

        self.assertNotIn("WBTCUSDT", symbols)
        self.assertIn("MIRAUSDT", symbols)

    def test_invalid_inside_entry_zone_cannot_be_ready(self):
        record = {
            "schema_version": "3.3.20",
            "symbol": "TESTUSDT",
            "status": "WAIT_TRIGGER",
            "best_mode": "PULLBACK",
            "score": 60.0,
            "snapshot_as_of": "2026-07-22T02:00:00Z",
            "change_24h": 2.0,
            "trade_reference": {
                "entry_reference": 100.0,
                "entry_zone": [99.7, 100.3],
                "invalid_below": 99.8,
                "targets": [
                    {"price": 104.0, "source": "SOURCE"},
                ],
            },
        }
        result = revalidate_candidate(
            record,
            {
                "symbol": "TESTUSDT",
                "lastPrice": "100.0",
                "bidPrice": "99.99",
                "askPrice": "100.0",
            },
            trigger_frame(100.1),
            pd.Timestamp("2026-07-22T02:46:00Z"),
            "MAIN",
        )

        self.assertEqual(
            result["status"],
            "INVALID_TRADE_PLAN",
        )
        self.assertFalse(result["sendable"])
        self.assertEqual(
            result["revalidation"]["reason"],
            "INVALIDATION_NOT_BELOW_ENTRY_ZONE",
        )
        self.assertNotIn("canonical_signal", result)

    def test_valid_invalidation_below_zone_can_be_ready(self):
        record = {
            "schema_version": "3.3.20",
            "symbol": "TESTUSDT",
            "status": "WAIT_TRIGGER",
            "best_mode": "PULLBACK",
            "score": 60.0,
            "snapshot_as_of": "2026-07-22T02:00:00Z",
            "change_24h": 2.0,
            "trade_reference": {
                "entry_reference": 100.0,
                "entry_zone": [99.7, 100.3],
                "invalid_below": 97.0,
                "targets": [
                    {"price": 104.0, "source": "SOURCE"},
                ],
            },
        }
        result = revalidate_candidate(
            record,
            {
                "symbol": "TESTUSDT",
                "lastPrice": "100.0",
                "bidPrice": "99.99",
                "askPrice": "100.0",
            },
            trigger_frame(100.1),
            pd.Timestamp("2026-07-22T02:46:00Z"),
            "MAIN",
        )

        self.assertEqual(result["status"], "READY_SIGNAL")
        signal = result["canonical_signal"]
        self.assertLess(
            signal["invalid_below"],
            signal["entry_zone"][0],
        )


if __name__ == "__main__":
    unittest.main()
