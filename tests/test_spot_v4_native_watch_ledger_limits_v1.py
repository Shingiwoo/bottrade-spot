"""A4c Option X: one capacity source of truth, no drift between consumers.

The point of the constant module is that raising or lowering capacity is one
edit. These tests fail if any consumer silently keeps its own copy again.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from screener_v33.spot_v4 import native_watch_ledger_limits_v1 as limits
from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as rotation

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, relative: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CapacityLimits(unittest.TestCase):
    def test_values_are_the_approved_2048_values(self):
        self.assertEqual(limits.MAX_SEGMENTS, 2048)
        self.assertEqual(limits.MAX_BYTES, 8_000_000)
        self.assertEqual(limits.MAX_TOTAL_BYTES, 18_500_000_000)
        self.assertEqual(limits.MAX_MANIFEST_BYTES, 4_000_000)
        self.assertEqual(limits.CAPACITY_ALARM_SEGMENTS, 1638)

    def test_total_cap_admits_a_completely_full_archive(self):
        self.assertGreater(limits.MAX_TOTAL_BYTES,
                           limits.MAX_SEGMENTS * limits.MAX_BYTES)

    def test_rotation_imports_the_same_objects(self):
        self.assertIs(rotation.MAX_SEGMENTS, limits.MAX_SEGMENTS)
        self.assertIs(rotation.MAX_BYTES, limits.MAX_BYTES)
        self.assertIs(rotation.MAX_MANIFEST_BYTES, limits.MAX_MANIFEST_BYTES)

    def test_preflight_imports_the_same_object(self):
        preflight = _load(
            "a4c_preflight",
            "scripts/ops/spot_v4_l3_integrity_preflight_readonly_20261020.py")
        self.assertIs(preflight.MAX_BYTES, limits.MAX_BYTES)

    def test_rollback_path_uses_the_same_capacity_objects(self):
        # The recovery writer is an independent code path, not an independent
        # capacity policy: it used to keep MAX_PARTS = 64 and would have refused
        # a ledger that already sealed segment 65.
        from screener_v33.spot_v4 import native_watch_rollback_v1 as recovery
        self.assertIs(recovery.MAX_BYTES, limits.MAX_BYTES)
        self.assertIs(recovery.MAX_PARTS, limits.MAX_SEGMENTS)

    def test_l0_uses_the_same_values(self):
        l0 = _load("a4c_l0",
                   "scripts/ops/spot_v4_l0_s8_native_watch_locked_snapshot_v1.py")
        self.assertEqual(l0.MAX_SEGMENTS, limits.MAX_SEGMENTS)
        self.assertEqual(l0.MAX_FILE_BYTES, limits.MAX_BYTES)
        self.assertEqual(l0.MAX_TOTAL_BYTES, limits.MAX_TOTAL_BYTES)

    def test_alarm_fires_at_eighty_percent_only(self):
        self.assertFalse(limits.capacity_alarm(1637)["alarm"])
        self.assertTrue(limits.capacity_alarm(1638)["alarm"])
        self.assertEqual(limits.capacity_alarm(64)["remaining_segments"], 1984)
        self.assertEqual(limits.capacity_alarm(64)["used_fraction"], 0.0312)
        self.assertTrue(limits.capacity_alarm(2048)["alarm"])
        self.assertEqual(limits.capacity_alarm(2048)["remaining_segments"], 0)
        self.assertEqual(limits.capacity_alarm(4096)["remaining_segments"], 0)

    def test_alarm_rejects_invalid_counts(self):
        for bad in (-1, 1.0, "64", True, None):
            with self.assertRaisesRegex(ValueError, "SEGMENT_COUNT_INVALID"):
                limits.capacity_alarm(bad)

    def test_preflight_report_carries_the_capacity_block(self):
        preflight = _load(
            "a4c_preflight_report",
            "scripts/ops/spot_v4_l3_integrity_preflight_readonly_20261020.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / preflight.DIAG).write_text(json.dumps({
                "model": "SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1",
                "status": "PASS_RESEARCH_STAGE_RECEIPT_CYCLE",
                "reason": None, "checked": 0, "receipts_appended": 0,
            }))
            report = preflight.inspect(root)
        self.assertEqual(report["capacity"]["segment_cap"], limits.MAX_SEGMENTS)
        self.assertFalse(report["capacity"]["alarm"])
        self.assertEqual(report["capacity"]["segment_count"], 0)


if __name__ == "__main__":
    unittest.main()
