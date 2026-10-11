"""Offline-only tests for the S8 P0.12A synthetic transaction model.

These tests MUST NOT read or modify runtime state or invoke systemd.
"""
import importlib.util
from dataclasses import replace
from pathlib import Path
import sys
import unittest

MODULE = Path(__file__).resolve().parents[2] / "scripts/ops/spot_v4_s8_p012_transaction_model_v1.py"
spec = importlib.util.spec_from_file_location("s8_p012_model", MODULE)
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)

H = "a" * 64


def fixture():
    writer = m.Writer(
        name="synthetic_writer",
        source_sha256=H,
        scheduler="example.timer",
        principal="synthetic",
        covers=m.CORE_DOMAINS,
        verified=True,
        can_drain=True,
        scope_closed=True,
    )
    artifacts = tuple(
        m.Artifact(
            domain=d, path=d + "/value.json", sha256=H,
            epoch="epoch-1", size=10,
        ) for d in sorted(m.CORE_DOMAINS)
    )
    return m.Trial(
        git_sha=H, timer_before={"example.timer": True},
        writers=(writer,), artifacts=artifacts, epoch="epoch-1",
        quiescent=True, cron_wrappers_closed=True,
        destination_independent=True, restore_from_real_copy=True,
        external_emissions_reconciled=True,
    )


class TransactionModelTests(unittest.TestCase):
    def assert_blocked(self, trial, expected):
        result = m.simulate(trial)
        self.assertEqual(result["verdict"], "SYNTHETIC_BLOCKED")
        self.assertFalse(result["production_authorized"])
        self.assertFalse(result["ledger_rewind_allowed"])
        self.assertTrue(any(expected in s for s in result["reasons"]))

    def test_fully_green_fixture_is_still_nonproduction(self):
        r = m.simulate(fixture())
        self.assertEqual(r["verdict"], "SYNTHETIC_PASS_ONLY")
        self.assertEqual(tuple(r["executed_phases"]), m.PHASES)
        self.assertFalse(r["production_authorized"])
        self.assertFalse(r["ledger_rewind_allowed"])

    def test_fail_each_phase_still_restores_timer_in_model(self):
        for phase in m.PHASES:
            with self.subTest(phase=phase):
                r = m.simulate(fixture(), fail_at=phase)
                self.assertEqual(r["verdict"], "SYNTHETIC_ABORT")
                self.assertTrue(r["timer_states_restored"])
                self.assertFalse(r["production_authorized"])

    def test_unknown_failpoint_rejected(self):
        with self.assertRaises(ValueError):
            m.simulate(fixture(), fail_at="live_cutover")

    def test_unverified_writer_blocked(self):
        t = fixture()
        self.assert_blocked(replace(t, writers=(replace(t.writers[0], verified=False),)), "UNVERIFIED_WRITER")

    def test_unowned_domain_blocked(self):
        t = fixture()
        w = replace(t.writers[0], covers=frozenset({"market_context"}))
        self.assert_blocked(replace(t, writers=(w,)), "UNOWNED_DOMAINS")

    def test_missing_drain_proof_blocked(self):
        self.assert_blocked(replace(fixture(), quiescent=False), "WRITERS_STILL_ACTIVE")

    def test_cron_or_wrapper_gap_blocked(self):
        self.assert_blocked(replace(fixture(), cron_wrappers_closed=False), "SCHEDULER_WRAPPER_GAP")

    def test_same_disk_backup_blocked(self):
        self.assert_blocked(replace(fixture(), destination_independent=False), "BACKUP_NOT_INDEPENDENT")

    def test_unproven_real_restore_blocked(self):
        self.assert_blocked(replace(fixture(), restore_from_real_copy=False), "REAL_RESTORE_NOT_PROVEN")

    def test_telegram_dedup_reconciliation_gap_blocked(self):
        self.assert_blocked(replace(fixture(), external_emissions_reconciled=False), "EXTERNAL_EMISSION_RECONCILIATION_MISSING")

    def test_missing_domain_blocked(self):
        t = fixture()
        self.assert_blocked(replace(t, artifacts=t.artifacts[:-1]), "MISSING_REQUIRED_DOMAINS")

    def test_cross_epoch_blocked(self):
        t = fixture()
        a = replace(t.artifacts[0], epoch="epoch-2")
        self.assert_blocked(replace(t, artifacts=(a,) + t.artifacts[1:]), "CROSS_EPOCH")

    def test_path_traversal_blocked(self):
        t = fixture()
        a = replace(t.artifacts[0], path="../escape.json")
        self.assert_blocked(replace(t, artifacts=(a,) + t.artifacts[1:]), "UNSAFE_OR_DUPLICATE_PATH")

    def test_hardlink_blocked(self):
        t = fixture()
        a = replace(t.artifacts[0], link_count=2)
        self.assert_blocked(replace(t, artifacts=(a,) + t.artifacts[1:]), "UNSAFE_FILE_TYPE_OR_LINK")

    def test_invalid_sha_blocked(self):
        self.assert_blocked(replace(fixture(), git_sha="not a sha"), "SOURCE_SHA_NOT_PINNED")

    def test_missing_original_timer_states_blocked(self):
        self.assert_blocked(replace(fixture(), timer_before={}), "NO_TIMER_BASELINE")

    def test_two_copy_capacity_gate(self):
        self.assertEqual(m.capacity_errors(active_bytes=100, temp_bytes=200, free_bytes=1000, growth_reserve=50, reserve=100), ())
        self.assertIn("INSUFFICIENT_CAPACITY", m.capacity_errors(active_bytes=100, temp_bytes=200, free_bytes=700, growth_reserve=50, reserve=100))
        self.assertIn("INVALID_CAPACITY_INPUT", m.capacity_errors(active_bytes=100, temp_bytes=200, free_bytes=1000, growth_reserve=50, reserve=100, copy_count=1))


if __name__ == "__main__":
    unittest.main()
