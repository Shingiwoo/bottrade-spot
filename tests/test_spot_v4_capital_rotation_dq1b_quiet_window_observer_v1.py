from __future__ import annotations

import importlib.util
from datetime import datetime, timezone, timedelta
from pathlib import Path
import subprocess
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/spot_v4_capital_rotation_dq1b_quiet_window_observer_v1.py"
SPEC = importlib.util.spec_from_file_location("dq1b_cycle_obs", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
OBS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(OBS)


class DQ1BQuietWindowObserverTests(unittest.TestCase):
    def test_psi_is_not_cpu_utilization_and_unavailable_is_null(self):
        self.assertEqual(OBS.psi_some_avg60("some avg10=39.35 avg60=29.58 avg300=23.05 total=500"),
                         29.58)
        for input_text in (None, "", "full avg60=0.00", "some nonsense"):
            self.assertIsNone(OBS.psi_some_avg60(input_text))

    def test_unit_metadata_allowlist_and_read_only_command(self):
        with self.assertRaises(ValueError):
            OBS.read_unit("spot-v4-unified-bs-v1.service; systemctl restart")
        fake = SimpleNamespace(
            returncode=0,
            stdout="LoadState=loaded\nActiveState=inactive\nResult=success\n"
        )
        with mock.patch.object(OBS.subprocess, "run", return_value=fake) as run:
            value = OBS.read_unit(OBS.SERVICE)
        self.assertTrue(value["accessible"])
        self.assertEqual(value["fields"]["Result"], "success")
        args = run.call_args.args[0]
        self.assertEqual(args[0:3], ["systemctl", "show", OBS.SERVICE])
        self.assertFalse(any("restart" in item or "start" in item for item in args))
        self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_fail_closed_on_unavailable_systemctl(self):
        with mock.patch.object(OBS.subprocess, "run",
                               side_effect=subprocess.TimeoutExpired("systemctl", 5)):
            result = OBS.read_unit(OBS.TIMER)
        self.assertFalse(result["accessible"])
        self.assertEqual(result["fields"], {})

    def test_sample_preserves_inactive_service_not_down(self):
        unit = {
            OBS.TIMER: {"accessible": True, "fields": {
                "ActiveState": "active", "LastTriggerUSec": "Thu 2026-10-08 08:15:34 CEST"}},
            OBS.SERVICE: {"accessible": True, "fields": {
                "ActiveState": "inactive", "Result": "success", "ExecMainStatus": "0"}},
        }
        with mock.patch.object(OBS, "read_unit", side_effect=lambda name: unit[name]), (
            mock.patch.object(OBS, "safe_read",
                              return_value="some avg10=1.0 avg60=21.00 avg300=4.0 total=1")
        ), mock.patch.object(OBS.os, "getloadavg", return_value=(1.3, 1.7, 2.0)):
            sample = OBS.sample_at(datetime(2026, 10, 8, 6, 20, tzinfo=timezone.utc))
        self.assertTrue(sample["load1_at_or_below_existing_limit"])
        self.assertEqual(sample["service"]["fields"]["ActiveState"], "inactive")
        self.assertEqual(sample["cpu_psi_some_avg60_pct"], 21.0)

    @staticmethod
    def fixture(i, load=1.1, trigger="one", *, accessible=True):
        observed_at = datetime(2026, 10, 8, 6, 20, tzinfo=timezone.utc) + timedelta(seconds=i * 30)
        return {"utc": observed_at.isoformat(),
                "load1": load, "load1_at_or_below_existing_limit": load <= 1.5,
                "cpu_psi_some_avg60_pct": 30.0,
                "timer": {"accessible": accessible,
                          "fields": {"ActiveState": "active",
                                     "LastTriggerUSec": trigger} if accessible else {}},
                "service": {"accessible": accessible,
                            "fields": {"ActiveState": "inactive",
                                       "Result": "success"} if accessible else {}}}

    def test_short_window_never_authorizes_execution_despite_passing_samples(self):
        samples = [self.fixture(i) for i in range(3)]
        result = OBS.summarize(samples, 60, 30)
        self.assertEqual(result["load_gate_pass_fraction_observed"], 1.0)
        self.assertEqual(result["final_status"], "INSUFFICIENT_EVIDENCE")
        self.assertFalse(result["quiet_window_authorized"])
        self.assertFalse(result["producer_execution_authorized"])
        self.assertFalse(result["archive_writes"])

    def test_incomplete_sources_fail_closed(self):
        samples = [self.fixture(1), self.fixture(2, accessible=False)]
        result = OBS.summarize(samples, 900, 30)
        self.assertEqual(result["final_status"], "INCOMPLETE_OBSERVABILITY")
        self.assertFalse(result["data_complete_per_sample"])

    def test_full_observation_still_needs_review(self):
        samples = [
            self.fixture(
                i,
                load=2.0 if i == 15 else 1.1,
                trigger="A" if i < 10 else "B" if i < 20 else "C",
            ) for i in range(31)
        ]
        result = OBS.summarize(samples, 900, 30)
        self.assertEqual(result["unified_bs_timer_trigger_transitions_observed"], 2)
        self.assertEqual(result["final_status"], "OBSERVATION_COMPLETE_REVIEW_REQUIRED")
        self.assertTrue(result["actual_time_coverage"]["complete"])
        self.assertEqual(result["actual_time_coverage"]["elapsed_seconds"], 900)
        self.assertFalse(result["quiet_window_authorized"])
        self.assertEqual(result["load_gate_block_samples"], 1)

    def test_requested_900_seconds_without_elapsed_time_rejected(self):
        samples = [self.fixture(i, trigger=f"trigger-{i}") for i in range(3)]
        result = OBS.summarize(samples, 900, 30)
        self.assertEqual(result["final_status"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(result["actual_time_coverage"]["reason"], "TOO_FEW_SAMPLES")
        self.assertFalse(result["quiet_window_authorized"])

    def test_missing_or_naive_timestamps_rejected(self):
        for bad_timestamp in (None, "not-a-date", "2026-10-08T06:20:00"):
            samples = [self.fixture(i, trigger=f"trigger-{i//10}") for i in range(31)]
            samples[10]["utc"] = bad_timestamp
            result = OBS.summarize(samples, 900, 30)
            self.assertEqual(result["final_status"], "INSUFFICIENT_EVIDENCE")
            self.assertEqual(result["actual_time_coverage"]["reason"],
                             "INVALID_OR_MISSING_TIMESTAMPS")

    def test_large_missing_interval_and_timestamp_reversal_rejected(self):
        for jump_seconds in (600, -60):
            samples = [self.fixture(i, trigger=f"trigger-{i//10}") for i in range(31)]
            t = datetime.fromisoformat(samples[12]["utc"])
            samples[12]["utc"] = (t + timedelta(seconds=jump_seconds)).isoformat()
            result = OBS.summarize(samples, 900, 30)
            self.assertEqual(result["final_status"], "INSUFFICIENT_EVIDENCE")
            self.assertEqual(result["actual_time_coverage"]["reason"],
                             "NONCONTIGUOUS_SAMPLE_TIMES")
            self.assertFalse(result["producer_execution_authorized"])

    def test_bounded_short_probe_and_invalid_durations(self):
        with mock.patch.object(OBS, "sample_at",
                               return_value=self.fixture(1)), (
            mock.patch.object(OBS.time, "sleep")
        ):
            out = OBS.observe(duration=0, interval=1)
        self.assertEqual(out["summary"]["observed_samples"], 1)
        self.assertEqual(out["existing_max_load1_unchanged"], 1.5)
        for params in ((901, 30), (-1, 30), (10, 0), (10, 61)):
            with self.subTest(params=params):
                with self.assertRaises(ValueError):
                    OBS.observe(*params)


if __name__ == "__main__":
    unittest.main()
