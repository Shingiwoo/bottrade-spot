"""Hermetic original-immutable/full-app source mirror only; NEVER release."""
from __future__ import annotations

from contextlib import ExitStack
from importlib.util import spec_from_file_location, module_from_spec
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_l0_s8_watch_v11_full_app_source_snapshot_v1.py"
SPEC=spec_from_file_location("watch_full_source_snapshot_test",SOURCE)
GATE=module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)
def sha(b):return hashlib.sha256(b).hexdigest()


class InertFullSourceSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.app=self.root/"original-app"
        self.app.mkdir()
        self.overlay=self.root/"overlay"
        self.overlay.mkdir()
        self.staging=self.root/"staging"
        self.staging.mkdir()
        self.output=self.staging/"l0-s8-watch-v11-full-app-source-synthetic"
        self.source={}
        self.replaced=b"STATUS_REASON='CAUSAL_GEOMETRY'\n"
        self.source[GATE.WATCH]=b"ORIGINAL_SCHEMA_VERSION='1.0.0'\n"
        self.imported=[GATE.WATCH]
        for i in range(20):
            name=f"screener_v33/spot_v4/module_{i:02d}.py"
            self.source[name]=f"original-module-{i}".encode()
            self.imported.append(name)
        self.source["scripts/start.py"]=b"print('original')\n"
        self.source["docs/readme.md"]=b"Original private docs\n"
        self.source["research/data.json"]=b"{}"
        for name,body in self.source.items():
            p=self.app/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(body)
        with patch.object(GATE, "_trust_directory", return_value=None):
            rows,_=GATE._enumerate(self.app)
        self.fingerprint=GATE._original_fingerprint(rows)
        for name in self.imported:
            p=self.overlay/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(self.replaced if name==GATE.WATCH else self.source[name])
        self.meta=self.overlay/"SOURCE_ONLY_MANIFEST.json"
        self.make_manifest()

    def make_manifest(self, **changes):
        body={
            "result":"PASS_ISOLATED_SOURCE_OVERLAY_ONLY",
            "deployment_authorized":False,"no_venv":True,
            "source_release":GATE.ORIGINAL_RELEASE_ID,
            "source_bridge_sha256":GATE.BRIDGE_SHA,
            "intentional_changed_paths":[GATE.WATCH],
            "overlay_local_dependency_file_count":21,
            "original_local_dependency_file_count":21,
            "local_dependency_manifest":{
                name:sha(self.replaced if name==GATE.WATCH else self.source[name])
                for name in self.imported
            },
            "original_module_manifest":{
                name:sha(self.source[name]) for name in self.imported
            }
        }
        body.update(changes)
        self.meta.write_text(json.dumps(body))

    def build(self,output=None):
        with ExitStack() as stack:
            for field,value in (
                ("STAGING",self.staging),
                ("EXPECTED_FILE_COUNT",len(self.source)),
                ("EXPECTED_TREE_SHA",self.fingerprint),
                ("WATCH_V10_SHA",sha(self.source[GATE.WATCH])),
                ("WATCH_V11_SHA",sha(self.replaced)),
            ):
                stack.enter_context(patch.object(GATE,field,value))
            stack.enter_context(patch.object(GATE,"_trust_directory",return_value=None))
            return GATE.build(output or self.output,original_app=self.app,
                              overlay=self.overlay)

    def test_exact_complete_app_copy_only_one_watch_delta(self):
        report=self.build()
        self.assertEqual(report["status"],"PASS_ISOLATED_COMPLETE_SOURCE_SNAPSHOT_ONLY")
        self.assertEqual(report["changed_paths"],[GATE.WATCH])
        self.assertEqual(report["candidate_app_file_count"],len(self.source))
        self.assertFalse(report["deployment_authorized"])
        self.assertTrue(report["no_venv"])
        self.assertEqual((self.output/"app"/GATE.WATCH).read_bytes(),self.replaced)
        self.assertEqual((self.output/"app/scripts/start.py").read_bytes(),
                         self.source["scripts/start.py"])
        self.assertEqual((self.app/GATE.WATCH).read_bytes(),self.source[GATE.WATCH])
        manifest=json.loads((self.output/"S8_FULL_APP_FILES.sha256.json").read_text())
        self.assertEqual(len(manifest["files"]),len(self.source))
        self.assertEqual(manifest["scope"],"FULL_APP_SOURCE_ONLY")
        self.assertEqual(self.output.stat().st_mode&0o777,0o700)
        self.assertEqual((self.output/"app").stat().st_mode&0o777,0o700)
        self.assertEqual((self.output/"app"/GATE.WATCH).stat().st_mode&0o777,0o600)
        self.assertEqual((self.output/"S8_FULL_APP_FILES.sha256.json").stat().st_mode&0o777,0o600)

    def test_duplicate_target_blocks_without_overwrite(self):
        self.build()
        before=(self.output/"S8_FULL_APP_FILES.sha256.json").read_bytes()
        with self.assertRaisesRegex(ValueError,"ONLY_NEW_PRIVATE_STAGING_OUTPUT_ALLOWED"):
            self.build()
        self.assertEqual(before,(self.output/"S8_FULL_APP_FILES.sha256.json").read_bytes())

    def test_direct_production_output_blocked(self):
        with self.assertRaisesRegex(ValueError,"ONLY_NEW_PRIVATE_STAGING_OUTPUT_ALLOWED"):
            self.build(Path("/opt/bottrade-spot/releases/l0-s8-watch-v11-full-app-source-test"))

    def test_original_app_nonwatch_tamper_blocks(self):
        (self.app/"scripts/start.py").write_text("UNREVIEWED\n")
        with self.assertRaisesRegex(ValueError,"ORIGINAL_RELEASE_WHOLE_APP_SHA_CHANGED"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_added_unreviewed_original_source_blocks(self):
        (self.app/"scripts/unexpected.py").write_bytes(b"print('new')\n")
        with self.assertRaisesRegex(ValueError,"UNEXPECTED_ORIGINAL_IMMUTABLE_APP_FILE_COUNT"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_original_source_symlink_refused(self):
        original=self.app/"scripts/start.py"
        original.unlink()
        original.symlink_to(self.app/"docs/readme.md")
        with self.assertRaisesRegex(ValueError,"UNTRUSTED_OR_OVERSIZED_SOURCE"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_source_overlay_tamper_blocks(self):
        (self.overlay/"screener_v33/spot_v4/module_03.py").write_bytes(b"modified")
        with self.assertRaisesRegex(ValueError,"OVERLAY_SOURCE_BYTES_CHANGED"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_extra_overlay_file_blocks(self):
        (self.overlay/"unlisted.py").write_bytes(b"EXTRA")
        with self.assertRaisesRegex(ValueError,"UNDECLARED_INERT_OVERLAY_FILE"):
            self.build()

    def test_overlay_attempting_multiple_deltas_blocks(self):
        name="screener_v33/spot_v4/module_01.py"
        (self.overlay/name).write_bytes(b"COMPROMISED\n")
        data=json.loads(self.meta.read_text())
        data["local_dependency_manifest"][name]=sha(b"COMPROMISED\n")
        self.meta.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError,"UNRELATED_IMPORTED_SOURCE_DRIFT"):
            self.build()

    def test_overlay_reclaims_deployment_authority_blocks(self):
        self.make_manifest(deployment_authorized=True)
        with self.assertRaisesRegex(ValueError,"UNTRUSTED_SOURCE_ONLY_OVERLAY_PROVENANCE"):
            self.build()

    def test_missing_imported_source_refused(self):
        (self.overlay/"screener_v33/spot_v4/module_04.py").unlink()
        with self.assertRaises((ValueError,OSError)):
            self.build()

    def test_new_watch_builder_hash_not_reviewed_blocks(self):
        (self.overlay/GATE.WATCH).write_bytes(b"WRONG_WATCH=1\n")
        with self.assertRaisesRegex(ValueError,"OVERLAY_SOURCE_BYTES_CHANGED"):
            self.build()

    def test_runtime_code_has_no_pip_systemd_or_trading_path(self):
        text=SOURCE.read_text()
        for forbidden in ("systemctl", "requests.post(", "pip install", "subprocess.run("):
            self.assertNotIn(forbidden,text)
        self.assertIn('"deployment_authorized": False',text)
        self.assertNotIn("RELEASES.mkdir",text)


if __name__=="__main__":
    unittest.main()
