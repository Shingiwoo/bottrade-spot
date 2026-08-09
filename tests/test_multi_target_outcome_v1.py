from __future__ import annotations

import unittest
import pandas as pd

from screener_v33.multi_target_outcome import apply_ordered_trades, new_outcome_state, target_state_map


class MultiTargetOutcomeV1Tests(unittest.TestCase):
    def signal(self, count=5):
        return {
            "signal_id": "S1",
            "symbol": "TESTUSDT",
            "ready_at": "2026-08-08T00:00:00+00:00",
            "entry_reference": 1.0,
            "invalid_below": 0.95,
            "extended_targets": [
                {"level": i, "price": 1.0 + 0.05 * i, "source": f"TP{i}", "kind": "TEST"}
                for i in range(1, count + 1)
            ],
        }

    def trades(self, prices):
        return pd.DataFrame([
            {"agg_id": i + 1, "price": price, "time": pd.Timestamp("2026-08-08T00:00:00Z") + pd.to_timedelta(i + 1, unit="min")}
            for i, price in enumerate(prices)
        ])

    def test_hits_multiple_targets_in_one_trade(self):
        signal = self.signal(5)
        outcome = new_outcome_state(signal)
        updated = apply_ordered_trades(signal, outcome, self.trades([1.16]), now="2026-08-08T00:10:00Z")
        self.assertEqual(updated["highest_tp_hit"], 3)
        self.assertEqual(updated["targets"][0]["state"], "HIT")
        self.assertEqual(updated["targets"][2]["state"], "HIT")
        self.assertEqual(updated["targets"][3]["state"], "PENDING")

    def test_stop_after_tp3_invalidates_remaining(self):
        signal = self.signal(5)
        outcome = new_outcome_state(signal)
        updated = apply_ordered_trades(signal, outcome, self.trades([1.16, 0.94]), now="2026-08-08T00:10:00Z")
        self.assertEqual(updated["status"], "TERMINAL")
        self.assertEqual(updated["terminal_reason"], "STOP_INVALIDATION")
        self.assertEqual(updated["highest_tp_hit"], 3)
        self.assertEqual(updated["first_unreached_tp"], 4)
        self.assertEqual(updated["targets"][3]["state"], "INVALIDATED")

    def test_all_defined_targets_hit_terminal(self):
        signal = self.signal(3)
        outcome = new_outcome_state(signal)
        updated = apply_ordered_trades(signal, outcome, self.trades([1.20]), now="2026-08-08T00:10:00Z")
        self.assertEqual(updated["status"], "TERMINAL")
        self.assertEqual(updated["terminal_reason"], "ALL_DEFINED_TARGETS_HIT")
        self.assertEqual(updated["highest_tp_hit"], 3)
        self.assertIsNone(updated["first_unreached_tp"])

    def test_active_pending_not_failed(self):
        signal = self.signal(5)
        outcome = new_outcome_state(signal)
        updated = apply_ordered_trades(signal, outcome, self.trades([1.03]), now="2026-08-08T00:10:00Z")
        self.assertEqual(updated["status"], "ACTIVE")
        self.assertTrue(all(item["state"] == "PENDING" for item in updated["targets"]))
        self.assertIsNone(updated["first_unreached_tp"])

    def test_expiry_marks_unreached_at_close(self):
        signal = self.signal(5)
        outcome = new_outcome_state(signal)
        updated = apply_ordered_trades(signal, outcome, self.trades([1.06]), now="2026-08-09T00:00:01Z", max_hold_hours=24)
        self.assertEqual(updated["status"], "TERMINAL")
        self.assertEqual(updated["highest_tp_hit"], 1)
        self.assertEqual(updated["first_unreached_tp"], 2)
        self.assertEqual(updated["targets"][1]["state"], "UNREACHED_AT_CLOSE")

    def test_mfe_mae_recorded(self):
        signal = self.signal(5)
        outcome = new_outcome_state(signal)
        updated = apply_ordered_trades(signal, outcome, self.trades([0.98, 1.10]), now="2026-08-08T00:10:00Z")
        self.assertAlmostEqual(updated["mae_pct"], -2.0, places=5)
        self.assertAlmostEqual(updated["mfe_pct"], 10.0, places=5)

    def test_incremental_agg_id_dedupe(self):
        signal = self.signal(5)
        outcome = new_outcome_state(signal)
        first = apply_ordered_trades(signal, outcome, self.trades([1.06]), now="2026-08-08T00:10:00Z")
        second = apply_ordered_trades(signal, first, self.trades([1.06, 1.11]), now="2026-08-08T00:20:00Z")
        self.assertEqual(second["highest_tp_hit"], 2)
        self.assertEqual(second["tp_hit_count"], 2)

    def test_target_state_map_not_defined(self):
        signal = self.signal(3)
        outcome = new_outcome_state(signal)
        mapped = target_state_map(outcome)
        self.assertEqual(mapped["tp3"], "PENDING")
        self.assertEqual(mapped["tp4"], "NOT_DEFINED")
        self.assertEqual(mapped["tp10"], "NOT_DEFINED")


if __name__ == "__main__":
    unittest.main()
