"""Hermetic admission tests. Synthetic root-only source staging, NEVER real /opt."""
from __future__ import annotations

from contextlib import ExitStack
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_l0_s8_watch_v11_full_app_inert_release_admission_v1.py"
SPEC=spec_from_file_location("watch_v11_app_source_admission_test",SOURCE)
GATE=module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


def sha(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


class InertSourceAdmissionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.rel=self.root/"releases"
        self.original=self.rel/GATE.ACTIVE_ID/"app"
        self.original.mkdir(parents=True)
        self.snapshot=self.root/"private-snapshot"
        self.snap_app=self.snapshot/"app"
        self.snap_app.mkdir(parents=True)
        self.approval=self.root/"separate-approval.json"
        self.dest=self.rel/GATE.CANDIDATE_ID
        self.source={
            GATE.WATCH:b"def native_watch(): return 'old'\n",
            "scripts/run.sh":b"#!/bin/sh\ntrue\n",
            "screener_v33/client.py":b"HTTP_CLIENT = 'unchanged'\n",
        }
        self.new_watch=b"def native_watch(): return 'v11'\n"
        self.modes={GATE.WATCH:0o644,"scripts/run.sh":0o755,
                    "screener_v33/client.py":0o644}
        for name,blob in self.source.items():
            old=self.original/name
            old.parent.mkdir(parents=True,exist_ok=True)
            old.write_bytes(blob)
            old.chmod(self.modes[name])
            future=self.snap_app/name
            future.parent.mkdir(parents=True,exist_ok=True)
            future.write_bytes(self.new_watch if name==GATE.WATCH else blob)
            future.chmod(0o600)
        old_rows=GATE.collect if False else {
            name:(sha(blob),self.modes[name]) for name,blob in self.source.items()
        }
        self.fingerprint=GATE.fingerprint(old_rows)
        self.meta={
            "scope":"FULL_APP_SOURCE_ONLY",
            "files":{n:sha(self.new_watch if n==GATE.WATCH else b)
                     for n,b in self.source.items()}
        }
        self.manifest=self.snapshot/"S8_FULL_APP_FILES.sha256.json"
        self.manifest.write_text(json.dumps(self.meta))
        self.manifest.chmod(0o600)
        self.receipt=self.snapshot/"S8_INERT_APP_SNAPSHOT_RECEIPT.json"
        self.receipt.write_text(json.dumps({
            "status":"PASS_ISOLATED_COMPLETE_SOURCE_SNAPSHOT_ONLY",
            "deployment_authorized":False,"no_venv":True,
            "original_app_source_fingerprint_sha256":self.fingerprint,
            "changed_paths":[GATE.WATCH],
            "candidate_app_file_count":3,
            "file_modes_of_original_release":self.modes
        }))
        self.receipt.chmod(0o600)
        self.make_approval()

    def make_approval(self, **changes):
        a={
            "scope":"ONLY_STAGE_NEW_INERT_FULL_APP_SOURCE_NO_VENV",
            "candidate_release_id":GATE.CANDIDATE_ID,
            "original_release_id":GATE.ACTIVE_ID,
            "manifest_sha256":sha(self.manifest.read_bytes()),
            "original_source_fingerprint":self.fingerprint,
            "allow_source_stage_only":True,
            "allow_venv":False,
            "allow_cutover":False,
            "allow_live_orders":False,
            "independent_review_reference":"SYNTHETIC_REVIEW_FOR_TESTS_ONLY"
        }
        a.update(changes)
        self.approval.write_text(json.dumps(a))
        self.approval.chmod(0o600)

    def run_gate(self, *, stage=False, new_sha=None):
        with ExitStack() as stack:
            for name,value in (
                ("RELEASES",self.rel),("ORIGINAL",self.original),
                ("SNAPSHOT",self.snapshot),("APPROVAL",self.approval),
                ("DESTINATION",self.dest),("COUNT",3),
                ("WATCH_V10",sha(self.source[GATE.WATCH])),
                ("WATCH_V11",sha(self.new_watch)),
                ("MANIFEST_SHA",sha(self.manifest.read_bytes())
                 if new_sha is None else new_sha),
                ("ORIGINAL_TREE_SHA",self.fingerprint),
            ):
                stack.enter_context(patch.object(GATE,name,value))
            stack.enter_context(patch.object(GATE,"protected_dir",return_value=None))
            return GATE.stage_source_only() if stage else GATE.inspect()

    def test_valid_preflight_never_stages(self):
        r=self.run_gate()
        self.assertEqual(r["result"],"PASS_INERT_SOURCE_ADMISSION_PREFLIGHT_ONLY")
        self.assertTrue(r["source_verified"])
        self.assertEqual(r["source_file_count"],3)
        self.assertEqual(r["unchanged_file_count"],2)
        self.assertFalse(r["source_stage_executed"])
        self.assertFalse(r["deployment_authorized"])
        self.assertFalse(self.dest.exists())

    def test_independently_approved_synthetic_inert_stage_atomic_no_venv(self):
        r=self.run_gate(stage=True)
        self.assertEqual(r["result"],"PASS_INERT_FULL_SOURCE_ONLY_STAGED_NO_CUTOVER")
        self.assertTrue(r["source_stage_executed"])
        self.assertFalse(r["deployment_authorized"])
        self.assertFalse((self.dest/"venv").exists())
        self.assertEqual((self.dest/"app"/GATE.WATCH).read_bytes(),self.new_watch)
        self.assertEqual((self.original/GATE.WATCH).read_bytes(),self.source[GATE.WATCH])
        self.assertEqual((self.dest/"app/scripts/run.sh").stat().st_mode&0o777,0o755)
        self.assertEqual((self.dest/"S8_FULL_APP_FILES.sha256.json").stat().st_mode&0o777,0o600)
        self.assertEqual(len(list(self.rel.glob(GATE.STAGING_PREFIX+"*"))),0)
        receipt=json.loads((self.dest/"S8_INERT_SOURCE_ADMISSION.json").read_text())
        self.assertFalse(receipt["deployment_authorized"])

    def test_missing_approval_holds_and_does_not_create_opt_candidate(self):
        self.approval.unlink()
        r=self.run_gate(stage=True)
        self.assertEqual(r["result"],"HOLD_SEPARATE_ROOT_OPERATOR_APPROVAL_ABSENT")
        self.assertTrue(r["source_verified"])
        self.assertFalse(self.dest.exists())

    def test_approval_granting_live_order_rejected(self):
        self.make_approval(allow_live_orders=True)
        self.assertFalse(self.run_gate()["operator_approval_verified"])

    def test_malformed_nonobject_approval_holds(self):
        self.approval.write_text("[]")
        self.assertEqual(self.run_gate()["result"],
                         "HOLD_SEPARATE_ROOT_OPERATOR_APPROVAL_ABSENT")

    def test_malformed_nonobject_snapshot_receipt_rejected(self):
        self.receipt.write_text("[]")
        self.assertEqual(self.run_gate()["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_malformed_nonobject_source_manifest_rejected(self):
        self.manifest.write_text("[]")
        self.assertEqual(self.run_gate()["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_approval_granting_venv_rejected(self):
        self.make_approval(allow_venv=True)
        self.assertFalse(self.run_gate()["operator_approval_verified"])

    def test_approval_granting_cutover_rejected(self):
        self.make_approval(allow_cutover=True)
        self.assertFalse(self.run_gate()["operator_approval_verified"])

    def test_changed_snapshot_watch_rejected(self):
        (self.snap_app/GATE.WATCH).write_bytes(b"malicious\n")
        self.assertEqual(self.run_gate()["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_changed_original_nonwatch_rejected(self):
        (self.original/"screener_v33/client.py").write_bytes(b"unexpected\n")
        self.assertEqual(self.run_gate()["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_unlisted_source_added_rejected(self):
        (self.snap_app/"scripts/unapproved.sh").write_bytes(b"new\n")
        self.assertEqual(self.run_gate()["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_source_symlink_rejected(self):
        p=self.snap_app/"scripts/run.sh"
        p.unlink();p.symlink_to(self.original/"scripts/run.sh")
        self.assertEqual(self.run_gate()["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_manifest_has_two_changed_files_rejected(self):
        new=b"unexpected change"
        p=self.snap_app/"scripts/run.sh"
        p.write_bytes(new);self.meta["files"]["scripts/run.sh"]=sha(new)
        self.manifest.write_text(json.dumps(self.meta))
        self.make_approval()
        self.assertEqual(self.run_gate()["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_wrong_manifest_hash_rejected(self):
        self.assertEqual(self.run_gate(new_sha="0"*64)["result"],
                         "HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")

    def test_existing_candidate_denied_without_overwrite(self):
        self.dest.mkdir()
        (self.dest/"do_not_modify").write_text("preserve")
        result=self.run_gate(stage=True)
        self.assertEqual(result["result"],"HOLD_FULL_SOURCE_TRUST_OR_IDENTITY")
        self.assertEqual((self.dest/"do_not_modify").read_text(),"preserve")

    def test_relative_path_traversal_rejected(self):
        for name in ("../../outside","/etc/shadow","dir/../evil","dir/./file"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    GATE.safe_rel(name)

    def test_atomic_noreplace_does_not_replace_existing_directory(self):
        first=self.root/"first";first.mkdir()
        target=self.root/"dest";target.mkdir()
        (target/"protect").write_text("DO_NOT_OVERWRITE")
        with self.assertRaises(OSError):
            GATE.exclusive_publish(first,target)
        self.assertTrue(first.is_dir())
        self.assertEqual((target/"protect").read_text(),"DO_NOT_OVERWRITE")

    def test_no_approval_issuer_network_installer_trading_or_service_actions(self):
        text=SOURCE.read_text()
        for prohibited in ("systemctl", "pip install", "subprocess.run(",
                           "BINANCE_API_KEY","requests.post(", "genui"):
            self.assertNotIn(prohibited,text)
        self.assertIn('"deployment_authorized":False',text)
        self.assertIn('RENAME_NOREPLACE = 1',text)


if __name__=="__main__":
    unittest.main()
