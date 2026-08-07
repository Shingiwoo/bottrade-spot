import json
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import EvaluationContext, VERSION
from screener_v33.engine import run_full_scan
from screener_v33.signals import (
    is_revalidation_candidate,
    revalidate_candidate,
    revalidate_symbol_records,
)


def trigger_frame(close: float) -> pd.DataFrame:
    return pd.DataFrame([{
        "open_time": pd.Timestamp("2026-07-22T02:15:00Z"),
        "close_time": pd.Timestamp("2026-07-22T02:29:59.999Z"),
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


def main_record(symbol: str = "MAINUSDT") -> dict:
    return {
        "schema_version": "3.3.20",
        "symbol": symbol,
        "status": "WAIT_TRIGGER",
        "best_mode": "PULLBACK",
        "score": 60.0,
        "snapshot_as_of": "2026-07-22T02:00:00Z",
        "change_24h": 2.0,
        "trade_reference": {
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.97,
            "targets": [
                {"price": 1.04, "source": "SOURCE"},
            ],
        },
    }


def pump_record(symbol: str = "MAINUSDT") -> dict:
    return {
        "schema_version": "3.3.20",
        "symbol": symbol,
        "status": "WAIT_TRIGGER",
        "watch_lane": "FAST_RELOAD",
        "core_score": 15,
        "sendable": True,
        "snapshot_as_of": "2026-07-22T02:00:00Z",
        "change_24h": 2.0,
        "entry_reference": 1.0,
        "entry_zone": [0.997, 1.003],
        "invalid_below": 0.97,
        "targets": [
            {"price": 1.04, "source": "SOURCE"},
        ],
        "trade_plan": {
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.97,
            "targets": [
                {"price": 1.04, "source": "SOURCE"},
            ],
        },
    }


class Patch339Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_main_wait_trigger_is_revalidation_candidate(self):
        self.assertTrue(
            is_revalidation_candidate(
                main_record(),
                "MAIN",
            )
        )

    def test_main_wait_trigger_promotes_to_ready_signal(self):
        record = revalidate_candidate(
            main_record(),
            {
                "symbol": "MAINUSDT",
                "lastPrice": "1.0",
                "bidPrice": "0.9998",
                "askPrice": "1.0",
            },
            trigger_frame(1.001),
            pd.Timestamp("2026-07-22T02:31:00Z"),
            "MAIN",
        )
        self.assertEqual(record["status"], "READY_SIGNAL")
        self.assertTrue(record["canonical_signal"]["entry_zone"])
        self.assertTrue(record["canonical_signal"]["targets"])

    def test_main_and_pump_share_one_fresh_fetch_pair(self):
        client = Mock()
        client.get_ticker.return_value = {
            "symbol": "MAINUSDT",
            "lastPrice": "1.0",
            "bidPrice": "0.9998",
            "askPrice": "1.0",
        }
        client.get_klines.return_value = trigger_frame(1.001)

        main, pump, metadata = revalidate_symbol_records(
            client,
            "MAINUSDT",
            main_record(),
            pump_record(),
        )

        self.assertEqual(client.get_ticker.call_count, 1)
        self.assertEqual(client.get_klines.call_count, 3)
        self.assertEqual(main["status"], "READY_SIGNAL")
        self.assertEqual(pump["status"], "READY_SIGNAL")
        self.assertEqual(metadata["candidate_count"], 2)
        self.assertEqual(metadata["ready_signal_count"], 2)

    def test_revalidation_error_fails_closed(self):
        client = Mock()
        client.get_ticker.side_effect = RuntimeError("ticker down")
        main, pump, metadata = revalidate_symbol_records(
            client,
            "MAINUSDT",
            main_record(),
            pump_record(),
        )
        self.assertFalse(metadata["success"])
        self.assertEqual(main["status"], "REVALIDATION_ERROR")
        self.assertEqual(pump["status"], "REVALIDATION_ERROR")
        self.assertFalse(main["sendable"])
        self.assertFalse(pump["sendable"])

    def test_ready_signal_is_emitted_before_slow_scan_finishes(self):
        tickers = [
            {
                "symbol": "FASTUSDT",
                "lastPrice": "1",
                "highPrice": "1.1",
                "lowPrice": "0.9",
                "quoteVolume": "3000000",
                "priceChangePercent": "2",
            },
            {
                "symbol": "SLOWUSDT",
                "lastPrice": "1",
                "highPrice": "1.1",
                "lowPrice": "0.9",
                "quoteVolume": "3000000",
                "priceChangePercent": "2",
            },
        ]
        client = Mock()
        client.get_all_tickers.return_value = tickers

        def load_snapshot(*args, **kwargs):
            symbol = kwargs["symbol"]
            if symbol == "SLOWUSDT":
                time.sleep(0.5)
            return Mock()

        def analyze(
            client,
            symbol,
            ticker,
            context,
            snapshot=None,
            admission=None,
        ):
            return main_record(symbol)

        def revalidate(
            client,
            symbol,
            main_value,
            pump_value,
        ):
            ready = dict(main_value)
            ready["status"] = "READY_SIGNAL"
            ready["canonical_signal"] = {
                "signal_id": f"id-{symbol}",
                "status": "READY_SIGNAL",
                "symbol": symbol,
                "lane": "PULLBACK",
                "ready_at": "2026-07-22T02:31:00+00:00",
                "entry_reference": 1.0,
                "entry_zone": [0.997, 1.003],
                "invalid_below": 0.97,
                "targets": [{"price": 1.04}],
                "anti_chase_pass": True,
                "before_pump_complete": True,
            }
            return ready, None, {
                "symbol": symbol,
                "performed": True,
                "success": True,
                "candidate_count": 1,
                "ready_signal_count": 1,
            }

        with tempfile.TemporaryDirectory() as temp:
            output_dir = Path(temp)
            result_holder = {}

            def execute_scan():
                try:
                    with (
                        patch(
                            "screener_v33.engine.load_symbol_snapshot",
                            side_effect=load_snapshot,
                        ),
                        patch(
                            "screener_v33.engine.analyze_coin",
                            side_effect=analyze,
                        ),
                        patch(
                            "screener_v33.engine.revalidate_symbol_records",
                            side_effect=revalidate,
                        ),
                    ):
                        result_holder["result"] = run_full_scan(
                            client,
                            EvaluationContext.live(),
                            run_main=True,
                            run_pump=False,
                            max_symbols=2,
                            max_workers=2,
                            output_dir=output_dir,
                            revalidation_workers=1,
                            stream_revalidate=True,
                        )
                except BaseException as exc:
                    result_holder["error"] = exc

            runner = threading.Thread(target=execute_scan)
            runner.start()
            ready_path = (
                output_dir / "ready_signal_stream_v3_3.jsonl"
            )
            emitted_while_running = False
            deadline = time.time() + 2.0
            while time.time() < deadline:
                if ready_path.exists() and ready_path.stat().st_size > 0:
                    emitted_while_running = runner.is_alive()
                    break
                time.sleep(0.01)
            runner.join(timeout=3.0)

            self.assertFalse(runner.is_alive())
            self.assertNotIn(
                "error",
                result_holder,
                msg=str(result_holder.get("error")),
            )
            self.assertIn("result", result_holder)
            self.assertTrue(emitted_while_running)
            rows = [
                json.loads(line)
                for line in ready_path.read_text().splitlines()
            ]
            self.assertTrue(
                any(row["symbol"] == "FASTUSDT" for row in rows)
            )

    def test_progress_tracks_streaming_revalidation(self):
        tickers = [{
            "symbol": "MAINUSDT",
            "lastPrice": "1",
            "highPrice": "1.1",
            "lowPrice": "0.9",
            "quoteVolume": "3000000",
            "priceChangePercent": "2",
        }]
        client = Mock()
        client.get_all_tickers.return_value = tickers

        with tempfile.TemporaryDirectory() as temp:
            with (
                patch(
                    "screener_v33.engine.load_symbol_snapshot",
                    return_value=Mock(),
                ),
                patch(
                    "screener_v33.engine.analyze_coin",
                    return_value=main_record(),
                ),
                patch(
                    "screener_v33.engine.revalidate_symbol_records",
                    return_value=(
                        main_record(),
                        None,
                        {
                            "symbol": "MAINUSDT",
                            "performed": True,
                            "success": True,
                            "candidate_count": 1,
                            "ready_signal_count": 0,
                        },
                    ),
                ),
            ):
                run_full_scan(
                    client,
                    EvaluationContext.live(),
                    run_main=True,
                    run_pump=False,
                    max_symbols=1,
                    max_workers=1,
                    output_dir=Path(temp),
                    revalidation_workers=1,
                    stream_revalidate=True,
                )

            progress = json.loads(
                (
                    Path(temp) / "scan_progress_v3_3.json"
                ).read_text()
            )
            self.assertEqual(progress["phase"], "COMPLETE")
            self.assertEqual(progress["scan_completed"], 1)
            self.assertEqual(
                progress["revalidation_submitted"],
                1,
            )
            self.assertEqual(
                progress["revalidation_completed"],
                1,
            )


if __name__ == "__main__":
    unittest.main()
