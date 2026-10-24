"""Native Pattern/Lane rotation safety: original Opportunity owner, no orders."""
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
