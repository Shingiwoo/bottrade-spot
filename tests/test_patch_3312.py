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

from screener_v33.config import (
    EvaluationContext,
    VERSION,
)
from screener_v33.engine import (
    print_pump_results,
    run_full_scan,
)
from screener_v33.presentation import (
    render_pump_results,
    resolve_pump_table_mode,
)


def pump_record(
    symbol: str = "SCRUSDT",
    *,
    lane: str = "REVERSAL_WATCH",
    status: str = "WAIT_TRIGGER",
) -> dict:
    return {
        "schema_version": "3.3.20",
        "symbol": symbol,
        "watch_lane": lane,
        "status": status,
        "sendable": True,
        "price": 0.02371,
        "change_24h": 3.40,
        "low_52w_distance_pct": 7.5,
        "new_52w_low": True,
        "core_score": 15,
        "core_score_max": 27,
        "structure_4h": "DOWNTREND",
        "supporting_features": {
            "cvd": "NEUTRAL",
            "bbw": "SQUEEZE_EXPANDING",
            "obv": "TREND_CONFIRMED",
        },
        "entry_reference": 0.02433,
        "target_references": [0.0259132],
        "warning_flags": [],
    }


def ticker(symbol: str) -> dict:
    return {
        "symbol": symbol,
        "lastPrice": "1",
        "highPrice": "1.1",
        "lowPrice": "0.9",
        "quoteVolume": "3000000",
        "priceChangePercent": "2",
    }


class Patch3312Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_default_compact_table_is_split(self):
        rendered, mode, width = render_pump_results(
            [pump_record()],
            explicit_width=130,
        )
        self.assertEqual(mode, "compact")
        self.assertEqual(width, 130)
        self.assertIn("PUMP WATCH — TRADE PLAN", rendered)
        self.assertIn(
            "PUMP WATCH — MARKET CONTEXT",
            rendered,
        )
        self.assertNotIn("From52wLow", rendered)

    def test_compact_table_lines_fit_130_columns(self):
        rows = [
            pump_record("SCRUSDT"),
            pump_record(
                "THETAUSDT",
                lane="REVERSAL_WATCH",
            ),
            pump_record(
                "CTSIUSDT",
                lane="PUMP_SQUEEZE",
            ),
        ]
        rendered, mode, _ = render_pump_results(
            rows,
            requested_mode="compact",
            explicit_width=130,
        )
        self.assertEqual(mode, "compact")
        longest = max(
            len(line)
            for line in rendered.splitlines()
        )
        self.assertLessEqual(longest, 130)

    def test_narrow_terminal_uses_stacked_cards(self):
        rendered, mode, width = render_pump_results(
            [pump_record()],
            requested_mode="compact",
            explicit_width=80,
        )
        self.assertEqual(mode, "stacked")
        self.assertEqual(width, 80)
        self.assertIn(
            "PUMP WATCH — NARROW TERMINAL",
            rendered,
        )
        self.assertIn("Trg=", rendered)

    def test_auto_full_requires_very_wide_terminal(self):
        self.assertEqual(
            resolve_pump_table_mode("auto", 150),
            "compact",
        )
        self.assertEqual(
            resolve_pump_table_mode("auto", 200),
            "full",
        )

    def test_full_mode_is_still_available(self):
        rendered, mode, _ = render_pump_results(
            [pump_record()],
            requested_mode="full",
            explicit_width=100,
        )
        self.assertEqual(mode, "full")
        self.assertIn("From52wLow", rendered)
        self.assertIn("Struct4H", rendered)

    def test_print_pump_displays_resolved_mode(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            print_pump_results(
                [pump_record()],
                table_mode="compact",
                terminal_width=130,
            )
        rendered = output.getvalue()
        self.assertIn(
            "Pump table mode=compact",
            rendered,
        )
        self.assertIn("TRADE PLAN", rendered)
        self.assertIn("MARKET CONTEXT", rendered)

    def test_finalizing_progress_path_no_longer_crashes(self):
        client = Mock()
        client.get_all_tickers.return_value = [
            ticker("FASTUSDT"),
        ]

        main_record = {
            "schema_version": "3.3.20",
            "symbol": "FASTUSDT",
            "best_mode": "PULLBACK",
            "status": "WAIT_TRIGGER",
            "score": 60.0,
            "price": 1.0,
            "change_24h": 2.0,
            "trade_reference": {
                "entry_reference": 1.0,
                "entry_zone": [0.997, 1.003],
                "invalid_below": 0.97,
                "targets": [{"price": 1.04}],
                "rr": 2.5,
            },
        }

        def revalidate(*args, **kwargs):
            ready = dict(main_record)
            ready["status"] = "READY_SIGNAL"
            ready["canonical_signal"] = {
                "signal_id": "ready-fast",
                "status": "READY_SIGNAL",
                "symbol": "FASTUSDT",
                "lane": "PULLBACK",
                "ready_at": "2026-07-22T03:00:00Z",
                "entry_reference": 1.0,
                "entry_zone": [0.997, 1.003],
                "invalid_below": 0.97,
                "targets": [{"price": 1.04}],
                "anti_chase_pass": True,
                "before_pump_complete": True,
            }
            return ready, None, {
                "symbol": "FASTUSDT",
                "performed": True,
                "success": True,
                "candidate_count": 1,
                "ready_signal_count": 1,
            }

        metrics = {}
        with tempfile.TemporaryDirectory() as temp:
            with (
                patch(
                    "screener_v33.engine.load_symbol_snapshot",
                    return_value=Mock(),
                ),
                patch(
                    "screener_v33.engine.analyze_coin",
                    return_value=main_record,
                ),
                patch(
                    "screener_v33.engine.revalidate_symbol_records",
                    side_effect=revalidate,
                ),
            ):
                main, pump = run_full_scan(
                    client,
                    EvaluationContext.live(),
                    run_main=True,
                    run_pump=False,
                    max_symbols=1,
                    max_workers=1,
                    output_dir=Path(temp),
                    revalidation_workers=1,
                    stream_revalidate=True,
                    metrics_sink=metrics,
                )

            self.assertEqual(len(main), 1)
            self.assertEqual(pump, [])
            self.assertEqual(
                main[0]["status"],
                "READY_SIGNAL",
            )
            progress = json.loads(
                (
                    Path(temp) / "scan_progress_v3_3.json"
                ).read_text()
            )
            self.assertEqual(progress["phase"], "COMPLETE")
            self.assertEqual(
                progress["revalidation_completed"],
                1,
            )
            self.assertEqual(
                progress["ready_signal_count"],
                1,
            )

    def test_production_schema_is_current(self):
        source = (
            ROOT / "screener_v33" / "engine.py"
        ).read_text()
        self.assertIn(
            '"schema_version": VERSION',
            source,
        )
        self.assertNotIn(
            '"schema_version": "3.3.11"',
            source,
        )


if __name__ == "__main__":
    unittest.main()
