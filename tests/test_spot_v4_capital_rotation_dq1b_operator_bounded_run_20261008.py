from __future__ import annotations

"""DQ1B root-operator shell safety contract; never executes archive writes."""

from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
OPERATOR = ROOT / "scripts/spot_v4_capital_rotation_dq1b_operator_bounded_run_20261008.sh"
SOURCE_SHA = "26a55c057b73dc4a0659682c92db451b434c29e9"


class OperatorRunbookTests(unittest.TestCase):
    def test_bash_syntax(self):
        p = subprocess.run(["bash", "-n", str(OPERATOR)],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 0, p.stderr)

    def test_requires_explicit_write_ack_even_before_root_check(self):
        p = subprocess.run(["bash", str(OPERATOR), "--execute"],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 65)
        self.assertIn("EXECUTION_REFUSED_EXPLICIT_ACK_REQUIRED", p.stderr)

    def test_default_preview_refuses_nonroot_without_network(self):
        import os
        if os.geteuid() == 0:
            self.skipTest("Nonroot negative control requires nonroot user")
        p = subprocess.run(["bash", str(OPERATOR)],
                           capture_output=True, text=True, timeout=5)
        self.assertEqual(p.returncode, 77)
        self.assertIn("OWNER_ROOT_TERMINAL_REQUIRED", p.stderr)

    def test_pinned_scope_and_resource_guards_wired(self):
        text = OPERATOR.read_text()
        for needle in (
            "PINNED_SHA=" + SOURCE_SHA,
            "UTC_DAY=2026-10-08",
            "BTCUSDT ETHUSDT ONEUSDT LSKUSDT",
            "--expected-last-date 2026-10-05",
            'payload["resource_guard"]["passed"] is True',
            'payload["eligible_to_execute"] is True',
            "timeout --signal=INT --kill-after=15s 10m",
            "nice -n 15",
            "GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES",
            "--ack-research-writes --approved-source-sha",
            "T10_7D_COVERAGE_VALIDATED=NO",
        ):
            self.assertIn(needle, text)

    def test_no_unconditional_producer_or_service_commands(self):
        text = OPERATOR.read_text()
        self.assertNotIn("systemctl restart", text)
        self.assertNotIn("crontab -", text)
        self.assertNotIn("sudo chmod", text)
        self.assertNotIn("sudo chown", text)
        self.assertNotIn("kill -9", text)


if __name__ == "__main__":
    unittest.main()
