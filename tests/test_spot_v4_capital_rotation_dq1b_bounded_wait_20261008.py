from __future__ import annotations

"""DQ1B bounded safe-slot wait regressions: no producer, no root, no archive writes."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/spot_v4_capital_rotation_dq1b_temporary_oneoff_20261008.sh"
SHA = "a" * 40


class OneOffWaitTests(unittest.TestCase):
    def test_bash_syntax(self):
        p = subprocess.run(["bash", "-n", str(SCRIPT)], capture_output=True,
                           text=True, timeout=5)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_opt_in_and_dual_ack_fail_closed(self):
        cases = (
            (["--preview", "BTCUSDT", SHA, "--bad-opt"], 64),
            (["--execute", "--ack-research-writes", "BTCUSDT", SHA,
              "--wait-until-safe"], 65),
            (["--execute", "--ack-research-writes",
              "--ack-temporary-load-exception", "BTCUSDT", SHA,
              "--bad-opt"], 64),
        )
        for args, expected in cases:
            with self.subTest(args=args):
                p = subprocess.run(["bash", str(SCRIPT), *args],
                                   capture_output=True, text=True, timeout=5)
                self.assertEqual(p.returncode, expected, p.stderr)

    def test_nonroot_wait_mode_refused_before_checkout(self):
        if os.geteuid() == 0:
            self.skipTest("nonroot only")
        for args in (
            ["--preview", "BTCUSDT", SHA, "--wait-until-safe"],
            ["--execute", "--ack-research-writes",
             "--ack-temporary-load-exception", "BTCUSDT", SHA,
             "--wait-until-safe"],
        ):
            p = subprocess.run(["bash", str(SCRIPT), *args],
                               capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 77, p.stderr)
            self.assertIn("OWNER_ROOT_TERMINAL_REQUIRED", p.stderr)

    def test_window_has_hard_upper_bound_and_uses_readonly_preview(self):
        s = SCRIPT.read_text()
        for val in ("MAX_WAIT_SECONDS=600", "WAIT_INTERVAL_SECONDS=15",
                    "WAIT_FOR_SAFE=NO", "WAIT_WINDOW_TIMEOUT",
                    "PRODUCER_RUNS=0", "ARCHIVE_WRITES=NO",
                    "--temporary-load-exception) || preview_status",
                    'if [ "$MODE" = "--preview" ]; then',
                    '--ack-temporary-load-exception',
                    "MAX_RUN_SECONDS=60",
                    "GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES"):
            self.assertIn(val, s)
        self.assertNotIn("systemctl stop", s)
        self.assertNotIn("systemctl restart", s)
        self.assertNotIn("crontab -", s)

    @staticmethod
    def _wait_block() -> str:
        text = SCRIPT.read_text()
        begin = text.index("wait_started=$(date +%s)")
        end = text.index('if [ "$MODE" = "--preview" ]; then\n    echo "PREVIEW_ONLY_', begin)
        return text[begin:end]

    def _run_extracted_wait(self, results: list[dict]) -> tuple[subprocess.CompletedProcess, int]:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            state = root / "state.json"
            state.write_text(json.dumps({"count": 0, "results": results}))
            wrapper = root / "fixture.py"
            wrapper.write_text(
                "import os,json,pathlib\n"
                "p=pathlib.Path(os.environ['FIXTURE_STATE'])\n"
                "v=json.loads(p.read_text())\n"
                "idx=min(v['count'],len(v['results'])-1)\n"
                "status=v['results'][idx]\n"
                "v['count']+=1\n"
                "p.write_text(json.dumps(v))\n"
                "print(json.dumps({'eligible_to_execute':status['eligible'],"
                "'target_last_closed_date':'2026-10-07',"
                "'required_existing_cutoff_date':'2026-10-05',"
                "'symbols':[{'symbol':'BTCUSDT'}],"
                "'temporary_capacity':{'passed':status['passed'],"
                "'reasons':status['reasons']}}))\n"
                "print('DRY_RUN=YES; NO_NETWORK=YES; NO_WRITES=YES')\n"
            )
            snippet = self._wait_block().replace(
                'sleep "$WAIT_INTERVAL_SECONDS"', "sleep 0"
            )
            program = (
                'PY=' + sys.executable + '\n'
                'wrapper=' + str(wrapper) + '\n'
                'SYMBOL=BTCUSDT\n'
                'EXPECTED_CUTOFF=2026-10-05\n'
                'EXPECTED_UTC_DATE=2026-10-08\n'
                'MAX_WAIT_SECONDS=600\n'
                'WAIT_INTERVAL_SECONDS=15\n'
                'WAIT_FOR_SAFE=YES\n'
                'date() { if [ "$1" = "-u" ]; then echo 2026-10-08; '
                'else /bin/date "$@"; fi; }\n'
                + snippet + '\n'
                'echo LOOP_ACCEPTED\n'
            )
            env = dict(os.environ, FIXTURE_STATE=str(state))
            p = subprocess.run(["bash", "-c", program], text=True,
                               capture_output=True, env=env, timeout=10)
            count = json.loads(state.read_text())["count"]
            return p, count

    def test_waits_after_temporary_capacity_block_then_exits_on_pass(self):
        p, count = self._run_extracted_wait([
            {"eligible": True, "passed": False,
             "reasons": ["CPU_PSI_HIGH_OR_UNKNOWN"]},
            {"eligible": True, "passed": True, "reasons": []},
        ])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(count, 2)
        self.assertIn("WAIT_FOR_SAFE_ELAPSED_SECONDS=", p.stderr)
        self.assertIn("MICROBATCH_CAPACITY_EXCEPTION_PREFLIGHT_PASS=YES", p.stdout)
        self.assertIn("LOOP_ACCEPTED", p.stdout)

    def test_permanent_storage_failure_aborts_without_waiting(self):
        p, count = self._run_extracted_wait([
            {"eligible": True, "passed": False,
             "reasons": ["ORIGINAL_NONLOAD_RESOURCE_BLOCKED"]},
        ])
        self.assertEqual(p.returncode, 71)
        self.assertEqual(count, 1)
        self.assertIn("REASONS=ORIGINAL_NONLOAD_RESOURCE_BLOCKED", p.stdout)
        self.assertNotIn("LOOP_ACCEPTED", p.stdout)

    def test_unknown_guard_failure_aborts_without_waiting(self):
        p, count = self._run_extracted_wait([
            {"eligible": True, "passed": False,
             "reasons": ["TEMP_EXCEPTION_EXPIRED"]},
        ])
        self.assertEqual(p.returncode, 71)
        self.assertEqual(count, 1)
        self.assertNotIn("LOOP_ACCEPTED", p.stdout)

    def test_does_not_retry_blocked_archive_data(self):
        p, count = self._run_extracted_wait([
            {"eligible": False, "passed": False,
             "reasons": ["UNIFIED_BS_TIMER_NOT_PROTECTED"]},
        ])
        self.assertEqual(p.returncode, 71)
        self.assertEqual(count, 1)
        self.assertIn("FINAL_STATUS=WAIT_DATA", p.stdout)
        self.assertNotIn("LOOP_ACCEPTED", p.stdout)


if __name__ == "__main__":
    unittest.main()
