from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


arb = load_module("spot_v4_strategy_matrix_promotion_arbitrator_v2", ROOT / "research" / "spot_v4_strategy_matrix_promotion_arbitrator_v2.py")


class ArbitratorV2Tests(unittest.TestCase):
    def test_pundix_overlap_resolves_to_medium_momentum(self):
        verdict = arb.arbitrate([
            "MEDIUM_MOMENTUM",
            "MEDIUM_TREND_FOLLOWING",
            "SWING_MOMENTUM",
        ])
        self.assertTrue(verdict["promotable"])
        self.assertEqual(verdict["primary_cell"], "MEDIUM_MOMENTUM")
        self.assertEqual(verdict["primary_lane"], "MEDIUM")
        self.assertEqual(verdict["primary_strategy"], "MOMENTUM")
        self.assertEqual(verdict["conflict_state"], "NONE")
        self.assertTrue(verdict["compatible_overlap"])
        self.assertEqual(verdict["arbitration_reason"], "STATIC_PRIORITY_WITHIN_COMPATIBLE_PROMOTABLE_OVERLAP")

    def test_same_family_multiple_lanes_uses_static_priority(self):
        verdict = arb.arbitrate(["SWING_MOMENTUM", "FAST_MOMENTUM", "MEDIUM_MOMENTUM"])
        self.assertEqual(verdict["primary_cell"], "FAST_MOMENTUM")
        self.assertEqual(verdict["priority_rank"], 10)

    def test_kernel_pullbacks_remain_not_promotable(self):
        verdict = arb.arbitrate(["FAST_PULLBACK", "MEDIUM_PULLBACK"])
        self.assertFalse(verdict["promotable"])
        self.assertEqual(verdict["conflict_state"], "NO_PROMOTABLE_MATCH")
        self.assertEqual(verdict["promotable_matches"], [])

    def test_unknown_cell_fails_closed(self):
        verdict = arb.arbitrate(["MEDIUM_MOMENTUM", "FAST_UNKNOWN"])
        self.assertFalse(verdict["promotable"])
        self.assertEqual(verdict["conflict_state"], "UNKNOWN_CELL_CONFLICT")

    def test_genuine_incompatible_family_fails_closed(self):
        old_status = arb.CELL_STATUS.get("FAST_BREAKOUT")
        old_priority = arb.CELL_PRIORITY.get("FAST_BREAKOUT")
        try:
            arb.CELL_STATUS["FAST_BREAKOUT"] = arb.PROMOTION_CANDIDATE
            arb.CELL_PRIORITY["FAST_BREAKOUT"] = 5
            verdict = arb.arbitrate(["FAST_BREAKOUT", "FAST_MOMENTUM"])
            self.assertFalse(verdict["promotable"])
            self.assertEqual(verdict["conflict_state"], "STRATEGY_CONFLICT_SHADOW")
            self.assertEqual(verdict["arbitration_reason"], "GENUINE_INCOMPATIBLE_PROMOTABLE_STRATEGY_FAMILIES")
        finally:
            arb.CELL_STATUS["FAST_BREAKOUT"] = old_status
            if old_priority is None:
                arb.CELL_PRIORITY.pop("FAST_BREAKOUT", None)
            else:
                arb.CELL_PRIORITY["FAST_BREAKOUT"] = old_priority

    def test_promotable_without_priority_fails_closed(self):
        old_status = arb.CELL_STATUS.get("SWING_TREND_FOLLOWING")
        try:
            arb.CELL_STATUS["SWING_TREND_FOLLOWING"] = arb.PROMOTION_CANDIDATE
            verdict = arb.arbitrate(["SWING_TREND_FOLLOWING"])
            self.assertFalse(verdict["promotable"])
            self.assertEqual(verdict["conflict_state"], "OWNER_POLICY_COVERAGE_GAP")
        finally:
            arb.CELL_STATUS["SWING_TREND_FOLLOWING"] = old_status

    def test_single_promotable_is_unchanged(self):
        verdict = arb.arbitrate(["MEDIUM_MOMENTUM", "FAST_PULLBACK"])
        self.assertTrue(verdict["promotable"])
        self.assertEqual(verdict["primary_cell"], "MEDIUM_MOMENTUM")
        self.assertEqual(verdict["arbitration_reason"], "SINGLE_UNCONFLICTED_PROMOTION_CANDIDATE")

    def test_build_snapshot_keeps_registry_unchanged_and_outcome_blind(self):
        source = {
            "model": arb.SOURCE_MODEL,
            "schema_version": arb.SOURCE_SCHEMA_VERSION,
            "execution_effect": "NONE",
            "production_mutation": False,
            "strategy_mutation": False,
            "ready_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "selection_uses_outcome": False,
            "outcome_selection_feedback": "FORBIDDEN",
            "observed_at": "2026-09-12T03:00:00Z",
            "active_matches": [{
                "detection_id": "DET-x",
                "symbol": "PUNDIXUSDT",
                "detection_at": "2026-09-12T02:59:00Z",
                "matched_cells": ["MEDIUM_MOMENTUM", "MEDIUM_TREND_FOLLOWING", "SWING_MOMENTUM"],
                "mfe_pct": 999,
                "mae_pct": -999,
            }],
        }
        snapshot = arb.build_snapshot(source)
        self.assertEqual(snapshot["integrity"], "PASS")
        self.assertFalse(snapshot["registry_mutated_by_v2"])
        self.assertFalse(snapshot["outcome_used_for_arbitration"])
        self.assertEqual(snapshot["routes"][0]["primary_cell"], "MEDIUM_MOMENTUM")


if __name__ == "__main__":
    unittest.main()
