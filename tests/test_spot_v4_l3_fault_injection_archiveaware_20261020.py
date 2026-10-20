"""Existing Opportunity L3 helper: disk failures never tear active signed JSONL."""
import errno
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as rotation
from scripts.ops import spot_v4_l3_integrity_preflight_readonly_20261020 as preflight


class FaultsAndArchivePreflight(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.active = self.root / rotation.ACTIVE

    def row(self, i, padding=150):
        body = {
            "model": "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
            "status": "PASS_NATIVE_PATTERN_LANE_WATCH_ONLY",
            "sequence": i, "symbol": "TESTUSDT",
            "test_padding": "Z" * padding,
            "decision_authority": "NONE", "ready_mutation": False,
            "paper_mutation": False, "be_mutation": False,
            "live_order_change": False,
        }
        return dict(body, receipt_id=rotation._digest(body))

    def test_partial_stage_write_then_enospc_never_corrupts_active(self):
        first, second = self.row(1), self.row(2)
        rotation.append_native_receipt(self.root, first)
        before = self.active.read_bytes()
        real_write = os.write
        calls = 0

        def simulate_write(fd, payload):
            nonlocal calls
            calls += 1
            if calls == 1:
                return real_write(fd, payload[:33])
            raise OSError(errno.ENOSPC, "synthetic disk full")

        with patch.object(rotation.os, "write", side_effect=simulate_write):
            with self.assertRaises(OSError) as failure:
                rotation.append_native_receipt(self.root, second)
        self.assertEqual(failure.exception.errno, errno.ENOSPC)
        self.assertEqual(self.active.read_bytes(), before)
        self.assertEqual(rotation.load_receipt_ids(self.root)[0], {first["receipt_id"]})
        self.assertTrue(rotation.append_native_receipt(self.root, second))
        self.assertEqual(len(rotation.load_receipt_ids(self.root)[0]), 2)
        self.assertFalse(list(self.root.glob(".native_watch_append-*")))

    def test_stage_file_fsync_enospc_does_not_mutate_active(self):
        one, two = self.row(1), self.row(2)
        rotation.append_native_receipt(self.root, one)
        before = self.active.read_bytes()
        with patch.object(rotation.os, "fsync",
                          side_effect=OSError(errno.ENOSPC, "synthetic fsync failure")):
            with self.assertRaises(OSError):
                rotation.append_native_receipt(self.root, two)
        self.assertEqual(self.active.read_bytes(), before)
        self.assertEqual(rotation.load_receipt_ids(self.root)[0], {one["receipt_id"]})
        self.assertFalse(list(self.root.glob(".native_watch_append-*")))

    def test_post_replace_directory_fsync_failure_remains_valid_and_deduped(self):
        one, two = self.row(1), self.row(2)
        rotation.append_native_receipt(self.root, one)
        actual_fsync = os.fsync
        calls = 0

        def fail_dir(fd):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError(errno.ENOSPC, "synthetic directory fsync error")
            return actual_fsync(fd)

        with patch.object(rotation.os, "fsync", side_effect=fail_dir):
            with self.assertRaises(OSError):
                rotation.append_native_receipt(self.root, two)
        # A failed directory fsync does not authorize success, but either
        # state is acceptable if it is fully signed and idempotently retried.
        seen, meta = rotation.load_receipt_ids(self.root)
        self.assertIn(one["receipt_id"], seen)
        self.assertEqual(meta["archive_count"], 0)
        self.assertTrue(seen.issubset({one["receipt_id"], two["receipt_id"]}))
        rotation.append_native_receipt(self.root, two)
        self.assertEqual(len(rotation.load_receipt_ids(self.root)[0]), 2)

    def test_rotation_fsync_crash_recovery_is_archive_aware_and_no_duplicates(self):
        with patch.object(rotation, "MAX_BYTES", 760), \
             patch.object(preflight, "MAX_BYTES", 760):
            one, two = self.row(1), self.row(2)
            rotation.append_native_receipt(self.root, one)
            before = self.active.read_bytes()
            stage = self.root / preflight.STAGE
            # A synthetic well-formed stage record; preflight reads both.
            stage_row = {
                "model": "SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1",
                "status": "PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY",
                "stage": "PRE_GAINER", "previous_stage": "UNAVAILABLE",
                "previous_receipt_id": None, "symbol": "TESTUSDT",
                "opportunity_id": "UO-1", "episode_index": 1,
                "source_close_time": "2026-10-20T00:59:59Z",
            }
            stage_row["receipt_id"] = preflight.digest(stage_row)
            stage.write_text(json.dumps(stage_row) + "\n")
            (self.root / preflight.DIAG).write_text(json.dumps({
                "model": "SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1",
                "status": "PASS_RESEARCH_STAGE_RECEIPT_CYCLE",
            }))
            with patch.object(rotation, "_new_empty_active",
                              side_effect=OSError(errno.ENOSPC, "no inode space")):
                with self.assertRaises(OSError):
                    rotation.append_native_receipt(self.root, two)
            seen, status = rotation.load_receipt_ids(self.root)
            self.assertTrue(status["pending_split"])
            self.assertEqual(seen, {one["receipt_id"]})
            self.assertEqual(self.active.read_bytes(), before)
            self.assertEqual(preflight.inspect(self.root)["pattern_lane_ledger"]["reason"],
                             "PENDING_ARCHIVE_SPLIT_OWNER_RECOVERY_REQUIRED")
            rotation.append_native_receipt(self.root, two)
            self.assertFalse(rotation.load_receipt_ids(self.root)[1]["pending_split"])
            info = preflight.check_native_archive(self.root)
            self.assertEqual(info["status"], "VERIFIED")
            self.assertEqual(info["count"], 2)
            self.assertEqual(info["archive_count"], 1)
            self.assertEqual(info["archived_count"], 1)
            self.assertEqual(info["active_count"], 1)
            self.assertEqual((self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}").read_bytes(),
                             before)
            self.assertFalse(rotation.append_native_receipt(self.root, one))
            self.assertFalse(rotation.append_native_receipt(self.root, two))

    def test_preflight_rejects_corrupt_archived_chain_and_duplicate(self):
        with patch.object(rotation, "MAX_BYTES", 760), \
             patch.object(preflight, "MAX_BYTES", 760):
            rotation.append_native_receipt(self.root, self.row(1))
            rotation.append_native_receipt(self.root, self.row(2))
            archive = self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}"
            contents = archive.read_bytes()
            archive.write_bytes(contents.replace(b"TESTUSDT", b"FAKEUSDT"))
            result = preflight.check_native_archive(self.root)
            self.assertEqual(result["status"], "INVALID")
            self.assertEqual(result["reason"], "LEDGER_CORRUPT_OR_INCONSISTENT")
            archive.write_bytes(contents)
            ids, meta = rotation.load_receipt_ids(self.root)
            self.assertEqual(len(ids), 2)
            self.assertFalse(meta["pending_split"])


if __name__ == "__main__":
    unittest.main()
