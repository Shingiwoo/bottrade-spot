"""Native Pattern/Lane rotation safety: original Opportunity owner, no orders."""
import errno
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from screener_v33.spot_v4 import native_watch_ledger_rotation_v1 as rotation


class NativeReceiptRotation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.active = self.root / rotation.ACTIVE
        rotation.LAST_TAIL_REPAIR = None

    def receipt(self, i, pad=120):
        body = {
            "model": "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1",
            "status": "PASS_NATIVE_PATTERN_LANE_WATCH_ONLY",
            "symbol": "TESTUSDT",
            "opportunity_id": "UO-ONE",
            "generation_id": "UG-ONE",
            "sequence": i,
            "payload_test_only": "X" * pad,
            "decision_authority": "NONE",
            "ready_mutation": False, "live_order_change": False,
        }
        return dict(body, receipt_id=rotation._digest(body))

    def test_initial_creation_is_private_and_idempotent(self):
        one = self.receipt(1)
        self.assertTrue(rotation.append_native_receipt(self.root, one))
        self.assertFalse(rotation.append_native_receipt(self.root, one))
        ids, meta = rotation.load_receipt_ids(self.root)
        self.assertEqual(ids, {one["receipt_id"]})
        self.assertEqual(meta["active_count"], 1)
        self.assertEqual(stat.S_IMODE(self.active.stat().st_mode), 0o600)

    def test_rollover_preserves_exact_archive_bytes_and_dedup(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            a, b, c = (self.receipt(i, 120) for i in (1, 2, 3))
            self.assertTrue(rotation.append_native_receipt(self.root, a))
            original = self.active.read_bytes()
            self.assertTrue(rotation.append_native_receipt(self.root, b))
            arch = self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}"
            self.assertTrue(arch.is_file())
            self.assertEqual(arch.read_bytes(), original)
            self.assertEqual(stat.S_IMODE(arch.stat().st_mode), 0o600)
            self.assertTrue(rotation.append_native_receipt(self.root, c))
            ids, meta = rotation.load_receipt_ids(self.root)
            self.assertEqual(ids, {a["receipt_id"], b["receipt_id"], c["receipt_id"]})
            self.assertFalse(rotation.append_native_receipt(self.root, a))
            self.assertGreaterEqual(meta["archive_count"], 1)

    def test_interrupted_rotation_recovers_with_no_data_loss(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            first, second = self.receipt(1), self.receipt(2)
            rotation.append_native_receipt(self.root, first)
            with patch.object(rotation, "_new_empty_active", side_effect=OSError("SIMULATED_CRASH")):
                with self.assertRaisesRegex(OSError, "SIMULATED_CRASH"):
                    rotation.append_native_receipt(self.root, second)
            ids, meta = rotation.load_receipt_ids(self.root)
            self.assertEqual(ids, {first["receipt_id"]})
            self.assertTrue(meta["pending_split"])
            self.assertTrue(rotation.append_native_receipt(self.root, second))
            ids, meta = rotation.load_receipt_ids(self.root)
            self.assertEqual(ids, {first["receipt_id"], second["receipt_id"]})
            self.assertFalse(meta["pending_split"])

    def test_archived_receipt_tamper_fails_closed(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            rotation.append_native_receipt(self.root, self.receipt(1))
            rotation.append_native_receipt(self.root, self.receipt(2))
            archived = self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}"
            payload = archived.read_bytes()
            archived.write_bytes(payload.replace(b"TESTUSDT", b"FAKEUSDT"))
            with self.assertRaisesRegex(ValueError, "UNVERIFIED_RECEIPT"):
                rotation.load_receipt_ids(self.root)
            with self.assertRaises(ValueError):
                rotation.append_native_receipt(self.root, self.receipt(3))

    def test_truncated_active_is_rejected(self):
        rotation.append_native_receipt(self.root, self.receipt(1))
        with self.active.open("ab") as handle:
            handle.write(b'{"bad":')
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_RECORD"):
            rotation.load_receipt_ids(self.root)

    def test_duplicate_across_archive_and_active_is_not_accepted(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            one, two = self.receipt(1), self.receipt(2)
            rotation.append_native_receipt(self.root, one)
            rotation.append_native_receipt(self.root, two)
            # Copy (not hardlink) a previously archived row into active.
            self.active.write_bytes((self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}").read_bytes())
            with self.assertRaisesRegex(ValueError, "DUPLICATE_ACROSS_SEGMENTS"):
                rotation.load_receipt_ids(self.root)

    def test_untrusted_active_symlink(self):
        elsewhere = self.root / "source"
        elsewhere.write_text("private")
        self.active.symlink_to(elsewhere)
        with self.assertRaisesRegex(ValueError, "UNTRUSTED"):
            rotation.append_native_receipt(self.root, self.receipt(1))
        self.assertEqual(elsewhere.read_text(), "private")

    def test_cross_source_undocumented_archive_fails_closed(self):
        (self.root / f"{rotation.PREFIX}BAD{rotation.SUFFIX}").write_text("x")
        with self.assertRaisesRegex(ValueError, "UNRECOGNIZED_ARCHIVE"):
            rotation.load_receipt_ids(self.root)

    def test_segment_sequence_gap_fails_closed(self):
        # Valid empty private archive, but numbered #2 without #1.
        p = self.root / f"{rotation.PREFIX}000002{rotation.SUFFIX}"
        p.write_bytes(b"")
        p.chmod(0o600)
        with self.assertRaisesRegex(ValueError, "ARCHIVE_SEQUENCE"):
            rotation.load_receipt_ids(self.root)

    def test_manifest_is_written_at_seal(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            one, two = self.receipt(1), self.receipt(2)
            rotation.append_native_receipt(self.root, one)
            rotation.append_native_receipt(self.root, two)
            document = json.loads(rotation._manifest_path(self.root).read_text())
            self.assertEqual(document["model"], rotation.MANIFEST_MODEL)
            self.assertEqual(document["schema_version"], rotation.MANIFEST_SCHEMA)
            self.assertEqual(len(document["segments"]), 1)
            entry = document["segments"][0]
            archive = self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}"
            self.assertEqual(entry["segment_id"], "000001")
            self.assertEqual(entry["previous_segment_sha256"], "")
            self.assertEqual(entry["size_bytes"], archive.stat().st_size)
            self.assertEqual(entry["record_count"], 1)
            self.assertEqual(entry["first_receipt_id"], one["receipt_id"])
            self.assertTrue(rotation.append_native_receipt(self.root, self.receipt(3)))
            self.assertEqual(stat.S_IMODE(rotation._manifest_path(self.root).stat().st_mode), 0o600)

    def test_manifest_stat_tamper_fails_closed(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            rotation.append_native_receipt(self.root, self.receipt(1))
            rotation.append_native_receipt(self.root, self.receipt(2))
            path = rotation._manifest_path(self.root)
            document = json.loads(path.read_text())
            document["segments"][0]["mtime_ns"] += 1
            path.write_text(json.dumps(document))
            with self.assertRaisesRegex(ValueError, "SEGMENT_STAT_MISMATCH"):
                rotation.append_native_receipt(self.root, self.receipt(3))

    def test_manifest_chain_tamper_fails_closed(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            for i in (1, 2, 3, 4):
                rotation.append_native_receipt(self.root, self.receipt(i))
            path = rotation._manifest_path(self.root)
            document = json.loads(path.read_text())
            self.assertGreaterEqual(len(document["segments"]), 2)
            document["segments"][1]["previous_segment_sha256"] = "f" * 64
            path.write_text(json.dumps(document))
            with self.assertRaisesRegex(ValueError, "MANIFEST_MISMATCH"):
                rotation.append_native_receipt(self.root, self.receipt(5))

    def test_shorter_manifest_is_extended_from_the_unknown_tail(self):
        # The independent rollback writer seals segments without touching this
        # metadata, so a short manifest must be extendable — but only downwards:
        # the entries already recorded stay pinned.
        rotation.LAST_MANIFEST_REBUILD = None
        with patch.object(rotation, "MAX_BYTES", 700):
            for i in (1, 2, 3, 4):
                rotation.append_native_receipt(self.root, self.receipt(i))
            path = rotation._manifest_path(self.root)
            document = json.loads(path.read_text())
            self.assertGreaterEqual(len(document["segments"]), 2)
            pinned = dict(document["segments"][0])
            document["segments"] = document["segments"][:1]
            path.write_text(json.dumps(document))

            extended = rotation.load_segment_manifest(self.root)
            self.assertEqual(len(extended["segments"]), len(rotation._segments(self.root)))
            self.assertEqual(extended["segments"][0], pinned)
            self.assertEqual(
                rotation.LAST_MANIFEST_REBUILD["event"],
                "NATIVE_LEDGER_MANIFEST_EXTENDED")
            # Persisted, and the next append still works through the same path.
            persisted = json.loads(path.read_text())
            self.assertEqual(len(persisted["segments"]), len(extended["segments"]))
            self.assertTrue(rotation.append_native_receipt(self.root, self.receipt(5)))

    def test_longer_manifest_than_segments_still_fails_closed(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            for i in (1, 2, 3, 4):
                rotation.append_native_receipt(self.root, self.receipt(i))
            path = rotation._manifest_path(self.root)
            document = json.loads(path.read_text())
            document["segments"].append(dict(document["segments"][-1]))
            path.write_text(json.dumps(document))
            with self.assertRaisesRegex(ValueError, "MANIFEST_MISMATCH"):
                rotation.load_segment_manifest(self.root)

    def test_missing_manifest_is_rebuilt_once_and_recorded(self):
        rotation.LAST_MANIFEST_REBUILD = None
        with patch.object(rotation, "MAX_BYTES", 700):
            one, two = self.receipt(1), self.receipt(2)
            rotation.append_native_receipt(self.root, one)
            rotation.append_native_receipt(self.root, two)
            rotation._manifest_path(self.root).unlink()
            self.assertTrue(rotation.append_native_receipt(self.root, self.receipt(3)))
            self.assertEqual(rotation.LAST_MANIFEST_REBUILD["sealed_segments"], 1)
            self.assertFalse(rotation.append_native_receipt(self.root, one))
            self.assertEqual(len(rotation.load_receipt_ids(self.root)[0]), 3)

    def test_missing_index_is_rebuilt_and_duplicates_still_rejected(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            one, two = self.receipt(1), self.receipt(2)
            rotation.append_native_receipt(self.root, one)
            rotation.append_native_receipt(self.root, two)
            index = rotation._index_path(self.root)
            self.assertTrue(index.is_file())
            index.unlink()
            self.assertTrue(rotation.append_native_receipt(self.root, self.receipt(3)))
            self.assertTrue(index.is_file())
            self.assertFalse(rotation.append_native_receipt(self.root, one))
            self.assertFalse(rotation.append_native_receipt(self.root, two))

    def test_stale_index_is_reconciled_before_accepting_a_receipt(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            one, two = self.receipt(1), self.receipt(2)
            rotation.append_native_receipt(self.root, one)
            rotation.append_native_receipt(self.root, two)
            connection = rotation._open_index(self.root)
            try:
                connection.execute("DELETE FROM receipts WHERE receipt_id=?",
                                   (one["receipt_id"],))
                connection.commit()
            finally:
                connection.close()
            self.assertFalse(rotation.append_native_receipt(self.root, one))
            self.assertEqual(len(rotation.load_receipt_ids(self.root)[0]), 2)

    def test_append_does_not_read_sealed_segments_or_full_history(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            rotation.append_native_receipt(self.root, self.receipt(1))
            rotation.append_native_receipt(self.root, self.receipt(2))
        # A large cap keeps this append from rotating, so any sealed-segment read
        # during it is a genuine hot-path violation.
        with patch.object(rotation, "MAX_BYTES", 100_000), \
             patch.object(rotation, "_verify_segment",
                          side_effect=AssertionError("sealed segment re-read")), \
             patch.object(rotation, "load_receipt_ids",
                          side_effect=AssertionError("full history verified")):
            self.assertTrue(rotation.append_native_receipt(self.root, self.receipt(3)))

    def test_torn_tail_is_repaired_before_next_append(self):
        one, two = self.receipt(1), self.receipt(2)
        rotation.append_native_receipt(self.root, one)
        before = self.active.read_bytes()
        partial = b'{"model":"TORN'
        with self.active.open("ab") as handle:
            handle.write(partial)
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_RECORD"):
            rotation.load_receipt_ids(self.root)
        self.assertTrue(rotation.append_native_receipt(self.root, two))
        self.assertEqual(rotation.LAST_TAIL_REPAIR["trimmed_bytes"], len(partial))
        self.assertTrue(self.active.read_bytes().startswith(before))
        self.assertTrue(self.active.read_bytes().endswith(b"\n"))
        self.assertEqual(rotation.load_receipt_ids(self.root)[0],
                         {one["receipt_id"], two["receipt_id"]})

    def test_crashed_append_without_rollback_is_repaired_by_next_append(self):
        one, two = self.receipt(1), self.receipt(2)
        rotation.append_native_receipt(self.root, one)
        real_write = os.write
        calls = 0

        def torn_write(fd, payload):
            nonlocal calls
            calls += 1
            if calls == 1:
                return real_write(fd, payload[:40])
            raise OSError(errno.ENOSPC, "synthetic disk full")

        with patch.object(rotation.os, "write", side_effect=torn_write), \
             patch.object(rotation.os, "ftruncate",
                          side_effect=OSError(errno.EIO, "no rollback")):
            with self.assertRaises(OSError):
                rotation.append_native_receipt(self.root, two)
        # Rollback failed: the torn tail is visible and still fails closed.
        with self.assertRaisesRegex(ValueError, "INCOMPLETE_RECORD"):
            rotation.load_receipt_ids(self.root)
        self.assertTrue(rotation.append_native_receipt(self.root, two))
        self.assertEqual(rotation.load_receipt_ids(self.root)[0],
                         {one["receipt_id"], two["receipt_id"]})

    def test_tail_repair_does_not_swallow_unterminated_garbage_lines(self):
        rotation.append_native_receipt(self.root, self.receipt(1))
        garbled = b'{"not_a_receipt":true}\n'
        partial = b'{"partial":'
        with self.active.open("ab") as handle:
            handle.write(garbled + partial)
        with self.assertRaisesRegex(ValueError, "UNVERIFIED_RECEIPT"):
            rotation.append_native_receipt(self.root, self.receipt(2))
        self.assertEqual(rotation.LAST_TAIL_REPAIR["trimmed_bytes"], len(partial))
        contents = self.active.read_bytes()
        self.assertTrue(contents.endswith(garbled))
        self.assertNotIn(partial, contents)
        with self.assertRaisesRegex(ValueError, "UNVERIFIED_RECEIPT"):
            rotation.load_receipt_ids(self.root)

    def test_tail_repair_never_trims_an_inode_published_as_archive(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            one, two = self.receipt(1), self.receipt(2)
            rotation.append_native_receipt(self.root, one)
            with patch.object(rotation, "_new_empty_active",
                              side_effect=OSError("SIMULATED_CRASH")):
                with self.assertRaisesRegex(OSError, "SIMULATED_CRASH"):
                    rotation.append_native_receipt(self.root, two)
            archived = self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}"
            self.assertTrue(os.path.samefile(self.active, archived))
            with self.active.open("ab") as handle:
                handle.write(b'{"torn":')
            size = self.active.stat().st_size
            with self.assertRaisesRegex(ValueError, "INCOMPLETE_RECORD"):
                rotation.append_native_receipt(self.root, self.receipt(3))
            self.assertEqual(self.active.stat().st_size, size)
            self.assertIsNone(rotation.LAST_TAIL_REPAIR)

    def test_signed_new_record_required(self):
        row = self.receipt(1)
        row["ready_mutation"] = True
        with self.assertRaisesRegex(ValueError, "UNSIGNED"):
            rotation.append_native_receipt(self.root, row)
        self.assertFalse(self.active.exists())

    def test_archive_segment_limit_blocks_without_deleting_history(self):
        with patch.object(rotation, "MAX_BYTES", 700), patch.object(rotation, "MAX_SEGMENTS", 1):
            a, b, c = [self.receipt(i) for i in (1, 2, 3)]
            rotation.append_native_receipt(self.root, a)
            rotation.append_native_receipt(self.root, b)
            with self.assertRaisesRegex(ValueError, "SEGMENT_LIMIT"):
                rotation.append_native_receipt(self.root, c)
            ids, meta = rotation.load_receipt_ids(self.root)
            self.assertEqual(ids, {a["receipt_id"], b["receipt_id"]})
            self.assertEqual(meta["archive_count"], 1)

    def test_oversized_record_fails_closed(self):
        with patch.object(rotation, "MAX_BYTES", 200):
            with self.assertRaisesRegex(ValueError, "EXCEEDS_CAP"):
                rotation.append_native_receipt(self.root, self.receipt(1, 1000))

    def test_private_archive_mode_enforced(self):
        with patch.object(rotation, "MAX_BYTES", 700):
            rotation.append_native_receipt(self.root, self.receipt(1))
            rotation.append_native_receipt(self.root, self.receipt(2))
            p = self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}"
            p.chmod(0o644)
            with self.assertRaisesRegex(ValueError, "PRIVATE_MODE_REQUIRED"):
                rotation.load_receipt_ids(self.root)
            p.chmod(0o600)

    def test_named_user_readonly_acl_is_accepted_without_broad_group_access(self):
        row = self.receipt(1)
        rotation.append_native_receipt(self.root, row)
        self.active.chmod(0o640)
        acl = b"".join([
            rotation.struct.pack("<I", rotation._POSIX_ACL_XATTR_VERSION),
            rotation.struct.pack("<HHI", rotation._ACL_USER_OBJ, 0o6, 0xFFFFFFFF),
            rotation.struct.pack("<HHI", rotation._ACL_USER, 0o4, 994),
            rotation.struct.pack("<HHI", rotation._ACL_GROUP_OBJ, 0o0, 0xFFFFFFFF),
            rotation.struct.pack("<HHI", rotation._ACL_MASK, 0o4, 0xFFFFFFFF),
            rotation.struct.pack("<HHI", rotation._ACL_OTHER, 0o0, 0xFFFFFFFF),
        ])
        with patch.object(rotation.os, "getxattr", return_value=acl):
            ids, meta = rotation.load_receipt_ids(self.root)
        self.assertEqual(ids, {row["receipt_id"]})
        self.assertEqual(meta["active_count"], 1)

    def test_plain_0640_without_verified_named_acl_still_fails_closed(self):
        rotation.append_native_receipt(self.root, self.receipt(1))
        self.active.chmod(0o640)
        with patch.object(rotation.os, "getxattr", side_effect=OSError("NO_ACL")):
            with self.assertRaisesRegex(ValueError, "PRIVATE_MODE_REQUIRED"):
                rotation.load_receipt_ids(self.root)

    def test_live_state_is_not_read_from_arbitrary_archive_name(self):
        fake = self.root / f"{rotation.PREFIX}000001{rotation.SUFFIX}"
        fake.symlink_to("/etc/passwd")
        with self.assertRaisesRegex(ValueError, "UNTRUSTED"):
            rotation.load_receipt_ids(self.root)

    def test_exact_bytes_pass_through_known_ids(self):
        row = self.receipt(1)
        rotation.append_native_receipt(self.root, row)
        serialized = json.loads(self.active.read_text().strip())
        self.assertEqual(serialized, row)
        self.assertTrue(rotation.load_receipt_ids(self.root)[0] == {row["receipt_id"]})


if __name__ == "__main__":
    unittest.main()
