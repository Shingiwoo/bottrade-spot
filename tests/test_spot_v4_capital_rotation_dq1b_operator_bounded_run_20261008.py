from __future__ import annotations

"""DQ1B root-operator shell safety contract; never executes archive writes."""

from pathlib import Path
import json
import sys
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
            'resource_guard.get("passed") is not True',
            'FINAL_STATUS=WAIT_RESOURCE',
            'ACTION=RETRY_PREFLIGHT',
            'ARCHIVE_WRITES=NO',
            'payload["eligible_to_execute"] is True',
            "timeout --signal=INT --kill-after=15s 10m",
            "nice -n 15",
            "GLOBAL_CONTROL_RECEIPTS_UNCHANGED=YES",
            "--ack-research-writes --approved-source-sha",
            "T10_7D_COVERAGE_VALIDATED=NO",
        ):
            self.assertIn(needle, text)

    @staticmethod
    def _validator_script() -> str:
        """Extract inline preview validator without ever running the root shell."""
        content = OPERATOR.read_text()
        start = content.index('printf \'%s\\n\' "$preview" | "$PY" -c \'\\n')
        code_start = start + len('printf \'%s\\n\' "$preview" | "$PY" -c \'\\n')
        code_end = content.index("\\n'\\n", code_start)
        return content[code_start:code_end]

    def _check_validator(self, payload: dict):
        raw = json.dumps(payload) + "\\nDRY_RUN=YES; NO_NETWORK=YES; NO_WRITES=YES\\n"
        return subprocess.run(
            [sys.executable, "-c", self._validator_script()],
            input=raw, capture_output=True, text=True, timeout=5,
        )

    @staticmethod
    def _valid_preview() -> dict:
        return {
            "eligible_to_execute": True,
            "target_last_closed_date": "2026-10-07",
            "symbols": [{"symbol": x} for x in ("BTCUSDT", "ETHUSDT", "ONEUSDT", "LSKUSDT")],
            "resource_guard": {"passed": True, "reasons": []},
        }

    def test_resource_block_prints_status_without_traceback(self):
        data = self._valid_preview()
        data["resource_guard"] = {
            "passed": False, "reasons": ["LOAD1_ABOVE_1_5"],
        }
        p = self._check_validator(data)
        self.assertEqual(p.returncode, 21, p.stderr)
        self.assertIn("FINAL_STATUS=WAIT_RESOURCE", p.stdout)
        self.assertIn("REASON=LOAD1_ABOVE_1_5", p.stdout)
        self.assertIn("ARCHIVE_WRITES=NO", p.stdout)
        self.assertIn("ACTION=RETRY_PREFLIGHT", p.stdout)
        self.assertNotIn("Traceback", p.stderr)
        self.assertNotIn("OPERATOR_PREFLIGHT_PASS=YES", p.stdout)

    def test_unknown_resource_state_fails_closed_without_traceback(self):
        for resource in (None, {"passed": False, "reasons": []},
                         {"passed": False, "reasons": ["unsafe value"]}):
            data = self._valid_preview()
            data["resource_guard"] = resource
            p = self._check_validator(data)
            self.assertEqual(p.returncode, 21, p.stderr)
            self.assertIn("FINAL_STATUS=WAIT_RESOURCE", p.stdout)
            self.assertIn("REASON=RESOURCE_GUARD_BLOCKED", p.stdout)
            self.assertNotIn("Traceback", p.stderr)

    def test_resource_pass_preserves_success_path(self):
        p = self._check_validator(self._valid_preview())
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertIn("OPERATOR_PREFLIGHT_PASS=YES", p.stdout)
        self.assertNotIn("FINAL_STATUS=WAIT_RESOURCE", p.stdout)

    def test_no_unconditional_producer_or_service_commands(self):
        text = OPERATOR.read_text()
        self.assertNotIn("systemctl restart", text)
        self.assertNotIn("crontab -", text)
        self.assertNotIn("sudo chmod", text)
        self.assertNotIn("sudo chown", text)
        self.assertNotIn("kill -9", text)


if __name__ == "__main__":
    unittest.main()
