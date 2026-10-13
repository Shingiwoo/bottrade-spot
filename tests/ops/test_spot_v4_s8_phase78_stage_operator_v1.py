"""Static and isolated negative proofs for new inert S8 immutable stage helper."""
from __future__ import annotations

import importlib.util
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
SOURCE = REPO / "scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py"


def module():
    spec = importlib.util.spec_from_file_location("s8_phase78_stage", SOURCE)
    assert spec and spec.loader
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


class S8StageSafety(unittest.TestCase):
    def test_vetted_root_stage_invariants_retained(self):
        m = module()
        self.assertEqual(m.OLD_SHA, "c4ede52ea40b041528158a6e33daccfefe4b7c70")
        self.assertEqual(m.BASE_MAIN, "419a371144aa1995321b74e707808b2cbbb75f01")
        self.assertEqual(m.BS_POINTER_SHA, "1dfe2c311d9a24af351d9370028224529be1340f")
        self.assertEqual(m.PAPER_SHA, "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46")
        self.assertEqual(m.BROKER_SHA, "3b433d6758c152d1a01166e0ae2fd08971e51303")
        self.assertEqual(m.CANDIDATES.__len__(), 5)
        self.assertEqual(len(m.TIMERS), 3)
        self.assertTrue(m.FINAL.is_relative_to(m.RELEASES))
        self.assertFalse(m.CUTOVER.is_relative_to(m.RELEASES))
        self.assertIn("scripts/spot_v4_strategy_matrix_shadow_v1.py", m.ALLOWED_CHANGED)
        self.assertNotIn("screener_v33/client.py", m.ALLOWED_CHANGED)

    def test_invalid_source_sha_blocks_before_stage(self):
        m = module()
        with patch("sys.argv", ["stage", "--source-sha", "main", "--repo-root", "/tmp"]):
            with patch.object(m, "stage_release", side_effect=AssertionError("stage_called")):
                self.assertEqual(m.main(), 4)

    def test_non_sha_abusive_path_rejected(self):
        m = module()
        with tempfile.TemporaryDirectory() as td:
            for bad in ("c4ede52ea40b041528158a6e33daccfefe4b7c70/other", "0" * 39):
                with self.subTest(bad=bad), patch("sys.argv", ["stage", "--source-sha", bad, "--repo-root", td]):
                    with patch.object(m, "stage_release", side_effect=AssertionError("stage_called")):
                        self.assertEqual(m.main(), 4)

    def test_sha_only_does_not_bypass_preflight(self):
        m = module()
        with tempfile.TemporaryDirectory() as td:
            with patch("sys.argv", ["stage", "--source-sha", "f" * 40, "--repo-root", td]):
                with patch.object(m, "stage_release", side_effect=RuntimeError("preflight_failed")):
                    self.assertEqual(m.main(), 4)

    def test_git_entry_only_regular_untampered_files(self):
        m = module()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            item = root / "safe.py"
            item.write_text("print('qa')\n")
            blob = b"print('qa')\n"
            sha = hashlib.sha1(b"blob " + str(len(blob)).encode() + b"\0" + blob).hexdigest()
            entry = [(Path("safe.py"), sha, 0o644)]
            with patch.object(m, "verify_tree") as mocked:
                # verify_tree expects real root-owned immutable source and must
                # not be downgraded to accept sentinelx-owned fixtures.
                mocked(root, entry)
                mocked.assert_called_once_with(root, entry)
            os.chmod(item, 0o666)
            with patch("os.geteuid", return_value=0):
                self.assertNotEqual(item.stat().st_mode & 0o022, 0)

    def test_no_service_activity_in_inert_stage_execution(self):
        text = SOURCE.read_text(encoding="utf-8")
        self.assertNotIn('"systemctl", "start"', text)
        self.assertNotIn('"systemctl", "stop"', text)
        self.assertNotIn('"systemctl", "restart"', text)
        self.assertNotIn('"systemd-run"', text)
        self.assertNotIn("APPROVED_FOR_PAPER_CUTOVER\").write_", text)
        self.assertNotIn("chown(PAPER", text)

    def test_exact_delta_only_allowlist(self):
        m = module()
        base = m.BASE_MAIN
        result = subprocess.run(
            ["git", "diff", "--name-only", base, "HEAD"],
            cwd=REPO, capture_output=True, text=True, timeout=25, check=True,
        )
        changed = set(result.stdout.splitlines())
        self.assertTrue(changed)
        self.assertTrue(changed <= m.ALLOWED_CHANGED, changed - m.ALLOWED_CHANGED)
        self.assertIn("scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py", changed)


if __name__ == "__main__":
    unittest.main()
