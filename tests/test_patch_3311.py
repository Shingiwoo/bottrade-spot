import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import EvaluationContext, VERSION
from screener_v33.engine import (
    print_main_results,
    run_full_scan,
    save_outputs,
)
from screener_v33.observability import (
    create_scan_metrics,
    main_result_reason,
    print_scan_observability,
)


def ticker(symbol: str, volume: str = "3000000") -> dict:
    return {
        "symbol": symbol,
        "lastPrice": "1",
        "highPrice": "1.1",
        "lowPrice": "0.9",
        "quoteVolume": volume,
        "priceChangePercent": "2",
    }


def main_result(
    symbol: str,
    status: str = "WAIT_TRIGGER",
    rr: float = 2.5,
) -> dict:
    return {
        "schema_version": "3.3.20",
        "symbol": symbol,
        "best_mode": "PULLBACK",
        "status": status,
        "score": 60.0,
        "price": 1.0,
        "change_24h": 2.0,
        "hhll_4h": {"structure": "ACCUMULATION"},
        "ema_4h": {"alignment": "FULL_BULL"},
        "cvd": {"cvd_signal": "NEUTRAL"},
        "bbw": {"bbw_signal": "NORMAL"},
        "trade_reference": {
            "rr": rr,
            "entry_zone": [0.99, 1.01],
            "invalid_below": 0.97,
            "targets": [{"price": 1.04}],
        },
        "lane_results": {
            "PULLBACK": {
                "failed_checks": ["TRIGGER_NOT_CLOSED"],
            },
        },
    }


class Patch3311Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_main_no_lane_match_is_counted(self):
        client = Mock()
        client.get_all_tickers.return_value = [
            ticker("AUSDT"),
            ticker("BUSDT", "3000000"),
        ]
        metrics = {}
        with (
            patch(
                "screener_v33.engine.load_symbol_snapshot",
                return_value=Mock(),
            ),
            patch(
                "screener_v33.engine.analyze_coin",
                side_effect=[
                    main_result("AUSDT"),
                    None,
                ],
            ),
        ):
            main, pump = run_full_scan(
                client,
                EvaluationContext.live(),
                run_main=True,
                run_pump=False,
                max_symbols=2,
                max_workers=1,
                stream_revalidate=False,
                metrics_sink=metrics,
            )

        self.assertEqual(len(main), 1)
        self.assertEqual(pump, [])
        self.assertEqual(metrics["main"]["selected"], 2)
        self.assertEqual(metrics["main"]["attempted"], 2)
        self.assertEqual(metrics["main"]["evaluated"], 2)
        self.assertEqual(metrics["main"]["matched"], 1)
        self.assertEqual(metrics["main"]["no_lane_match"], 1)
        self.assertEqual(metrics["main"]["errors"], 0)

    def test_main_evaluator_error_is_not_no_match(self):
        client = Mock()
        client.get_all_tickers.return_value = [ticker("AUSDT")]
        metrics = {}
        with (
            patch(
                "screener_v33.engine.load_symbol_snapshot",
                return_value=Mock(),
            ),
            patch(
                "screener_v33.engine.analyze_coin",
                side_effect=RuntimeError("indicator failed"),
            ),
        ):
            run_full_scan(
                client,
                EvaluationContext.live(),
                run_main=True,
                run_pump=False,
                max_symbols=1,
                max_workers=1,
                stream_revalidate=False,
                metrics_sink=metrics,
            )

        self.assertEqual(metrics["main"]["attempted"], 1)
        self.assertEqual(metrics["main"]["evaluated"], 0)
        self.assertEqual(metrics["main"]["matched"], 0)
        self.assertEqual(metrics["main"]["no_lane_match"], 0)
        self.assertEqual(metrics["main"]["errors"], 1)

    def test_progress_json_contains_lane_counters(self):
        client = Mock()
        client.get_all_tickers.return_value = [ticker("AUSDT")]
        metrics = {}
        with tempfile.TemporaryDirectory() as temp:
            with (
                patch(
                    "screener_v33.engine.load_symbol_snapshot",
                    return_value=Mock(),
                ),
                patch(
                    "screener_v33.engine.analyze_coin",
                    return_value=None,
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
                    stream_revalidate=False,
                    metrics_sink=metrics,
                )

            progress = json.loads(
                (
                    Path(temp) / "scan_progress_v3_3.json"
                ).read_text()
            )
            self.assertEqual(progress["main"]["selected"], 1)
            self.assertEqual(progress["main"]["evaluated"], 1)
            self.assertEqual(
                progress["main"]["no_lane_match"],
                1,
            )
            self.assertIn("pump", progress)

    def test_metrics_artifact_is_written(self):
        metrics = create_scan_metrics(
            main_selected=200,
            pump_selected=551,
            union_selected=551,
        )
        metrics["main"]["attempted"] = 200
        metrics["main"]["evaluated"] = 200
        metrics["main"]["matched"] = 7
        metrics["main"]["no_lane_match"] = 193

        with tempfile.TemporaryDirectory() as temp:
            save_outputs(
                Path(temp),
                [],
                [],
                scan_metrics=metrics,
            )
            path = (
                Path(temp) / "hasil_scan_metrics_v3_3.json"
            )
            self.assertTrue(path.exists())
            saved = json.loads(path.read_text())
            self.assertEqual(saved["main"]["selected"], 200)
            self.assertEqual(saved["main"]["matched"], 7)

    def test_blocked_rr_reason_is_exact(self):
        record = main_result(
            "BLOCKEDUSDT",
            status="BLOCKED_RR",
            rr=1.42,
        )
        self.assertEqual(
            main_result_reason(record),
            "RR 1.42 < minimum 2.00",
        )

    def test_risk_reason_uses_revalidation_reason(self):
        record = main_result(
            "RISKUSDT",
            status="INVALID_TRADE_PLAN",
        )
        record["revalidation"] = {
            "reason": "INVALIDATION_NOT_BELOW_ENTRY_ZONE",
        }
        self.assertEqual(
            main_result_reason(record),
            "INVALIDATION_NOT_BELOW_ENTRY_ZONE",
        )

    def test_terminal_prints_risk_and_blocked_tables(self):
        risk = main_result(
            "RISKUSDT",
            status="INVALID_TRADE_PLAN",
        )
        risk["revalidation"] = {
            "reason": "INVALIDATION_NOT_BELOW_ENTRY_ZONE",
        }
        blocked = main_result(
            "BLOCKEDUSDT",
            status="BLOCKED_RR",
            rr=1.25,
        )

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_main_results([risk, blocked])

        rendered = output.getvalue()
        self.assertIn("MAIN RISK", rendered)
        self.assertIn("MAIN BLOCKED R:R", rendered)
        self.assertIn(
            "INVALIDATION_NOT_BELOW_ENTRY_ZONE",
            rendered,
        )
        self.assertIn("RR 1.25 < minimum 2.00", rendered)

    def test_terminal_observability_separates_main_and_pump(self):
        metrics = create_scan_metrics(
            main_selected=200,
            pump_selected=551,
            union_selected=551,
        )
        metrics["main"].update({
            "attempted": 200,
            "evaluated": 200,
            "matched": 7,
            "no_lane_match": 193,
            "errors": 0,
        })
        metrics["pump"].update({
            "attempted": 551,
            "evaluated": 551,
            "matched": 87,
            "no_lane_match": 464,
            "errors": 0,
        })

        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_scan_observability(metrics)

        rendered = output.getvalue()
        self.assertIn("MAIN", rendered)
        self.assertIn("PUMP", rendered)
        self.assertIn("200", rendered)
        self.assertIn("551", rendered)
        self.assertIn("193", rendered)
        self.assertIn("464", rendered)

    def test_production_record_schema_matches_package(self):
        engine_source = (
            ROOT / "screener_v33" / "engine.py"
        ).read_text()
        self.assertNotIn(
            '"schema_version": "3.3.9"',
            engine_source,
        )
        self.assertIn(
            '"schema_version": VERSION',
            engine_source,
        )


if __name__ == "__main__":
    unittest.main()
