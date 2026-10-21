"""Hermetic source-only 18-wheel hash-declaration / historical installer gate."""
from __future__ import annotations

from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import hashlib
import json
import tempfile
import unittest

SOURCE = (
    Path(__file__).resolve().parents[1] /
    "scripts/ops/spot_v4_l0_s8_watch_wheel_lock_reuse_gate_v1.py"
)
SPEC = spec_from_file_location("watch_wheel_source_gate", SOURCE)
GATE = module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class WheelSourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.old_lock = self.root / "requirements.lock.txt"
        self.pins = [
            (f"package{idx:02d}", f"1.{idx}", f"{idx+1:064x}")
            for idx in range(18)
        ]
        self.old_lock.write_text("\n".join(
            f"{name}=={ver}" for name,ver,_ in self.pins[:13]
        )+"\n")
        self.overlay = self.root / "SOURCE_ONLY_MANIFEST.json"
        self.overlay.write_text(json.dumps({
            "result": "PASS_ISOLATED_SOURCE_OVERLAY_ONLY",
            "deployment_authorized": False,
            "no_venv": True,
            "intentional_changed_paths": [GATE.WATCH],
            "original_local_dependency_file_count": 21,
            "overlay_local_dependency_file_count": 21,
            "reviewed_git_head": "f"*40,
            "source_release": "a"*40,
            "local_dependency_manifest": {GATE.WATCH: "b"*64},
        }))
        self.installer=self.root / "s8-historical.sh"
        self.write_installer()
        self.installer_sha=sha(self.installer)
        self.lock_sha=sha(self.old_lock)

    def write_installer(self, edits=None, lock_sha_override=None):
        entries = [
            f"{name}=={ver} --hash=sha256:{digest}" for name,ver,digest in self.pins
        ]
        if edits is not None:
            entries=edits
        block="# test frozen wheel declarations\n"+"\n".join(entries)+"\n"
        digest=hashlib.sha256(block.encode()).hexdigest()
        self.installer.write_text(
            "#!/usr/bin/env bash\n"+
            "SHA="+"a"*40+"\n"+
            "LOCK_SHA="+(lock_sha_override or digest)+"\n"+
            GATE.BEGIN+block+
            "S8_WHEEL_LOCK\n"
        )

    def audit(self, **changes):
        args=dict(installer=self.installer,
            expected_installer_sha=self.installer_sha,
            legacy_lock=self.old_lock,expected_lock_sha=self.lock_sha,
            overlay_manifest=self.overlay)
        args.update(changes)
        return GATE.check(**args)

    def test_18_hashes_cover_13_direct_requirements_without_release(self):
        r=self.audit()
        self.assertEqual(r["result"],
            "PASS_DECLARED_WHEEL_HASHES_COVER_LOCK_HISTORICAL_INSTALLER_HOLD")
        self.assertEqual(r["wheel_hash_declaration_count"],18)
        self.assertEqual(r["covered_direct_requirement_versions"],13)
        self.assertEqual(len(r["additional_wheel_declaration_names"]),5)
        self.assertEqual(r["wheel_artifact_files_verified"],0)
        self.assertFalse(r["installer_executed"])
        self.assertFalse(r["pip_executed"])
        self.assertFalse(r["release_approved"])
        self.assertFalse(r["production_modified"])

    def test_installer_sha_pin_mismatch_fails_closed(self):
        r=self.audit(expected_installer_sha="0"*64)
        self.assertEqual(r["result"],"HOLD_HISTORICAL_INSTALLER_SHA_MISMATCH")

    def test_legacy_requirement_lock_hash_changed_fails(self):
        self.old_lock.write_text(self.old_lock.read_text()+"#changed\n")
        r=self.audit()
        self.assertEqual(r["result"],"HOLD_ACTIVE_REQUIREMENT_LOCK_SHA_MISMATCH")

    def test_duplicate_wheel_declared_name_fails(self):
        entries = [
            f"{name}=={ver} --hash=sha256:{digest}" for name,ver,digest in self.pins
        ]
        entries[2]=entries[0]
        self.write_installer(edits=entries)
        self.installer_sha=sha(self.installer)
        self.assertEqual(self.audit()["result"],"HOLD_WHEEL_LOCK_EVIDENCE_MALFORMED")

    def test_missing_wheel_declared_hash_fails(self):
        entries = [
            f"{name}=={ver} --hash=sha256:{digest}" for name,ver,digest in self.pins
        ]
        entries[0]="package00==1.0"
        self.write_installer(edits=entries)
        self.installer_sha=sha(self.installer)
        self.assertEqual(self.audit()["result"],"HOLD_WHEEL_LOCK_EVIDENCE_MALFORMED")

    def test_embedded_sha_lock_not_equal_declared_block_fails(self):
        self.write_installer(lock_sha_override="0"*64)
        self.installer_sha=sha(self.installer)
        self.assertEqual(self.audit()["result"],"HOLD_WHEEL_LOCK_EVIDENCE_MALFORMED")

    def test_changed_direct_version_cannot_pass_old_pin_list(self):
        self.old_lock.write_text(self.old_lock.read_text().replace(
            "package00==1.0","package00==9.9"))
        self.lock_sha=sha(self.old_lock)
        self.assertEqual(self.audit()["result"],
                         "HOLD_DIRECT_REQUIREMENTS_NOT_COVERED_BY_WHEEL_PINS")

    def test_overlay_provenance_cannot_be_release_authority(self):
        r=json.loads(self.overlay.read_text())
        r["deployment_authorized"]=True
        self.overlay.write_text(json.dumps(r))
        self.assertEqual(self.audit()["result"],
                         "HOLD_SOURCE_OVERLAY_PROVENANCE_NOT_ESTABLISHED")

    def test_unsafe_lock_input_symlink_denied(self):
        real=self.root/"locked-real.txt"
        real.write_bytes(self.old_lock.read_bytes())
        self.old_lock.unlink()
        self.old_lock.symlink_to(real)
        self.assertEqual(self.audit()["result"],"HOLD_WHEEL_LOCK_EVIDENCE_MALFORMED")

    def test_no_pip_or_installer_launch_or_network_in_auditor(self):
        src=SOURCE.read_text()
        self.assertNotIn("subprocess.run(",src)
        self.assertNotIn("urllib.request",src)
        self.assertNotIn("systemctl",src)
        self.assertIn('"pip_executed": False',src)
        self.assertIn('"release_approved": False',src)


if __name__=="__main__":
    unittest.main()
