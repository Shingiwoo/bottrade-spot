import copy
import json
import unittest
from research.bs_fast_target_room_reconciliation_r0 import evaluate

class TestOriginal4Coins(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("research/fixtures/bs_fast_target_room_t0_4coin_20261020.json") as f:
            cls.snapshots = {x["symbol"]:x for x in json.load(f)["snapshots"]}

    def test_original_source_preserved(self):
        for row in self.snapshots.values():
            v = evaluate(row)
            self.assertTrue(v["is_legacy_4pct_target_formula"])
            self.assertEqual(v["decision"], "OBSERVE_NO_READY_OR_TARGET_OVERRIDE")
            self.assertFalse(v["ready_mutation"])
            self.assertFalse(v["uses_future_outcome"])

    def test_gtc_barrier_and_ask_at_resistance(self):
        x = evaluate(self.snapshots["GTCUSDT"])
        self.assertTrue(x["tp1_beyond_first_barrier"])
        self.assertIn("ASK_ALREADY_AT_OR_IN_FIRST_RESISTANCE", x["flags"])
        self.assertIn("15M_LH_WITH_5M_HH_HL", x["flags"])

    def test_amp_room_from_quote_under_one_percent(self):
        x = evaluate(self.snapshots["AMPUSDT"])
        self.assertLess(x["known_resistance"]["room_ask_to_lower_pct"],1)

    def test_gmx_positive_control_not_blocked(self):
        x = evaluate(self.snapshots["GMXUSDT"])
        self.assertEqual(x["decision"],"OBSERVE_NO_READY_OR_TARGET_OVERRIDE")
        self.assertNotIn("15M_LH_WITH_5M_HH_HL", x["flags"])

    def test_edu_missing_is_unknown(self):
        x = evaluate(self.snapshots["EDUUSDT"])
        self.assertEqual(x["barrier_evidence"],"MISSING")
        self.assertIsNone(x["tp1_beyond_first_barrier"])

    def test_future_quote_rejected(self):
        x = dict(self.snapshots["GTCUSDT"])
        x["quote_at"] = "2026-10-15T19:34:00Z"
        with self.assertRaisesRegex(ValueError,"FUTURE_QUOTE"): evaluate(x)

    def test_future_zone_rejected(self):
        x = copy.deepcopy(self.snapshots["GTCUSDT"])
        x["nearest_resistance"]["available_at"] = "2026-10-15T19:34:00Z"
        with self.assertRaisesRegex(ValueError,"FUTURE_RESISTANCE"): evaluate(x)

    def test_bad_identity_rejected(self):
        x = dict(self.snapshots["GTCUSDT"]); x["plan_hash"]=""
        with self.assertRaisesRegex(ValueError,"EXACT_IDENTITY"): evaluate(x)

    def test_bad_stop_rejected(self):
        x = dict(self.snapshots["GTCUSDT"]); x["structural_stop"]=0.3
        with self.assertRaisesRegex(ValueError,"ORIGINAL_PLAN_GEOMETRY"): evaluate(x)

    def test_inverted_zone_rejected(self):
        x = copy.deepcopy(self.snapshots["GTCUSDT"]); x["nearest_resistance"]["bottom"]=0.3
        with self.assertRaisesRegex(ValueError,"ZONE_INVERTED"): evaluate(x)

if __name__=="__main__":unittest.main()
