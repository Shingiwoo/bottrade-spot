from __future__ import annotations

import unittest
from unittest.mock import Mock

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import VERSION
from screener_v33.market_guard import evaluate_live_ticker_guard
from screener_v33.signals import (
    _canonicalize_pre_pump_ready_state,
    revalidate_candidate,
)
from screener_v33.support_resistance import merge_support_resistance


def active_info(symbol: str = "TESTUSDT", *, status: str = "TRADING") -> dict:
    return {
        "symbol": symbol,
        "status": status,
        "baseAsset": symbol.removesuffix("USDT"),
        "quoteAsset": "USDT",
        "isSpotTradingAllowed": True,
        "orderTypes": ["LIMIT", "MARKET"],
    }


def ticker(
    symbol: str,
    now: pd.Timestamp,
    *,
    bid: float = 1.0,
    ask: float = 1.001,
    bid_qty: float = 100.0,
    ask_qty: float = 100.0,
    status: str = "TRADING",
) -> dict:
    return {
        "symbol": symbol,
        "lastPrice": str(ask),
        "bidPrice": str(bid),
        "askPrice": str(ask),
        "bidQty": str(bid_qty),
        "askQty": str(ask_qty),
        "quoteVolume": "1000000",
        "priceChangePercent": "4",
        "closeTime": int(now.timestamp() * 1000),
        "_market_guard_required": True,
        "exchange_status": status,
        "is_spot_trading_allowed": True,
        "quote_asset": "USDT",
        "order_types": ["LIMIT", "MARKET"],
        "market_universe_eligible": status == "TRADING",
    }


def trigger_frame(close_time: pd.Timestamp, close: float = 1.001) -> pd.DataFrame:
    return pd.DataFrame([{
        "open_time": close_time - pd.to_timedelta(5, unit="min") + pd.to_timedelta(1, unit="ms"),
        "close_time": close_time,
        "open": 1.0,
        "high": 1.01,
        "low": 0.999,
        "close": close,
        "volume": 100.0,
        "quote_volume": 100.0,
        "trades": 10,
        "taker_buy_base": 60.0,
        "taker_buy_quote": 60.0,
        "ignore": 0,
    }])


def ready_record() -> dict:
    return {
        "schema_version": "3.3.34",
        "symbol": "TESTUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": "PULLBACK",
        "score": 70.0,
        "snapshot_as_of": "2026-08-01T00:00:00Z",
        "change_24h": 4.0,
        "plan_generation_id": "PG-TEST",
        "trade_reference": {
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.97,
            "targets": [
                {"price": 1.04, "source": "TEST"},
                {"price": 1.08, "source": "TEST"},
                {"price": 1.12, "source": "TEST"},
            ],
        },
    }


class Patch3334MarketGuardTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_active_universe_excludes_break_and_keeps_trading(self):
        now = pd.Timestamp.now(tz="UTC")
        client = BinancePublicClient(base_url="https://example.invalid")
        client._get_json = Mock(side_effect=[
            {
                "symbols": [
                    active_info("ACTIVEUSDT"),
                    active_info("LOKAUSDT", status="BREAK"),
                ]
            },
            [
                ticker("ACTIVEUSDT", now),
                ticker("LOKAUSDT", now, status="BREAK", bid=0, ask=0, bid_qty=0, ask_qty=0),
            ],
        ])
        rows = client.get_all_tickers("USDT")
        self.assertEqual([row["symbol"] for row in rows], ["ACTIVEUSDT"])
        self.assertTrue(rows[0]["market_guard"]["passed"])

    def test_exact_ticker_preserves_break_status_for_fail_closed_revalidation(self):
        now = pd.Timestamp.now(tz="UTC")
        client = BinancePublicClient(base_url="https://example.invalid")
        client._get_json = Mock(side_effect=[
            {"symbols": [active_info("LOKAUSDT", status="BREAK")]},
            ticker("LOKAUSDT", now, status="BREAK", bid=0, ask=0, bid_qty=0, ask_qty=0),
        ])
        row = client.get_ticker("LOKAUSDT")
        guard = evaluate_live_ticker_guard(row, validated_at=now)
        self.assertFalse(guard["passed"])
        self.assertEqual(guard["failure_status"], "NON_TRADING_MARKET")
        self.assertEqual(guard["exchange_status"], "BREAK")

    def test_zero_live_book_cannot_fallback_to_last_price(self):
        now = pd.Timestamp("2026-08-01T03:20:00Z")
        result = revalidate_candidate(
            ready_record(),
            ticker("TESTUSDT", now, bid=0, ask=0, bid_qty=0, ask_qty=0),
            trigger_frame(now - pd.to_timedelta(1, unit="s")),
            now,
            "MAIN",
            trigger_interval="5m",
        )
        self.assertEqual(result["status"], "NON_EXECUTABLE_MARKET")
        self.assertNotIn("canonical_signal", result)
        self.assertEqual(
            result["revalidation"]["reason"],
            "LIVE_ORDERBOOK_UNAVAILABLE",
        )

    def test_stale_trigger_candle_cannot_be_ready(self):
        now = pd.Timestamp("2026-08-01T03:20:00Z")
        result = revalidate_candidate(
            ready_record(),
            ticker("TESTUSDT", now),
            trigger_frame(now - pd.to_timedelta(1, unit="h")),
            now,
            "MAIN",
            trigger_interval="5m",
        )
        self.assertEqual(result["status"], "STALE_MARKET_DATA")
        self.assertEqual(result["revalidation"]["reason"], "STALE_TRIGGER_CANDLE")
        self.assertNotIn("canonical_signal", result)

    def test_merged_htf_resistance_inside_price_forces_zero_room(self):
        current = {
            "by_timeframe": {
                "5m": {
                    "atr": 0.01,
                    "zones": [{
                        "zone_id": "5m:R:FAR",
                        "state": "ACTIVE",
                        "direction": "RESISTANCE",
                        "bottom": 1.10,
                        "top": 1.12,
                        "strength_score": 20.0,
                    }],
                }
            }
        }
        existing = {
            "by_timeframe": {
                "1h": {
                    "atr": 0.02,
                    "zones": [{
                        "zone_id": "1h:R:INSIDE",
                        "state": "ACTIVE",
                        "direction": "RESISTANCE",
                        "bottom": 0.99,
                        "top": 1.02,
                        "strength_score": 80.0,
                    }],
                }
            }
        }
        merged = merge_support_resistance(
            current,
            existing,
            refreshed_timeframes=("5m",),
            entry_reference=1.0,
        )
        self.assertEqual(merged["nearest_resistance"]["zone_id"], "1h:R:INSIDE")
        self.assertTrue(merged["inside_active_resistance"])
        self.assertEqual(merged["nearest_resistance_room_pct"], 0.0)
        self.assertFalse(merged["room_gate_pass"])

    def test_ready_canonicalization_removes_resolved_retest_blocker(self):
        now = pd.Timestamp("2026-08-01T03:20:00Z")
        finalized = _canonicalize_pre_pump_ready_state(
            {
                "status": "WAIT_RETEST",
                "retest_required": True,
                "blockers": ["PREMIUM_ZONE_RETEST_REQUIRED"],
            },
            strategy_evidence={"retest_accepted": True},
            support_resistance={
                "room_gate_pass": True,
                "nearest_resistance_room_pct": 5.0,
                "support_maturity_gate_pass": True,
                "nearest_support": {"zone_id": "15m:S"},
                "nearest_resistance": {"zone_id": "1h:R"},
            },
            validated_at=now,
        )
        self.assertEqual(finalized["status"], "READY_SIGNAL")
        self.assertTrue(finalized["retest_accepted"])
        self.assertTrue(finalized["room_gate_pass"])
        self.assertEqual(finalized["blockers"], [])


if __name__ == "__main__":
    unittest.main()
