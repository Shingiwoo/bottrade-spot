"""P0.12B: only exact fingerprint-attested disjoint Spot timers are exempt.

All tests run against synthetic unit/file identities; no systemctl mutation.
"""
import hashlib
import importlib.util
import os
from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"

def module():
    spec=importlib.util.spec_from_file_location("p012b_fingerprint_timer_guard",SCRIPT)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

class TestDisjointSchedulerGuard(unittest.TestCase):
    def test_exact_reviewed_allowlist_and_checkpoint_guard(self):
        m=module()
        self.assertEqual(len(m.DISJOINT_SPOT_TIMER_FILE_PINS),4)
        self.assertEqual(len(m.TIMERS),3)
        self.assertNotIn(m.HOUSEKEEPING_TIMER,m.DISJOINT_SPOT_TIMER_FILE_PINS)
        text=SCRIPT.read_text()
        self.assertGreaterEqual(text.count("assert_no_uncontrolled_spot_timers("),3)

    def test_unknown_active_timer_rejected(self):
        m=module()
        with self.assertRaisesRegex(RuntimeError,"OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER"):
            m.attest_disjoint_spot_timer("spot-v4-unknown-reporter.timer")

    def test_good_fingerprint_and_verified_units_pass(self):
        m=module()
        unit="spot-v4-etf-institutional-flow-v1.timer"
        with TemporaryDirectory() as tmp:
            paths={}
            for ext in ("timer","service"):
                p=Path(tmp)/(unit.removesuffix(".timer")+"."+ext)
                p.write_bytes(b"safe-"+ext.encode())
                paths[str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()
            src=Path(tmp)/"source.py";src.write_bytes(b"fixed")
            paths[str(src)]=hashlib.sha256(src.read_bytes()).hexdigest()
            def fake(*args,check=True):
                assert args[0:2]==("systemctl","show")
                name=args[2]
                return SimpleNamespace(stdout="FragmentPath=/etc/systemd/system/"+name+"\nDropInPaths=\nNeedDaemonReload=no\nLoadState=loaded\n",returncode=0)
            with patch.object(m,"DISJOINT_SPOT_TIMER_FILE_PINS",{unit:paths}),patch.object(m,"command",fake),patch.object(m,"sha_file",side_effect=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()),patch.object(m.os,"geteuid",return_value=0):
                # Source files in temp test root have the local test UID, which is
                # intentionally not root; mocked lstat isolates policy logic.
                from os import stat_result
                actual=Path.lstat
                def root_lstat(path):
                    value=actual(path)
                    vals=list(value);vals[4]=0
                    return stat_result(vals)
                with patch.object(Path,"lstat",root_lstat):
                    m.attest_disjoint_spot_timer(unit)

    def test_changed_file_fingerprint_rejected(self):
        m=module()
        unit="spot-v4-fred-daily-v1.timer"
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"script.py";p.write_bytes(b"changed")
            def fake(*args,check=True):
                return SimpleNamespace(stdout="FragmentPath=/etc/systemd/system/"+args[2]+"\nDropInPaths=\nNeedDaemonReload=no\nLoadState=loaded\n")
            actual=Path.lstat
            def root_lstat(path):
                from os import stat_result
                st=list(actual(path));st[4]=0
                return stat_result(st)
            with patch.object(m,"DISJOINT_SPOT_TIMER_FILE_PINS",{unit:{str(p):"0"*64}}),patch.object(m,"command",fake),patch.object(Path,"lstat",root_lstat):
                with self.assertRaisesRegex(RuntimeError,"DISJOINT_SOURCE_OR_UNIT_DRIFT"):
                    m.attest_disjoint_spot_timer(unit)

    def test_dropin_and_daemon_reload_fail_closed(self):
        m=module()
        unit="spot-v4-etf-institutional-flow-v1.timer"
        for key,txt in (("DropInPaths","/etc/systemd/system/override.conf"),("NeedDaemonReload","yes")):
            def fake(*args,check=True):
                value={"FragmentPath":"/etc/systemd/system/"+args[2],
                       "DropInPaths":"","NeedDaemonReload":"no","LoadState":"loaded"}
                value[key]=txt
                return SimpleNamespace(stdout="".join(k+"="+v+"\n" for k,v in value.items()))
            with patch.object(m,"DISJOINT_SPOT_TIMER_FILE_PINS",{unit:{}}),patch.object(m,"command",fake):
                with self.assertRaisesRegex(RuntimeError,"DISJOINT_UNIT_RUNTIME_DRIFT"):
                    m.attest_disjoint_spot_timer(unit)


    def test_exact_known_dropin_is_only_allowed_for_pinned_owner(self):
        m=module()
        timer="spot-v4-custom-signal-healthcheck.timer"
        unit_file=Path("/etc/systemd/system/spot-v4-custom-signal-healthcheck.timer.d/fast-check.conf")
        expected=str(unit_file)
        def fake(*args,check=True):
            unit=args[2]
            extra=expected if unit==timer else ""
            return SimpleNamespace(stdout="FragmentPath=/etc/systemd/system/"+unit+"\nDropInPaths="+extra+"\nNeedDaemonReload=no\nLoadState=loaded\n")
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"source.py";f.write_bytes(b"safe")
            digest=hashlib.sha256(f.read_bytes()).hexdigest()
            from os import stat_result
            original=Path.lstat
            def root_lstat(path):
                st=list(original(path));st[4]=0
                return stat_result(st)
            with patch.object(m,"DISJOINT_SPOT_TIMER_FILE_PINS",{timer:{str(f):digest}}),patch.object(m,"DISJOINT_SPOT_TIMER_DROPIN_PINS",{expected:digest}),patch.object(m,"DISJOINT_SPOT_TIMER_UNIT_DROPINS",{timer:expected}),patch.object(m,"command",fake),patch.object(Path,"lstat",root_lstat):
                # Redirect drop-in sha to a synthetic fixed file; no system file mutation.
                def sha(path):
                    return digest
                with patch.object(m,"sha_file",sha):
                    m.attest_disjoint_spot_timer(timer)

    def test_guard_is_invoked_at_both_copy_boundaries(self):
        s=SCRIPT.read_text()
        pre=s.index("entries = quiescent_checkpoint_rows()")
        post=s.index("raise RuntimeError(\"POSTCOPY_WRITER_OR_UNREADABLE_PROC\")")
        # After arm_failsafe(), guard must recognize ONLY this transaction's
        # exact watchdog; otherwise it rejects its own independently armed timer.
        self.assertIn("assert_no_uncontrolled_spot_timers(watchdog)",s[pre:post])
        self.assertIn("assert_no_uncontrolled_spot_timers(watchdog)",s[post:])
        self.assertEqual(s.count("assert_no_uncontrolled_spot_timers(watchdog)"),2)
        # Initial admission must still reject a pre-existing active failsafe.
        self.assertIn("assert_no_uncontrolled_spot_timers()\n        # Inventory",s)

if __name__=="__main__":
    unittest.main()
