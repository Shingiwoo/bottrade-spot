from __future__ import annotations

import json
import tempfile
import unittest
from datetime import UTC, datetime
from pathlib import Path

from scripts.spot_v4_research_signal_feed_v2 import (
    MODEL,
    SCHEMA_VERSION,
    SOURCE_CONTRACT_VERSION,
    adapt_p4f,
    build_feed,
)


class SpotV4ResearchSignalFeedV2Tests(unittest.TestCase):
    def snapshot(self, *, signal_id="V4R1-TEST", signal_at="2026-09-10T02:34:59.999000+00:00"):
        return {
            "version": SOURCE_CONTRACT_VERSION,
            "schema_version": "1.0.0",
            "snapshot_id": "P4F-TEST",
            "signal_id": signal_id,
            "generation_id": "SG-TEST",
            "symbol": "SAHARAUSDT",
            "trigger_at": signal_at,
            "frozen_at": "2026-09-10T02:36:35.679205+00:00",
            "entry_reference": 0.01078,
            "entry_zone": [0.01074766, 0.01081234],
            "invalid_below": 0.0105347814,
            "execution_effect": "NONE",
            "ready_mutated": False,
            "valid": True,
            "outcome_fields_present_at_freeze": [],
            "p2_target_ladder": {
                "risk_pct": 2.274755,
                "target_profile": {"profile": "CONTINUATION"},
                "targets": [
                    {"level": 1, "price": 0.0112704372, "kind": "CANONICAL_TP1", "source": "CANONICAL_TP1"},
                    {"level": 2, "price": 0.0117212547, "kind": "MEASUREMENT_EXTENSION", "source": "P2_MEASUREMENT_EXTENSION_4.000PCT"},
                ],
            },
        }

    def test_adapts_p4f_to_simulate_only_contract(self):
        row = adapt_p4f(self.snapshot(), producer_git_sha="abc123")
        self.assertEqual(row["adapter_model"], MODEL)
        self.assertEqual(row["adapter_schema_version"], SCHEMA_VERSION)
        self.assertEqual(row["producer_git_sha"], "abc123")
        self.assertEqual(row["signal_plane"], "RESEARCH")
        self.assertEqual(row["execution_mode_eligibility"], ["SIMULATE"])
        self.assertEqual(row["execution_effect"], "NONE")
        self.assertFalse(row["canonical_execution_eligible"])
        self.assertEqual(row["source_signal_id"], "V4R1-TEST")
        self.assertEqual(row["source_generation_id"], "SG-TEST")
        self.assertEqual(row["entry"], 0.01078)
        self.assertEqual(row["invalidation"], 0.0105347814)

    def test_post_entry_fields_are_never_exported(self):
        snapshot = self.snapshot()
        snapshot["outcome"] = {"highest_tp_hit": 10, "mfe_pct": 99.0}
        row = adapt_p4f(snapshot, producer_git_sha="abc123")
        encoded = json.dumps(row, sort_keys=True)
        for forbidden in ("outcome", "highest_tp_hit", "mfe_pct", "mae_pct", "settlement", "future_candles"):
            self.assertNotIn(f'"{forbidden}"', encoded)

    def test_non_causal_freeze_fails_closed(self):
        snapshot = self.snapshot()
        snapshot["outcome_fields_present_at_freeze"] = ["mfe_pct"]
        with self.assertRaisesRegex(RuntimeError, "P4F_OUTCOME_PRESENT_AT_FREEZE"):
            adapt_p4f(snapshot, producer_git_sha="abc123")

    def test_cutover_excludes_history_and_keeps_forward_signal_once(self):
        cutover = datetime(2026, 9, 9, 5, 52, 9, 803520, tzinfo=UTC)
        generated = datetime(2026, 9, 10, 13, 0, 0, tzinfo=UTC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = self.snapshot(signal_id="OLD", signal_at="2026-08-11T23:30:25+00:00")
            old["frozen_at"] = "2026-08-11T23:31:00+00:00"
            new = self.snapshot(signal_id="V4R1-dec3d2e2aa0f08b158")
            (root / "P4F-OLD.json").write_text(json.dumps(old), encoding="utf-8")
            (root / "P4F-NEW.json").write_text(json.dumps(new), encoding="utf-8")

            feed = build_feed(
                frozen_dir=root,
                cutover_at=cutover,
                producer_git_sha="abc123",
                generated_at=generated,
            )

        self.assertEqual(feed["historical_excluded_count"], 1)
        self.assertEqual(feed["source_signal_count"], 1)
        self.assertEqual(feed["rows"][0]["source_signal_id"], "V4R1-dec3d2e2aa0f08b158")
        self.assertEqual(feed["latest_signal_at"], "2026-09-10T02:34:59.999000Z")
        self.assertEqual(feed["cutover_at"], "2026-09-09T05:52:09.803520Z")

    def test_duplicate_source_identity_fails_closed(self):
        cutover = datetime(2026, 9, 9, 5, 52, 9, 803520, tzinfo=UTC)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            a = self.snapshot(signal_id="DUP")
            b = self.snapshot(signal_id="DUP")
            b["snapshot_id"] = "P4F-OTHER"
            (root / "P4F-A.json").write_text(json.dumps(a), encoding="utf-8")
            (root / "P4F-B.json").write_text(json.dumps(b), encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "DUPLICATE_SOURCE_SIGNAL_ID:DUP"):
                build_feed(
                    frozen_dir=root,
                    cutover_at=cutover,
                    producer_git_sha="abc123",
                    generated_at=datetime.now(UTC),
                )


if __name__ == "__main__":
    unittest.main()
