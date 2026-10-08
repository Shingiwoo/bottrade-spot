"""S8R-4N Plan3: real stdlib unittest of read-only Python provenance."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import subprocess

SRC = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_python_dependency_provenance_readonly_v1.py"
spec = importlib.util.spec_from_file_location("python_provenance_s8r4n", SRC)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class PythonTrustBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="s8r4n_fixture_")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.runtime = self.base / "runtime"
        self.venv = self.runtime / ".venv"
        self.bin = self.venv / "bin"
        self.bin.mkdir(parents=True)
        self.python = self.bin / "python"
        self.python.symlink_to(Path(sys.executable).resolve())
        self.site = self.venv / "lib/python3.14/site-packages"
        self.site.mkdir(parents=True)
        (self.site / "module.py").write_text("x = 1")
        (self.venv / "pyvenv.cfg").write_text(
            f"home = {Path(sys.executable).parent}\n"
            f"include-system-site-packages = false\n"
            f"version = 3.14.4\n"
            f"executable = {Path(sys.executable).resolve()}\n"
        )
        self.unit = self.base / "signal.service"
        self.unit.write_text(
            "User=root\n"
            f"ExecStart={self.python} /app/scripts/signal.py\n"
            f"EnvironmentFile=-{self.base}/secret.env\n"
            "NoNewPrivileges=true\n"
        )
        (self.base / "secret.env").write_text("DO_NOT_DISCLOSE=top-secret\n")

    def run_audit(self, **kw):
        # ACL is a separate selected-path audit; verify result flags without
        # depending on root ownership in synthetic temp fixtures.
        with patch.object(audit, "_acl", return_value={
            "verified": True, "nonroot_write_grant": False, "named_entry_count": 0
        }):
            return audit.inspect(self.runtime, units=(self.unit,), **kw)

    def test_never_authorizes_even_with_clean_virtualenv(self):
        result = self.run_audit()
        self.assertEqual(result["verdict"], "BLOCKED_NO_DEPLOY")
        self.assertFalse(result["deployment_authorized"])
        self.assertFalse(result["root_acl_attested"])
        self.assertFalse(result["complete_dependency_attestation"])
        self.assertFalse(result["runs_interpreter_or_observer"])
        self.assertTrue(result["site_package_inventory"]["scan_complete"])

    def test_synthetic_pth_hook_is_detected(self):
        (self.site / "injection.pth").write_text("import imported_code\n")
        r = self.run_audit()
        self.assertIn("SITE_STARTUP_HOOKS_REVIEW_REQUIRED", r["blockers"])
        self.assertIn("injection.pth", r["site_package_inventory"]["startup_hooks"])

    def test_sitecustomize_hook_is_detected(self):
        (self.site / "sitecustomize.py").write_text("value = 2")
        self.assertIn("SITE_STARTUP_HOOKS_REVIEW_REQUIRED", self.run_audit()["blockers"])

    def test_site_tree_symlink_is_detected(self):
        (self.site / "link.py").symlink_to(self.site / "module.py")
        self.assertIn("SITE_PACKAGE_TREE_SYMLINKS", self.run_audit()["blockers"])

    def test_scan_limit_fails_closed(self):
        self.assertIn("SITE_PACKAGE_INVENTORY_INCOMPLETE", self.run_audit(max_entries=0)["blockers"])

    def test_site_root_missing_blocks(self):
        (self.site / "module.py").unlink()
        self.site.rmdir()
        self.assertIn("SITE_PACKAGE_INVENTORY_INCOMPLETE", self.run_audit()["blockers"])

    def test_include_system_packages_fails_closed(self):
        cfg=self.venv / "pyvenv.cfg"
        cfg.write_text(cfg.read_text().replace("= false", "= true"))
        self.assertIn("VENV_SYSTEM_SITE_PACKAGES_NOT_DISABLED", self.run_audit()["blockers"])

    def test_unparseable_python_version_fails_closed(self):
        cfg=self.venv / "pyvenv.cfg"
        cfg.write_text(cfg.read_text().replace("3.14.4", "invalid-version"))
        self.assertIn("VENV_PYTHON_VERSION_UNVERIFIED", self.run_audit()["blockers"])

    def test_unexpected_python_symlink_fails_closed(self):
        self.python.unlink()
        self.python.write_text("not python")
        self.assertIn("INTERPRETER_LINK_TARGET_MISMATCH", self.run_audit()["blockers"])

    def test_mismatched_systemd_execstart_fails_closed(self):
        self.unit.write_text("User=root\nExecStart=/tmp/untrusted/python task.py\n")
        self.assertIn("ROOT_SERVICE_INTERPRETER_DECLARATIONS_INCOMPLETE", self.run_audit()["blockers"])

    def test_environment_file_contents_never_exposed(self):
        r = self.run_audit()
        self.assertIn("ROOT_SERVICE_ENVIRONMENT_VALUES_NOT_ATTESTED", r["blockers"])
        self.assertTrue(r["unit_declarations"][0]["uses_environment_files"])
        self.assertNotIn("top-secret", str(r))

    def test_real_acl_named_default_write_is_detected(self):
        fake = subprocess.CompletedProcess(["getfacl"], 0,
            stdout="user::rwx\nuser:sentinelx:rwx\n"
                   "default:user:svpsa-agent:rwx\ngroup::r-x\nmask::rwx\nother::r-x\n")
        with patch.object(audit.subprocess, "run", return_value=fake):
            a = audit._acl(self.site)
        self.assertTrue(a["verified"])
        self.assertTrue(a["nonroot_write_grant"])

    def test_missing_acl_utility_is_inconclusive(self):
        with patch.object(audit.subprocess,"run",side_effect=OSError("not installed")):
            self.assertFalse(audit._acl(self.site)["verified"])

    def test_symlink_permission_bits_are_not_directory_write_grant(self):
        meta = audit._path(self.python, include_acl=False)
        self.assertTrue(meta["symlink"])
        self.assertFalse(meta["group_other_write_mode"])
        self.assertFalse(meta["auditor_writable"])

    def test_no_startup_or_external_interpreter_execution(self):
        code = SRC.read_text()
        self.assertNotIn("import screener_v33", code)
        self.assertNotIn("subprocess.Popen(", code)
        self.assertNotIn("python -m", code)
        self.assertIn('["getfacl", "-cp", str(path)]', code)


if __name__ == "__main__":
    unittest.main()
