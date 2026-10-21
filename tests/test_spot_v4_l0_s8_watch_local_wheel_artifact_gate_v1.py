"""Hermetic actual wheel-byte SHA, metadata, RECORD, ZIP and safety gates."""
from __future__ import annotations
import base64
import csv
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

SOURCE=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_l0_s8_watch_local_wheel_artifact_gate_v1.py"
SPEC=spec_from_file_location("local_wheel_artifact_gate_tests",SOURCE)
AUDIT=module_from_spec(SPEC);SPEC.loader.exec_module(AUDIT)
from spot_v4_l0_s8_watch_wheel_lock_reuse_gate_v1 import BEGIN


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def record_line(name: str, body: bytes) -> str:
    digest=base64.urlsafe_b64encode(hashlib.sha256(body).digest()).decode().rstrip("=")
    out=io.StringIO()
    writer=csv.writer(out,lineterminator="\n")
    writer.writerow([name,"sha256="+digest,str(len(body))])
    return out.getvalue()


class WheelArtifactTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.wheels=self.root/"wheels";self.wheels.mkdir()
        self.pins={}
        for i in range(18):
            name=f"package{i:02d}"
            wheel=self.build_wheel(name)
            self.pins[name]={"version":"1.0","expected_wheel_sha256":sha(wheel.read_bytes())}
        self.installer=self.root/"historical.sh"
        self.lock=self.root/"requirements.lock"
        self.overlay=self.root/"SOURCE_ONLY_MANIFEST.json"
        self.rebuild_installer()
        self.lock.write_text("\n".join(f"package{i:02d}==1.0" for i in range(13))+"\n")
        self.overlay.write_text(json.dumps({
            "result":"PASS_ISOLATED_SOURCE_OVERLAY_ONLY",
            "deployment_authorized":False,"no_venv":True,
            "intentional_changed_paths":[
                "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"],
            "original_local_dependency_file_count":21,
            "overlay_local_dependency_file_count":21,
            "reviewed_git_head":"f"*40,"source_release":"a"*40,
            "local_dependency_manifest":{
                "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py":"a"*64,
            },
        }))
        self.installer_sha=sha(self.installer.read_bytes())
        self.lock_sha=sha(self.lock.read_bytes())

    def build_wheel(self,name: str,*,version="1.0", metadata_name=None,
                    tag="py3-none-any", member="module.py",
                    record_valid=True):
        f=self.wheels/f"{name}-{version}-{tag}.whl"
        base=f"{name}-{version}.dist-info/"
        files={
            "module.py":b"NO_TRADE = True\n",
            base+"METADATA":(
                f"Metadata-Version: 2.4\nName: {metadata_name or name}\n"
                f"Version: {version}\n\n").encode(),
            base+"WHEEL":(
                f"Wheel-Version: 1.0\nRoot-Is-Purelib: true\n"
                f"Tag: {tag}\n\n").encode(),
        }
        if member!="module.py":
            files[member]=files.pop("module.py")
        records="".join(record_line(k,v) for k,v in files.items())
        if not record_valid:
            records=records.replace("sha256=", "sha256=broken",1)
        record_path=base+"RECORD"
        records+=f"{record_path},,\n"
        with zipfile.ZipFile(f,"w",compression=zipfile.ZIP_DEFLATED) as archive:
            for rel,body in files.items():
                archive.writestr(rel,body)
            archive.writestr(record_path,records.encode())
        return f

    def rebuild_installer(self):
        declarations=[
            f"{name}=={info['version']} --hash=sha256:{info['expected_wheel_sha256']}"
            for name,info in sorted(self.pins.items())
        ]
        block="# hermetic\n"+"\n".join(declarations)+"\n"
        digest=sha(block.encode())
        self.installer.write_text(
            "#!/usr/bin/env bash\nSHA="+"a"*40+"\nLOCK_SHA="+digest+"\n"+
            BEGIN+block+"S8_WHEEL_LOCK\n"
        )
        self.installer_sha=sha(self.installer.read_bytes())

    def audit(self):
        with patch.object(AUDIT,"_protected_tree",return_value=None):
            return AUDIT.audit(
                installer=self.installer,installer_sha=self.installer_sha,
                old_lock=self.lock,old_lock_sha=self.lock_sha,
                overlay_manifest=self.overlay,wheels=self.wheels)

    def pinned_wheel(self,name="package00"):
        return next(self.wheels.glob(name+"-*.whl"))

    def test_all_18_real_binary_sha_metadata_zip_and_record(self):
        result=self.audit()
        self.assertEqual(result["result"],"PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY")
        self.assertEqual(result["wheel_files_sha_verified"],18)
        self.assertEqual(result["internal_record_hashes_verified"],18*3)
        self.assertFalse(result["release_approved"])
        self.assertFalse(result["pip_called"])
        self.assertFalse(result["installed"])
        self.assertFalse(result["venv_created"])

    def test_modified_wheel_bytes_denied_even_valid_zip(self):
        w=self.pinned_wheel()
        w.write_bytes(w.read_bytes()+b"EXTRA")
        self.assertEqual(self.audit()["result"],"HOLD_LOCAL_WHEEL_BYTE_OR_METADATA_ATTESTATION_FAILED")

    def test_archived_internal_record_mismatch_denied_even_re_pinned_outer_hash(self):
        w=self.pinned_wheel();w.unlink()
        w=self.build_wheel("package00",record_valid=False)
        self.pins["package00"]["expected_wheel_sha256"]=sha(w.read_bytes())
        self.rebuild_installer()
        self.assertEqual(self.audit()["result"],"HOLD_LOCAL_WHEEL_BYTE_OR_METADATA_ATTESTATION_FAILED")

    def test_wrong_internal_package_name_denied_with_matching_outer_hash(self):
        w=self.pinned_wheel();w.unlink()
        w=self.build_wheel("package00",metadata_name="other")
        self.pins["package00"]["expected_wheel_sha256"]=sha(w.read_bytes())
        self.rebuild_installer()
        self.assertEqual(self.audit()["result"],"HOLD_LOCAL_WHEEL_BYTE_OR_METADATA_ATTESTATION_FAILED")

    def test_zip_path_traversal_denied_with_matching_outer_hash(self):
        w=self.pinned_wheel();w.unlink()
        w=self.build_wheel("package00",member="../exfil.py")
        self.pins["package00"]["expected_wheel_sha256"]=sha(w.read_bytes())
        self.rebuild_installer()
        self.assertEqual(self.audit()["result"],"HOLD_LOCAL_WHEEL_BYTE_OR_METADATA_ATTESTATION_FAILED")

    def test_wrong_python_wheel_abi_denied(self):
        w=self.pinned_wheel();w.unlink()
        w=self.build_wheel("package00",tag="cp311-cp311-manylinux_2_28_x86_64")
        self.pins["package00"]["expected_wheel_sha256"]=sha(w.read_bytes())
        self.rebuild_installer()
        self.assertEqual(self.audit()["result"],"HOLD_LOCAL_WHEEL_BYTE_OR_METADATA_ATTESTATION_FAILED")

    def test_extra_wheel_file_denied(self):
        (self.wheels/"unexpected-pkg-0.2-py3-none-any.whl").write_bytes(b"not a wheel")
        self.assertEqual(self.audit()["result"],"HOLD_WHEEL_DIRECTORY_EXTRA_MISSING_OR_SYMLINK")

    def test_missing_wheel_file_denied(self):
        self.pinned_wheel().unlink()
        self.assertEqual(self.audit()["result"],"HOLD_WHEEL_DIRECTORY_EXTRA_MISSING_OR_SYMLINK")

    def test_no_python_target_drift_allowed(self):
        with patch.object(AUDIT,"_protected_tree",return_value=None):
            result=AUDIT.audit(
                installer=self.installer,installer_sha=self.installer_sha,
                old_lock=self.lock,old_lock_sha=self.lock_sha,
                overlay_manifest=self.overlay,wheels=self.wheels,
                target_python="cp311")
        self.assertEqual(result["result"],"HOLD_TARGET_PYTHON_OR_PLATFORM_UNSUPPORTED")

    def test_untrusted_tmp_ancestor_directory_rejected(self):
        # Protected real root audit staging is used in production, not /tmp.
        with self.assertRaises(ValueError):
            AUDIT._protected_tree(self.wheels)

    def test_no_pip_network_or_install_execution_paths(self):
        src=SOURCE.read_text()
        self.assertNotIn("subprocess.run(",src)
        self.assertNotIn("requests.get(",src)
        self.assertNotIn("systemctl",src)
        self.assertIn('"release_approved": False',src)
        self.assertIn('"network_used": False',src)


if __name__=="__main__":
    unittest.main()
