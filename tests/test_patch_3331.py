from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from screener_v33.config import VERSION
from screener_v33.smc import (
    confirmed_pivots,
    extract_smc_confluence,
    structure_events,
)
from screener_v33.telegram_notifier import notify_scan


def structure_frame() -> pd.DataFrame:
    closes = [10.0, 9.0, 8.0, 9.0, 10.0, 9.0, 7.5, 8.5, 10.5, 9.8, 11.0]
    highs = [10.2, 9.2, 8.2, 9.2, 10.2, 9.2, 8.0, 8.8, 10.7, 10.0, 11.2]
    lows = [9.8, 8.8, 7.8, 8.8, 9.8, 8.8, 7.3, 8.2, 10.0, 9.5, 10.8]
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


def ready_record() -> dict:
    return {
        "symbol": "TESTUSDT",
        "best_mode": "PULLBACK",
        "status": "READY_SIGNAL",
        "plan_generation_id": "PG-test",
        "canonical_signal": {
            "ready_at": "2026-07-24T01:00:00+00:00",
            "entry_zone": [1.0, 1.01],
            "invalid_below": 0.98,
            "targets": [{"price": 1.05}],
            "rr": 2.5,
            "trigger_closed_at": "2026-07-24T00:59:59+00:00",
        },
        "smc_confluence": {
            "score": 6,
            "production_confluence": True,
            "positives": ["INTERNAL_CHOCH_THEN_BOS", "DISCOUNT_ZONE"],
            "warnings": [],
            "swing_bias_1h": "BULLISH",
            "swing_bias_4h": "BULLISH",
            "dealing_range": {"zone": "DISCOUNT"},
            "liquidity": {"sweep": {"type": "EQL_SWEEP_RECLAIM"}},
            "internal_execution": {"last_event": {"direction": "BULLISH"}},
        },
    }


class Patch3331Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_pivot_requires_right_side_confirmation(self):
        full = structure_frame()
        highs_short, lows_short = confirmed_pivots(full.iloc[:3], left=1, right=1)
        self.assertEqual(highs_short, [])
        self.assertEqual(lows_short, [])
        _, lows_confirmed = confirmed_pivots(full.iloc[:4], left=1, right=1)
        self.assertTrue(any(pivot.index == 2 for pivot in lows_confirmed))

    def test_internal_choch_then_bos_sequence(self):
        result = structure_events(structure_frame(), left=1, right=1)
        self.assertTrue(result["bullish_choch_then_bos"])
        self.assertEqual(result["bullish_choch"]["kind"], "CHOCH")
        self.assertEqual(result["bullish_bos_after_choch"]["kind"], "BOS")

    def test_smc_payload_has_direction_gate(self):
        record = {
            "hhll_1h": {"structure": "UPTREND"},
            "ema_1h": {"alignment": "FULL_BULL"},
            "hhll_4h": {"structure": "UPTREND"},
            "ema_4h": {"alignment": "FULL_BULL"},
        }
        payload = extract_smc_confluence(record, structure_frame(), structure_frame())
        self.assertFalse(payload["shadow_only"])
        self.assertEqual(
            payload["policy"],
            "RECENCY_AWARE_SMC_WITH_FAIL_CLOSED_DIRECTION_GATE",
        )
        self.assertIn("structure_score", payload)
        self.assertIn("execution_readiness_score", payload)
        self.assertIn("ready_direction_gate", payload)
        self.assertIn("internal_execution", payload)
        self.assertIn("dealing_range", payload)
        self.assertIn("order_blocks", payload)
        self.assertIn("fair_value_gaps", payload)

    @patch("screener_v33.telegram_notifier.requests.post")
    def test_telegram_ready_delivery_is_deduplicated(self, post: Mock):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"ok": True, "result": {"message_id": 1}}
        post.return_value = response
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": "123:abc",
                "TELEGRAM_CHAT_ID": "-1001234567890",
                "SCREENER_TELEGRAM_ENABLED": "1",
                "SCREENER_TELEGRAM_NOTIFY_READY": "1",
                "SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW": "0",
                "SCREENER_TELEGRAM_DELIVERY_STORE": str(Path(tmp) / "delivery.json"),
                "SCREENER_ENV_FILE": str(Path(tmp) / "missing.env"),
            },
            clear=False,
        ):
            first = notify_scan([ready_record()], [], historical=False, shadow_mode=False)
            second = notify_scan([ready_record()], [], historical=False, shadow_mode=False)
        self.assertEqual(first["delivered"], 1)
        self.assertEqual(second["deduplicated"], 1)
        self.assertEqual(post.call_count, 1)

    @patch("screener_v33.telegram_notifier.requests.post")
    def test_private_group_smc_shadow_notification(self, post: Mock):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"ok": True}
        post.return_value = response
        candidate = ready_record()
        candidate["status"] = "WAIT_TRIGGER"
        candidate.pop("canonical_signal")
        candidate["snapshot_as_of"] = "2026-07-24T01:00:00+00:00"
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": "123:abc",
                "TELEGRAM_CHAT_ID": "-1001234567890",
                "SCREENER_TELEGRAM_ENABLED": "1",
                "SCREENER_TELEGRAM_NOTIFY_READY": "0",
                "SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW": "1",
                "SCREENER_TELEGRAM_NOTIFY_DURING_SHADOW": "1",
                "SCREENER_TELEGRAM_DELIVERY_STORE": str(Path(tmp) / "delivery.json"),
                "SCREENER_ENV_FILE": str(Path(tmp) / "missing.env"),
            },
            clear=False,
        ):
            result = notify_scan([candidate], [], historical=False, shadow_mode=True)
        self.assertEqual(result["shadow_attempted"], 1)
        self.assertEqual(result["delivered"], 1)
        sent_payload = post.call_args.kwargs["json"]
        self.assertEqual(sent_payload["chat_id"], "-1001234567890")
        self.assertIn("SMC SHADOW WATCH", sent_payload["text"])


if __name__ == "__main__":
    unittest.main()
