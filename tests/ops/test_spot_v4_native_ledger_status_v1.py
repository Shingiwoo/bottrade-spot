"""Read-only native ledger status: never writes, reports rate and projection."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as rotation
from screener_v33.spot_v4.native_watch_ledger_limits_v1 import CAPACITY_ALARM_SEGMENTS
from scripts.ops import spot_v4_native_ledger_status_v1 as status

HOUR_NS = 3_600_000_000_000
DAY_NS = 24 * HOUR_NS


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


def build_ledger(root: Path, mtimes_ns: list) -> list:
    """Sealed segments + matching manifest at explicit mtime_ns values."""
    root.mkdir(parents=True)
    entries = []
    previous = ""
    for i, mtime in enumerate(mtimes_ns, 1):
        raw = (json.dumps(receipt(i), sort_keys=True,
                          separators=(",", ":")) + "\n").encode()
        path = root / f"{rotation.PREFIX}{i:06d}{rotation.SUFFIX}"
        path.write_bytes(raw)
        os.chmod(path, 0o600)
        os.utime(path, ns=(mtime, mtime))
        digest = hashlib.sha256(raw).hexdigest()
        entries.append({
            "segment_id": f"{i:06d}",
            "sha256": digest,
            "previous_segment_sha256": previous,
            "record_count": 1,
            "size_bytes": len(raw),
            "first_receipt_id": receipt(i)["receipt_id"],
            "last_receipt_id": receipt(i)["receipt_id"],
            "inode": path.stat().st_ino,
            "mtime_ns": mtime,
            "sealed_at": "2026-12-03T02:34:12.643956Z",
        })
        previous = digest
    meta = root / rotation.META_DIR
    meta.mkdir()
    os.chmod(meta, 0o700)
    document = {
        "model": rotation.MANIFEST_MODEL,
        "schema_version": rotation.MANIFEST_SCHEMA,
        "segments": entries,
    }
    (meta / rotation.MANIFEST).write_text(json.dumps(document))
    return entries


def now_ns():
    import time
    return time.time_ns()


class LedgerStatus(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "ledger"
        self.anchor = self.base / "anchor"
        self.anchor.mkdir()
        self.state = self.base / "status.json"

    def _stable(self, count=20, hours=6.0, last_age_hours=1.0):
        last = now_ns() - int(last_age_hours * HOUR_NS)
        step = int(hours * HOUR_NS)
        mtimes = [last - (count - 1 - i) * step for i in range(count)]
        return build_ledger(self.root, mtimes)

    def test_clean_ledger_reports_manifest_anchor_rate_and_projection(self):
        self._stable()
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
        self.assertEqual(report["segment_count"], 20)
        self.assertEqual(report["problems"], [])
        self.assertTrue(report["manifest"]["present"])
        self.assertTrue(report["manifest"]["readable"])
        self.assertEqual(report["manifest"]["segment_count"], 20)
        self.assertEqual(report["sealed_record_count"], 20)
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
        self.assertEqual(report["anchor"]["gap"], 19)

        rate = report["sealed_rate"]
        self.assertEqual(rate["method"], "median_inter_segment_gap")
        self.assertEqual(rate["timestamp_source"], "segment_mtime_ns")
        self.assertEqual(rate["basis"], "3d")
        self.assertFalse(rate["bulk_seal_detected"])
        for name in ("3d", "7d"):
            window = rate["windows"][name]
            self.assertEqual(window["status"], "ok")
            self.assertAlmostEqual(window["median_gap_hours"], 6.0, places=3)
            self.assertAlmostEqual(window["segments_per_day"], 4.0, places=3)

        projected = report["projection"][str(CAPACITY_ALARM_SEGMENTS)]
        self.assertEqual(projected["target_segment"], CAPACITY_ALARM_SEGMENTS)
        self.assertEqual(projected["basis"], "3d")
        self.assertAlmostEqual(
            projected["days"], (CAPACITY_ALARM_SEGMENTS - 20) / 4.0, places=2)
        self.assertIn("date_utc", projected)
        self.assertIn("7d", projected["by_window"])
        # Headline is the earliest of the two windows.
        self.assertEqual(projected["date_utc"],
                         projected["by_window"]["3d"]["date_utc"])
        self.assertEqual(report["last_scrub"], {"present": False,
                                                "path": str(self.state)})

    def test_bulk_seal_is_not_counted_as_rotation_rate(self):
        # 65 segments sealed in one instant (bootstrap shape) followed by a
        # stable cadence: only the real rotations may set the rate.
        bulk = now_ns() - 30 * HOUR_NS
        mtimes = [bulk] * 65
        mtimes += [bulk + (i + 1) * 6 * HOUR_NS for i in range(4)]
        build_ledger(self.root, mtimes)

        report = status.collect(self.root, self.anchor, None, 7.0)

        rate = report["sealed_rate"]
        self.assertTrue(rate["bulk_seal_detected"])
        for name in ("3d", "7d"):
            window = rate["windows"][name]
            self.assertGreaterEqual(window["zero_gaps"], 60)
            self.assertEqual(window["status"], "ok")
            self.assertAlmostEqual(window["median_gap_hours"], 6.0, places=3)
            self.assertAlmostEqual(window["segments_per_day"], 4.0, places=3)

    def test_outage_gap_is_excluded_from_the_median(self):
        # Stable 6h cadence, then a 21-day outage, then stable 6h cadence
        # again ending just now. The outage ends inside the window and must
        # not drag the projection out.
        last = now_ns() - HOUR_NS
        step = int(6 * HOUR_NS)
        recent = [last - (8 - i) * step for i in range(9)]
        gap_start = recent[0] - int(21 * DAY_NS)
        older = [gap_start - (29 - i) * step for i in range(30)]
        build_ledger(self.root, older + recent)

        report = status.collect(self.root, self.anchor, None, 7.0)

        window = report["sealed_rate"]["windows"]["3d"]
        self.assertEqual(window["status"], "ok")
        self.assertGreaterEqual(window["outlier_gaps_excluded"], 1)
        self.assertAlmostEqual(window["median_gap_hours"], 6.0, places=3)
        self.assertLess(window["median_gap_hours"], 24.0)

    def test_insufficient_data_is_reported_instead_of_a_number(self):
        build_ledger(self.root, [now_ns() - 2 * HOUR_NS,
                                 now_ns() - HOUR_NS])

        report = status.collect(self.root, self.anchor, None, 7.0)

        rate = report["sealed_rate"]
        self.assertEqual(rate["basis"], "insufficient_data")
        for window in rate["windows"].values():
            self.assertEqual(window["status"], "insufficient_data")
            self.assertIsNone(window["segments_per_day"])
        for projection in report["projection"].values():
            self.assertEqual(projection["basis"], "insufficient_data")
            self.assertIsNone(projection["date_utc"])
            self.assertIsNone(projection["days"])

    def test_window_without_recent_segments_is_insufficient(self):
        old = now_ns() - 20 * DAY_NS
        mtimes = [old + i * 6 * HOUR_NS for i in range(10)]
        build_ledger(self.root, mtimes)

        report = status.collect(self.root, self.anchor, None, 7.0)

        for window in report["sealed_rate"]["windows"].values():
            self.assertEqual(window["status"], "insufficient_data")
        self.assertEqual(report["sealed_rate"]["basis"], "insufficient_data")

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
        self._stable()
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
        self._stable()
        before = snapshot(self.base)
        status.collect(self.root, self.anchor, self.state, 7.0)
        self.assertEqual(snapshot(self.base), before)


if __name__ == "__main__":
    unittest.main()
