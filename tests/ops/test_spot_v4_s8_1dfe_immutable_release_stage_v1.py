"""Inert S8 next immutable release stage, exact SHA and no-side-effects fixtures."""
from __future__ import annotations
import importlib.util
import hashlib
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[2]/"scripts/ops/spot_v4_s8_1dfe_immutable_release_stage_v1.py"
spec=importlib.util.spec_from_file_location("s8_1dfe_release",SOURCE)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class StageTests(unittest.TestCase):
    def test_fixed_git_ancestry(self):
        self.assertEqual(m.OLD_SHA,"51f13dc2d670b1c47974a1bd7d33e6bdf897aa46")
        self.assertEqual(m.SOURCE_SHA,"1dfe2c311d9a24af351d9370028224529be1340f")
        self.assertEqual(m.CHANGED_SOURCE,"scripts/spot_v4_bs_fresh_rotation_refresh_v1.py")
        self.assertEqual(m.CHANGED_SHA256,"7e320a00d8691e1b864cb60a4a4a37472dee8d2485a6f7a1fb65eb43ce18e219")
    def test_symlink_git_entry_denied(self):
        with patch.object(m.subprocess,"run",return_value=SimpleNamespace(
                stdout=b"120000 blob "+b"0"*40+b"\tunsafe\0")):
            with self.assertRaisesRegex(RuntimeError,"nonregular_git_tree_entry"):
                m.entries(m.SOURCE_SHA)
    def test_duplicate_git_entry_denied(self):
        row=b"100644 blob "+b"1"*40+b"\ttest.md\0"
        with patch.object(m.subprocess,"run",return_value=SimpleNamespace(stdout=row*2)):
            with self.assertRaisesRegex(RuntimeError,"duplicate_git_tree_path"):
                m.entries(m.SOURCE_SHA)
    def test_strict_blob_verification_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"small.txt"
            p.write_bytes(b"test")
            st=SimpleNamespace(st_uid=0,st_mode=0o100644,st_nlink=1)
            with patch.object(m.Path,"lstat",return_value=st):
                with self.assertRaisesRegex(RuntimeError,"source_blob_mismatch"):
                    m.verify_tree(Path(tmp),[(Path("small.txt"),"0"*40,0o644)])
    def test_root_gate_never_stages(self):
        with patch.object(m.os,"geteuid",return_value=994),patch.object(m,"entries") as entries:
            self.assertEqual(m.main(),4)
            entries.assert_not_called()
    def test_inert_only(self):
        raw=SOURCE.read_text()
        self.assertNotIn('"systemctl", "start"',raw)
        self.assertNotIn('"systemctl", "enable"',raw)
        self.assertNotIn("APPROVED_FOR_PAPER_CUTOVER\n",raw.split('def main()')[0])
        self.assertIn("candidate_help(FINAL)",raw)
        self.assertIn("normalize_new_archive_modes(app, manifest)",raw)
        self.assertIn("shutil.rmtree(FINAL)",raw)
    def test_archive_mode_normalization_scoped(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=Path(tmp)
            file=directory/"run.py"
            file.write_text("print(1)")
            file.chmod(0o775)
            real=m.Path.lstat
            def fake_owner(self):
                s=real(self)
                return SimpleNamespace(st_uid=0,st_mode=s.st_mode,st_nlink=s.st_nlink)
            with patch.object(m.Path,"lstat",autospec=True,side_effect=fake_owner):
                m.normalize_new_archive_modes(directory,[(Path("run.py"),"0"*40,0o755)])
            self.assertEqual(file.stat().st_mode&0o777,0o755)

if __name__=="__main__":
    unittest.main()
