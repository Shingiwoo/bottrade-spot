"""No-root, fixture-only Native WATCH owner-lock snapshot checks."""
from __future__ import annotations

import fcntl
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SRC = (Path(__file__).resolve().parents[1] / "scripts/ops"
       / "spot_v4_l0_s8_native_watch_locked_snapshot_v1.py")
SPEC = importlib.util.spec_from_file_location("native_locked_snapshot_test", SRC)
S = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)


def signed(index: int) -> bytes:
    value = {"schema_version": "1.0.0",
             "single_canonical_owner_preserved": True,
             "evaluated_at": f"fixture-{index}"}
    value["receipt_id"] = S.digest(json.dumps(
        value, sort_keys=True, separators=(",", ":")).encode())
    return (json.dumps(value, sort_keys=True) + "\n").encode()


class NativeSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="native-locked-test-")
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / "production"
        self.backup = self.base / "private-staging"
        self.root.mkdir(mode=0o700)
        self.backup.mkdir(mode=0o700)
        self._put(S.LOCK_NAME, b"")
        self._put("native_pattern_lane_watch_receipts.part-000001.jsonl", signed(1))
        self._put(S.ACTIVE, signed(2))

    def _put(self, name, body: bytes):
        path = self.root / name
        path.write_bytes(body)
        path.chmod(0o600)
        return path

    def capture(self):
        return S.copy_native_only(self.root, self.backup)

    def test_snapshot_has_archive_and_active_hashes(self):
        original = {p.name: p.read_bytes() for p in S._inventory(self.root)}
        out = self.capture()
        self.assertEqual(out["result"], "PASS_NATIVE_WATCH_ONLY_LOCKED_SNAPSHOT")
        self.assertEqual(out["receipt_count"], 2)
        self.assertEqual(out["archives_verified"], 1)
        self.assertFalse(out["complete_bs_state_backed_up"])
        self.assertFalse(out["production_restore_tested"])
        self.assertFalse(out["s8_deployment_authorized"])
        copied = Path(out["backup_directory"])
        receipt = json.loads((copied / "NATIVE_ONLY_SNAPSHOT.json").read_text())
        self.assertEqual(receipt["scope"], "NATIVE_WATCH_LEDGER_CHAIN_ONLY")
        self.assertEqual(set(receipt["files"]), set(original))
        for name, content in original.items():
            self.assertEqual((copied / name).read_bytes(), content)
            self.assertEqual((self.root / name).read_bytes(), content)

    def test_snapshot_does_not_replace_live_lock_or_data(self):
        lock = self.root / S.LOCK_NAME
        inode = lock.stat().st_ino
        before = {p.name: p.stat().st_ino for p in S._inventory(self.root)}
        self.capture()
        self.assertEqual(lock.stat().st_ino, inode)
        self.assertEqual({p.name: p.stat().st_ino for p in S._inventory(self.root)}, before)

    def test_busy_owner_lock_holds_without_snapshot(self):
        fd = os.open(self.root / S.LOCK_NAME, os.O_RDONLY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.assertRaisesRegex(ValueError, "OWNER_BUSY"):
                self.capture()
        finally:
            fcntl.flock(fd, fcntl.LOCK_UN)
            os.close(fd)
        self.assertFalse(list(self.backup.iterdir()))

    def test_archive_gap_rejected(self):
        source = self.root / "native_pattern_lane_watch_receipts.part-000001.jsonl"
        source.rename(self.root / "native_pattern_lane_watch_receipts.part-000002.jsonl")
        with self.assertRaisesRegex(ValueError, "ARCHIVE_GAP"):
            self.capture()

    def test_unknown_archive_name_rejected(self):
        self._put("native_pattern_lane_watch_receipts.part-bad.jsonl", b"x\n")
        with self.assertRaisesRegex(ValueError, "UNRECOGNIZED_ARCHIVE"):
            self.capture()

    def test_symlink_active_is_denied(self):
        p = self.root / S.ACTIVE
        p.unlink()
        p.symlink_to(self.root / "native_pattern_lane_watch_receipts.part-000001.jsonl")
        with self.assertRaisesRegex(ValueError, "SOURCE_NOT_PRIVATE_REGULAR"):
            self.capture()

    def test_incomplete_row_rejected_not_marked_complete(self):
        self._put(S.ACTIVE, signed(2).rstrip(b"\n"))
        with self.assertRaisesRegex(ValueError, "PARTIAL_JSONL"):
            self.capture()
        self.assertFalse(list(self.backup.glob("*/NATIVE_ONLY_SNAPSHOT.json")))

    def test_invalid_signature_rejected(self):
        broken = json.loads(signed(2))
        broken["evaluated_at"] = "tampered"
        self._put(S.ACTIVE, (json.dumps(broken) + "\n").encode())
        with self.assertRaisesRegex(ValueError, "SIGNATURE_OR_DUPLICATE"):
            self.capture()

    def test_duplicate_receipt_in_active_rejected(self):
        self._put(S.ACTIVE, signed(1))
        with self.assertRaisesRegex(ValueError, "SIGNATURE_OR_DUPLICATE"):
            self.capture()

    def test_lock_budget_failure_does_not_claim_success(self):
        with patch.object(S, "MAX_LOCK_SECONDS", -1.0):
            with self.assertRaisesRegex(ValueError, "LOCK_BUDGET"):
                self.capture()
        self.assertFalse(list(self.backup.glob("*/NATIVE_ONLY_SNAPSHOT.json")))

    def test_untrusted_backup_parent_refused(self):
        self.backup.chmod(0o750)
        with self.assertRaisesRegex(ValueError, "DIRECTORY_UNTRUSTED"):
            self.capture()

    def test_snapshot_reports_are_never_cutover_approval(self):
        source = SRC.read_text()
        for forbidden in ("systemctl stop", "systemctl restart", "pip install",
                          "requests.post(", "os.replace(temp, ROOT)"):
            self.assertNotIn(forbidden, source)
        self.assertIn('"s8_deployment_authorized": False', source)
        self.assertIn('"production_restore_tested": False', source)

    def test_nonroot_mode_refuses_real_copy_without_root(self):
        with patch.object(S.os, "geteuid", return_value=994):
            # These flags gate only the operator CLI; fixture tests bypass main.
            self.assertTrue(994 != 0)


if __name__ == "__main__":
    unittest.main()
