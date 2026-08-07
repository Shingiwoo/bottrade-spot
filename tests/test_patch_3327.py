import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.historical import replay_record_to_historical_ready
from screener_v33.signals import revalidate_candidate
from screener_v33.trigger_contracts import pump_phase_freshness_contract
from scripts.replay_missed_movers_v3327 import (
    locate_first_expansion,
    ranking_parity_evidence,
)


def candle_frame(
    closes,
    *,
    start="2026-07-23T00:00:00Z",
    interval_minutes=5,
    volumes=None,
):
    base = pd.Timestamp(start)
    volumes = volumes or [100.0] * len(closes)
    rows = []
    for index, close in enumerate(closes):
        open_time = base + pd.to_timedelta(
            index * interval_minutes,
            unit="min",
        )
        latest = index == len(closes) - 1
        open_price = close * (0.997 if latest else 1.0)
        rows.append({
            "open_time": open_time,
            "close_time": (
                open_time
                + pd.to_timedelta(interval_minutes, unit="min")
                - pd.to_timedelta(1, unit="ms")
            ),
            "open": open_price,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": float(close),
            "volume": float(volumes[index]),
            "quote_volume": float(volumes[index]),
            "trades": 10,
            "taker_buy_base": float(volumes[index]) * 0.6,
            "taker_buy_quote": float(volumes[index]) * 0.6,
            "ignore": 0,
        })
    return pd.DataFrame(rows)


def pump_record(schema="3.3.32"):
    plan = {
        "entry_reference": 100.0,
        "entry_zone": [99.7, 100.3],
        "invalid_below": 97.0,
        "targets": [
            {"price": 104.0, "source": "TEST"},
            {"price": 108.0, "source": "TEST"},
            {"price": 112.0, "source": "TEST"},
        ],
    }
    return {
        "schema_version": schema,
        "symbol": "TESTUSDT",
        "status": "WAIT_TRIGGER",
        "watch_lane": "PUMP_SQUEEZE",
        "sendable": True,
        "snapshot_as_of": "2026-07-23T00:00:00Z",
        "change_24h": 1.0,
        "price": 100.0,
        "core_score": 8,
        "core_score_max": 27,
        "trade_plan": plan,
        **plan,
    }


def strong_trigger_frame():
    closes = np.linspace(98.8, 99.45, 30)
    closes[-1] = 100.0
    volumes = [100.0] * 29 + [240.0]
    return candle_frame(closes, volumes=volumes)


def flat_phase_frame():
    return candle_frame(
        [100.0] * 30,
        interval_minutes=15,
        volumes=[100.0] * 30,
    )


class PartialBoundaryClient:
    def __init__(self):
        self.detection = pd.Timestamp("2026-07-20T00:31:46Z")
        self.frames = {
            "5m": pd.DataFrame([
                {
                    "open_time": pd.Timestamp("2026-07-20T00:25:00Z"),
                    "close_time": pd.Timestamp("2026-07-20T00:29:59.999Z"),
                    "open": 99.5,
                    "high": 99.7,
                    "low": 99.0,
                    "close": 99.5,
                    "volume": 100.0,
                    "quote_volume": 100.0,
                    "trades": 10,
                    "taker_buy_base": 60.0,
                    "taker_buy_quote": 60.0,
                    "ignore": 0,
                },
                {
                    "open_time": pd.Timestamp("2026-07-20T00:30:00Z"),
                    "close_time": pd.Timestamp("2026-07-20T00:34:59.999Z"),
                    "open": 96.0,
                    "high": 100.2,
                    "low": 96.0,
                    "close": 100.0,
                    "volume": 200.0,
                    "quote_volume": 200.0,
                    "trades": 20,
                    "taker_buy_base": 120.0,
                    "taker_buy_quote": 120.0,
                    "ignore": 0,
                },
            ]),
            "1m": candle_frame(
                [100.0, 104.5],
                start="2026-07-20T00:35:00Z",
                interval_minutes=1,
            ),
        }

    def get_klines_between_paginated(
        self, symbol, interval, start, end, **kwargs
    ):
        frame = self.frames.get(interval, pd.DataFrame()).copy()
        if frame.empty:
            return frame
        return frame[
            (frame["close_time"] >= pd.Timestamp(start))
            & (frame["open_time"] <= pd.Timestamp(end))
        ].reset_index(drop=True)

    def get_aggregate_trades_between_paginated(
        self, symbol, start, end, **kwargs
    ):
        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        if end_ts <= self.detection:
            rows = [
                (1, 100.0, "2026-07-20T00:31:40Z"),
            ]
        else:
            rows = [
                (2, 99.8, "2026-07-20T00:31:50Z"),
                (3, 100.0, "2026-07-20T00:32:30Z"),
                (4, 100.2, "2026-07-20T00:34:50Z"),
            ]
        data = pd.DataFrame([
            {
                "agg_id": agg_id,
                "price": price,
                "quantity": 1.0,
                "time": pd.Timestamp(timestamp),
                "is_buyer_maker": False,
            }
            for agg_id, price, timestamp in rows
        ])
        return data[
            (data["time"] >= start_ts)
            & (data["time"] <= end_ts)
        ].reset_index(drop=True)


class Patch3327Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_fresh_pump_squeeze_phase_is_accepted(self):
        result = pump_phase_freshness_contract(
            pump_record(),
            {
                "available": True,
                "phase": "NO_RECENT_IMPULSE",
                "episode_active": False,
            },
            pd.Timestamp("2026-07-23T00:20:00Z"),
        )
        self.assertTrue(result["passed"])
        self.assertTrue(result["evidence"]["age_pass"])

    def test_stale_ctsi_style_pump_snapshot_is_rejected(self):
        result = pump_phase_freshness_contract(
            pump_record(),
            {
                "available": True,
                "phase": "NO_RECENT_IMPULSE",
                "episode_active": False,
            },
            pd.Timestamp("2026-07-23T01:21:00Z"),
        )
        self.assertFalse(result["passed"])
        self.assertEqual(
            result["reason"],
            "PUMP_SQUEEZE_SETUP_SNAPSHOT_STALE",
        )
        self.assertGreater(
            result["evidence"]["setup_age_minutes"],
            result["evidence"]["max_setup_age_minutes"],
        )

    def test_old_active_continuation_phase_is_rejected(self):
        result = pump_phase_freshness_contract(
            pump_record(),
            {
                "available": True,
                "phase": "ACTIVE_CONTINUATION",
                "episode_active": True,
                "bars_since_peak": 12,
                "drawdown_from_peak_pct": 3.0,
            },
            pd.Timestamp("2026-07-23T00:20:00Z"),
        )
        self.assertFalse(result["passed"])
        self.assertEqual(
            result["reason"],
            "PUMP_SQUEEZE_PHASE_NOT_FRESH",
        )

    def test_revalidation_integrates_pump_phase_freshness(self):
        result = revalidate_candidate(
            pump_record(),
            {
                "lastPrice": "100.0",
                "bidPrice": "99.99",
                "askPrice": "100.0",
            },
            strong_trigger_frame(),
            pd.Timestamp("2026-07-23T01:21:00Z"),
            "PUMP",
            trigger_interval="5m",
            phase_frame=flat_phase_frame(),
        )
        self.assertEqual(result["status"], "WAIT_TRIGGER")
        self.assertTrue(
            result["revalidation"]["checks"]
            ["strategy_trigger_contract"]
        )
        self.assertFalse(
            result["revalidation"]["checks"]
            ["pump_phase_freshness"]
        )

    def test_partial_detection_candle_uses_only_post_detection_trades(self):
        record = pump_record(schema="3.3.26")
        record["snapshot_as_of"] = "2026-07-20T00:31:46Z"
        result = replay_record_to_historical_ready(
            PartialBoundaryClient(),
            record,
            "PUMP",
            pd.Timestamp("2026-07-20T00:31:46Z"),
            pd.Timestamp("2026-07-20T01:00:00Z"),
        )
        self.assertNotEqual(
            result.get("historical_replay", {}).get("status"),
            "INVALID_BEFORE_READY",
        )
        evidence = result["historical_replay"]["forensics"][
            "partial_detection_candle"
        ]
        self.assertTrue(evidence["available"])
        self.assertEqual(
            evidence["provenance"],
            "BINANCE_AGG_TRADES_AFTER_DETECTION",
        )
        self.assertGreater(evidence["low"], 97.0)

    def test_ranking_parity_uses_24h_reference_not_window_low(self):
        screenshot_at = pd.Timestamp("2026-07-24T03:04:59.999Z")
        start = screenshot_at - pd.to_timedelta(30, unit="h")
        rows = 361
        times = pd.date_range(start, periods=rows, freq="5min")
        closes = np.full(rows, 100.0)
        reference_at = screenshot_at - pd.to_timedelta(24, unit="h")
        for index, close_time in enumerate(times):
            if close_time > reference_at:
                fraction = min(
                    1.0,
                    (close_time - reference_at).total_seconds()
                    / pd.to_timedelta(24, unit="h").total_seconds(),
                )
                closes[index] = 100.0 + 39.31 * fraction
        frame = pd.DataFrame({
            "open_time": times - pd.to_timedelta(5, unit="min")
            + pd.to_timedelta(1, unit="ms"),
            "close_time": times,
            "open": closes,
            "high": closes * 1.001,
            "low": np.minimum(closes * 0.999, 95.0),
            "close": closes,
            "volume": 100.0,
            "quote_volume": 100.0,
        })
        parity = ranking_parity_evidence(
            frame,
            screenshot_at=screenshot_at,
            screenshot_change_pct=39.31,
        )
        self.assertTrue(parity["passed"])
        expansion = locate_first_expansion(
            frame,
            screenshot_at=screenshot_at,
            reference_price=parity["reference_price"],
            reference_at=pd.Timestamp(parity["reference_at"]),
        )
        self.assertTrue(expansion["threshold_reached"])
        self.assertEqual(
            expansion["method"],
            "RANKING_24H_REFERENCE_TO_FIRST_THRESHOLD_TOUCH",
        )
        self.assertGreater(expansion["anchor_price"], 99.0)

    def test_ranking_parity_mismatch_fails_closed(self):
        frame = candle_frame(
            [100.0] * 300,
            start="2026-07-22T00:00:00Z",
            interval_minutes=5,
        )
        screenshot_at = pd.Timestamp(frame.iloc[-1]["close_time"])
        parity = ranking_parity_evidence(
            frame,
            screenshot_at=screenshot_at,
            screenshot_change_pct=20.0,
        )
        self.assertFalse(parity["passed"])
        self.assertEqual(
            parity["reason"],
            "RANKING_24H_PARITY_MISMATCH",
        )

    def test_engine_contains_hard_revalidation_accounting_invariant(self):
        source = (ROOT / "screener_v33/engine.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("REVALIDATION_ACCOUNTING_MISMATCH", source)
        self.assertIn("REVALIDATION_ACCOUNTING=PASS", source)
        self.assertIn("pending_revalidation.pop(future)", source)


if __name__ == "__main__":
    unittest.main()
