"""Hermetic tests: source-only overlay, no active BS release or service writes."""
from __future__ import annotations

import hashlib
from importlib.util import spec_from_file_location, module_from_spec
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_l0_l2_watch_minimal_overlay_v1.py"
SPEC = spec_from_file_location("watch_inert_source_overlay", SCRIPT)
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class MinimalOverlayTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.releases = self.root / "releases"
        self.release = self.releases / ("a" * 40)
        self.original = self.release / "app"
        self.original.mkdir(parents=True)
        self.git = self.root / "source"
        self.git.mkdir()
        sources = {
            GATE.ENTRY: (
                "from screener_v33.spot_v4.native_pattern_lane_watch_source_v1 "
                "import build_native_pattern_lane_watch_source_v1\n"
                "from screener_v33.client import BinancePublicClient\n"
            ),
            "screener_v33/client.py": (
                "class BinancePublicClient:\n    pass\n"
            ),
            GATE.NATIVE: (
                "SCHEMA_VERSION = '1.0.0'\n"
                "def retain_unmodified(x):\n    return x\n"
                "def build_native_pattern_lane_watch_source_v1(x):\n"
                "    return {'schema_version':'1.0.0', 'x':x}\n"
            ),
        }
        for name, content in sources.items():
            for root in (self.original, self.git):
                dst=root / name
                dst.parent.mkdir(parents=True,exist_ok=True)
                dst.write_text(content)
        future = self.git / GATE.NATIVE
        future.write_text(
            "import re\n"
            "SCHEMA_VERSION = '1.1.0'\n"
            "def retain_unmodified(x):\n    return x\n"
            "def _verified_source_geometry_reason(x):\n    return None\n"
            "def build_native_pattern_lane_watch_source_v1(x):\n"
            "    return {'schema_version':'1.1.0','status_reason':None,'x':x}\n"
        )
        self.stage_sha=sha(future)
        self.bridge=self.root / "bridge.py"
        self.bridge.write_text("ROOT_ONLY_PINS = {}\n")
        self.bridge_sha=sha(self.bridge)
        cp = subprocess.run(["git","init","-q",str(self.git)],
                            capture_output=True,text=True,timeout=8)
        if cp.returncode: raise RuntimeError(cp.stderr)
        subprocess.run(["git","-C",str(self.git),"add","."],
                       check=True,capture_output=True,timeout=8)
        subprocess.run([
            "git","-C",str(self.git),"-c","user.name=Test",
            "-c","user.email=test@example.invalid","commit","-q","-m","fixture"
        ],check=True,capture_output=True,timeout=8)
        self.head=subprocess.check_output(
            ["git","-C",str(self.git),"rev-parse","HEAD"],text=True).strip()
        self.destination=self.root / "l2-watch-v11-overlay-unit"
        self.attestation = {
            "status":"PASS_ACTIVE_IMMUTABLE_STAGE_BRIDGE_PINS",
            "source_owner_verified":True,
            "bridge_sha256":self.bridge_sha,
            "release_id":"a"*40
        }

    def prepare(self, **kwargs):
        params=dict(
            bridge=self.bridge,releases=self.releases,git_root=self.git,
            destination=self.destination,
            expected_bridge_sha=self.bridge_sha,
            expected_git_head=self.head,expected_watch_sha=self.stage_sha
        )
        params.update(kwargs)
        # In hermetic test only, replace production staging path checks.
        with patch.object(GATE,"_validate_destination",side_effect=lambda d,p:
                          (_ for _ in ()).throw(ValueError("DUPLICATE"))
                          if d.exists() or d.is_symlink() else None):
            with patch.object(GATE,"_active_bridge_attestation",
                              return_value=self.attestation):
                return GATE.prepare(**params)

    def test_source_only_produces_same_dependency_closure_and_one_change(self):
        original_hashes={p:sha(self.original/p) for p in (
            GATE.ENTRY,GATE.NATIVE,"screener_v33/client.py")}
        result=self.prepare()
        self.assertEqual(result["result"],"PASS_ISOLATED_SOURCE_OVERLAY_ONLY")
        self.assertEqual(result["intentional_changed_paths"],[GATE.NATIVE])
        self.assertEqual(result["overlay_local_dependency_file_count"],3)
        self.assertEqual(result["original_local_dependency_file_count"],3)
        self.assertFalse(result["deployment_authorized"])
        self.assertFalse(result["s8_release_accepted"])
        self.assertTrue(result["no_venv"])
        self.assertFalse((self.destination/"venv").exists())
        self.assertEqual(sha(self.original/GATE.ENTRY),original_hashes[GATE.ENTRY])
        self.assertEqual(sha(self.original/GATE.NATIVE),original_hashes[GATE.NATIVE])
        self.assertEqual(sha(self.destination/"screener_v33/client.py"),
                         original_hashes["screener_v33/client.py"])
        self.assertEqual(sha(self.destination/GATE.NATIVE),self.stage_sha)
        self.assertEqual((self.destination/"SOURCE_ONLY_MANIFEST.json").stat().st_mode & 0o777,0o600)

    def test_no_existing_destination_overwrite(self):
        self.prepare()
        self.assertRaisesRegex(ValueError,"DUPLICATE",self.prepare)

    def test_wrong_git_commit_fails_before_any_output(self):
        with self.assertRaisesRegex(ValueError,"GIT_HEAD_PIN_NOT_EXACT"):
            self.prepare(expected_git_head="0"*40)
        self.assertFalse(self.destination.exists())

    def test_wrong_git_stage_sha_fails_without_output(self):
        with self.assertRaisesRegex(ValueError,"REVIEWED_WATCH_SOURCE_HASH_DIFFERENT"):
            self.prepare(expected_watch_sha="0"*64)
        self.assertFalse(self.destination.exists())

    def test_extra_relative_module_import_in_stage_candidate_fails(self):
        src=self.git/GATE.NATIVE
        # HEAD remains unchanged, so first reject changed unchecked source.
        src.write_text(src.read_text()+"from .new_module import dangerous\n")
        with self.assertRaisesRegex(ValueError,"REVIEWED_WATCH_SOURCE_HASH_DIFFERENT"):
            self.prepare()
        self.assertFalse(self.destination.exists())
        self.assertFalse(GATE._legacy_and_future_function_deltas(
            (self.original/GATE.NATIVE).read_bytes(),src.read_bytes()))

    def test_unreviewed_existing_function_changes_rejected(self):
        original=(self.original/GATE.NATIVE).read_bytes()
        changed=(self.git/GATE.NATIVE).read_text().replace(
            "def retain_unmodified(x):\n    return x",
            "def retain_unmodified(x):\n    return -x"
        ).encode()
        self.assertFalse(GATE._legacy_and_future_function_deltas(original,changed))

    def test_dynamic_import_rejected_in_pure_helper(self):
        original=(self.original/GATE.NATIVE).read_bytes()
        changed=(self.git/GATE.NATIVE).read_text().replace(
            "def _verified_source_geometry_reason(x):\n    return None",
            "def _verified_source_geometry_reason(x):\n    return __import__('os')"
        ).encode()
        self.assertFalse(GATE._legacy_and_future_function_deltas(original,changed))

    def test_existing_production_staging_path_guard(self):
        with self.assertRaisesRegex(ValueError,"DESTINATION_MUST_BE_ISOLATED"):
            GATE._validate_destination(
                Path("/opt/bottrade-spot/releases/l2-watch-v11-overlay-unsafe"),
                Path("/opt/bottrade-spot/releases")
            )

    def test_bad_bridge_attestation_fails_closed(self):
        wrong=dict(self.attestation, source_owner_verified=False)
        with patch.object(GATE,"_validate_destination",return_value=None):
            with patch.object(GATE,"_active_bridge_attestation",return_value=wrong):
                with self.assertRaisesRegex(ValueError,"ACTIVE_BRIDGE"):
                    GATE.prepare(bridge=self.bridge,releases=self.releases,
                        git_root=self.git,destination=self.destination,
                        expected_bridge_sha=self.bridge_sha,
                        expected_git_head=self.head,
                        expected_watch_sha=self.stage_sha)
        self.assertFalse(self.destination.exists())


if __name__ == "__main__":
    unittest.main()
