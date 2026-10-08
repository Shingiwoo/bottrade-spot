"""S8R-4X: unprivileged safety tests for opt-in disposable two-UID fixture."""
from __future__ import annotations

import errno
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
from scripts import spot_v4_s8_two_uid_dac_disposable_fixture_v1 as probe


class DisposableUIDTests(unittest.TestCase):
    def test_01_preflight_does_not_authorize(self):
        x=probe.preflight(uid=994)
        self.assertFalse(x["authorizes_deployment"])
        self.assertFalse(x["ready_paper_be_order_allowed"])
        self.assertEqual(x["test_scope"],"DISPOSABLE_TMP_ONLY")

    def test_02_preflight_nonroot_does_not_offer_execution(self):
        self.assertFalse(probe.preflight(uid=994)["root_execution_available"])

    def test_03_preflight_distinct_ids(self):
        self.assertNotEqual(probe.PRODUCER_ID,probe.CONSUMER_ID)

    def test_04_no_reserved_root_identity(self):
        self.assertTrue(probe.PRODUCER_ID>1000)
        self.assertTrue(probe.CONSUMER_ID>1000)

    def test_05_preflight_free_ids_are_readonly(self):
        x=probe.preflight(uid=994)
        self.assertIn("ids_unallocated_in_passwd_group",x)
        self.assertIn("tmp_parent_root_sticky_dir",x)

    def test_06_root_fixture_blocks_nonroot_before_creating_temp(self):
        with patch.object(probe,"preflight",return_value=dict(
            root_execution_available=False,
            ids_unallocated_in_passwd_group=True,
            tmp_parent_root_sticky_dir=True,
        )),patch.object(probe.tempfile,"mkdtemp",side_effect=AssertionError("must not run")):
            r=probe.execute_root_fixture()
        self.assertEqual(r["status"],"BLOCKED_PREFLIGHT")

    def test_07_root_fixture_blocks_existing_id(self):
        with patch.object(probe,"preflight",return_value=dict(
            root_execution_available=True,
            ids_unallocated_in_passwd_group=False,
            tmp_parent_root_sticky_dir=True,
        )),patch.object(probe.tempfile,"mkdtemp",side_effect=AssertionError("must not run")):
            r=probe.execute_root_fixture()
        self.assertEqual(r["status"],"BLOCKED_PREFLIGHT")

    def test_08_root_fixture_blocks_tmp_unsafe(self):
        with patch.object(probe,"preflight",return_value=dict(
            root_execution_available=True,
            ids_unallocated_in_passwd_group=True,
            tmp_parent_root_sticky_dir=False,
        )),patch.object(probe.tempfile,"mkdtemp",side_effect=AssertionError("must not run")):
            r=probe.execute_root_fixture()
        self.assertEqual(r["status"],"BLOCKED_PREFLIGHT")

    def test_09_reserved_id_if_passwd_exists(self):
        with patch.object(probe.pwd,"getpwuid",return_value=object()):
            self.assertFalse(probe._free_numeric_id(61231))

    def test_10_reserved_gid_if_group_exists(self):
        with patch.object(probe.pwd,"getpwuid",side_effect=KeyError),patch.object(probe.grp,"getgrgid",return_value=object()):
            self.assertFalse(probe._free_numeric_id(61231))

    def test_11_free_if_both_nss_absent(self):
        with patch.object(probe.pwd,"getpwuid",side_effect=KeyError),patch.object(probe.grp,"getgrgid",side_effect=KeyError):
            self.assertTrue(probe._free_numeric_id(61231))

    def test_12_kernel_errno_set(self):
        self.assertEqual(probe.DENIED,{errno.EACCES,errno.EPERM})

    def test_13_all_unsafe_ops_in_scope(self):
        self.assertEqual(set(probe.OPERATIONS),{"read","append","create","unlink","rename","hardlink","symlink","rename_dir"})

    def test_14_no_network_api_or_bot_imports(self):
        source=Path(probe.__file__).read_text()
        for x in ("requests.", "binance_client", "from screener_v33",
                  "systemctl start", "chmod /home/", "chown /home/",
                  "subprocess.Popen(", "sudo "):
            self.assertNotIn(x,source)

    def test_15_nonroot_preflight_cli(self):
        p=subprocess.run([sys.executable,"-B",probe.__file__,"--preflight"],
                         capture_output=True,text=True,timeout=8)
        self.assertIn(p.returncode,(0,4))
        self.assertIn('"authorizes_deployment": false',p.stdout.lower())

    def test_16_nonroot_execute_cli_fails_closed(self):
        if os.geteuid()==0:
            self.skipTest("would execute disposable root fixture: tests must run nonroot")
        p=subprocess.run([sys.executable,"-B",probe.__file__,"--execute-root-fixture"],
                         capture_output=True,text=True,timeout=8)
        self.assertEqual(p.returncode,4)
        self.assertIn("BLOCKED_PREFLIGHT",p.stdout)

    def test_17_no_python_env_read(self):
        source=Path(probe.__file__).read_text()
        self.assertNotIn("os.environ",source)
        self.assertNotIn("getenv(",source)

    def test_18_payload_is_random_and_ephemeral(self):
        import inspect
        source=inspect.getsource(probe.execute_root_fixture)
        self.assertIn("secrets.token_bytes(32)",source)
        self.assertIn("finally:",source)
        self.assertIn("shutil.rmtree(name)",source)

    def test_19_parent_restricted_no_world_write(self):
        import inspect
        s=inspect.getsource(probe.execute_root_fixture)
        self.assertIn("os.chmod(name, 0o711)",s)
        self.assertIn("inner.mkdir(mode=0o700)",s)
        self.assertIn("os.chmod(inner, 0o700)",s)

    def test_20_failure_never_returns_production_permission(self):
        x=probe.preflight(uid=0)
        self.assertFalse(x["changes_production"])
        self.assertFalse(x["authorizes_deployment"])


    def test_21_fork_transport_is_synthetic_only(self):
        from pathlib import Path
        response={"operation":"read", "status":"DENIED_BY_KERNEL", "errno":errno.EACCES}
        with patch.object(probe, "_child", return_value=response):
            out=probe._fork_as(61231, Path("/tmp"), Path("/tmp"), "read", b"")
        self.assertEqual(out,response)
        # Mocked child outcome is a transport test, never UID isolation proof.

    def test_22_stuck_child_killed_with_bounded_wait(self):
        import time
        from pathlib import Path
        def blocked(*_a):
            time.sleep(4.0)
            return {"operation":"read","status":"UNEXPECTED_ALLOWED"}
        before=time.monotonic()
        with patch.object(probe, "_child", side_effect=blocked),patch.object(probe,"MAX_CHILD_SECONDS",0.12):
            out=probe._fork_as(61231,Path("/tmp"),Path("/tmp"),"read",b"")
        self.assertEqual(out["status"],"CHILD_TIMEOUT")
        self.assertLess(time.monotonic()-before,2.0)

    def test_23_fork_setup_error_closed(self):
        from pathlib import Path
        with patch.object(probe.os,"fork",side_effect=OSError(errno.EAGAIN,"resource")):
            out=probe._fork_as(61231,Path("/tmp"),Path("/tmp"),"read",b"")
        self.assertEqual(out["status"],"CHILD_FORK_FAILED")

    def test_24_timeout_positive_short_bound(self):
        self.assertTrue(0 < probe.MAX_CHILD_SECONDS <= 5)

    def test_25_root_execution_permission_remains_explicit(self):
        import inspect
        code=inspect.getsource(probe.execute_root_fixture)
        self.assertIn('before["root_execution_available"]',code)
        self.assertIn('os.chown(inner, CONSUMER_ID, CONSUMER_ID)',code)
        self.assertIn('shutil.rmtree(name)',code)
        self.assertFalse(probe.preflight(uid=994)["authorizes_deployment"])


if __name__=="__main__":
    unittest.main()
