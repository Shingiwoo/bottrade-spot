from __future__ import annotations

"""DQ1B one-symbol microbatch root operator test contract; no real writes."""

import contextlib
import io
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
from unittest import mock
import unittest

ROOT = Path(__file__).resolve().parents[1]
OPERATOR = ROOT / "scripts/spot_v4_capital_rotation_dq1b_one_symbol_microbatch_20261008.sh"
SOURCE_SHA = "26a55c057b73dc4a0659682c92db451b434c29e9"


def timer_guard_code() -> str:
    text = OPERATOR.read_text(encoding="utf-8")
    start_marker = "timer_check=$(python3 - <<'PY'\n"
    end_marker = "\nPY\n) || timer_result=$?"
    assert text.count(start_marker) == 1
    assert text.count(end_marker) == 1
    return text.split(start_marker, 1)[1].split(end_marker, 1)[0]


class MicrobatchTests(unittest.TestCase):
    def test_bash_syntax(self):
        p = subprocess.run(["bash", "-n", str(OPERATOR)], capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_hardcoded_source_and_scope(self):
        s = OPERATOR.read_text(encoding="utf-8")
        for phrase in (
            "PINNED_SOURCE_SHA=" + SOURCE_SHA,
            "EXPECTED_UTC_DATE=2026-10-08",
            "EXPECTED_CUTOFF=2026-10-05",
            "MAX_RUN_SECONDS=60",
            "BTCUSDT|ETHUSDT|ONEUSDT|LSKUSDT",
            'exec',  # present only as explicitly acknowledged option
            "OWNER_ROOT_TERMINAL_REQUIRED",
            "GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES",
            "OTHER_THREE_SYMBOLS_NOT_VERIFIED=YES",
            "T10_7D_COHORT_NOT_VERIFIED=YES",
            'nice -n 19 ionice -c 3',
            '--execute --ack-research-writes --approved-source-sha',
            '--expected-last-date "$EXPECTED_CUTOFF"',
        ):
            self.assertIn(phrase, s)

    def test_nonroot_and_unacknowledged_execute_fail_before_network(self):
        p = subprocess.run(["bash", str(OPERATOR), "--execute", "BTCUSDT"],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 65)
        self.assertIn("EXECUTION_REFUSED_ACK_REQUIRED", p.stderr)
        p = subprocess.run(["bash", str(OPERATOR), "--execute",
                            "--ack-research-writes", "DOGEUSDT"],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 66)
        self.assertIn("EXECUTION_REFUSED_SYMBOL_NOT_IN_COHORT", p.stderr)

    def test_timer_gate_allows_only_confirmed_idle_healthy_service(self):
        code = timer_guard_code()
        def run_ok(argv, **kwargs):
            if argv[1] == "cat":
                return SimpleNamespace(returncode=0, stdout=(
                    "OnCalendar=*-*-* *:00/5:00\nRandomizedDelaySec=10\n"))
            if argv[2].endswith(".timer"):
                return SimpleNamespace(returncode=0, stdout="ActiveState=active\n")
            return SimpleNamespace(returncode=0, stdout=(
                "ActiveState=inactive\nResult=success\nExecMainStatus=0\n"))
        with mock.patch("subprocess.run", side_effect=run_ok):
            with mock.patch("time.time", return_value=1000.0):
                with io.StringIO() as output:
                    with contextlib.redirect_stdout(output):
                        exec(compile(code, "<timer_gate>", "exec"), {"__name__": "__main__"})
                    self.assertIn("PROTECTED_TIMER_GATE=PASS", output.getvalue())

    def test_timer_gate_denies_active_service_and_insufficient_slice(self):
        code = timer_guard_code()
        for current_time, service_active, expected_reason in (
            (1000.0, True, "PROTECTED_SERVICE_NOT_IDLE_HEALTHY"),
            (901.0, False, "NO_SIXTY_SECOND_SLICE"),
            (1190.0, False, "NO_SIXTY_SECOND_SLICE"),
        ):
            def fake_run(argv, **kwargs):
                if argv[1] == "cat":
                    return SimpleNamespace(returncode=0, stdout=(
                        "OnCalendar=*-*-* *:00/5:00\nRandomizedDelaySec=10\n"))
                if argv[2].endswith(".timer"):
                    return SimpleNamespace(returncode=0, stdout="ActiveState=active\n")
                return SimpleNamespace(returncode=0, stdout=(
                    "ActiveState="+("activating" if service_active else "inactive")+
                    "\nResult=success\nExecMainStatus=0\n"))
            with self.subTest(current_time=current_time, active=service_active):
                with mock.patch("subprocess.run", side_effect=fake_run):
                    with mock.patch("time.time", return_value=current_time):
                        with io.StringIO() as output:
                            with contextlib.redirect_stdout(output):
                                with self.assertRaises(SystemExit) as caught:
                                    exec(compile(code, "<timer_gate>", "exec"),
                                         {"__name__": "__main__"})
                            self.assertEqual(caught.exception.code, 34)
                            self.assertIn(expected_reason, output.getvalue())
                            self.assertIn("ARCHIVE_WRITES=NO", output.getvalue())

    def test_scheduler_not_manipulated(self):
        s=OPERATOR.read_text(encoding="utf-8")
        for bad in ("systemctl restart", "systemctl stop", "systemctl disable",
                    "systemctl mask", "crontab -", "--force", "--no-rest-tail"):
            self.assertNotIn(bad,s)


if __name__ == "__main__":
    unittest.main()
