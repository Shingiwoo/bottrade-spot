from __future__ import annotations

"""DQ1B host pressure evidence is observational, never a trading/write gate."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts/spot_v4_capital_rotation_dq1b_capacity_audit_v1.py"
SPEC = importlib.util.spec_from_file_location("dq1b_capacity_audit", MODULE)
assert SPEC is not None and SPEC.loader is not None
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


class DQ1BCapacityAuditTests(unittest.TestCase):
    def test_cpu_pressure_missing_is_null_not_zero(self):
        self.assertEqual(AUDIT.parse_pressure(None), {"some": None, "full": None})
        self.assertEqual(AUDIT.parse_pressure("garbled"), {"some": None, "full": None})

    def test_cpu_pressure_parses_three_windows_without_cpu_utilization_claim(self):
        value = AUDIT.parse_pressure(
            "some avg10=38.55 avg60=28.91 avg300=23.07 total=57540885953\n"
            "full avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
        )
        self.assertEqual(value["some"]["avg60_pct"], 28.91)
        self.assertEqual(value["full"]["avg10_pct"], 0.0)
        self.assertEqual(value["some"]["total_microseconds"], 57540885953)

    def test_cpu_delta_uses_interval_not_boot_average(self):
        before = AUDIT.parse_cpu_totals("cpu  100 0 50 800 50 0 0 0 0 0\n")
        after = AUDIT.parse_cpu_totals("cpu  130 0 60 950 60 0 0 0 0 0\n")
        result = AUDIT.cpu_interval(before, after)
        self.assertAlmostEqual(result["busy_pct"], 20.0, places=1)
        self.assertAlmostEqual(result["idle_pct"], 75.0, places=1)
        self.assertAlmostEqual(result["iowait_pct"], 5.0, places=1)
        self.assertIsNone(AUDIT.cpu_interval(before, before)["busy_pct"])

    def test_cpu_quota_unlimited_limited_and_unknown(self):
        self.assertEqual(AUDIT.parse_cpu_quota("max 100000")["quota_mode"], "UNLIMITED")
        self.assertEqual(AUDIT.parse_cpu_quota("150000 100000")["quota_cpu_equivalents"], 1.5)
        self.assertEqual(AUDIT.parse_cpu_quota(None)["quota_mode"], "UNAVAILABLE")
        self.assertEqual(AUDIT.parse_cpu_quota("bad")["quota_mode"], "UNPARSEABLE")

    def test_cgroup_throttle_counter_is_cumulative_not_rate(self):
        stat = AUDIT._cpu_stat("nr_periods 80\nnr_throttled 5\nthrottled_usec 300\n")
        self.assertEqual(stat["nr_throttled"], 5)
        self.assertEqual(stat["throttled_usec"], 300)
        self.assertIsNone(AUDIT._cpu_stat(None)["nr_throttled"])

    def test_collect_under_over_and_missing_load_never_authorizes_backfill(self):
        fixture = {
            "/proc/stat": "cpu 100 0 50 800 50 0 0 0 0 0\n",
            "/proc/pressure/cpu": "some avg10=38.55 avg60=28.91 avg300=23.07 total=50\n",
            "/proc/pressure/io": "some avg10=0.01 avg60=0.01 avg300=0.01 total=2\n",
            "/proc/pressure/memory": "some avg10=0.00 avg60=0.00 avg300=0.00 total=0\n",
            "/sys/fs/cgroup/cpu.max": "max 100000\n",
        }
        def fake_read(path):
            return fixture.get(str(path))
        def fake_cgroup(path):
            return {
                "cgroup_present": False,
                "cpu_quota": AUDIT.parse_cpu_quota(None),
                "cpu_stat_cumulative": AUDIT._cpu_stat(None),
                "cpu_pressure": AUDIT.parse_pressure(None),
            }
        for load, expected in ((1.05, True), (2.39, False), (float("nan"), False)):
            with self.subTest(load=load), (
                mock.patch.object(AUDIT, "_read", side_effect=fake_read)
            ), mock.patch.object(AUDIT.os, "getloadavg", return_value=(load, 1.75, 1.87)), (
                mock.patch.object(AUDIT.os, "sched_getaffinity", return_value=set(range(6)))
            ), mock.patch.object(AUDIT.time, "sleep"), (
                mock.patch.object(AUDIT, "_cgroup_summary", side_effect=fake_cgroup)
            ), mock.patch.object(AUDIT, "_available_memory_bytes", return_value=7 * 1024**3), (
                mock.patch.object(AUDIT.shutil, "disk_usage", return_value=SimpleNamespace(
                    free=200 * 1024**3
                ))
            ):
                output = AUDIT.collect(Path("/no_archive_write"), duration_seconds=1.0)
            self.assertEqual(output["existing_load_guard_observed_pass"], expected)
            self.assertEqual(output["existing_load1_limit_unchanged"], 1.5)
            self.assertEqual(output["logical_cpu_allowed"], 6)
            self.assertEqual(output["pressure"]["cpu"]["some"]["avg60_pct"], 28.91)
            self.assertEqual(output["decision_authority"], "NONE")
            self.assertFalse(output["allows_producer_execution"])
            self.assertFalse(output["archive_mutation"])
            self.assertFalse(output["ready_paper_telegram_be_live_mutation"])

    def test_bad_duration_rejected(self):
        for delay in (-0.1, 4.0):
            with self.assertRaises(ValueError):
                AUDIT.collect(Path("/tmp"), duration_seconds=delay)


if __name__ == "__main__":
    unittest.main()
