"""Hermetic source-bound off-line install PLAN, never executable installation."""
from __future__ import annotations

from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

S = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_l0_s8_watch_v11_offline_installer_plan_v1.py"
SPEC = spec_from_file_location("watch_offline_installer_plan_test", S)
PLAN = module_from_spec(SPEC)
SPEC.loader.exec_module(PLAN)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class StrictOfflineInstallerPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git = self.root / "git"
        self.git.mkdir()
        self.source_bytes = b"SCHEMA_VERSION = '1.1.0'\n"
        watch = self.git / PLAN.WATCH
        watch.parent.mkdir(parents=True)
        watch.write_bytes(self.source_bytes)
        subprocess.run(["git", "-C", str(self.git), "init", "-q"],
                       check=True, stdout=subprocess.DEVNULL)
        subprocess.run(["git", "-C", str(self.git), "add", "."], check=True)
        subprocess.run(["git", "-C", str(self.git), "-c", "user.name=Test",
                        "-c", "user.email=test@example.invalid",
                        "commit", "-q", "-m", "source"],
                       check=True)
        self.head = subprocess.check_output(
            ["git", "-C", str(self.git), "rev-parse", "HEAD"], text=True).strip()

        self.overlay = self.root / "source-overlay"
        self.overlay.mkdir()
        entries = {PLAN.WATCH: sha(self.source_bytes)}
        for i in range(20):
            rel = f"screener_v33/spot_v4/legacy_{i:02d}.py"
            entries[rel] = sha(f"ORIGINAL_{i}\n".encode())
        for rel, digest in entries.items():
            content = self.source_bytes if rel == PLAN.WATCH else (
                f"ORIGINAL_{int(Path(rel).stem.split('_')[-1])}\n".encode()
            )
            path = self.overlay / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
            self.assertEqual(sha(content), digest)
        self.manifest = self.overlay / "SOURCE_ONLY_MANIFEST.json"
        self.manifest.write_text(json.dumps({
            "result": "PASS_ISOLATED_SOURCE_OVERLAY_ONLY",
            "deployment_authorized": False, "no_venv": True,
            "intentional_changed_paths": [PLAN.WATCH],
            "original_local_dependency_file_count": 21,
            "overlay_local_dependency_file_count": 21,
            "local_dependency_manifest": entries,
            "reviewed_git_head": "a"*40,
            "source_release": "b"*40,
        }))
        self.installer = self.root / "installer.sh"
        self.installer.write_text("HISTORICAL_INSTALLER = TRUE\n")
        self.original_lock = self.root / "requirements.lock.txt"
        self.original_lock.write_text("test==1.0\n")
        self.wheels = self.root / "wheels"
        self.wheels.mkdir()
        self.wheel_names = {
            f"testpkg{i:02d}": {
                "version": f"2.{i}",
                "expected_wheel_sha256": f"{i+1:064x}"
            } for i in range(18)
        }
        self.fake_binary_attest = {
            "result": "PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY",
            "wheel_files_sha_verified": 18,
            "internal_record_hashes_verified": 4360,
            "release_approved": False,
            "wheel_files": [
                {"package": name, "filename": f"{name}-{p['version']}-py3-none-any.whl",
                 "sha256": p["expected_wheel_sha256"]}
                for name, p in sorted(self.wheel_names.items())
            ],
        }
        self.output = self.root / "l0-s8-watch-v11-install-plan-synthetic"

    def call(self, **kwargs):
        args = {
            "original_installer": self.installer,
            "original_installer_sha": sha(self.installer.read_bytes()),
            "original_lock": self.original_lock,
            "original_lock_sha": sha(self.original_lock.read_bytes()),
            "overlay_manifest": self.manifest,
            "wheels": self.wheels,
            "git_root": self.git,
            "reviewed_git_head": self.head,
            "expected_watch_sha": sha(self.source_bytes),
            "output": self.output,
        }
        args.update(kwargs)
        with patch.object(PLAN, "STAGING", self.root), patch.object(
            PLAN, "_root_protected", return_value=None
        ), patch.object(
            PLAN, "attest_wheels", return_value=self.fake_binary_attest
        ), patch.object(
            PLAN, "inspect_installer", return_value={
                "wheel_hash_declarations": self.wheel_names
            }
        ):
            return PLAN.build_plan(**args)

    def test_plan_exact_source_release_identity_hashlock_and_no_execution(self):
        result = self.call()
        self.assertEqual(result["wheel_file_count"], 18)
        self.assertEqual(result["internal_record_file_hashes"], 4360)
        self.assertEqual(result["status"],
                         "PASS_OFFLINE_INSTALLER_PLAN_ONLY_NO_EXECUTABLE_RELEASE")
        self.assertFalse(result["deployment_authorized"])
        self.assertFalse(result["pip_executed"])
        self.assertFalse(result["venv_created"])
        self.assertFalse(result["production_modified"])
        self.assertFalse(result["orders_created"])
        self.assertFalse(result["webanalisa_activated"])
        self.assertFalse(Path(result["candidate_final_release_path"]).exists())
        requirements = (self.output/"s8-wheel-requirements.hashes.txt").read_bytes()
        self.assertEqual(sha(requirements), result["wheel_hash_requirements_sha256"])
        self.assertEqual(requirements.count(b"--hash=sha256:"), 18)
        argv = result["future_offline_pip_command_for_separate_review_only"]
        self.assertIn("--no-index", argv)
        self.assertIn("--require-hashes", argv)
        self.assertIn("--no-deps", argv)
        self.assertIn("--only-binary=:all:", argv)
        self.assertIn("--isolated", argv)
        self.assertEqual(argv[0], result["candidate_final_release_path"]+"/venv/bin/python")
        for f in self.output.iterdir():
            self.assertEqual(f.stat().st_mode & 0o777, 0o600)

    def test_wrong_reviewed_git_commit_must_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "CURRENT_GIT_HEAD_NOT_REVIEWED"):
            self.call(reviewed_git_head="0"*40)
        self.assertFalse(self.output.exists())

    def test_changed_watch_source_cannot_be_silently_planned(self):
        (self.git/PLAN.WATCH).write_bytes(b"FORGED_WATCH = True\n")
        with self.assertRaisesRegex(ValueError, "WATCH_SOURCE_DIFFERS"):
            self.call()
        self.assertFalse(self.output.exists())

    def test_changed_prior_source_overlay_file_refused(self):
        (self.overlay/"screener_v33/spot_v4/legacy_00.py").write_bytes(
            b"CHANGED_CAUSAL_MARKET_DATA = True\n")
        with self.assertRaisesRegex(ValueError, "INERT_SOURCE_OVERLAY_BYTES_CHANGED"):
            self.call()
        self.assertFalse(self.output.exists())

    def test_wrong_manifest_release_authority_refused(self):
        d = json.loads(self.manifest.read_text())
        d["deployment_authorized"] = True
        self.manifest.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError, "UNTRUSTED_OLD_SOURCE_OVERLAY"):
            self.call()

    def test_failed_actual_wheel_binary_audit_cannot_generate_plan(self):
        with patch.object(PLAN, "STAGING", self.root), patch.object(
            PLAN, "_root_protected", return_value=None
        ), patch.object(
            PLAN, "attest_wheels", return_value={"result": "HOLD_WHEEL_SHA_MISMATCH"}
        ):
            with self.assertRaisesRegex(ValueError, "OFFLINE_WHEEL_BINARY_TRUST_GATE_NOT_PASS"):
                PLAN.build_plan(
                    original_installer=self.installer,
                    original_installer_sha=sha(self.installer.read_bytes()),
                    original_lock=self.original_lock,
                    original_lock_sha=sha(self.original_lock.read_bytes()),
                    overlay_manifest=self.manifest, wheels=self.wheels,
                    git_root=self.git, reviewed_git_head=self.head,
                    expected_watch_sha=sha(self.source_bytes),
                    output=self.output,
                )
        self.assertFalse(self.output.exists())

    def test_duplicate_output_is_denied_without_overwrite(self):
        first = self.call()
        snapshot = (self.output/"S8_SOURCE_ONLY_INSTALLER_PLAN.json").read_bytes()
        with self.assertRaisesRegex(ValueError, "NO_EXISTING_OUTPUT_OVERWRITE"):
            self.call()
        self.assertEqual((self.output/"S8_SOURCE_ONLY_INSTALLER_PLAN.json").read_bytes(), snapshot)
        self.assertFalse(first["deployment_authorized"])

    def test_prod_release_root_never_allowed_as_output(self):
        bad = PLAN.PROD_RELEASE_ROOT / "l0-s8-watch-v11-install-plan-forbidden"
        with self.assertRaisesRegex(ValueError, "ONLY_ISOLATED_AUDIT_STAGING_ALLOWED"):
            self.call(output=bad)

    def test_external_requirement_pin_invalid(self):
        with self.assertRaisesRegex(ValueError, "EXPLICIT_VERIFIED_SOURCE_HASH_PINS_REQUIRED"):
            self.call(original_lock_sha="invalid")

    def test_static_no_installer_execution_or_network_code(self):
        contents = S.read_text()
        self.assertNotIn("pip install", contents)
        self.assertNotIn("subprocess.check_call(", contents)
        self.assertNotIn("urllib.request", contents)
        self.assertNotIn("os.system(", contents)
        self.assertIn('"pip_executed": False', contents)
        self.assertIn('"deployment_authorized": False', contents)


if __name__ == "__main__":
    unittest.main()
