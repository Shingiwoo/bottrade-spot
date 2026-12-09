"""Read-only native ledger status: never writes, reports rate and projection."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as rotation
from scripts.ops import spot_v4_native_ledger_status_v1 as status


def receipt(i):
    body = {
        "model": "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
        "status": "PASS_NATIVE_PATTERN_LANE_WATCH_ONLY",
        "symbol": "TESTUSDT",
        "sequence": i,
        "decision_authority": "NONE",
        "ready_mutation": False, "live_order_change": False,
    }
    return dict(body, receipt_id=rotation._digest(body))


def snapshot(root: Path):
    """Path -> (size, mtime_ns, sha256) for every file below root."""
    state = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            raw = path.read_bytes()
            meta = path.stat()
            state[str(path.relative_to(root))] = (
                meta.st_size, meta.st_mtime_ns, hashlib.sha256(raw).hexdigest())
    return state


class LedgerStatus(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "ledger"
        self.anchor = self.base / "anchor"
        self.anchor.mkdir()
        self.state = self.base / "status.json"
        self.root.mkdir()
        with patch.object(rotation, "MAX_BYTES", 700):
            for i in range(1, 7):
                rotation.append_native_receipt(self.root, receipt(i))
        self.segments = len(rotation._segments(self.root))
        self.assertGreaterEqual(self.segments, 2)

    def test_clean_ledger_reports_manifest_anchor_rate_and_projection(self):
        anchor = {
            "model": "SPOT_V4_NATIVE_LEDGER_MANIFEST_ANCHOR_V1",
            "ledger_root": str(self.root),
            "segment_count": 1,
            "scrubbed_at": "2026-12-09T01:55:45.954697Z",
        }
        (self.anchor / status.ANCHOR).write_text(json.dumps(anchor))

        report = status.collect(self.root, self.anchor, self.state, 7.0)

        self.assertFalse(report["writes"])
        self.assertFalse(report["state_write"])
        self.assertFalse(report["anchor_write"])
        self.assertEqual(report["segment_count"], self.segments)
        self.assertEqual(report["problems"], [])
        self.assertTrue(report["manifest"]["present"])
        self.assertTrue(report["manifest"]["readable"])
        self.assertEqual(report["manifest"]["segment_count"], self.segments)
        self.assertGreater(report["sealed_record_count"], 0)
        self.assertEqual(report["sealed_record_count"],
                         report["manifest"]["sealed_record_count"])

        manifest = json.loads(
            (self.root / rotation.META_DIR / rotation.MANIFEST).read_text())
        canonical = json.dumps(
            manifest["segments"], sort_keys=True, separators=(",", ":"),
            allow_nan=False).encode()
        self.assertEqual(report["manifest"]["manifest_sha256"],
                         hashlib.sha256(canonical).hexdigest())

        self.assertEqual(report["anchor"]["segment"], 1)
        self.assertEqual(report["anchor"]["gap"], self.segments - 1)

        rate = report["sealed_rate"]
        self.assertEqual(rate["window_days"], 7.0)
        self.assertEqual(rate["sealed_in_window"], self.segments)
        self.assertAlmostEqual(rate["segments_per_day"],
                               self.segments / 7.0, places=2)
        self.assertEqual(rate["median_segments_per_day"], self.segments)
        self.assertFalse(rate["bulk_seal_detected"])
        self.assertEqual(rate["projection_basis"], "median_daily_window")
        projected = report["projection"]["410"]
        self.assertEqual(projected["target_segment"], 410)
        self.assertAlmostEqual(
            projected["days"], (410 - self.segments) / self.segments,
            places=2)
        self.assertIn("date_utc", projected)
        self.assertEqual(report["last_scrub"], {"present": False,
                                                "path": str(self.state)})

    def test_missing_manifest_is_reported_and_meta_is_not_created(self):
        fresh = self.base / "fresh"
        fresh.mkdir()
        for number in (1, 2):
            path = fresh / f"{rotation.PREFIX}{number:06d}{rotation.SUFFIX}"
            path.write_bytes((json.dumps(receipt(number), sort_keys=True,
                                         separators=(",", ":")) + "\n").encode())
            os.chmod(path, 0o600)
        active = fresh / rotation.ACTIVE
        active.write_bytes((json.dumps(receipt(3), sort_keys=True,
                                       separators=(",", ":")) + "\n").encode())
        os.chmod(active, 0o600)
        before = snapshot(fresh)

        report = status.collect(fresh, None, None, 7.0)

        self.assertEqual(report["segment_count"], 2)
        self.assertFalse(report["manifest"]["present"])
        self.assertIn("MANIFEST_MISSING", report["problems"])
        self.assertEqual(report["active_record_count"], 1)
        self.assertFalse((fresh / rotation.META_DIR).exists())
        self.assertEqual(snapshot(fresh), before)

    def test_last_scrub_is_read_from_status_json(self):
        state = {
            "level": "OK", "status": "PASS", "reasons": [], "problems": [],
            "segment_count": 3, "record_count": 3, "anchor_segment_gap": 0,
            "evaluated_at": "2026-12-09T02:21:24.358359+00:00",
            "notification": {"reason": "DELIVERED"},
        }
        self.state.write_text(json.dumps(state))

        report = status.collect(self.root, self.anchor, self.state, 7.0)

        self.assertTrue(report["last_scrub"]["present"])
        self.assertEqual(report["last_scrub"]["level"], "OK")
        self.assertEqual(report["last_scrub"]["status"], "PASS")
        self.assertEqual(report["last_scrub"]["anchor_segment_gap"], 0)
        self.assertEqual(report["last_scrub"]["notification"]["reason"],
                         "DELIVERED")

    def test_collect_does_not_modify_any_file(self):
        before = snapshot(self.base)
        status.collect(self.root, self.anchor, self.state, 7.0)
        self.assertEqual(snapshot(self.base), before)


if __name__ == "__main__":
    unittest.main()
