"""Offline, no-root fixture tests for the S8 P0.12B real-copy primitives."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SRC = (Path(__file__).resolve().parents[2] / "scripts" / "ops" /
       "spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py")
spec = importlib.util.spec_from_file_location("p012b_tx", SRC)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)


class CopyAndRestoreTests(unittest.TestCase):
    def test_drain_budget_covers_legitimate_oneshot(self):
        # Original 120s timeout was shorter than production Unified BS runs.
        self.assertEqual(m.DRAIN_SECONDS, 600)
        self.assertEqual(m.TIME_LIMIT_SECONDS, 900)
        self.assertLess(m.DRAIN_SECONDS, m.TIME_LIMIT_SECONDS)

    def test_independent_resume_is_after_alarm(self):
        from types import SimpleNamespace
        seen = []
        def fake(*cmd, check=True):
            seen.append(cmd)
            if cmd[:2] == ("systemctl", "is-active"):
                return SimpleNamespace(returncode=0, stdout="active\n")
            return SimpleNamespace(returncode=0, stdout="")
        with patch.object(m, "command", side_effect=fake):
            unit = m.arm_failsafe()
        self.assertTrue(unit.startswith("spot-s8-p012b-resume-"))
        self.assertEqual(len([c for c in seen if c[0] == "systemd-run"]), 1)
        call = next(c for c in seen if c[0] == "systemd-run")
        self.assertIn("--on-active=18m", call)
        self.assertIn("spot-v4-unified-bs-v1.timer", call)
        self.assertIn("spot-v4-canonical-signal-dev-paper-v1.timer", call)
        # Housekeeping is deliberately disabled and MUST NOT be resumed.
        self.assertNotIn("spot-v4-storage-housekeeping.timer", call)

    def test_private_copy_exact_hash_and_permission(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root) / "original.json"
            target = Path(root) / "copy" / "object.json"
            source.write_bytes(b'{"snapshot": "mock"}\n')
            md = m.private_copy(source, target)
            self.assertEqual(md["bytes"], source.stat().st_size)
            self.assertEqual(md["sha256"], m.sha_file(source))
            self.assertEqual(md["sha256"], m.sha_file(target))
            self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    def test_isolated_restore_rechecks_sha(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            source = root / "source.json"
            source.write_bytes(b'{"ok":true}\n')
            backup = root / "backup"
            archive = backup / "research" / "domain" / "source.json"
            md = m.private_copy(source, archive)
            m.isolated_restore(backup, root / "restored", {
                "research/domain/source.json": md,
            })
            self.assertEqual((root / "restored/research/domain/source.json").read_bytes(),
                             source.read_bytes())

    def test_tampered_backup_fails_restore(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            source = root / "source.json"
            source.write_text("original")
            archive = root / "backup/research/a.json"
            md = m.private_copy(source, archive)
            archive.write_text("tampered")
            with self.assertRaisesRegex(RuntimeError, "ISOLATED_RESTORE_DIFFERENT"):
                m.isolated_restore(root / "backup", root / "restore",
                                   {"research/a.json": md})

    def test_symlink_source_refused(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            real = root / "regular"
            real.write_text("no-link")
            link = root / "link"
            link.symlink_to(real)
            with self.assertRaisesRegex(RuntimeError, "SOURCE_FILE_TYPE_CHANGED"):
                m.private_copy(link, root / "copy")

    def test_hardlink_source_refused(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            original = root / "regular"
            original.write_text("test")
            (root / "hard").hardlink_to(original)
            with self.assertRaisesRegex(RuntimeError, "SOURCE_FILE_TYPE_CHANGED"):
                m.private_copy(original, root / "copy")

    def test_existing_backup_never_overwritten(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            source = root / "original"
            source.write_text("new")
            target = root / "existing"
            target.write_text("old")
            with self.assertRaises(FileExistsError):
                m.private_copy(source, target)
            self.assertEqual(target.read_text(), "old")

    def test_non_root_or_options_blocked(self):
        with patch.object(m.os, "geteuid", return_value=994):
            self.assertEqual(m.main(), 40)

    def test_no_timer_stop_when_source_is_wrong(self):
        with patch.object(m.os, "geteuid", return_value=0):
            with patch.object(sys, "argv", ["audit.py"]):
                with patch.object(m, "VAULT") as vault:
                    vault.exists.return_value = True
                    vault.is_symlink.return_value = False
                    vault.stat.return_value.st_uid = 0
                    vault.stat.return_value.st_mode = 0o40700
                    with patch.object(m, "src_hashes",
                                      side_effect=RuntimeError("bad source")):
                        with patch.object(m, "command") as control:
                            code = m.main()
        self.assertEqual(code, 4)
        control.assert_not_called()

    def test_failsafe_must_exist_before_pause(self):
        with patch.object(m.os, "geteuid", return_value=0), \
             patch.object(sys, "argv", ["audit.py"]), \
             tempfile.TemporaryDirectory() as root:
            with patch.object(m, "VAULT", Path(root) / "vault"):
                with patch.object(m, "src_hashes"), \
                     patch.object(m, "timer_state", return_value={x: {} for x in m.TIMERS}), \
                     patch.object(m, "assert_no_uncontrolled_spot_timers", return_value=m.TIMERS), \
                     patch.object(m, "safe_tree_items", return_value=[(Path("x"), Path("x"))]), \
                     patch.object(m, "reserve_bytes", return_value=1), \
                     patch.object(m, "arm_failsafe", side_effect=RuntimeError("no timer")):
                    with patch.object(m, "command") as control:
                        code = m.main()
        self.assertEqual(code, 4)
        control.assert_not_called()

    def test_success_path_restores_timers_with_fixture_copy(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            a = root / "source"; a.write_text('{"k":1}')
            with patch.object(m.os, "geteuid", return_value=0), \
                 patch.object(sys, "argv", ["audit.py"]), \
                 patch.object(m, "VAULT", root / "vault"), \
                 patch.object(m, "src_hashes"), \
                 patch.object(m, "timer_state", return_value={x: {"active_before": "active", "enabled_before": "enabled"} for x in m.TIMERS}), \
                 patch.object(m, "assert_no_uncontrolled_spot_timers", return_value=m.TIMERS), \
                 patch.object(m, "safe_tree_items", return_value=[(a, Path("research") / "x.json")]), \
                 patch.object(m, "reserve_bytes", return_value=7), \
                 patch.object(m, "arm_failsafe", return_value="fake.timer"), \
                 patch.object(m, "idle", return_value=True), \
                 patch.object(m, "writable_scope_fds", return_value=(0,0)), \
                 patch.object(m, "assert_housekeeping_dormant", return_value=None), \
                 patch.object(m, "restore_timers", return_value=True) as restore, \
                 patch.object(m, "command") as control, \
                 patch.object(m, "R", root):
                control.return_value.returncode = 0
                code = m.main()
                restore.assert_called_once()
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
