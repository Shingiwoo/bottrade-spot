"""P0/P2-A: discovery priority must not imply exact current READY."""
from __future__ import annotations

import unittest

from spot_v4_web.candidate_reconciliation import _operational_explanation
from spot_v4_web.comparative_selection import compare_current_candidates


class CandidateReadyExplanationTests(unittest.TestCase):
    def setUp(self):
        self.input = {
            "source_membership": ["PURE_BS", "EARLY_EVIDENCE"],
            "fast_strength_state": "EARLY_ARMED",
            "current_blockers": [],
            "current_blocker": None,
        }

    def test_unverified_priority_never_claims_trade_ready(self):
        got = _operational_explanation(
            self.input, "PRIORITY_NOW", exact_ready_identity=False)
        self.assertIn("belum terverifikasi", got["why"]["text"])
        self.assertNotIn("Canonical READY aktif", got["why"]["text"])
        self.assertEqual(got["blocker"]["code"], "CURRENT_READY_IDENTITY_UNVERIFIED")
        self.assertEqual(got["next"]["condition"], "WAIT_EXACT_CURRENT_READY")
        self.assertEqual(got["decision_authority"], "NONE")
        self.assertEqual(got["execution_effect"], "NONE")

    def test_verified_ready_keeps_existing_action(self):
        got = _operational_explanation(
            self.input, "PRIORITY_NOW", exact_ready_identity=True)
        self.assertIn("Canonical READY aktif", got["why"]["text"])
        self.assertIsNone(got["blocker"]["code"])
        self.assertEqual(got["next"]["condition"], "FOLLOW_CURRENT_READY_PLAN")

    def test_near_entry_explanation_unchanged(self):
        got = _operational_explanation(
            self.input, "NEAR_ENTRY", exact_ready_identity=False)
        self.assertIn("retest / requalification", got["why"]["text"])

    def test_comparative_never_promotes_unverified_discovery(self):
        explanation = _operational_explanation(
            self.input, "PRIORITY_NOW", exact_ready_identity=False)
        candidate = {
            "symbol": "CVXUSDT",
            "opportunity_id": "UO-fixture",
            "episode_index": 2,
            "identity_quality": "EXACT_OPPORTUNITY",
            "source_membership": ["PURE_BS", "EARLY_EVIDENCE"],
            "canonical_ready": True,
            "current_ready_identity_source": None,
            "current_plan_available": True,
            "generation_id": "UG-fixture",
            "signal_id": None,
            "plan_hash": None,
            "canonical_lane_source": "CURRENT_BS_EXACT_GENERATION",
            "canonical_lane": "FAST",
            "included_in_primary_4": True,
            "primary4_slot": 1,
            "current_disposition": "PRIORITY_NOW",
            "operational_explanation": explanation,
        }
        got = compare_current_candidates(
            [candidate], evaluated_at="2026-10-20T10:00:00Z")
        row = got["primary4_compared"][0]
        self.assertFalse(row["canonical_ready_identity_verified"])
        self.assertEqual(row["blocker_bs"], "CURRENT_READY_IDENTITY_UNVERIFIED")
        self.assertEqual(row["next_bs"], "WAIT_EXACT_CURRENT_READY")
        self.assertNotIn("READY aktif", row["why_bs"])
        self.assertFalse(row["entry_plan_authorized"])
        self.assertIsNone(got["best_coin_now"])
        self.assertTrue(got["primary4_discovery_not_trade_ranking"])


if __name__ == "__main__":
    unittest.main()
