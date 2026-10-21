"""Hermetic operator-only venv installation safety tests; no real pip."""
from __future__ import annotations

from contextlib import ExitStack
from importlib.util import module_from_spec,spec_from_file_location
import hashlib,json,tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/"scripts/ops/spot_v4_l0_s8_watch_v11_offline_venv_operator_v1.py"
SPEC=spec_from_file_location("watch_venv_only_operator_test",SOURCE)
GATE=module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)
def sha(b):return hashlib.sha256(b).hexdigest()


class OfflineOperatorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.releases=self.root/"releases"
        self.app=self.releases/GATE.RELEASE_ID/"app"
        self.app.mkdir(parents=True)
        self.files={
            GATE.NATIVE_WATCH:b"SCHEMA='1.1.0'\n",
            "screener_v33/spot_v4/old1.py":b"ORIGINAL_1=True\n",
            "screener_v33/spot_v4/old2.py":b"ORIGINAL_2=True\n",
        }
        for name,data in self.files.items():
            p=self.app/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
        self.manifest=self.app.parent/"S8_FULL_APP_FILES.sha256.json"
        self.manifest.write_text(json.dumps({"scope":"FULL_APP_SOURCE_ONLY",
            "files":{n:sha(b) for n,b in self.files.items()}}))
        self.manifest.chmod(0o600)
        self.python=self.root/"python3.14";self.python.write_bytes(b"FAKE_PYTHON")
        self.plan=self.root/"plan";self.plan.mkdir()
        self.wheels=self.root/"wheels";self.wheels.mkdir()
        wheelpins={}
        for i in range(18):
            name=f"fake{i:02d}-1.0-py3-none-any.whl"
            data=f"wheel{i}".encode()
            (self.wheels/name).write_bytes(data);wheelpins[name]=sha(data)
        (self.plan/"s8-wheel-requirements.hashes.txt").write_text(
            "demo==1 --hash=sha256:"+"a"*64+"\n")
        self.plan_data={
            "status":"PASS_OFFLINE_INSTALLER_PLAN_ONLY_NO_EXECUTABLE_RELEASE",
            "candidate_release_id":GATE.RELEASE_ID,
            "candidate_final_release_path":str(self.app.parent),
            "deployment_authorized":False,"pip_executed":False,
            "venv_created":False,"watch_v11_sha256":sha(self.files[GATE.NATIVE_WATCH]),
            "wheel_file_count":18,"wheel_sha256_by_filename":wheelpins,
            "wheel_hash_requirements_sha256":sha(
                (self.plan/"s8-wheel-requirements.hashes.txt").read_bytes())}
        (self.plan/"S8_SOURCE_ONLY_INSTALLER_PLAN.json").write_text(json.dumps(self.plan_data))
        (self.plan/"S8_SOURCE_ONLY_INSTALLER_PLAN.json").chmod(0o600)
        (self.plan/"s8-wheel-requirements.hashes.txt").chmod(0o600)
        self.approval=self.root/"operator-approval.json"
        self.write_approval()

    def write_approval(self,**kwargs):
        body={"scope":"ONLY_CREATE_NEW_VENV_NO_RUNTIME_CUTOVER",
              "release_id":GATE.RELEASE_ID,
              "original_release_id":GATE.ACTIVE_RELEASE_ID,
              "full_app_manifest_sha256":sha(self.manifest.read_bytes()),
              "offline_plan_sha256":sha(
                  (self.plan/"S8_SOURCE_ONLY_INSTALLER_PLAN.json").read_bytes()),
              "wheel_lock_sha256":sha(
                  (self.plan/"s8-wheel-requirements.hashes.txt").read_bytes()),
              "allow_create_venv_only":True,"allow_trading":False,
              "allow_systemd_cutover":False,
              "independent_review_reference":"UNIT_TEST_ONLY"}
        body.update(kwargs)
        self.approval.write_text(json.dumps(body));self.approval.chmod(0o600)

    def audit(self, execute=False,target=None,wrong_py_sha=False):
        with ExitStack() as stack:
            for name,value in (
                ("RELEASES",self.releases),("PLAN",self.plan),
                ("WHEELS",self.wheels),("APPROVAL",self.approval),
                ("BASE_PYTHON",self.python),
                ("BASE_PYTHON_SHA","f"*64 if wrong_py_sha else sha(self.python.read_bytes())),
                ("PLAN_SHA",sha((self.plan/"S8_SOURCE_ONLY_INSTALLER_PLAN.json").read_bytes())),
                ("LOCK_SHA",sha((self.plan/"s8-wheel-requirements.hashes.txt").read_bytes())),
                ("WATCH_SHA",sha(self.files[GATE.NATIVE_WATCH])),
                ("MIN_SOURCE_FILES",3),
            ):
                stack.enter_context(patch.object(GATE,name,value))
            stack.enter_context(patch.object(GATE,"_root_dir",return_value=None))
            return GATE.install_venv_only() if execute else GATE.inspect(
                target=target or self.app.parent)

    def test_valid_source_and_approval_only_preflight_no_install(self):
        r=self.audit()
        self.assertEqual(r["result"],"PASS_VENV_ONLY_OPERATOR_PREFLIGHT_NOT_DEPLOYMENT_AUTHORITY")
        self.assertFalse(r["deployment_authorized"])
        self.assertFalse((self.app.parent/"venv").exists())

    def test_absent_root_approval_blocks(self):
        self.approval.unlink()
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_malformed_approval_scope_blocks(self):
        self.write_approval(scope="FULL_LIVE_TRADING")
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_trading_and_cutover_authority_are_forbidden(self):
        self.write_approval(allow_trading=True,allow_systemd_cutover=True)
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_modification_of_original_source_blocks(self):
        (self.app/"screener_v33/spot_v4/old1.py").write_bytes(b"DRIFT\n")
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_added_source_not_declared_blocks(self):
        (self.app/"unexpected.py").write_text("evil=True\n")
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_unsafe_manifest_path_blocks(self):
        with self.assertRaisesRegex(ValueError,"UNSAFE_SOURCE_MANIFEST_PATH"):
            GATE._safe_app_rel("../etc/shadow")

    def test_wheel_binary_tamper_blocks(self):
        first=next(self.wheels.iterdir())
        first.write_bytes(first.read_bytes()+b"x")
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_plan_claiming_deployment_authority_blocks(self):
        d=dict(self.plan_data,deployment_authorized=True)
        (self.plan/"S8_SOURCE_ONLY_INSTALLER_PLAN.json").write_text(json.dumps(d))
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_other_candidate_target_blocks(self):
        self.assertTrue(self.audit(target=self.releases/("0"*40))["result"].startswith("HOLD_"))

    def test_existing_venv_prevents_overwrite(self):
        (self.app.parent/"venv").mkdir()
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_wrong_base_python_hash_blocks(self):
        self.assertTrue(self.audit(wrong_py_sha=True)["result"].startswith("HOLD_"))

    def test_execute_never_calls_subprocess_without_independent_approval(self):
        self.approval.unlink()
        with patch.object(GATE,"_run") as called:
            report=self.audit(execute=True)
            called.assert_not_called()
        self.assertTrue(report["result"].startswith("HOLD_"))
        self.assertFalse((self.app.parent/"venv").exists())

    def test_symlink_in_source_tree_fails_closed(self):
        child=self.app/"screener_v33/spot_v4/old1.py"
        content=child.read_bytes()
        child.unlink()
        external=self.root/"external.py"
        external.write_bytes(content)
        child.symlink_to(external)
        self.assertTrue(self.audit()["result"].startswith("HOLD_"))

    def test_no_systemd_direct_trading_or_source_destruction(self):
        s=SOURCE.read_text()
        for forbidden in ("systemctl", "BINANCE_API_KEY","shutil.rmtree",
                          "requests.post","git checkout"):
            self.assertNotIn(forbidden,s)
        self.assertIn('"deployment_authorized":False',s)


if __name__=="__main__":
    unittest.main()
