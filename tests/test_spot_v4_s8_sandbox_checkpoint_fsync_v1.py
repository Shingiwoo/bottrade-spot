"""S8R-4S: real fsync syscalls in disposable /tmp sandbox; no service IO."""
from dataclasses import replace
from pathlib import Path
import os
import tempfile
import unittest
from scripts.spot_v4_s8_consumer_checkpoint_crash_model_v1 import Head
from scripts.spot_v4_s8_sandbox_checkpoint_fsync_v1 import (
    Hold, SimulatedCrash, seed_synthetic, read_synthetic, advance_synthetic,
)
A = "a" * 40
H1 = "f" * 64
H2 = "e" * 64
OLD = Head(A, 994, "1" * 32, "2" * 32, 8, H1, "3" * 32,
           "2026-10-08T11:30:00+00:00")
NEW = Head(A, 994, "1" * 32, "2" * 32, 9, H2, "4" * 32,
           "2026-10-08T11:31:00+00:00")


class FilesystemFixtures(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="s8r4s_", dir="/tmp")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        seed_synthetic(self.root, OLD)

    def advance(self, next_head=NEW, expected=OLD, **kw):
        return advance_synthetic(self.root, expected, next_head,
                                 predecessor_hash=kw.pop("predecessor_hash", H1),
                                 pin=kw.pop("pin", A), **kw)

    def fail(self, reason, **kw):
        with self.assertRaises(Hold) as error:
            self.advance(**kw)
        self.assertEqual(str(error.exception), reason)

    def test_01_seed_and_read(self):
        self.assertEqual(read_synthetic(self.root), OLD)

    def test_02_normal_atomic_fsync(self):
        self.assertIn("NOT_ATTESTED", self.advance())
        self.assertEqual(read_synthetic(self.root), NEW)

    def test_03_duplicate_seed(self):
        with self.assertRaisesRegex(Hold, "NO_RESEED"):
            seed_synthetic(self.root, OLD)

    def test_04_stale_cas(self):
        self.advance()
        self.fail("STALE_CAS")

    def test_05_replay(self):
        self.fail("REPLAY_ROLLBACK_OR_GENERATION_GAP", next_head=OLD)

    def test_06_gap(self):
        self.fail("REPLAY_ROLLBACK_OR_GENERATION_GAP",
                  next_head=replace(NEW, generation=11))

    def test_07_predecessor_wrong(self):
        self.fail("PREDECESSOR_CHECKPOINT_LINK_MISMATCH",
                  predecessor_hash="0" * 64)

    def test_08_source_changed(self):
        self.fail("SOURCE_CHANGED", next_head=replace(NEW, source_sha="b" * 40))

    def test_09_boot_changed(self):
        self.fail("IDENTITY_OR_EPOCH_CHANGED",
                  next_head=replace(NEW, boot_id="b" * 32))

    def test_10_missing_head_holds(self):
        (self.root / "checkpoint.json").unlink()
        with self.assertRaisesRegex(Hold, "MISSING_CONSUMER_CHECKPOINT"):
            read_synthetic(self.root)

    def test_11_malformed_data_rejected(self):
        (self.root / "checkpoint.json").write_bytes(b"not json")
        with self.assertRaises(Hold):
            read_synthetic(self.root)

    def test_12_symlink_checkpoint_denied(self):
        target = self.root / "target"
        target.write_bytes((self.root / "checkpoint.json").read_bytes())
        (self.root / "checkpoint.json").unlink()
        (self.root / "checkpoint.json").symlink_to(target)
        with self.assertRaises(Hold):
            read_synthetic(self.root)

    def test_13_hardlink_checkpoint_denied(self):
        p = self.root / "checkpoint.json"
        os.link(p, self.root / "copy")
        with self.assertRaisesRegex(Hold, "UNSAFE_CHECKPOINT_FILE"):
            read_synthetic(self.root)

    def test_14_private_directory_required(self):
        self.root.chmod(0o777)
        with self.assertRaisesRegex(Hold, "FIXTURE_DIRECTORY_NOT_PRIVATE"):
            read_synthetic(self.root)
        self.root.chmod(0o700)

    def test_15_wrong_root_refused(self):
        with self.assertRaisesRegex(Hold, "FIXTURE_ROOT_ONLY"):
            read_synthetic(Path("/home/coin_screener_v4_0_0_rc1_1/research"))

    def test_16_fault_after_file_fsync_old_head(self):
        with self.assertRaises(SimulatedCrash):
            self.advance(crash="after_file_fsync")
        self.assertEqual(read_synthetic(self.root), OLD)

    def test_17_fault_after_replace_new_visible_not_powerloss_proof(self):
        with self.assertRaises(SimulatedCrash):
            self.advance(crash="after_replace")
        self.assertEqual(read_synthetic(self.root), NEW)

    def test_18_fault_after_dir_fsync_new_visible(self):
        with self.assertRaises(SimulatedCrash):
            self.advance(crash="after_dir_fsync")
        self.assertEqual(read_synthetic(self.root), NEW)

    def test_19_invalid_fault_stage(self):
        self.fail("UNKNOWN_CRASH_POINT", crash="unrecognized")
        self.assertEqual(read_synthetic(self.root), OLD)

    def test_20_replay_after_reopened_checkpoint(self):
        self.advance()
        self.fail("STALE_CAS", expected=OLD)

    def test_21_timestamp_regression(self):
        self.fail("CLOCK_NOT_MONOTONIC",
                  next_head=replace(NEW, evaluated_at=OLD.evaluated_at))

    def test_22_bad_checksum(self):
        p = self.root / "checkpoint.json"
        p.write_bytes(p.read_bytes().replace(H1.encode(), b"0" * 64))
        with self.assertRaisesRegex(Hold, "CHECKPOINT_DIGEST_MISMATCH"):
            read_synthetic(self.root)

    def test_23_lock_file_symlink_rejected(self):
        lock = self.root / ".checkpoint.lock"
        lock.unlink()
        lock.symlink_to(self.root / "checkpoint.json")
        with self.assertRaises(OSError):
            read_synthetic(self.root)

    def test_24_missing_expected_hash_fails_closed(self):
        self.fail("PREDECESSOR_CHECKPOINT_LINK_MISMATCH", predecessor_hash="")

    def test_25_no_absolute_powerloss_claim(self):
        from scripts import spot_v4_s8_sandbox_checkpoint_fsync_v1 as mod
        self.assertFalse(hasattr(mod, "deploy"))
        self.assertFalse(hasattr(mod, "trade"))
        self.assertIn("fixture", mod.__doc__)


if __name__ == "__main__":
    unittest.main()
