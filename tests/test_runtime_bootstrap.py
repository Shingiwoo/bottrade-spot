import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coin_screener_v3_3 as cli
from screener_v33.client import BinancePublicClient
from screener_v33.config import EvaluationContext, VERSION


class RuntimeBootstrapTests(unittest.TestCase):
    def test_evaluation_context_live_constructor(self):
        context = EvaluationContext.live()
        self.assertFalse(context.historical)
        self.assertIsNotNone(context.as_of.tzinfo)

    def test_evaluation_context_historical_constructor(self):
        context = EvaluationContext(
            as_of=pd.Timestamp("2026-07-16T23:59:59Z"),
            historical=True,
        )
        self.assertTrue(context.historical)
        self.assertEqual(context.as_of.isoformat(), "2026-07-16T23:59:59+00:00")

    def test_binance_client_bootstrap_has_versioned_user_agent(self):
        client = BinancePublicClient(base_url="https://example.invalid")
        self.assertEqual(client.session.headers["User-Agent"], f"coin-screener/{VERSION}")

    def test_live_cli_bootstrap_without_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv = [
                "coin_screener_v3_3.py",
                "--max-symbols", "10",
                "--output-dir", tmp,
            ]
            with patch.object(sys, "argv", argv),                      patch.object(cli, "BinancePublicClient", return_value=object()),                      patch.object(cli, "run_full_scan", return_value=([], [])):
                self.assertEqual(cli.main(), 0)

    def test_historical_cli_bootstrap_without_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv = [
                "coin_screener_v3_3.py",
                "--symbol", "ERAUSDT",
                "--as-of", "2026-07-16T23:59:59Z",
                "--pump-only",
                "--replay-hours", "168",
                "--output-dir", tmp,
            ]
            with patch.object(sys, "argv", argv),                      patch.object(cli, "BinancePublicClient", return_value=object()),                      patch.object(cli, "scan_one_symbol", return_value=([], [])):
                self.assertEqual(cli.main(), 0)


if __name__ == "__main__":
    unittest.main()
