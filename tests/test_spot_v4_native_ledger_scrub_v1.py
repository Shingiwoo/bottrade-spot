"""Read-only scrub: manifest chain plus full receipt verification, no authority."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as rotation
from scripts.ops import spot_v4_native_ledger_scrub_v1 as scrub


def receipt(i, pad=120):
    body = {
        "model": "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
        "status": "PASS_NATIVE_PATTERN_LANE_WATCH_ONLY",
        "symbol": "TESTUSDT",
        "sequence": i,
        "payload_test_only": "X" * pad,
        "decision_authority": "NONE",
        "ready_mutation": False, "live_order_change": False,
    }
    return dict(body, receipt_id=rotation._digest(body))


class LedgerScrub(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.anchor = Path(tmp.name) / "anchor"
        self.anchor.mkdir()
        with patch.object(rotation, "MAX_BYTES", 700):
            for i in (1, 2, 3):
                rotation.append_native_receipt(self.root, receipt(i))

    def archive(self, number=1):
        return self.root / f"{rotation.PREFIX}{number:06d}{rotation.SUFFIX}"

    def test_clean_ledger_passes(self):
        report = scrub.scrub(self.root)
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["problems"], [])
        self.assertEqual(report["segment_count"], len(rotation._segments(self.root)))
        self.assertEqual(report["record_count"], 3)
        self.assertFalse(report["state_write"])

    def test_sealed_segment_byte_flip_is_detected_by_stat_guard(self):
        path = self.archive()
        payload = path.read_bytes()
        path.write_bytes(payload.replace(b"TESTUSDT", b"FAKEUSDT"))
        report = scrub.scrub(self.root)
        self.assertEqual(report["status"], "INVALID")
        self.assertEqual(report["reason"], "NATIVE_LEDGER_SEGMENT_STAT_MISMATCH")

    def test_sealed_segment_byte_flip_is_detected_by_hash(self):
        # Same length, and the timestamp is restored: only the sealed sha256 can
        # still prove the segment. This is what the scheduled scrub exists for.
        path = self.archive()
        meta = path.stat()
        payload = path.read_bytes()
        path.write_bytes(payload.replace(b"TESTUSDT", b"FAKEUSDT"))
        os.utime(path, ns=(meta.st_atime_ns, meta.st_mtime_ns))
        report = scrub.scrub(self.root)
        self.assertEqual(report["status"], "INVALID")
        self.assertIn("SHA256_MISMATCH:000001", report["problems"])

    def test_missing_manifest_is_reported_without_writing(self):
        rotation._manifest_path(self.root).unlink()
        report = scrub.scrub(self.root)
        self.assertEqual(report["status"], "INVALID")
        self.assertEqual(report["reason"], "MANIFEST_MISSING")
        self.assertFalse(rotation._manifest_path(self.root).exists())
        self.assertFalse(report["state_write"])

    def test_explicit_manifest_bootstrap_is_recorded_and_then_passes(self):
        rotation._manifest_path(self.root).unlink()
        report = scrub.scrub(self.root, init_manifest=True)
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["manifest_initialized"])
        self.assertTrue(report["state_write"])
        self.assertTrue(rotation._manifest_path(self.root).is_file())
        self.assertEqual(scrub.scrub(self.root)["status"], "PASS")

    def test_anchor_records_last_segment_hash(self):
        report = scrub.scrub(self.root, anchor_dir=self.anchor)
        self.assertEqual(report["status"], "PASS")
        anchor = json.loads((self.anchor / scrub.ANCHOR).read_text())
        self.assertEqual(anchor["segment_count"], len(rotation._segments(self.root)))
        self.assertEqual(anchor["record_count"], 3)
        manifest = json.loads(rotation._manifest_path(self.root).read_text())
        self.assertEqual(anchor["last_segment_sha256"],
                         manifest["segments"][-1]["sha256"])

    def test_anchor_is_written_once_then_compared_not_overwritten(self):
        first = scrub.scrub(self.root, anchor_dir=self.anchor)
        self.assertTrue(first["state_write"])
        anchor_file = self.anchor / scrub.ANCHOR
        frozen = anchor_file.read_bytes()
        second = scrub.scrub(self.root, anchor_dir=self.anchor)
        self.assertEqual(second["status"], "PASS")
        self.assertFalse(second["state_write"])
        self.assertEqual(anchor_file.read_bytes(), frozen)

    def test_rebuilt_manifest_cannot_launder_a_tampered_segment(self):
        # D1: a valid-looking rebuild must still be caught by the anchor.
        self.assertEqual(
            scrub.scrub(self.root, anchor_dir=self.anchor)["status"], "PASS")
        path = self.archive(1)
        row = json.loads(path.read_bytes().splitlines()[0])
        row["symbol"] = "EVILUSDT"  # same length, still a valid signature
        row.pop("receipt_id")
        row["receipt_id"] = rotation._digest(row)
        path.write_bytes(
            json.dumps(row, sort_keys=True, separators=(",", ":")).encode() + b"\n")
        rotation._manifest_path(self.root).unlink()
        rebuilt = scrub.scrub(self.root, init_manifest=True, anchor_dir=self.anchor)
        self.assertEqual(rebuilt["status"], "INVALID")
        self.assertEqual(rebuilt["reason"], "MANIFEST_ANCHOR_MISMATCH")
        self.assertIn("ANCHOR_MISMATCH", rebuilt["problems"])

    def test_unreadable_anchor_fails_closed(self):
        self.assertEqual(
            scrub.scrub(self.root, anchor_dir=self.anchor)["status"], "PASS")
        (self.anchor / scrub.ANCHOR).write_text("not-json", encoding="utf-8")
        report = scrub.scrub(self.root, anchor_dir=self.anchor)
        self.assertEqual(report["status"], "INVALID")
        self.assertEqual(report["reason"], "MANIFEST_ANCHOR_MISMATCH")

    def _rotate(self):
        """Force a legitimate rotation so the anchor becomes stale."""
        before = len(rotation._segments(self.root))
        with patch.object(rotation, "MAX_BYTES", 700):
            for i in range(10, 60):
                rotation.append_native_receipt(self.root, receipt(i))
                if len(rotation._segments(self.root)) > before:
                    return before
        self.fail("expected a rotation")

    def test_stale_anchor_fails_closed_without_advance(self):
        self.assertEqual(
            scrub.scrub(self.root, anchor_dir=self.anchor)["status"], "PASS")
        self._rotate()
        report = scrub.scrub(self.root, anchor_dir=self.anchor)
        self.assertEqual(report["status"], "INVALID")
        self.assertEqual(report["reason"], "MANIFEST_ANCHOR_MISMATCH")
        self.assertFalse(report["state_write"])

    def test_advance_anchor_archives_previous_and_writes_current(self):
        self.assertEqual(
            scrub.scrub(self.root, anchor_dir=self.anchor)["status"], "PASS")
        anchor_file = self.anchor / scrub.ANCHOR
        previous = json.loads(anchor_file.read_text())
        self._rotate()

        report = scrub.scrub(self.root, anchor_dir=self.anchor, advance_anchor=True)
        self.assertEqual(report["status"], "PASS")
        self.assertTrue(report["state_write"])
        self.assertTrue(report["anchor_advanced"])
        archived = Path(report["anchor_previous_archived"])
        self.assertEqual(archived.parent, self.anchor / "anchors")
        self.assertEqual(json.loads(archived.read_text()), previous)
        current = json.loads(anchor_file.read_text())
        self.assertEqual(current["segment_count"], len(rotation._segments(self.root)))
        self.assertNotEqual(current["manifest_sha256"], previous["manifest_sha256"])

        # Compare-only again: the new anchor is not overwritten.
        frozen = anchor_file.read_bytes()
        second = scrub.scrub(self.root, anchor_dir=self.anchor, advance_anchor=True)
        self.assertEqual(second["status"], "PASS")
        self.assertFalse(second["anchor_advanced"])
        self.assertFalse(second["state_write"])
        self.assertEqual(anchor_file.read_bytes(), frozen)

    def test_advance_anchor_refuses_when_data_does_not_scrub_clean(self):
        self.assertEqual(
            scrub.scrub(self.root, anchor_dir=self.anchor)["status"], "PASS")
        anchor_file = self.anchor / scrub.ANCHOR
        frozen = anchor_file.read_bytes()
        self._rotate()
        path = self.archive(len(rotation._segments(self.root)))
        meta = path.stat()
        path.write_bytes(path.read_bytes().replace(b"TESTUSDT", b"FAKEUSDT"))
        os.utime(path, ns=(meta.st_atime_ns, meta.st_mtime_ns))

        report = scrub.scrub(self.root, anchor_dir=self.anchor, advance_anchor=True)
        self.assertEqual(report["status"], "INVALID")
        self.assertEqual(report["reason"], "MANIFEST_OR_SEGMENT_MISMATCH")
        self.assertIn("ANCHOR_NOT_ADVANCED_DATA_INVALID", report["problems"])
        self.assertNotIn("ANCHOR_MISMATCH", report["problems"])
        self.assertNotIn("anchor_advanced", report)
        self.assertEqual(anchor_file.read_bytes(), frozen)
        self.assertFalse((self.anchor / "anchors").exists())

    def test_advance_anchor_refuses_after_manifest_rebuild(self):
        self.assertEqual(
            scrub.scrub(self.root, anchor_dir=self.anchor)["status"], "PASS")
        rotation._manifest_path(self.root).unlink()
        report = scrub.scrub(self.root, init_manifest=True, anchor_dir=self.anchor,
                             advance_anchor=True)
        self.assertEqual(report["status"], "INVALID")
        self.assertIn("ANCHOR_NOT_ADVANCED_MANIFEST_REBUILT", report["problems"])
        self.assertFalse(report.get("anchor_advanced"))

    def test_unreadable_anchor_fails_closed_even_with_advance(self):
        self.assertEqual(
            scrub.scrub(self.root, anchor_dir=self.anchor)["status"], "PASS")
        (self.anchor / scrub.ANCHOR).write_text("not-json", encoding="utf-8")
        report = scrub.scrub(self.root, anchor_dir=self.anchor, advance_anchor=True)
        self.assertEqual(report["status"], "INVALID")
        self.assertIn("ANCHOR_UNREADABLE", report["problems"])
        self.assertEqual((self.anchor / scrub.ANCHOR).read_text(), "not-json")

    def test_advance_anchor_requires_anchor_dir(self):
        with self.assertRaises(SystemExit):
            scrub.main(["--root", str(self.root), "--advance-anchor"])

    def test_scrub_cli_exit_codes(self):
        with patch("builtins.print"):
            self.assertEqual(scrub.main(["--root", str(self.root)]), 0)
        self.archive().write_bytes(self.archive().read_bytes().replace(b"TESTUSDT", b"FAKEUSDT"))
        with patch("builtins.print"):
            self.assertEqual(scrub.main(["--root", str(self.root)]), 2)


if __name__ == "__main__":
    unittest.main()
