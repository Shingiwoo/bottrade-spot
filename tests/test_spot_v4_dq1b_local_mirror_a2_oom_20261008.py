from __future__ import annotations

from pathlib import Path
import os
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
DQ=ROOT/"scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh"
A2=ROOT/"scripts/spot_v4_a2_incremental_memory_headroom_20261008.sh"

class OwnerFixTests(unittest.TestCase):
    def test_bash_syntax(self):
        for script in (DQ,A2):
            with self.subTest(script=script):
                p=subprocess.run(["bash","-n",str(script)],capture_output=True,text=True,timeout=8)
                self.assertEqual(p.returncode,0,p.stderr)

    def test_dq1b_local_mirror_closes_root_https_auth_gap(self):
        script=DQ.read_text()
        for phrase in (
            "SOURCE_MIRROR=/home/bottrade-spot-sync",
            "LOCAL_GIT_MIRROR_ORIGIN_MISMATCH",
            'merge-base --is-ancestor "$PINNED_SOURCE_SHA" "$mirror_head"',
            'git clone -q --no-local --no-checkout "$SOURCE_MIRROR" "$work/source"',
            "PINNED_SHA_NOT_ANCESTOR_OF_LOCAL_ORIGIN_MAIN",
            "PINNED_SHA_MISSING_FROM_ISOLATED_CLONE",
            "LOCAL_ORIGIN_MAIN_COPY_FAILED",
            'fetch -q --no-tags "$SOURCE_MIRROR" refs/remotes/origin/main',
            "LOCAL_MIRROR_HEAD_COPY_MISMATCH",
            "ROOT_OWNER_REQUIRED",
        ):
            if phrase=="ROOT_OWNER_REQUIRED":
                self.assertIn("OWNER_ROOT_TERMINAL_REQUIRED",script)
            else:
                self.assertIn(phrase,script)
        self.assertNotIn("git clone -q --depth 160",script)
        self.assertNotIn("https://github.com/Shingiwoo/bottrade-spot.git \"$work/source\"",script)

    def test_dq1b_keeps_dual_ack_60s_and_service_gate(self):
        script=DQ.read_text()
        for phrase in ("MAX_RUN_SECONDS=60", "MAX_WAIT_SECONDS=600",
                       "WAIT_INTERVAL_SECONDS=15","--ack-research-writes",
                       "--ack-temporary-load-exception",
                       "GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES",
                       "--approved-source-sha"):
            self.assertIn(phrase,script)
        for bad in ("systemctl stop", "systemctl restart", "systemctl disable", "crontab -"):
            self.assertNotIn(bad,script)

    def test_a2_root_write_is_explicit(self):
        src=A2.read_text()
        for token in ("--preview", "--apply", "--ack-a2-memory-512m",
                      "ROOT_OWNER_REQUIRED", "OLD_MAX=268435456",
                      "NEW_MAX=536870912", "NEW_HIGH=469762048",
                      "MemoryHigh=448M", "MemoryMax=512M",
                      "Restart=on-failure", "RestartSec=300s",
                      "StartLimitIntervalSec=3600", "StartLimitBurst=2",
                      "RestartPreventExitStatus=2",
                      "A2_OOM_RESTART=ON_FAILURE_DELAY_300S_MAX_TWO_STARTS_PER_3600S",
                      "MIN_MEM_KIB=3145728", "MIN_FREE_BYTES=128849018880",
                      "A2_ALREADY_APPLIED=YES", "A2_APPLY_VERIFY_FAILED",
                      "CPUQuotaPerSecUSec", "A2_TIMER",
                      "systemctl daemon-reload",
                      'systemctl reset-failed "$UNIT"',
                      "NO_SERVICE_RESTART=YES"):
            self.assertIn(token,src)
        for bad in ("systemctl start", "systemctl restart",
                    "systemctl stop", "systemctl enable", "systemctl disable",
                    "crontab -", "MemoryMax=infinity"):
            self.assertNotIn(bad,src)

    def test_a2_nonroot_apply_refused_without_state_change(self):
        if os.geteuid()==0:
            self.skipTest("intended to run as nonroot SentinelX")
        p=subprocess.run(["bash",str(A2),"--apply","--ack-a2-memory-512m"],
                         capture_output=True,text=True,timeout=8)
        self.assertEqual(p.returncode,77,p.stderr)
        self.assertIn("ROOT_OWNER_REQUIRED",p.stderr)

    def test_a2_missing_ack_refused(self):
        for args in (["--apply"],["--apply","--not-authorized"]):
            p=subprocess.run(["bash",str(A2),*args],capture_output=True,text=True,timeout=8)
            self.assertEqual(p.returncode,65,p.stderr)
            self.assertIn("EXPLICIT_A2_MEMORY_ACK_REQUIRED",p.stderr)

    def test_a2_service_recovery_guard_systemd_verify(self):
        import shutil
        import tempfile
        if not shutil.which("systemd-analyze"):
            self.skipTest("systemd-analyze not installed")
        contents=(
            "[Unit]\nDescription=Fixture A2 auto-recovery validation\n"
            "StartLimitIntervalSec=3600\nStartLimitBurst=2\n"
            "[Service]\nType=oneshot\nExecStart=/usr/bin/true\n"
            "MemoryHigh=448M\nMemoryMax=512M\n"
            "Restart=on-failure\nRestartSec=300s\n"
            "RestartPreventExitStatus=2\n"
        )
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"a2-test.service"
            p.write_text(contents)
            r=subprocess.run(["systemd-analyze","verify",str(p)],
                             capture_output=True,text=True,timeout=10)
            self.assertEqual(r.returncode,0,r.stderr)

    def test_a2_readonly_host_preview(self):
        p=subprocess.run(["bash",str(A2),"--preview"],capture_output=True,text=True,timeout=15)
        # This is a read-only contract check of the current host and may
        # return 71 if another operator changed A2 meanwhile.
        self.assertIn(p.returncode,(0,71),p.stderr)
        self.assertIn("A2_UNIT_FRAGMENT=",p.stdout)
        self.assertIn("A2_MEMORY_MAX_BEFORE=",p.stdout)
        self.assertIn("A2_CPU_QUOTA_BEFORE=",p.stdout)
        if p.returncode==0:
            self.assertTrue("A2_PREVIEW_PASS=YES; NO_WRITES=YES" in p.stdout or
                            "A2_ALREADY_APPLIED=YES" in p.stdout)


if __name__=="__main__":
    unittest.main()
