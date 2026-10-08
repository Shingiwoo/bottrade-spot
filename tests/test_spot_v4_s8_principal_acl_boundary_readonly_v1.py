"""S8R-4V negative tests: simulated permissions are NOT live second-UID proof."""
import os
from pathlib import Path
import stat
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts import spot_v4_s8_principal_acl_boundary_readonly_v1 as audit


def clean_path():
    return dict(exists=True, uid=0, gid=0, mode=0o640, symlink=False,
                auditor_writable=False, mode_nonowner_write=False,
                acl=dict(complete=True, named_nonroot_write=False,
                         default_nonroot_write=False, entries=0))


def normal_unit(user="spot-producer", env=False, strict="strict"):
    return dict(exists=True, keys={
        "User": user, "ProtectSystem": strict,
        "NoNewPrivileges": "true",
    }, uses_external_environment=env)


class ReadonlyACLTests(unittest.TestCase):
    def setUp(self):
        self.paths = {name: clean_path() for name in audit.PATHS}
        self.units = {name: normal_unit() for name in audit.UNITS}

    def verdict(self):
        return audit.classify(self.paths, self.units)

    def assert_block(self, reason):
        result = self.verdict()
        self.assertIn(reason, result["blockers"])
        self.assertEqual(result["verdict"], "BLOCKED_NO_DEPLOY")
        for field in ("rootless_producer_attested", "independent_consumer_attested",
                      "trusted_source_attested", "order_unreachability_attested",
                      "deploy_authorized"):
            self.assertFalse(result[field])

    def test_01_even_passing_static_metadata_not_runtime_auth(self):
        r = self.verdict()
        self.assertNotIn("ROOT_SERVICE_OBSERVED", r["blockers"])
        self.assertFalse(r["deploy_authorized"])
        self.assertIn("ORDER_PATH_AND_CREDENTIAL_REACHABILITY_NOT_ATTESTED", r["blockers"])

    def test_02_owner_mutable_worktree_detected(self):
        self.paths["source_worktree"]["auditor_writable"] = True
        self.assert_block("SOURCE_NONROOT_WRITE_POSSIBLE")

    def test_03_observer_named_acl_detected(self):
        self.paths["source_observer"]["acl"]["named_nonroot_write"] = True
        self.assert_block("SOURCE_NONROOT_WRITE_POSSIBLE")

    def test_04_default_acl_source_detected(self):
        self.paths["source_worktree"]["acl"]["default_nonroot_write"] = True
        self.assert_block("SOURCE_NONROOT_WRITE_POSSIBLE")

    def test_05_research_root_nonroot_write_detected(self):
        self.paths["research_dir"]["mode_nonowner_write"] = True
        self.assert_block("OUTPUT_NONROOT_WRITE_POSSIBLE")

    def test_06_root_owned_json_with_named_acl_still_mutable(self):
        self.paths["research_latest"]["uid"] = 0
        self.paths["research_latest"]["acl"]["named_nonroot_write"] = True
        self.assert_block("OUTPUT_NONROOT_WRITE_POSSIBLE")

    def test_07_state_user_writable(self):
        self.paths["research_state"]["auditor_writable"] = True
        self.assert_block("OUTPUT_NONROOT_WRITE_POSSIBLE")

    def test_08_absent_acl_is_not_implicitly_safe(self):
        self.paths["source_observer"]["acl"] = audit.analyze_acl(None)
        self.assert_block("SOURCE_ACL_INCONCLUSIVE")

    def test_09_absent_path_is_hard_block(self):
        self.paths["research_state"] = dict(exists=False, acl=audit.analyze_acl(None))
        self.assert_block("REQUIRED_PATH_METADATA_MISSING")

    def test_10_path_symlink_is_hard_block(self):
        self.paths["research_state"]["symlink"] = True
        self.assert_block("OUTPUT_SYMLINK_PATH")

    def test_11_missing_service_is_hard_block(self):
        self.units["signal_dev"]["exists"] = False
        self.assert_block("REQUIRED_UNIT_METADATA_MISSING")

    def test_12_root_bs_unit_blocks(self):
        self.units["bs"] = normal_unit(user="root")
        self.assert_block("ROOT_SERVICE_OBSERVED")

    def test_13_root_signal_dev_blocks(self):
        self.units["signal_dev"] = normal_unit(user="root")
        self.assert_block("ROOT_SERVICE_OBSERVED")

    def test_14_unspecified_user_is_root_default(self):
        self.units["signal_dev"]["keys"].pop("User")
        self.assert_block("ROOT_SERVICE_OBSERVED")

    def test_15_no_protectsystem_strict(self):
        self.units["signal_dev"] = normal_unit(strict="full")
        self.assert_block("SERVICE_STRICT_FS_SANDBOX_NOT_DECLARED")

    def test_16_no_new_privileges_unverified(self):
        self.units["bs"]["keys"]["NoNewPrivileges"] = "false"
        self.assert_block("SERVICE_NO_NEW_PRIVILEGES_NOT_ATTESTED")

    def test_17_env_present_keeps_secret_reachability_unattested(self):
        self.units["signal_dev"] = normal_unit(env=True)
        self.assert_block("SERVICE_ENVIRONMENT_OR_CREDENTIAL_NOT_ATTESTED")

    def test_18_acl_named_user_effective_write(self):
        raw = "user::rwx\nuser:sentinelx:rwx\t#effective:rw-\nmask::rw-\n"
        acl = audit.analyze_acl(raw)
        self.assertTrue(acl["named_nonroot_write"])

    def test_19_acl_mask_removes_write(self):
        raw = "user::rwx\nuser:sentinelx:rwx\t#effective:r--\nmask::r--\n"
        acl = audit.analyze_acl(raw)
        self.assertFalse(acl["named_nonroot_write"])

    def test_20_default_named_user_write(self):
        raw = "user::rwx\ndefault:user:sentinelx:rwx\ndefault:mask::rwx\n"
        self.assertTrue(audit.analyze_acl(raw)["default_nonroot_write"])

    def test_21_group_named_write(self):
        acl = audit.analyze_acl("group:other-process:rwx\nmask::rwx\n")
        self.assertTrue(acl["named_nonroot_write"])

    def test_22_anonymous_group_entry_not_mistaken_for_named_principal(self):
        acl = audit.analyze_acl("user::rwx\ngroup::rwx\nother::r--\n")
        self.assertFalse(acl["named_nonroot_write"])

    def test_23_real_readonly_metadata_from_temp_path(self):
        with tempfile.TemporaryDirectory(prefix="s8r4v_meta_", dir="/tmp") as d:
            path = Path(d) / "f"
            path.write_text("sample")
            with patch.object(audit.subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, stdout="user::rw-\ngroup::r--\nother::r--\n")):
                ev = audit.evidence_for_path(path)
            self.assertTrue(ev["exists"])
            self.assertEqual(ev["uid"], os.geteuid())
            self.assertTrue(ev["acl"]["complete"])

    def test_24_environment_file_contents_never_read(self):
        with tempfile.TemporaryDirectory(prefix="s8r4v_unit_", dir="/tmp") as d:
            path = Path(d) / "unit.service"
            secret = Path(d) / "secret.env"
            secret.write_text("CREDENTIAL_EXAMPLE_DO_NOT_ECHO=irrelevant\n")
            path.write_text("[Service]\nUser=root\n"
                            f"EnvironmentFile={secret}\n"
                            "NoNewPrivileges=true\nPrivateTmp=true\n")
            result = audit.evidence_for_unit(path)
            self.assertEqual(result["keys"]["User"], "root")
            self.assertTrue(result["uses_external_environment"])
            self.assertNotIn("CREDENTIAL_EXAMPLE_DO_NOT_ECHO", str(result))
            self.assertNotIn(str(secret), str(result))

    def test_25_missing_getfacl_is_inconclusive(self):
        with tempfile.TemporaryDirectory(prefix="s8r4v_noacl_", dir="/tmp") as d:
            path = Path(d) / "file"
            path.write_text("sample")
            with patch.object(audit.subprocess, "run", side_effect=OSError("missing")):
                info = audit.evidence_for_path(path)
            self.assertFalse(info["acl"]["complete"])

    def test_26_no_uid_change_or_file_mutation_source(self):
        source = Path(audit.__file__).read_text()
        for phrase in ("os.setuid(", "os.setgid(", "chmod(", "chown(",
                       "subprocess.run([\"setfacl\"", "sudo ", "subprocess.Popen(", "binance_client",
                       "requests.post(", "exec(", "eval("):
            self.assertNotIn(phrase, source)
        self.assertIn("raise SystemExit(4)", source)


if __name__ == "__main__":
    unittest.main()
