import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.config import VERSION
from screener_v33.engine import (
    partition_main_results,
    resolve_watch_plan_adaptive,
)
from screener_v33.indicators import resolve_trade_sequence


def kline(open_time, high, low):
    open_ts = pd.Timestamp(open_time)
    return {
        "open_time": open_ts,
        "high": high,
        "low": low,
        "close_time": open_ts + pd.to_timedelta(1, unit="m")
            - pd.to_timedelta(1, unit="ms"),
    }


class Patch335Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_main_risk_is_not_sendable(self):
        sendable, risk, blocked = partition_main_results([
            {"status": "WAIT_TRIGGER"},
            {"status": "WAIT_TRIGGER_RISK"},
            {"status": "BLOCKED_RR"},
        ])
        self.assertEqual([item["status"] for item in sendable], ["WAIT_TRIGGER"])
        self.assertEqual([item["status"] for item in risk], ["WAIT_TRIGGER_RISK"])
        self.assertEqual([item["status"] for item in blocked], ["BLOCKED_RR"])

    def test_aggregate_trades_method_exists_on_real_client(self):
        client = BinancePublicClient(base_url="https://example.invalid")
        self.assertTrue(callable(client.get_aggregate_trades_between_paginated))

    def test_aggregate_trades_pagination(self):
        client = BinancePublicClient(base_url="https://example.invalid")
        start = pd.Timestamp("2026-07-21T00:49:00Z")
        first = [
            {
                "a": index,
                "p": "0.0776",
                "q": "1",
                "T": int(start.timestamp() * 1000) + index,
                "m": False,
            }
            for index in range(1000)
        ]
        second = [{
            "a": 1000,
            "p": "0.0780",
            "q": "1",
            "T": int(start.timestamp() * 1000) + 1001,
            "m": False,
        }]
        client._get_json = Mock(side_effect=[first, second])
        frame = client.get_aggregate_trades_between_paginated(
            symbol="ERAUSDT",
            start=start,
            end=start + pd.to_timedelta(1, unit="m")
                - pd.to_timedelta(1, unit="ms"),
        )
        self.assertEqual(len(frame), 1001)
        self.assertEqual(client._get_json.call_count, 2)
        self.assertEqual(frame["agg_id"].iloc[-1], 1000)

    def test_trade_sequence_entry_then_target(self):
        base = pd.Timestamp("2026-07-21T00:49:00Z")
        trades = pd.DataFrame([
            {"agg_id": 1, "price": 0.0775, "time": base},
            {"agg_id": 2, "price": 0.0776,
             "time": base + pd.to_timedelta(769, unit="ms")},
            {"agg_id": 3, "price": 0.0800,
             "time": base + pd.to_timedelta(1, unit="s")},
        ])
        result = resolve_trade_sequence(
            trades=trades,
            entry_price=0.077595,
            stop_price=0.07371525,
            target_price=0.1008735,
        )
        self.assertEqual(result["outcome"], "FILLED_NO_EVENT")
        self.assertEqual(
            result["entry_time"],
            "2026-07-21T00:49:00.769000+00:00",
        )

    def test_adaptive_replay_uses_agg_trades_and_continues(self):
        ambiguous_1h = pd.DataFrame([
            kline("2026-07-21T00:00:00Z", 0.1100, 0.0700),
        ])
        ambiguous_15m = pd.DataFrame([
            kline("2026-07-21T00:45:00Z", 0.0900, 0.0700),
        ])
        one_minute = pd.DataFrame([
            kline("2026-07-21T00:49:00Z", 0.0899, 0.0763),
            kline("2026-07-21T02:32:00Z", 0.1012, 0.0985),
        ])
        entry_base = pd.Timestamp("2026-07-21T00:49:00Z")
        target_base = pd.Timestamp("2026-07-21T02:32:00Z")
        entry_trades = pd.DataFrame([
            {"agg_id": 1, "price": 0.0775, "time": entry_base},
            {"agg_id": 2, "price": 0.0776,
             "time": entry_base + pd.to_timedelta(769, unit="ms")},
            {"agg_id": 3, "price": 0.0800,
             "time": entry_base + pd.to_timedelta(2, unit="s")},
        ])
        target_trades = pd.DataFrame([
            {"agg_id": 4, "price": 0.1008, "time": target_base},
            {"agg_id": 5, "price": 0.1009,
             "time": target_base + pd.to_timedelta(32_722, unit="ms")},
        ])

        fake = Mock()
        fake.get_klines_between_paginated.side_effect = [
            ambiguous_1h, ambiguous_15m, one_minute,
        ]
        fake.get_aggregate_trades_between_paginated.side_effect = [
            entry_trades, target_trades,
        ]

        result = resolve_watch_plan_adaptive(
            client=fake,
            symbol="ERAUSDT",
            start=pd.Timestamp("2026-07-16T23:59:59Z"),
            end=pd.Timestamp("2026-07-23T23:59:59Z"),
            entry_price=0.077595,
            stop_price=0.07371525,
            target_price=0.1008735,
        )
        self.assertEqual(result["outcome"], "TARGET_FIRST")
        self.assertEqual(result["resolution"], "aggTrades")
        self.assertEqual(
            result["entry_time"],
            "2026-07-21T00:49:00.769000+00:00",
        )
        self.assertEqual(
            result["event_time"],
            "2026-07-21T02:32:32.722000+00:00",
        )


if __name__ == "__main__":
    unittest.main()
