import sys
import unittest
import warnings
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.historical import (
    _INTERVAL_DURATION_NS,
    _trigger_checkpoints,
)


class EmptyClient:
    def get_klines_between_paginated(
        self,
        *,
        symbol,
        interval,
        start,
        end,
    ):
        return pd.DataFrame()


class Patch3315Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_interval_duration_is_exact_nanoseconds(self):
        self.assertEqual(
            _INTERVAL_DURATION_NS,
            {
                "1m": 60_000_000_000,
                "3m": 180_000_000_000,
                "5m": 300_000_000_000,
                "15m": 900_000_000_000,
                "1h": 3_600_000_000_000,
            },
        )

    def test_all_trigger_intervals_are_warning_clean(self):
        detection = pd.Timestamp("2026-07-23T04:31:46Z")
        expiry = detection + pd.to_timedelta(24, unit="h")
        client = EmptyClient()

        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            for interval in ("1m", "3m", "5m", "15m", "1h"):
                result = _trigger_checkpoints(
                    client=client,
                    symbol="TESTUSDT",
                    detection_at=detection,
                    plan_valid_until=expiry,
                    interval=interval,
                )
                self.assertTrue(result.empty)

    def test_all_runtime_modules_forbid_pd_timedelta_constructor(self):
        offenders = []
        runtime_root = ROOT / "screener_v33"
        for path in sorted(runtime_root.glob("*.py")):
            source = path.read_text(encoding="utf-8")
            if "pd.Timedelta(" in source:
                offenders.append(path.name)
        self.assertEqual(offenders, [])

    def test_historical_uses_explicit_to_timedelta_unit(self):
        source = (
            ROOT / "screener_v33" / "historical.py"
        ).read_text(encoding="utf-8")
        self.assertIn(
            'pd.to_timedelta(duration_ns, unit="ns")',
            source,
        )
        self.assertNotIn("pd.Timedelta(", source)


if __name__ == "__main__":
    unittest.main()
