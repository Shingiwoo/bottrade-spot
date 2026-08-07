import sys
import unittest
import warnings
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from test_patch_336 import generic_frame, mira_closed_1h_frame


class Patch337Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_mira_fixture_has_no_deprecation_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            frame = mira_closed_1h_frame()
        self.assertFalse(frame.empty)
        self.assertTrue(
            pd.api.types.is_datetime64_any_dtype(
                frame["close_time"].dtype
            )
        )

    def test_generic_fixture_has_no_deprecation_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error", DeprecationWarning)
            frame = generic_frame(
                135,
                "1h",
                "2026-07-15T06:00:00Z",
            )
        self.assertEqual(len(frame), 135)
        self.assertTrue(
            frame["close_time"].iloc[-1]
            > frame["open_time"].iloc[-1]
        )

    def test_runtime_has_no_keyword_timedelta_constructor(self):
        offenders = []
        for path in sorted((ROOT / "screener_v33").glob("*.py")):
            source = path.read_text(encoding="utf-8")
            if "pd.Timedelta(" in source:
                offenders.append(path.name)
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
