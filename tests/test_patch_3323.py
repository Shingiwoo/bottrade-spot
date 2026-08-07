import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION


class Patch3323Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_sweep_direct_execution_bootstraps_package_root(self):
        script = ROOT / "scripts" / "replay_discovery_sweep_v3323.py"
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ)
            env.pop("PYTHONPATH", None)
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=temp,
                env=env,
                text=True,
                capture_output=True,
                timeout=30,
            )
        self.assertEqual(
            result.returncode,
            0,
            msg=result.stdout + result.stderr,
        )
        self.assertNotIn("ModuleNotFoundError", result.stderr)
        self.assertIn("--output", result.stdout)

    def test_legacy_v3322_sweep_is_bootstrapped_too(self):
        script = ROOT / "scripts" / "replay_discovery_sweep_v3322.py"
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ)
            env.pop("PYTHONPATH", None)
            result = subprocess.run(
                [sys.executable, str(script), "--help"],
                cwd=temp,
                env=env,
                text=True,
                capture_output=True,
                timeout=30,
            )
        self.assertEqual(
            result.returncode,
            0,
            msg=result.stdout + result.stderr,
        )
        self.assertNotIn("ModuleNotFoundError", result.stderr)

    def test_wrapper_exports_package_root(self):
        text = (
            ROOT / "scripts" / "replay_zkc_zama_v3323.sh"
        ).read_text()
        self.assertIn('export PYTHONPATH="$ROOT', text)
        self.assertIn("replay_discovery_sweep_v3323.py", text)
        self.assertIn("validate_zkc_zama_v3323.py", text)

    def test_validator_missing_artifact_fails_closed(self):
        script = ROOT / "scripts" / "validate_zkc_zama_v3323.py"
        result = subprocess.run(
            [sys.executable, str(script), "/tmp/does-not-exist-v3323.json"],
            cwd=ROOT,
            text=True,
            capture_output=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 10)
        self.assertIn("FAIL_ARTIFACT_MISSING", result.stdout)


if __name__ == "__main__":
    unittest.main()
