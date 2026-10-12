"""S8 isolated immutable release staging preflight and rollback invariants."""
from __future__ import annotations
import importlib.util
import hashlib
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_s8_1dfe_immutable_release_inert_stage_v1.py"
spec = importlib.util.spec_from_file_location("s8_release_stage", SRC)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class StageTests(unittest.TestCase):
    def test_target_sha_is_pinned_not_floating(self):
        self.assertEqual(len(m.SOURCE_SHA), 40)
        self.assertEqual(m.SOURCE_SHA, "1dfe2c311d9a24af351d9370028224529be1340f")
        self.assertNotEqual(m.OLD_SHA, m.SOURCE_SHA)
        self.assertIn(m.SOURCE_SHA, str(m.FINAL))
        self.assertIn(m.OLD_SHA, str(m.BASE))

    def test_fresh_source_hash_separately_pinned(self):
        self.assertEqual(m.FRESH_SHA256, "7e320a00d8691e1b864cb60a4a4a37472dee8d2485a6f7a1fb65eb43ce18e219")
        self.assertEqual(m.FRESH_SOURCE, "scripts/spot_v4_bs_fresh_rotation_refresh_v1.py")
        self.assertEqual(m.OLD_SHA, "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46")

    def test_no_untrusted_tree_mode(self):
        with patch.object(m.subprocess, "run", return_value=SimpleNamespace(
            stdout=b"120000 blob " + b"1" * 40 + b"\tfake\0",
            returncode=0)):
            with self.assertRaisesRegex(RuntimeError, "nonregular_git_tree_entry"):
                m.entries(m.SOURCE_SHA)

    def test_duplicate_tree_path_denied(self):
        entry=b"100644 blob " + b"1" * 40 + b"\tx.py\0"
        with patch.object(m.subprocess, "run", return_value=SimpleNamespace(
            stdout=entry * 2,returncode=0)):
            with self.assertRaisesRegex(RuntimeError, "duplicate_git_tree_path"):
                m.entries(m.SOURCE_SHA)

    def test_changed_file_blob_verified(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            file=root/"fixture.txt"
            file.write_bytes(b"ABCD")
            digest=hashlib.sha1(b"blob 4\0ABCD").hexdigest()
            fake = SimpleNamespace(st_mode=0o100644, st_uid=0, st_nlink=1)
            with patch.object(m.Path, "lstat", return_value=fake):
                with self.assertRaisesRegex(RuntimeError, "unexpected_git_tree_count"):
                    m.verify_tree(root, [(Path("fixture.txt"), digest, 0o644)])
                with self.assertRaisesRegex(RuntimeError, "source_blob_mismatch"):
                    m.verify_tree(root, [(Path("fixture.txt"), "0"*40, 0o644)])

    def test_git_archive_0664_and_0775_normalized_only_in_staging(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            folder = root / "scripts"
            folder.mkdir()
            (root / "README.md").write_bytes(b"readme")
            child = folder / "run.sh"
            child.write_bytes(b"shell")
            (root / "README.md").chmod(0o664)
            child.chmod(0o775)
            folder.chmod(0o775)
            original = m.Path.lstat

            def root_owned(path):
                st = original(path)
                return SimpleNamespace(st_mode=st.st_mode, st_uid=0, st_nlink=st.st_nlink)

            manifest = [
                (Path("README.md"), "f" * 40, 0o644),
                (Path("scripts/run.sh"), "e" * 40, 0o755),
            ]
            with patch.object(m.Path, "lstat", autospec=True, side_effect=root_owned):
                m.normalize_new_archive_modes(root, manifest)
            self.assertEqual((root / "README.md").stat().st_mode & 0o777, 0o644)
            self.assertEqual(child.stat().st_mode & 0o777, 0o755)
            self.assertEqual(folder.stat().st_mode & 0o777, 0o755)

    def test_unexpected_extra_tar_file_denied_without_chmod(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            extra = root / "unexpected.txt"
            extra.write_bytes(b"not in Git tree")
            extra.chmod(0o664)
            real_lstat = m.Path.lstat

            def root_owned(path):
                st = real_lstat(path)
                return SimpleNamespace(st_mode=st.st_mode, st_uid=0, st_nlink=st.st_nlink)

            with patch.object(m.Path, "lstat", autospec=True, side_effect=root_owned):
                with self.assertRaisesRegex(RuntimeError, "staging_file_identity_invalid"):
                    m.normalize_new_archive_modes(root, [])
            self.assertEqual(extra.stat().st_mode & 0o777, 0o664)

    def test_tar_symlink_denied(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            (root / "real.txt").write_bytes(b"hello")
            (root / "link.txt").symlink_to(root / "real.txt")
            original = m.Path.lstat

            def root_owned(path):
                st = original(path)
                return SimpleNamespace(st_mode=st.st_mode, st_uid=0, st_nlink=st.st_nlink)

            with patch.object(m.Path, "lstat", autospec=True, side_effect=root_owned):
                with self.assertRaisesRegex(RuntimeError, "staging_file_identity_invalid"):
                    m.normalize_new_archive_modes(
                        root, [(Path("real.txt"), "f" * 40, 0o644),
                               (Path("link.txt"), "e" * 40, 0o644)],
                    )

    def test_root_is_required_without_mutation(self):
        with patch.object(m.os, "geteuid", return_value=994), patch.object(m, "entries") as rows:
            self.assertEqual(m.main(), 4)
            rows.assert_not_called()

    def test_scope_inert_no_telegram_credentials(self):
        body=SRC.read_text()
        self.assertNotIn("systemctl\", \"start",body)
        self.assertNotIn("systemctl\", \"enable",body)
        self.assertNotIn("BOT_TOKEN",body)
        self.assertNotIn("telegram.sendMessage",body)
        self.assertNotIn("activation.json",body)
        self.assertIn("candidate_help(FINAL)",body)\n        self.assertIn("pinned_fresh_rotation_fix_sha256_mismatch",body)
        self.assertIn("shutil.rmtree(FINAL)",body)

    def test_preflight_refuses_existing_cutover_or_target(self):
        with patch.object(m.os,"geteuid",return_value=0), \
             patch.object(m.Path,"exists",return_value=True):
            with self.assertRaisesRegex(RuntimeError,"cutover_or_release_target_exists"):
                m.preflight()


if __name__=="__main__":
    unittest.main()
