from __future__ import annotations

import unittest

from screener_v33.dynamic_target_ladder import build_dynamic_target_ladder


class DynamicTargetLadderV1Tests(unittest.TestCase):
    def record(self):
        return {
            "best_mode": "CONTINUATION_RECLAIM",
            "recent_impulse_phase": {"phase": "ACTIVE_CONTINUATION"},
            "canonical_signal": {
                "entry_reference": 1.0,
                "invalid_below": 0.96,
                "targets": [
                    {"price": 1.05, "source": "CORE_TP1"},
                    {"price": 1.12, "source": "CORE_TP2"},
                    {"price": 1.20, "source": "CORE_TP3"},
                ],
            },
            "support_resistance": {
                "by_timeframe": {
                    "4h": {
                        "zones": [
                            {"direction": "RESISTANCE", "state": "ACTIVE", "strength_score": 20, "bottom": 1.31, "top": 1.34},
                            {"direction": "RESISTANCE", "state": "ACTIVE", "strength_score": 15, "bottom": 1.55, "top": 1.58},
                        ]
                    }
                }
            },
        }

    def test_preserves_canonical_tp1(self):
        result = build_dynamic_target_ladder(self.record())
        self.assertTrue(result["valid"])
        self.assertEqual(result["targets"][0]["price"], 1.05)
        self.assertTrue(result["canonical_tp1_preserved"])

    def test_targets_are_strictly_ascending(self):
        result = build_dynamic_target_ladder(self.record())
        prices = [item["price"] for item in result["targets"]]
        self.assertTrue(all(a < b for a, b in zip(prices, prices[1:])))

    def test_maximum_ten_targets(self):
        result = build_dynamic_target_ladder(self.record(), max_targets=10)
        self.assertLessEqual(len(result["targets"]), 10)
        self.assertGreaterEqual(len(result["targets"]), 5)

    def test_structural_levels_precede_research_extension(self):
        result = build_dynamic_target_ladder(self.record())
        structural_prices = [item["price"] for item in result["targets"] if "STRUCTURAL" in item["kind"]]
        self.assertIn(1.31, structural_prices)
        self.assertIn(1.55, structural_prices)

    def test_non_continuation_does_not_force_ten_targets(self):
        record = self.record()
        record["best_mode"] = "RANGE"
        record["recent_impulse_phase"] = {"phase": "COOLDOWN"}
        result = build_dynamic_target_ladder(record)
        self.assertFalse(result["research_extension_used"])
        self.assertLess(result["target_count"], 10)

    def test_invalid_geometry_fails_closed(self):
        record = self.record()
        record["canonical_signal"]["invalid_below"] = 1.01
        result = build_dynamic_target_ladder(record)
        self.assertFalse(result["valid"])

    def test_missing_canonical_targets_fails_closed(self):
        record = self.record()
        record["canonical_signal"]["targets"] = []
        result = build_dynamic_target_ladder(record)
        self.assertFalse(result["valid"])


if __name__ == "__main__":
    unittest.main()
