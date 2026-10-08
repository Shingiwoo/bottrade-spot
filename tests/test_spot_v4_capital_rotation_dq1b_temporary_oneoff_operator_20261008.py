from __future__ import annotations

from pathlib import Path
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh"

class OneOffOperatorTests(unittest.TestCase):
    def run_shell(self,*args):
        return subprocess.run(["bash",str(SCRIPT),*args],capture_output=True,text=True,timeout=5)

    def test_shell_syntax(self):
        result=subprocess.run(["bash","-n",str(SCRIPT)],capture_output=True,text=True,timeout=5)
        self.assertEqual(result.returncode,0,result.stderr)

    def test_missing_double_ack_rejected_before_git(self):
        for args in [
            ("--execute","--ack-research-writes","BTCUSDT","a"*40),
            ("--execute","--ack-temporary-load-exception","BTCUSDT","a"*40),
            ("--execute","--ack-research-writes","--ack-temporary-load-exception","BTCUSDT"),
        ]:
            with self.subTest(args=args):
                r=self.run_shell(*args)
                self.assertEqual(r.returncode,65,r.stderr)
                self.assertIn("DUAL_ACK_REQUIRED",r.stderr)

    def test_invalid_symbol_denied(self):
        for symbol in ("DOGEUSDT","BTC/USDT","../BTCUSDT"):
            r=self.run_shell("--preview",symbol,"a"*40)
            self.assertEqual(r.returncode,66,r.stderr)
            self.assertIn("SYMBOL_NOT_IN_COHORT",r.stderr)

    def test_nonroot_denied_before_git(self):
        import os
        if os.geteuid()==0:
            self.skipTest("requires nonroot negative control")
        r=self.run_shell("--preview","BTCUSDT","a"*40)
        self.assertEqual(r.returncode,77,r.stderr)
        self.assertIn("OWNER_ROOT_TERMINAL_REQUIRED",r.stderr)

    def test_source_exact_sha_and_single_symbol_scope(self):
        source=SCRIPT.read_text()
        for token in (
            "PINNED_SHA_NOT_ANCESTOR_OF_LOCAL_ORIGIN_MAIN",
            "TEMP_EXCEPTION_SOURCE_NOT_PRESENT",
            'merge-base --is-ancestor "$PINNED_SOURCE_SHA" "$mirror_head"',
            'EXPECTED_UTC_DATE=2026-10-08',
            'EXPECTED_CUTOFF=2026-10-05',
            "MAX_RUN_SECONDS=60",
            'nice -n 19 ionice -c 3',
            '--temporary-load-exception',
            '--ack-temporary-load-exception',
            'MICROBATCH_CAPACITY_EXCEPTION_PREFLIGHT_PASS=YES',
            'GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES',
            'OTHER_THREE_SYMBOLS_NOT_VERIFIED=YES',
            'T10_7D_COHORT_NOT_VERIFIED=YES',
        ):
            self.assertIn(token,source)

    def test_no_protected_service_mutations_or_load_hardcode_override(self):
        src=SCRIPT.read_text()
        for bad in ("systemctl stop", "systemctl restart", "systemctl disable",
                    "systemctl mask", "crontab -", "--force", "MAX_LOAD1=6"):
            self.assertNotIn(bad,src)


if __name__=="__main__":
    unittest.main()
