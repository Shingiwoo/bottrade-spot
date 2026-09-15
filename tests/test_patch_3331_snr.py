from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from screener_v33.admission import select_gainer_diagnostic_candidates
from screener_v33.config import VERSION
from screener_v33.indicators import structural_trade_reference
from screener_v33.signals import is_revalidation_candidate, revalidate_candidate
from screener_v33.smc import extract_smc_confluence, structure_events
from screener_v33.support_resistance import (
    build_zones_for_frame,
    confirmed_pivot_seeds,
    extract_support_resistance,
)
from screener_v33.telegram_notifier import notify_scan


def frame(closes: list[float], minutes: int = 5) -> pd.DataFrame:
    times = pd.date_range("2026-07-27", periods=len(closes), freq=f"{minutes}min", tz="UTC")
    rows = []
    previous = closes[0]
    for i, close in enumerate(closes):
        open_ = previous
        rows.append({
            "open_time": times[i],
            "close_time": times[i] + pd.to_timedelta(minutes, unit="min") - pd.to_timedelta(1, unit="ms"),
            "open": open_,
            "high": max(open_, close) + 0.02,
            "low": min(open_, close) - 0.02,
            "close": close,
            "volume": 1000.0 + i,
            "quote_volume": 100_000.0 + i * 1000.0,
        })
        previous = close
    return pd.DataFrame(rows)


def stale_bullish_then_bearish_frame() -> pd.DataFrame:
    closes = [10.0, 9.0, 8.0, 9.0, 10.0, 9.0, 7.5, 8.5, 10.5, 9.8, 11.0, 9.2, 7.2, 6.7]
    highs = [10.2, 9.2, 8.2, 9.2, 10.2, 9.2, 8.0, 8.8, 10.7, 10.0, 11.2, 11.0, 9.4, 7.4]
    lows = [9.8, 8.8, 7.8, 8.8, 9.8, 8.8, 7.3, 8.2, 10.0, 9.5, 10.8, 9.0, 7.0, 6.5]
    times = pd.date_range("2026-07-24", periods=len(closes), freq="5min", tz="UTC")
    return pd.DataFrame({
        "open_time": times,
        "close_time": times + pd.to_timedelta(5, unit="min") - pd.to_timedelta(1, unit="ms"),
        "open": closes,
        "high": highs,
        "low": lows,
        "close": closes,
        "quote_volume": [100_000.0] * len(closes),
    })


class Patch3331SnrTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_pivot_seed_is_available_only_after_right_confirmation(self):
        data = stale_bullish_then_bearish_frame()
        seeds = confirmed_pivot_seeds(data, left=1, right=1)
        low = next(seed for seed in seeds if seed.direction == "SUPPORT")
        self.assertEqual(low.origin_index, 2)
        self.assertEqual(low.available_index, 3)
        self.assertGreater(low.available_index, low.origin_index)

    def test_zone_lifecycle_tracks_touch_and_broken_state(self):
        data = stale_bullish_then_bearish_frame()
        result = build_zones_for_frame(
            data,
            timeframe="5m",
            include_pivots=True,
            include_donchian=False,
        )
        self.assertTrue(result["available"])
        self.assertTrue(any(zone["touch_episodes"] >= 1 for zone in result["zones"]))
        self.assertTrue(any(zone["state"] == "BROKEN" for zone in result["zones"]))

    def test_nearest_resistance_room_is_computed(self):
        data = frame([10.0, 10.2, 10.5, 10.2, 10.0, 10.3, 10.6, 10.3, 10.2])
        result = extract_support_resistance({"15m": data}, entry_reference=10.2)
        self.assertIn("room_gate_pass", result)
        self.assertIn("nearest_resistance_room_pct", result)

    def test_trade_plan_keeps_near_resistance_as_context_and_enforces_tp1_floor(self):
        data_1h = frame([10 + i * 0.02 for i in range(80)], minutes=60)
        data_4h = frame([9 + i * 0.03 for i in range(80)], minutes=240)
        data_1d = frame([8 + i * 0.05 for i in range(80)], minutes=1440)
        sr = {
            "available": True,
            "nearest_support": {
                "base_price": 9.9,
                "bottom": 9.85,
                "top": 9.95,
                "timeframe": "15m",
            },
            "nearest_resistance": {
                "bottom": 10.1,
                "top": 10.2,
                "timeframe": "15m",
                "zone_id": "15m:R",
            },
            "nearest_resistance_room_pct": 1.0,
            "room_gate_pass": False,
            "structural_invalid": 9.8,
            "by_timeframe": {"15m": {"atr": 0.05}},
        }
        plan = structural_trade_reference(
            entry=10.0,
            base="TEST",
            df_1h=data_1h,
            df_4h=data_4h,
            df_1d=data_1d,
            df_15m=data_1h.tail(60),
            mode="PULLBACK",
            support_resistance=sr,
        )
        self.assertNotIn("NEAREST_RESISTANCE_ROOM_BELOW_MIN", plan["plan_blockers"])
        self.assertGreaterEqual(plan["tp1_pct"] + 1e-9, 4.0)
        self.assertTrue(plan["nearest_resistance_before_tp1"])
        self.assertTrue(plan["complete"], plan["plan_blockers"])

    def test_stale_bullish_sequence_is_retired_by_bearish_break(self):
        data = stale_bullish_then_bearish_frame()
        structure = structure_events(data, left=1, right=1)
        self.assertEqual(structure["last_event"]["direction"], "BEARISH")
        self.assertFalse(structure["fresh_bullish_choch_then_bos"])
        record = {
            "hhll_1h": {"structure": "UPTREND"},
            "ema_1h": {"alignment": "FULL_BULL"},
            "hhll_4h": {"structure": "UPTREND"},
            "ema_4h": {"alignment": "FULL_BULL"},
        }
        smc = extract_smc_confluence(record, data, data)
        self.assertGreaterEqual(smc["score"], 0)
        self.assertLessEqual(smc["score"], 5)
        self.assertFalse(smc["ready_direction_gate"]["passed"])

    @patch("screener_v33.signals.extract_support_resistance")
    @patch("screener_v33.signals.extract_smc_confluence")
    @patch("screener_v33.signals.main_trigger_contract")
    def test_ready_is_blocked_on_bearish_smc_direction(
        self,
        trigger_contract: Mock,
        smc_extract: Mock,
        sr_extract: Mock,
    ):
        trigger_contract.return_value = {
            "passed": True,
            "reason": "PULLBACK_5M_EMA13_RECLAIM",
            "evidence": {"ema_reclaim": True},
        }
        smc_extract.return_value = {
            "score": 0,
            "structure_score": 3,
            "execution_readiness_score": 0,
            "ready_direction_gate": {
                "passed": False,
                "conflicts": ["LATEST_INTERNAL_BREAK_BEARISH"],
            },
        }
        sr_extract.return_value = {
            "available": True,
            "room_gate_pass": True,
            "nearest_resistance": None,
        }
        record = {
            "schema_version": "3.3.32",
            "symbol": "LINKUSDT",
            "status": "WAIT_TRIGGER",
            "best_mode": "PULLBACK",
            "ema_4h": {"alignment": "FULL_BULL"},
            "hhll_4h": {"structure": "ACCUMULATION"},
            "support_resistance": {
                "available": True,
                "nearest_resistance": {"bottom": 10.0},
                "room_gate_pass": True,
            },
            "trade_reference": {
                "complete": True,
                "entry_reference": 8.78,
                "entry_zone": [8.75, 8.81],
                "invalid_below": 8.53,
                "targets": [{"price": 10.034, "source": "SWING_HIGH_1D"}],
            },
        }
        data = frame([8.7] * 20 + [8.75, 8.78, 8.80])
        result = revalidate_candidate(
            record,
            {"lastPrice": "8.80", "bidPrice": "8.799", "askPrice": "8.80"},
            data,
            pd.Timestamp("2026-07-27T10:00:00Z"),
            "MAIN",
            trigger_interval="5m",
            phase_frame=data,
        )
        self.assertEqual(result["status"], "WAIT_FRESH_BULLISH_STRUCTURE")
        self.assertNotIn("canonical_signal", result)

    def test_gainer_diagnostic_admission_is_ranked_and_non_revalidating(self):
        tickers = [
            {"symbol": "AUSDT", "lastPrice": "1", "quoteVolume": "100000", "priceChangePercent": "5"},
            {"symbol": "BUSDT", "lastPrice": "1", "quoteVolume": "200000", "priceChangePercent": "12"},
            {"symbol": "CUSDT", "lastPrice": "1", "quoteVolume": "500000", "priceChangePercent": "1"},
        ]
        selected = select_gainer_diagnostic_candidates(tickers)
        self.assertEqual(selected[0]["symbol"], "BUSDT")
        self.assertEqual({item["symbol"] for item in selected}, {"AUSDT", "BUSDT"})
        self.assertFalse(is_revalidation_candidate({"diagnostic_only": True, "status": "WAIT_TRIGGER"}, "MAIN"))

    @patch("screener_v33.telegram_notifier.requests.post")
    def test_shadow_dedup_ignores_snapshot_timestamp(self, post: Mock):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"ok": True}
        post.return_value = response
        base = {
            "symbol": "TRXUSDT",
            "best_mode": "PUMP_SQUEEZE",
            "status": "WAIT_TRIGGER",
            "plan_generation_id": "PG-1",
            "score": 70,
            "smc_confluence": {
                "production_confluence": True,
                "structure_score": 4,
                "execution_readiness_score": 4,
                "positives": ["FRESH_INTERNAL_CHOCH_THEN_BOS"],
                "warnings": [],
                "internal_execution": {"last_event": {"direction": "BULLISH", "kind": "BOS", "level": 1.0}},
                "setup_structure": {"last_event": {"direction": "BULLISH", "kind": "BOS", "level": 1.0}},
                "dealing_range": {"zone": "DISCOUNT"},
                "liquidity": {"sweep": None},
            },
        }
        first = dict(base, snapshot_as_of="2026-07-27T10:00:00Z")
        second = dict(base, snapshot_as_of="2026-07-27T10:15:00Z")
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": "123:abc",
                "TELEGRAM_CHAT_ID": "-1001",
                "SCREENER_TELEGRAM_ENABLED": "1",
                "SCREENER_TELEGRAM_NOTIFY_READY": "0",
                "SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW": "1",
                "SCREENER_TELEGRAM_NOTIFY_DURING_SHADOW": "1",
                "SCREENER_TELEGRAM_DELIVERY_STORE": str(Path(tmp) / "delivery.json"),
                "SCREENER_ENV_FILE": str(Path(tmp) / "none.env"),
            },
            clear=False,
        ):
            a = notify_scan([first], [], historical=False, shadow_mode=True)
            b = notify_scan([second], [], historical=False, shadow_mode=True)
        self.assertEqual(a["delivered"], 1)
        self.assertEqual(b["deduplicated"], 1)
        self.assertEqual(post.call_count, 1)


if __name__ == "__main__":
    unittest.main()
