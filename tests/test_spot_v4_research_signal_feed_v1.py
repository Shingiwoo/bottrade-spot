from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.spot_v4_research_signal_feed_v1 import (
    MODEL,
    SOURCE_MODEL,
    adapt_research_signal,
    build_feed,
    main,
)


class SpotV4ResearchSignalFeedV1Tests(unittest.TestCase):
    def research_signal(self):
        return {
            "model": SOURCE_MODEL,
            "schema_version": "1.0.0",
            "signal_id": "SIG-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "lane": "MEDIUM",
            "best_mode": "CONTINUATION_RECLAIM",
            "ready_at": "2026-09-09T00:00:00+00:00",
            "entry_reference": 1.0,
            "entry_zone": [0.995, 1.005],
            "invalid_below": 0.95,
            "extended_targets": [
                {"price": 1.05, "source": "CORE_TP1"},
                {"price": 1.12, "source": "RESEARCH_EXTENSION"},
            ],
            "target_count": 2,
            "target_ladder_model": "DYNAMIC_TARGET_LADDER_V1",
            "canonical_tp1_preserved": True,
            "research_extension_used": True,
            "risk_pct": 5.0,
            "trigger_timeframe": "15m",
            "trigger_closed_at": "2026-09-09T00:00:00+00:00",
            "plan_generation_id": "GEN-1",
            "episode_id": "EP-1",
            "source_signal_snapshot": {
                "signal_id": "SIG-1",
                "post_entry_accidental_field": "MUST_NOT_LEAK",
            },
            "outcome": {
                "status": "TERMINAL",
                "terminal_reason": "TP2",
                "highest_tp_hit": 2,
                "mfe_pct": 20.0,
                "mae_pct": -2.0,
            },
        }

    def test_exports_simulation_only_research_envelope(self):
        row, reason = adapt_research_signal(self.research_signal())
        self.assertIsNone(reason)
        self.assertIsNotNone(row)
        assert row is not None
        self.assertEqual(row["adapter_model"], MODEL)
        self.assertEqual(row["signal_plane"], "RESEARCH")
        self.assertEqual(row["signal_eligibility"], "RESEARCH")
        self.assertEqual(row["execution_mode_eligibility"], ["SIMULATE"])
        self.assertEqual(row["execution_effect"], "NONE")
        self.assertFalse(row["canonical_execution_eligible"])
        self.assertEqual(row["signal_id"], "RESEARCH::SIG-1")
        self.assertEqual(row["source_signal_id"], "SIG-1")
        self.assertEqual(row["generation_id"], "GEN-1")
        self.assertEqual(row["targets"][0]["price"], 1.05)

    def test_post_entry_outcome_and_broad_snapshot_never_leak(self):
        row, _ = adapt_research_signal(self.research_signal())
        assert row is not None
        encoded = json.dumps(row, sort_keys=True)
        self.assertNotIn('"outcome"', encoded)
        self.assertNotIn('"terminal_reason"', encoded)
        self.assertNotIn('"highest_tp_hit"', encoded)
        self.assertNotIn('"mfe_pct"', encoded)
        self.assertNotIn('"mae_pct"', encoded)
        self.assertNotIn("post_entry_accidental_field", encoded)
        self.assertNotIn("source_signal_snapshot", row)

    def test_incomplete_geometry_is_rejected_fail_closed(self):
        signal = self.research_signal()
        signal["entry_zone"] = None
        row, reason = adapt_research_signal(signal)
        self.assertIsNone(row)
        self.assertEqual(reason, "ENTRY_ZONE_REQUIRED")

    def test_build_feed_rejects_wrong_source_model(self):
        with self.assertRaisesRegex(RuntimeError, "RESEARCH_STATE_MODEL_MISMATCH"):
            build_feed({"model": "WRONG", "signals": {}})

    def test_build_feed_is_deterministic_and_keeps_canonical_plane_untouched(self):
        first = self.research_signal()
        second = self.research_signal()
        second["signal_id"] = "SIG-2"
        second["symbol"] = "SECONDUSDT"
        second["ready_at"] = "2026-09-09T00:01:00+00:00"
        second["plan_generation_id"] = "GEN-2"
        payload = {
            "model": SOURCE_MODEL,
            "schema_version": "1.0.0",
            "signals": {"SIG-2": second, "SIG-1": first},
        }
        report = build_feed(payload)
        self.assertEqual(report["signal_plane"], "RESEARCH")
        self.assertEqual(report["execution_effect"], "NONE")
        self.assertEqual(report["execution_mode_eligibility"], ["SIMULATE"])
        self.assertEqual(report["canonical_ready_feed_mutation"], "NO")
        self.assertEqual(report["production_gate_change"], "NO")
        self.assertEqual(
            [row["source_signal_id"] for row in report["rows"]],
            ["SIG-1", "SIG-2"],
        )

    def test_cli_without_summary_out_writes_only_feed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            output = root / "research_signal_feed.json"
            state.write_text(
                json.dumps(
                    {
                        "model": SOURCE_MODEL,
                        "schema_version": "1.0.0",
                        "signals": {"SIG-1": self.research_signal()},
                    }
                ),
                encoding="utf-8",
            )
            with patch(
                "sys.argv",
                [
                    "spot_v4_research_signal_feed_v1.py",
                    "--paper-state",
                    str(state),
                    "--output",
                    str(output),
                ],
            ):
                self.assertEqual(main(), 0)
            self.assertTrue(output.is_file())
            rows = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["signal_id"], "RESEARCH::SIG-1")


if __name__ == "__main__":
    unittest.main()
