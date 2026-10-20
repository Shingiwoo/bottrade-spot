import copy, json, unittest
from research.bs_lifecycle_s6_s7_bridge_r2 import evaluate, S6, S7

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open("research/fixtures/bs_lane_lifecycle_4coin_t0_20261020.json") as f:
            cls.rows={r["symbol"]:r for r in json.load(f)["signals"]}

    def sample(self, name="GTCUSDT"):
        s=self.rows[name]
        safe={k:False for k in ("ready_mutation","paper_mutation","telegram_mutation","be_mutation","live_order_change")}
        a={"model":S6,"authority":"RESEARCH_ONLY","symbol":name,"generation_id":s["generation_id"],
           "decision_cutoff":"2026-10-15T19:29:59Z","timeframe":"15m","primary_regime":"HORIZONTAL_RANGE",
           "global_market_regime_evaluated":False,"profile":{"profile_id":"EXPERIMENTAL_TEST"},
           "source_versions":["SYNTHETIC_CLOSED_15M"],
           "preregistration":"SYNTHETIC_EXPERIMENT_ONLY_NOT_CALIBRATED_FOR_PRODUCTION",
           "evidence":{"touch_count":6},"safety":safe}
        b={"model":S7,"authority":"RESEARCH_ONLY","symbol":name,"generation_id":s["generation_id"],
           "decision_cutoff":"2026-10-15T19:29:59Z","lane":"FAST","price_source_tf":"5m",
           "price_closed_at":"2026-10-15T19:29:59Z","structure_regime":"HORIZONTAL_RANGE",
           "location":"MID_RANGE","research_status":"WAIT_SOURCE_EVIDENCE_RESEARCH_ONLY",
           "parent_thesis":"INTACT","latest_child_failed":False,"causal_events":[],
           "stop_or_tp_mutation":False,"global_macro_evaluated":False,"safety":dict(safe)}
        return s,a,b

    def test_real_four_original_readonly(self):
        for x in self.rows.values():
            original=copy.deepcopy(x);v=evaluate(x)
            self.assertEqual(x,original)
            self.assertEqual(v["authority"],"RESEARCH_ONLY")
            self.assertFalse(v["ready_mutation"])
            self.assertFalse(v["lane_lifecycle_complete"])

    def test_joins_regime_and_location_not_base_demand(self):
        s,a,b=self.sample();v=evaluate(s,s6=a,s7=b)
        self.assertEqual(v["coin_timeframes"]["15m"]["regime"],"HORIZONTAL_RANGE")
        self.assertEqual(v["coin_timeframes"]["5m"]["price_location"],"MID_RANGE")
        self.assertEqual(v["coin_timeframes"]["15m"]["phase"],"UNKNOWN")
        self.assertEqual(v["coin_timeframes"]["5m"]["zone_type"],"UNKNOWN")
        self.assertIn("RANGE_OR_COMPRESSION_MIDRANGE_OBSERVATION",v["flags"])

    def test_s7_without_s6(self):
        s,a,b=self.sample()
        with self.assertRaisesRegex(ValueError,"WITHOUT_S6"):evaluate(s,s7=b)
    def test_future_s6(self):
        s,a,b=self.sample();a["decision_cutoff"]="2026-10-15T19:50:00Z"
        with self.assertRaisesRegex(ValueError,"FUTURE"):evaluate(s,s6=a)
    def test_future_s7(self):
        s,a,b=self.sample();b["decision_cutoff"]="2026-10-15T19:50:00Z"
        with self.assertRaisesRegex(ValueError,"FUTURE"):evaluate(s,s6=a,s7=b)
    def test_cross_generation(self):
        s,a,b=self.sample();b["generation_id"]="DIFFERENT"
        with self.assertRaisesRegex(ValueError,"GENERATION"):evaluate(s,s6=a,s7=b)
    def test_model_authority(self):
        s,a,b=self.sample();a["authority"]="CANONICAL_ACTIVE"
        with self.assertRaisesRegex(ValueError,"RESEARCH_AUTHORITY"):evaluate(s,s6=a)
    def test_regime_mismatch(self):
        s,a,b=self.sample();b["structure_regime"]="ASCENDING_CHANNEL"
        with self.assertRaisesRegex(ValueError,"REGIME_MISMATCH"):evaluate(s,s6=a,s7=b)
    def test_s7_after_future_s6(self):
        s,a,b=self.sample();a["decision_cutoff"]="2026-10-15T19:31:00Z"
        with self.assertRaisesRegex(ValueError,"BEFORE_S6"):evaluate(s,s6=a,s7=b)
    def test_unclosed_s7_price(self):
        s,a,b=self.sample();b["price_closed_at"]="2026-10-15T19:30:01Z"
        with self.assertRaisesRegex(ValueError,"UNCLOSED_PRICE"):evaluate(s,s6=a,s7=b)
    def test_unclosed_event(self):
        s,a,b=self.sample();b["causal_events"]=[{"source_version":"SYNTH","source_tf":"5m",
            "candle_close_at":"2026-10-15T19:30:00Z","observed_at":"2026-10-15T19:29:59Z"}]
        with self.assertRaisesRegex(ValueError,"FUTURE_EVENT"):evaluate(s,s6=a,s7=b)
    def test_broken_safety(self):
        s,a,b=self.sample();b["safety"]["ready_mutation"]=True
        with self.assertRaisesRegex(ValueError,"SAFETY"):evaluate(s,s6=a,s7=b)
    def test_missing_candle_versions_rejected(self):
        s,a,b=self.sample();a["source_versions"]=[]
        with self.assertRaisesRegex(ValueError,"SOURCE_VERSIONS"):evaluate(s,s6=a)
    def test_promoted_profile_claim_rejected(self):
        s,a,b=self.sample();a["preregistration"]="CANONICAL_ACTIVE"
        with self.assertRaisesRegex(ValueError,"PREREG_EXPERIMENT"):evaluate(s,s6=a)
    def test_parent_failure_no_ready_mutation(self):
        s,a,b=self.sample();b["research_status"]="PARENT_INVALID_OBSERVATION_ONLY";b["parent_thesis"]="INVALIDATED_AS_OF_CLOSED_CHILD"
        out=evaluate(s,s6=a,s7=b)
        self.assertEqual(out["signal_revalidation"],"RECHECK_RECOMMENDED_RESEARCH_ONLY")
        self.assertTrue(out["signal_unchanged"])
    def test_child_failure_keeps_parent(self):
        s,a,b=self.sample();b["research_status"]="EXECUTION_FAILED_WAIT_REENTRY";b["latest_child_failed"]=True
        out=evaluate(s,s6=a,s7=b)
        self.assertEqual(out["s6_s7_evidence"]["s7"]["parent_thesis"],"INTACT")
    def test_gmx_positive_control(self):
        self.assertEqual(evaluate(self.rows["GMXUSDT"])["suggested_entry"],"NONE_RESEARCH_ONLY")
if __name__=="__main__":unittest.main()
