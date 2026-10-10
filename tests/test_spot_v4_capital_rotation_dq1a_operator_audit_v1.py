from __future__ import annotations

"""Synthetic read-only DQ1A operator probe acceptance fixtures (stdlib only)."""

import csv
from datetime import UTC, datetime, timedelta
import gzip
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts" / "spot_v4_capital_rotation_dq1a_operator_audit_v1.py"
SPEC = importlib.util.spec_from_file_location("dq1a_ro_probe", SOURCE)
assert SPEC is not None and SPEC.loader is not None
PROBE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PROBE)


class DQ1AOperatorAuditTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.at = datetime(2026, 10, 8, 0, 30, tzinfo=UTC)
        self.archive = self.root / PROBE.ARCHIVE_REL

    def write_days(self, symbol, day_names, *, close=123456.789):
        months = {}
        for d in day_names:
            day = datetime.fromisoformat(d + "T00:00:00+00:00")
            cutoff = int(((day + timedelta(days=1)).timestamp() * 1000)) - 1
            months.setdefault(d[:7], []).append((cutoff, close))
        for month, rows in months.items():
            p = self.archive / symbol / f"{symbol}-1d-{month}.csv.gz"
            p.parent.mkdir(parents=True, exist_ok=True)
            with gzip.open(p, "wt", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(("close_time_ms", "close"))
                writer.writerows(rows)

    def all_days(self):
        start = datetime(2026, 9, 30, tzinfo=UTC)
        return [(start + timedelta(days=x)).strftime("%Y-%m-%d") for x in range(8)]

    def test_completed_8_daily_bars_cross_months_and_ignore_future(self):
        self.write_days("BTCUSDT", self.all_days() + ["2026-10-08"])
        row = PROBE.analyse_symbol(self.archive, "BTCUSDT", self.at)
        self.assertEqual(row["status"], "AVAILABLE")
        self.assertTrue(row["consecutive_8"])
        self.assertEqual(row["selected_month_files"], 2)
        self.assertEqual(row["latest_closed_bar_utc"], "2026-10-07T23:59:59.999000Z")
        self.assertLess(row["age_seconds"], 3600)

    def test_stale_36h_is_rejected_without_zero_fill(self):
        self.write_days("ONEUSDT", self.all_days())
        row = PROBE.analyse_symbol(
            self.archive, "ONEUSDT", datetime(2026, 10, 12, tzinfo=UTC)
        )
        self.assertEqual(row["status"], "STALE_REJECTED")
        self.assertGreater(row["age_seconds"], PROBE.MAX_AGE_SECONDS)

    def test_missing_daily_bar_never_passes_contiguity(self):
        days = [d for d in self.all_days() if d != "2026-10-04"]
        self.write_days("LSKUSDT", days)
        row = PROBE.analyse_symbol(self.archive, "LSKUSDT", self.at)
        self.assertEqual(row["status"], "INSUFFICIENT_CONTIGUOUS_HISTORY")
        self.assertFalse(row["consecutive_8"])

    def test_absent_files_and_future_only_are_missing(self):
        self.write_days("AAAUSDT", ["2026-10-08"])
        self.assertEqual(
            PROBE.analyse_symbol(self.archive, "AAAUSDT", self.at)["status"],
            "MISSING",
        )
        self.assertEqual(
            PROBE.analyse_symbol(self.archive, "NOTUSDT", self.at)["status"],
            "MISSING",
        )

    def test_aggregates_only_metadata_and_does_not_modify_archives(self):
        self.write_days("BTCUSDT", self.all_days())
        self.write_days("ONEUSDT", self.all_days()[:-1])
        file = self.archive / "BTCUSDT" / "BTCUSDT-1d-2026-10.csv.gz"
        before = file.read_bytes()
        report = PROBE.audit(
            self.root, self.at, symbols=["BTCUSDT", "ONEUSDT"],
            include_scheduler=False,
        )
        self.assertEqual(file.read_bytes(), before)
        self.assertFalse(report["authority"]["archive_mutation"])
        self.assertFalse(report["taxonomy_t10_eligible_cohort_verified"])
        self.assertEqual(report["status_counts"]["AVAILABLE"], 1)
        self.assertEqual(report["status_counts"]["INSUFFICIENT_CONTIGUOUS_HISTORY"], 1)
        self.assertEqual(report["samples"]["ETHUSDT"]["status"], "MISSING")
        self.assertNotIn("123456.789", json.dumps(report))
        self.assertEqual(report["scheduler"]["status"], "NOT_REQUESTED")

    def test_reject_naive_evaluation_time(self):
        self.assertRaises(
            ValueError, PROBE.analyse_symbol, self.archive, "BTCUSDT",
            datetime(2026, 10, 8, 0, 30),
        )


if __name__ == "__main__":
    unittest.main()
