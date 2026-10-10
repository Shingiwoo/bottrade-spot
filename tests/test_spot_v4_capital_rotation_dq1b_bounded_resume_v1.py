from __future__ import annotations

"""DQ1B bounded producer gating regression, no Binance calls / no runtime writes."""

from datetime import UTC, datetime, date, timedelta
import csv
import gzip
import io
from types import SimpleNamespace
from unittest import mock
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py"
SPEC = importlib.util.spec_from_file_location("dq1b_gate", FILE)
assert SPEC and SPEC.loader
GATE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GATE)


class BoundedResumeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.now = datetime(2026, 10, 8, 4, 32, tzinfo=UTC)
        self.cutoff = date(2026, 10, 5)

    def write_days(self, symbol: str, start: date, count: int) -> Path:
        last_path = None
        days = {}
        for i in range(count):
            day = start + timedelta(days=i)
            close_ms = (int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp()*1000)
                        + GATE.DAY_MS - 1)
            days.setdefault(day.strftime("%Y-%m"), []).append((close_ms, 1.25))
        for month, rows in days.items():
            dest = self.root / "market/binance/spot/capital_rotation_v1/normalized/1d" / symbol / (
                f"{symbol}-1d-{month}.csv.gz"
            )
            dest.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(dest, "wt", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(("close_time_ms", "close"))
                writer.writerows(rows)
            last_path = dest
        assert last_path is not None
        return last_path

    def test_eligible_recovery_is_limited_to_two_d1_days(self):
        self.write_days("BTCUSDT", date(2026, 9, 27), 9)
        planned = GATE.build_plan(
            self.root, ["BTCUSDT"], self.now, expected_last_date=self.cutoff
        )
        self.assertTrue(planned["eligible_to_execute"])
        self.assertEqual(planned["symbols"][0]["last_cutoff_date"], "2026-10-05")
        self.assertEqual(planned["symbols"][0]["missing_closed_days"], 2)
        cmd = GATE.producer_command(
            ROOT, ["BTCUSDT"], planned, "1" * 40
        )
        self.assertEqual(cmd[cmd.index("--intervals") + 1], "1d")
        self.assertEqual(cmd[cmd.index("--workers") + 1], "1")
        self.assertEqual(cmd[cmd.index("--start") + 1], "2026-10-05")
        self.assertEqual(cmd[cmd.index("--archive-end") + 1], "2026-10-07")
        self.assertEqual(cmd[-1], "BTCUSDT")

    def test_isolated_batch_receipts_do_not_overwrite_global_universe(self):
        self.write_days("BTCUSDT", date(2026, 9, 27), 9)
        plan = GATE.build_plan(
            self.root, ["BTCUSDT"], self.now, expected_last_date=self.cutoff
        )
        command = GATE.producer_command(
            ROOT, ["BTCUSDT"], plan, "1" * 40
        )
        self.assertIn("--state-root", command)
        receipt_root = Path(command[command.index("--state-root") + 1])
        global_control = (GATE.DEFAULT_DATA_ROOT /
                          "market/binance/spot/capital_rotation_v1/control")
        self.assertNotEqual(receipt_root, global_control)
        self.assertEqual(receipt_root.parent, global_control / "dq1b_batches")
        self.assertNotEqual(receipt_root / "universe.json",
                            global_control / "universe.json")
        self.assertTrue(receipt_root.name.startswith("2026-10-07-"))
        self.assertEqual(
            command[command.index("--intervals") + 1], "1d"
        )

    def test_receipts_are_deterministic_and_separate_between_cohorts(self):
        self.write_days("BTCUSDT", date(2026, 9, 27), 9)
        plan = GATE.build_plan(
            self.root, ["BTCUSDT"], self.now, expected_last_date=self.cutoff
        )
        root1 = GATE.isolated_receipt_root(["BTCUSDT"], plan, "a" * 40)
        self.assertEqual(
            root1, GATE.isolated_receipt_root(["BTCUSDT"], plan, "a" * 40)
        )
        self.assertNotEqual(root1,
                            GATE.isolated_receipt_root(["ETHUSDT"], plan,
                                                       "a" * 40))
        self.assertNotEqual(root1,
                            GATE.isolated_receipt_root(["BTCUSDT"], plan,
                                                       "b" * 40))

    def test_mixed_cutoffs_fail_closed_no_partial_write(self):
        self.write_days("BTCUSDT", date(2026, 9, 27), 9)
        self.write_days("ETHUSDT", date(2026, 9, 28), 9)
        plan = GATE.build_plan(
            self.root, ["BTCUSDT", "ETHUSDT"], self.now,
            expected_last_date=self.cutoff,
        )
        self.assertFalse(plan["eligible_to_execute"])
        self.assertEqual(plan["symbols"][1]["status"], "BLOCKED_CUTOFF_MISMATCH")
        with self.assertRaises(ValueError):
            GATE.producer_command(ROOT, ["BTCUSDT", "ETHUSDT"], plan, "1" * 40)

    def test_missing_or_old_archive_does_not_bootstrap(self):
        self.write_days("ONEUSDT", date(2026, 9, 18), 9)
        plan = GATE.build_plan(
            self.root, ["ONEUSDT", "MISSINGUSDT"], self.now,
            expected_last_date=date(2026, 9, 26),
        )
        self.assertEqual(plan["symbols"][0]["status"], "BLOCKED_OVER_BATCH_DAY_LIMIT")
        self.assertEqual(plan["symbols"][1]["status"], "BLOCKED_NO_ARCHIVE")
        self.assertFalse(plan["eligible_to_execute"])

    def test_contiguity_guard(self):
        self.write_days("LSKUSDT", date(2026, 10, 5), 1)
        plan = GATE.build_plan(
            self.root, ["LSKUSDT"], self.now,
            expected_last_date=self.cutoff,
        )
        self.assertFalse(plan["eligible_to_execute"])
        self.assertEqual(
            plan["symbols"][0]["status"], "BLOCKED_INCOMPLETE_EXISTING_D1_HISTORY"
        )

    def test_invalid_symbol_or_large_batch_rejected(self):
        for symbols in (["BTCUSDT"] * 11, ["BTCUSDT", "BTCUSDT"], ["../../etc/passwd"]):
            with self.assertRaises(ValueError):
                GATE.build_plan(self.root, symbols, self.now,
                                expected_last_date=self.cutoff)

    def test_future_d1_bar_cannot_make_plan_valid(self):
        self.write_days("ARBUSDT", date(2026, 10, 8), 1)
        plan = GATE.build_plan(
            self.root, ["ARBUSDT"], self.now,
            expected_last_date=self.cutoff,
        )
        self.assertEqual(plan["symbols"][0]["status"], "BLOCKED_NO_ARCHIVE")

    def test_cli_default_is_read_only_plan_not_network(self):
        path = self.write_days("BTCUSDT", date(2026, 9, 27), 9)
        before = path.read_bytes()
        command = [
            sys.executable, str(FILE), "--data-root", str(self.root),
            "--symbols", "BTCUSDT",
            "--expected-last-date", "2026-10-05",
            "--evaluated-at", "2026-10-08T04:32:00Z",
        ]
        proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("DRY_RUN=YES; NO_NETWORK=YES; NO_WRITES=YES", proc.stdout)
        self.assertEqual(path.read_bytes(), before)
        self.assertFalse((self.root / "market/binance/spot/capital_rotation_v1/control").exists())
        report = json.loads(proc.stdout.split("\nDRY_RUN=")[0])
        self.assertTrue(report["eligible_to_execute"])

    def test_post_run_requires_latest_completed_target_and_contiguity(self):
        self.write_days("BTCUSDT", date(2026, 9, 30), 8)
        self.write_days("ONEUSDT", date(2026, 9, 27), 9)
        accepted = GATE.verify_recovered(
            self.root, ["BTCUSDT", "ONEUSDT"], date(2026, 10, 7),
            self.now,
        )
        self.assertEqual(accepted, {"BTCUSDT": True, "ONEUSDT": False})

    def test_execute_denied_for_noncanonical_data_root(self):
        self.write_days("BTCUSDT", date(2026, 9, 27), 9)
        cmd = [
            sys.executable, str(FILE), "--data-root", str(self.root),
            "--symbols", "BTCUSDT", "--expected-last-date", "2026-10-05",
            "--execute", "--ack-research-writes",
            "--approved-source-sha", "a" * 40,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("EXECUTION_REFUSED_NONCANONICAL_ROOT", proc.stderr)

    def resource_gate(self, *, load=0.8, available_gib=8.0, disk_gib=200.0):
        memory_kib = int(available_gib * 1024 * 1024)
        with mock.patch.object(GATE.os, "getloadavg", return_value=(load, 1.0, 1.0)), (
            mock.patch("builtins.open", return_value=io.StringIO(
                f"MemAvailable: {memory_kib} kB\\n"
            ))
        ), mock.patch.object(GATE.shutil, "disk_usage", return_value=SimpleNamespace(
            free=int(disk_gib * 1024 ** 3)
        )):
            return GATE.check_host_resources(self.root)

    def test_resource_guard_passes_at_limits(self):
        report = self.resource_gate(load=1.5, available_gib=3.0, disk_gib=120.0)
        self.assertTrue(report["passed"], report["reasons"])
        self.assertEqual(report["gate_semantics"],
                         "READ_ONLY_FAIL_CLOSED_EXECUTION_GATE")

    def test_resource_guard_refuses_load_above_threshold(self):
        report = self.resource_gate(load=2.16)
        self.assertFalse(report["passed"])
        self.assertIn("LOAD1_ABOVE_1_5", report["reasons"])
        self.assertEqual(report["max_load1"], 1.5)

    def test_resource_guard_refuses_memory_or_disk_shortage(self):
        self.assertIn("MEM_AVAILABLE_BELOW_3_GIB",
                      self.resource_gate(available_gib=2.9)["reasons"])
        self.assertIn("DISK_FREE_BELOW_120_GIB",
                      self.resource_gate(disk_gib=119.9)["reasons"])

    def test_resource_guard_fails_closed_without_memory_evidence(self):
        with mock.patch.object(GATE.os, "getloadavg", return_value=(0.7, 1, 1)), (
            mock.patch("builtins.open", side_effect=OSError("restricted"))
        ), mock.patch.object(GATE.shutil, "disk_usage", return_value=SimpleNamespace(
            free=200 * 1024 ** 3
        )):
            report = GATE.check_host_resources(self.root)
        self.assertFalse(report["passed"])
        self.assertIn("MEM_AVAILABLE_UNKNOWN", report["reasons"])

    def test_naive_datetime_and_future_cutoff_rejected(self):
        with self.assertRaises(ValueError):
            GATE.build_plan(self.root, ["BTCUSDT"], datetime(2026, 10, 8),
                            expected_last_date=self.cutoff)
        with self.assertRaises(ValueError):
            GATE.build_plan(self.root, ["BTCUSDT"], self.now,
                            expected_last_date=date(2026, 10, 7))


if __name__ == "__main__":
    unittest.main()
