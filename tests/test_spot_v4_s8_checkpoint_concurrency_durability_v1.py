"""S8R-4T: adversarial concurrent writers and filesystem syscall failures.

Runs only in disposable private /tmp fixtures.  No production files, root,
exchange or service calls.  Real os.fsync() on tmp is not a power-loss test.
"""
from dataclasses import replace
import json
import multiprocessing
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch

from scripts.spot_v4_s8_consumer_checkpoint_crash_model_v1 import Head
from scripts import spot_v4_s8_sandbox_checkpoint_fsync_v1 as ck

SOURCE = "a" * 40
PREV = Head(SOURCE, 994, "1" * 32, "2" * 32, 8, "f" * 64,
            "3" * 32, "2026-10-08T11:30:00+00:00")
N1 = Head(SOURCE, 994, "1" * 32, "2" * 32, 9, "e" * 64,
          "4" * 32, "2026-10-08T11:31:00+00:00")
N2 = Head(SOURCE, 994, "1" * 32, "2" * 32, 9, "d" * 64,
          "5" * 32, "2026-10-08T11:31:30+00:00")


def worker(path, next_head, gate, queue):
    try:
        if not gate.wait(3):
            queue.put("START_TIMEOUT")
            return
        output = ck.advance_synthetic(Path(path), PREV, next_head,
                                      predecessor_hash=PREV.receipt_sha256,
                                      pin=SOURCE)
        queue.put("OK" if "NOT_ATTESTED" in output else "BAD_OUTPUT")
    except ck.Hold as exc:
        queue.put(str(exc))
    except BaseException as exc:
        queue.put("UNEXPECTED_" + type(exc).__name__)


class ConcurrencyDurability(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="s8r4t_", dir="/tmp")
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)
        ck.seed_synthetic(self.path, PREV)

    def next(self, **overrides):
        return replace(N1, **overrides)

    def advance(self, next_head=N1, **kw):
        return ck.advance_synthetic(self.path, PREV, next_head,
                                    predecessor_hash=kw.pop("previous", PREV.receipt_sha256),
                                    pin=kw.pop("pin", SOURCE), **kw)

    def leftover_temps(self):
        return sorted(x.name for x in self.path.iterdir() if x.name.startswith(".checkpoint.") and x.name.endswith(".tmp"))

    def race(self):
        ctx = multiprocessing.get_context("fork")
        gate = ctx.Event()
        results = ctx.Queue()
        processes = [
            ctx.Process(target=worker, args=(str(self.path), h, gate, results))
            for h in (N1, N2)
        ]
        try:
            for p in processes:
                p.start()
            gate.set()
            outcomes = [results.get(timeout=4), results.get(timeout=4)]
            for p in processes:
                p.join(4)
                self.assertEqual(p.exitcode, 0)
            self.assertEqual(sorted(outcomes), ["OK", "STALE_CAS"])
            self.assertIn(ck.read_synthetic(self.path), (N1, N2))
        finally:
            for p in processes:
                if p.is_alive():
                    p.terminate()
                p.join(1)
            results.close()
            results.join_thread()

    def test_01_race_two_processes_one_winner(self):
        self.race()

    def test_02_race_repeated_fresh_cohorts(self):
        for _ in range(3):
            self.race()
            self.path.joinpath(ck.NAME).unlink()
            ck.seed_synthetic(self.path, PREV)

    def test_03_sequential_loser_denied(self):
        self.advance()
        with self.assertRaisesRegex(ck.Hold, "STALE_CAS"):
            self.advance(N2)

    def test_04_no_double_advance_after_recovery(self):
        self.advance()
        self.assertEqual(ck.read_synthetic(self.path).generation, 9)
        with self.assertRaisesRegex(ck.Hold, "STALE_CAS"):
            self.advance()

    def test_05_file_fsync_failure_preserves_head_and_cleans_temp(self):
        original = ck.os.fsync
        def fail_file(fd):
            if stat.S_ISREG(os.fstat(fd).st_mode):
                raise OSError("injected_file_fsync_failure")
            return original(fd)
        with patch.object(ck.os, "fsync", side_effect=fail_file):
            with self.assertRaisesRegex(OSError, "injected_file_fsync_failure"):
                self.advance()
        self.assertEqual(ck.read_synthetic(self.path), PREV)
        self.assertEqual(self.leftover_temps(), [])

    def test_06_write_failure_preserves_head_and_cleans_temp(self):
        original = ck.os.write
        def fail_write(fd, data):
            if b'"format"' in data:
                raise OSError("injected_write_failure")
            return original(fd, data)
        with patch.object(ck.os, "write", side_effect=fail_write):
            with self.assertRaisesRegex(OSError, "injected_write_failure"):
                self.advance()
        self.assertEqual(ck.read_synthetic(self.path), PREV)
        self.assertEqual(self.leftover_temps(), [])

    def test_07_zero_write_fails_closed_without_spin(self):
        original = ck.os.write
        def zero_write(fd, data):
            if b'"format"' in data:
                return 0
            return original(fd, data)
        with patch.object(ck.os, "write", side_effect=zero_write):
            with self.assertRaises(ck.Hold):
                self.advance()
        self.assertEqual(ck.read_synthetic(self.path), PREV)
        self.assertEqual(self.leftover_temps(), [])

    def test_08_replace_failure_preserves_head_and_cleans_temp(self):
        with patch.object(ck.os, "replace", side_effect=OSError("injected_replace_failure")):
            with self.assertRaisesRegex(OSError, "injected_replace_failure"):
                self.advance()
        self.assertEqual(ck.read_synthetic(self.path), PREV)
        self.assertEqual(self.leftover_temps(), [])

    def test_09_directory_fsync_failure_does_not_claim_success(self):
        original = ck.os.fsync
        def fail_dir(fd):
            if stat.S_ISDIR(os.fstat(fd).st_mode):
                raise OSError("injected_dir_fsync_failure")
            return original(fd)
        with patch.object(ck.os, "fsync", side_effect=fail_dir):
            with self.assertRaisesRegex(OSError, "injected_dir_fsync_failure"):
                self.advance()
        self.assertEqual(ck.read_synthetic(self.path), N1)
        self.assertEqual(self.leftover_temps(), [])

    def test_10_dir_fsync_failure_followup_replay_denied(self):
        original = ck.os.fsync
        with patch.object(ck.os, "fsync", side_effect=lambda fd: (
            (_ for _ in ()).throw(OSError("dir_fsync")) if stat.S_ISDIR(os.fstat(fd).st_mode)
            else original(fd)
        )):
            with self.assertRaises(OSError):
                self.advance()
        with self.assertRaisesRegex(ck.Hold, "STALE_CAS"):
            self.advance()

    def test_11_injected_replace_stage_exception_new_visible(self):
        with self.assertRaises(ck.SimulatedCrash):
            self.advance(crash="after_replace")
        self.assertEqual(ck.read_synthetic(self.path), N1)

    def test_12_file_stage_exception_old_visible(self):
        with self.assertRaises(ck.SimulatedCrash):
            self.advance(crash="after_file_fsync")
        self.assertEqual(ck.read_synthetic(self.path), PREV)

    def test_13_completed_stage_exception_new_visible(self):
        with self.assertRaises(ck.SimulatedCrash):
            self.advance(crash="after_dir_fsync")
        self.assertEqual(ck.read_synthetic(self.path), N1)

    def test_14_corrupted_head_is_not_silent_reseed(self):
        self.path.joinpath(ck.NAME).write_bytes(b'{"head":')
        with self.assertRaises(ck.Hold):
            self.advance()
        with self.assertRaises(ck.Hold):
            ck.seed_synthetic(self.path, PREV)

    def test_15_symlinked_parent_denied(self):
        target = self.path
        alias = target.parent / (target.name + "_alias")
        alias.symlink_to(target, target_is_directory=True)
        self.addCleanup(lambda: alias.unlink(missing_ok=True))
        with self.assertRaises(OSError):
            ck.read_synthetic(alias)

    def test_16_world_writable_lock_denied(self):
        lock = self.path / ck.LOCK
        lock.chmod(0o666)
        with self.assertRaisesRegex(ck.Hold, "UNSAFE_LOCK"):
            ck.read_synthetic(self.path)
        lock.chmod(0o600)

    def test_17_hardlinked_lock_denied(self):
        os.link(self.path / ck.LOCK, self.path / "lock2")
        with self.assertRaisesRegex(ck.Hold, "UNSAFE_LOCK"):
            ck.read_synthetic(self.path)

    def test_18_hash_self_reported_still_no_auth(self):
        content = json.loads(self.path.joinpath(ck.NAME).read_text())
        new = replace(PREV, generation=100)
        forged = ck._serialize(new)
        self.path.joinpath(ck.NAME).write_bytes(forged)
        self.assertEqual(ck.read_synthetic(self.path).generation, 100)
        self.assertFalse(hasattr(ck, "authenticated_identity"))

    def test_19_backup_rollback_without_independent_anchor_not_detected(self):
        earlier = self.path.joinpath(ck.NAME).read_bytes()
        self.advance()
        self.path.joinpath(ck.NAME).write_bytes(earlier)
        self.assertEqual(ck.read_synthetic(self.path), PREV)
        # Known vulnerability: checksum and this file alone cannot spot rollback.

    def test_20_mismatched_predecessor_after_restart_denied(self):
        self.advance()
        with self.assertRaisesRegex(ck.Hold, "STALE_CAS"):
            self.advance(N2)

    def test_21_missing_checkpoint_never_seeds_during_advance(self):
        self.path.joinpath(ck.NAME).unlink()
        with self.assertRaisesRegex(ck.Hold, "MISSING_CONSUMER_CHECKPOINT"):
            self.advance()

    def test_22_oversize_checkpoint_denied(self):
        self.path.joinpath(ck.NAME).write_bytes(b"X" * (ck.MAX_SIZE + 1))
        with self.assertRaisesRegex(ck.Hold, "UNSAFE_CHECKPOINT_FILE"):
            ck.read_synthetic(self.path)

    def test_23_no_order_or_live_consumer(self):
        self.assertFalse(hasattr(ck, "execute_order"))
        self.assertFalse(hasattr(ck, "run_live"))

    def test_24_crash_points_not_power_loss(self):
        self.assertEqual(ck.advance_synthetic.__module__,
                         "scripts.spot_v4_s8_sandbox_checkpoint_fsync_v1")
        self.assertIn("power-loss tests", ck.__doc__)

if __name__ == "__main__":
    unittest.main()
