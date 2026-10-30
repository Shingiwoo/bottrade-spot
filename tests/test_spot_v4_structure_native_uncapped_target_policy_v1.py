"""Regression: BS TP follows causal structural line evidence and PAPER keeps every level."""
import datetime
import unittest

from screener_v33.spot_v4.final_target_exit_plan_research_v1 import _qualified_structural_line_targets
from screener_v33.spot_v4.canonical_signal_dev_paper_v1 import evaluate_execution_geometry, validate_ready_row
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import _targets


class StructuralTargetsNoCapTest(unittest.TestCase):
    def setUp(self):
        self.now = datetime.datetime(2026, 10, 22, 0, 0, tzinfo=datetime.timezone.utc)

    def test_evidence_more_than_ten_distinct_levels_without_lane_cap(self):
        evidence = {"causal_identity_verified": True, "evidence_as_of": "2026-10-21T22:00:00Z", "structural_targets": [
            {"price": 110 + i, "known_at": "2026-10-21T20:00:00Z", "timeframe": "1h"}
            for i in range(16)
        ]}
        targets = _qualified_structural_line_targets(
            {}, evidence, entry=100, invalid=98, tick_size=0.01, evaluated_at=self.now,
        )
        self.assertEqual(len(targets), 16)
        self.assertEqual([p["level"] for p in targets], list(range(1, 17)))
        self.assertEqual(targets[0]["price"], 110)
        self.assertEqual(targets[-1]["price"], 125)

    def test_zone_bottom_base_top_are_real_targets_below_four_percent(self):
        row = {"entry_support_resistance_geometry": {
            "available": True, "causal_boundary_verified": True,
            "market_data_as_of": "2026-10-21T23:00:00Z",
            "nearest_resistance": {
                "direction": "RESISTANCE", "state": "ACTIVE",
                "available_at": "2026-10-21T22:00:00Z",
                "bottom": 101.0, "base_price": 102.0, "top": 103.0,
                "timeframe": "15m", "zone_id": "causal-zone",
            },
        }}
        targets = _qualified_structural_line_targets(
            row, None, entry=100, invalid=98, tick_size=0.01, evaluated_at=self.now,
        )
        self.assertEqual([x["price"] for x in targets], [101, 102, 103])
        self.assertEqual(targets[0]["return_pct"], 1.0)
        self.assertTrue(all(x["kind"] == "STRUCTURAL" for x in targets))

    def test_future_zone_and_unavailable_evidence_ignored(self):
        row = {"entry_support_resistance_geometry": {
            "available": True, "causal_boundary_verified": True,
            "market_data_as_of": "2026-10-22T04:00:00Z",
            "nearest_resistance": {"direction": "RESISTANCE", "state": "ACTIVE",
                                   "available_at": "2026-10-21T22:00:00Z",
                                   "bottom": 101},
        }}
        evidence = {"causal_identity_verified": True, "evidence_as_of": "2026-10-21T22:00:00Z", "structural_targets": [{"price": 105, "known_at": "2026-10-22T04:00:00Z"}]}
        self.assertEqual(_qualified_structural_line_targets(
            row, evidence, entry=100, invalid=98, tick_size=0.01, evaluated_at=self.now,
        ), [])

    def test_price_tick_floor_and_dedup(self):
        evidence = {"causal_identity_verified": True, "evidence_as_of": "2026-10-21T22:00:00Z", "structural_targets": [
            {"price": x, "known_at": "2026-10-21T22:00:00Z"} for x in (101.008, 101.009, 102.000)
        ]}
        got = _qualified_structural_line_targets(
            {}, evidence, entry=100, invalid=98, tick_size=.01, evaluated_at=self.now,
        )
        self.assertEqual([x["price"] for x in got], [101, 102])


class PaperUsesLineNotFourPercentTest(unittest.TestCase):
    def test_wld_structural_target_passes_when_net_after_two_market_fees_exceeds_one_percent(self):
        out = evaluate_execution_geometry(
            execution_price=.5812, entry_reference=.5773, invalid_below=.5726761,
            targets=[{"price": .6004}],
        )
        self.assertTrue(out["passed"], out["reasons"])
        self.assertAlmostEqual(out["gross_tp1_return_pct"], 3.30350997935307, places=5)
        self.assertAlmostEqual(out["net_tp1_return_pct"], 3.100206469373712, places=5)
        self.assertEqual(out["minimum_tp1_edge_pct"], 0.0)
        self.assertEqual(out["minimum_tp1_rr"], 0.0)
        self.assertEqual(out["minimum_net_tp1_return_pct"], 1.0)
        self.assertTrue(out["acceptance_checks"]["TP1_NET_OK"])

    def test_target_consumed_still_rejected(self):
        out = evaluate_execution_geometry(
            execution_price=102, entry_reference=100, invalid_below=98,
            targets=[{"price": 101}],
        )
        self.assertFalse(out["passed"])
        self.assertIn("EXECUTION_TP1_CONSUMED", out["reasons"])

    def test_old_fixed_four_percent_ready_plan_is_quarantined(self):
        row = {"plan": {"targets": [
            {"level": 1, "price": 104.0, "source": "MAX_4PCT_OR_2R_THEN_TICK_CEIL"}
        ]}}
        _, reasons = validate_ready_row(row)
        self.assertIn("LEGACY_SYNTHETIC_TP_PLAN_NOT_ELIGIBLE", reasons)
        row["plan"]["targets"][0] = {
            "level": 1, "price": 101.0,
            "source": "CAUSAL_RESISTANCE_ZONE_BOTTOM", "kind": "STRUCTURAL",
        }
        _, new_reasons = validate_ready_row(row)
        self.assertNotIn("LEGACY_SYNTHETIC_TP_PLAN_NOT_ELIGIBLE", new_reasons)

    def test_all_targets_reach_telegram_lifecycle(self):
        given = [{"level": i, "price": 100 + i} for i in range(1, 21)]
        self.assertEqual(_targets({"targets": given}), given)


if __name__ == "__main__":
    unittest.main()
