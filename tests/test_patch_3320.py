import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.admission import (
    build_main_admission_policy,
    evaluate_pump_to_main_promotion,
    nearest_rank_quantile,
)
from screener_v33.config import VERSION, EvaluationContext
from screener_v33.engine import run_full_scan
from screener_v33.snapshot import (
    SymbolMarketSnapshot,
    augment_snapshot_for_main,
)
from scripts.build_stop_first_forensics_v3320 import extract_stop_first


def ticker(
    symbol: str,
    volume: float,
    *,
    count: int = 1000,
    bid: float = 1.0,
    ask: float = 1.001,
    change: float = 1.0,
) -> dict:
    return {
        "symbol": symbol,
        "lastPrice": "1.0",
        "quoteVolume": str(volume),
        "priceChangePercent": str(change),
        "bidPrice": str(bid),
        "askPrice": str(ask),
        "count": count,
    }


def pump_record(symbol: str) -> dict:
    return {
        "schema_version": "3.3.20",
        "symbol": symbol,
        "status": "WAIT_TRIGGER",
        "watch_lane": "PUMP_SQUEEZE",
        "sendable": True,
        "risk_flags": [],
        "core_score": 8,
        "trade_plan": {
            "status": "WAIT_TRIGGER",
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.97,
            "targets": [
                {"price": 1.04},
                {"price": 1.08},
                {"price": 1.12},
            ],
        },
        "entry_zone": [0.997, 1.003],
        "invalid_below": 0.97,
        "targets": [{"price": 1.04}],
    }


class FakeClient:
    def __init__(self, tickers):
        self.tickers = tickers
        self.intervals = []

    def get_all_tickers(self, quote):
        return list(self.tickers)

    def get_klines(self, symbol, interval, limit, as_of):
        self.intervals.append((symbol, interval, limit))
        return pd.DataFrame({
            "close": [1.0] * max(60, min(limit, 260)),
        })


class Patch3320Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_nearest_rank_quantile_is_exact(self):
        self.assertEqual(
            nearest_rank_quantile([10, 20, 30, 40, 50], 0.60),
            30.0,
        )
        self.assertEqual(
            nearest_rank_quantile([10, 20], 0.60),
            20.0,
        )

    def test_dynamic_core_is_not_static_two_million(self):
        rows = [
            ticker("AUSDT", 200_000),
            ticker("BUSDT", 500_000),
            ticker("CUSDT", 800_000),
            ticker("DUSDT", 1_000_000),
            ticker("EUSDT", 1_500_000),
        ]
        policy, core = build_main_admission_policy(rows, None)
        self.assertEqual(policy.core_threshold_usdt, 800_000.0)
        self.assertEqual(
            [item["symbol"] for item in core],
            ["EUSDT", "DUSDT", "CUSDT"],
        )
        self.assertNotEqual(
            policy.core_threshold_usdt,
            2_000_000.0,
        )

    def test_pump_promotion_requires_exact_quality_gates(self):
        rows = [
            ticker("COREUSDT", 3_000_000),
            ticker("PROMOUSDT", 1_000_000),
            ticker("LOWUSDT", 100_000),
        ]
        policy, _ = build_main_admission_policy(rows, None)
        decision = evaluate_pump_to_main_promotion(
            rows[1],
            pump_record("PROMOUSDT"),
            policy,
        )
        self.assertTrue(decision["eligible"])
        self.assertEqual(
            decision["admission"]["source"],
            "MAIN_PROMOTED_FROM_PUMP",
        )
        wide = ticker(
            "WIDEUSDT",
            1_000_000,
            bid=1.0,
            ask=1.02,
        )
        rejected = evaluate_pump_to_main_promotion(
            wide,
            pump_record("WIDEUSDT"),
            policy,
        )
        self.assertFalse(rejected["eligible"])
        self.assertIn(
            "PROMOTION_SPREAD_TOO_WIDE",
            rejected["reasons"],
        )

    def test_promoted_pump_snapshot_fetches_only_15m(self):
        client = FakeClient([])
        context = EvaluationContext.live()
        snapshot = SymbolMarketSnapshot(
            symbol="PROMOUSDT",
            ticker=MappingProxyType(ticker("PROMOUSDT", 1_000_000)),
            as_of=context.as_of,
            loaded_at=context.as_of,
            frames=MappingProxyType({
                "1w": pd.DataFrame({"close": [1.0]}),
                "1d": pd.DataFrame({"close": [1.0]}),
                "4h": pd.DataFrame({"close": [1.0]}),
                "1h": pd.DataFrame({"close": [1.0]}),
            }),
        )
        augmented, fetched = augment_snapshot_for_main(
            client,
            snapshot,
            context,
        )
        self.assertEqual(fetched, ["15m"])
        self.assertEqual(
            [interval for _, interval, _ in client.intervals],
            ["15m"],
        )
        self.assertIn("15m", augmented.frames)

    def test_full_scan_promotes_sendable_pump_into_main(self):
        rows = [
            ticker("COREUSDT", 3_000_000),
            ticker("PROMOUSDT", 1_000_000),
        ]
        client = FakeClient(rows)
        context = EvaluationContext.live()

        def fake_snapshot(client, symbol, ticker, context, need_main, need_pump):
            frames = {
                "1w": pd.DataFrame({"close": [1.0]}),
                "1d": pd.DataFrame({"close": [1.0]}),
                "4h": pd.DataFrame({"close": [1.0]}),
                "1h": pd.DataFrame({"close": [1.0]}),
            }
            if need_main:
                frames["15m"] = pd.DataFrame({"close": [1.0]})
            return SymbolMarketSnapshot(
                symbol=symbol,
                ticker=MappingProxyType(dict(ticker)),
                as_of=context.as_of,
                loaded_at=context.as_of,
                frames=MappingProxyType(frames),
            )

        def fake_main(*args, **kwargs):
            symbol = args[1]
            admission = kwargs.get("admission") or {}
            return {
                "symbol": symbol,
                "status": "WAIT_TRIGGER",
                "score": 10.0,
                "main_admission_source": admission.get("source"),
                "trade_reference": {"rr": 2.0},
            }

        def fake_pump(*args, **kwargs):
            return pump_record(args[1])

        metrics = {}
        with (
            patch("screener_v33.engine.load_symbol_snapshot", side_effect=fake_snapshot),
            patch("screener_v33.engine.analyze_coin", side_effect=fake_main),
            patch("screener_v33.engine.analyze_pump_watch", side_effect=fake_pump),
        ):
            main, pump = run_full_scan(
                client,
                context,
                run_main=True,
                run_pump=True,
                max_symbols=None,
                max_workers=1,
                revalidation_workers=1,
                stream_revalidate=False,
                metrics_sink=metrics,
            )
        sources = {
            row["symbol"]: row["main_admission_source"]
            for row in main
        }
        self.assertEqual(sources["COREUSDT"], "MAIN_CORE_DYNAMIC")
        self.assertEqual(
            sources["PROMOUSDT"],
            "MAIN_PROMOTED_FROM_PUMP",
        )
        self.assertEqual(metrics["universe"]["main_core_admitted"], 1)
        self.assertEqual(metrics["universe"]["main_promoted_from_pump"], 1)
        self.assertEqual(metrics["main"]["selected"], 2)
        self.assertEqual(metrics["main"]["evaluated"], 2)

    def test_stop_first_forensic_classifies_recovery_candidate(self):
        row = {
            "symbol": "OPUSDT",
            "best_mode": "PULLBACK",
            "historical_replay": {
                "replay_outcome": {"outcome": "STOP_FIRST"},
            },
            "canonical_signal": {
                "entry_reference": 1.0,
                "entry_zone": [0.99, 1.01],
                "invalid_below": 0.97,
                "targets": [{"price": 1.05}],
                "rr": 1.67,
                "replay_outcome": {
                    "outcome": "STOP_FIRST",
                    "event_time": "2026-07-23T01:00:00Z",
                    "stop_recovery": {
                        "stop_then_target": True,
                        "target_after_stop_time": "2026-07-23T02:00:00Z",
                    },
                },
            },
        }
        forensic = extract_stop_first(row)
        self.assertIsNotNone(forensic)
        self.assertEqual(
            forensic["forensic_class"],
            "INVALIDATION_TOO_TIGHT_CANDIDATE",
        )


if __name__ == "__main__":
    unittest.main()
