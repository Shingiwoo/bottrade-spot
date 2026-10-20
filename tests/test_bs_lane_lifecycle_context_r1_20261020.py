import copy,json,unittest
from research.bs_lane_lifecycle_context_r1 import evaluate,LANES
class T(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  with open("research/fixtures/bs_lane_lifecycle_4coin_t0_20261020.json",encoding="utf-8") as fixture:
   cls.rows={x["symbol"]:x for x in json.load(fixture)["signals"]}
 def rec(self,s,tf,btc=False,evt=None):
  r={"symbol":"BTCUSDT" if btc else s["symbol"],"market_context_id":s["plan"]["market_context"]["market_context_id"],
     "timeframe":tf,"source_version":"TEST_SYNTHETIC","closed_bar_at":"2026-10-15T19:29:59Z",
     "observed_at":"2026-10-15T19:30:00Z","regime":"BEARISH" if btc else "HORIZONTAL_RANGE",
     "phase":"BASE_FORMATION","price_location":"RANGE_LOW","zone_type":"DEMAND"}
  if not btc:r["generation_id"]=s["generation_id"]
  if evt is not None:r["micro_reversal_event"]=evt;r["event_id"]="SYNTHETIC_EVENT"
  return r
 def test_four_original_readonly(self):
  for s in self.rows.values():
   a=evaluate(s);self.assertFalse(a["ready_mutation"]);self.assertFalse(a["lane_lifecycle_complete"])
   self.assertEqual(a["suggested_entry"],"NONE_RESEARCH_ONLY");self.assertEqual(a["relative_strength"]["forward_rs"],"NOT_KNOWN_AT_T0")
 def test_gtc_parent_child(self):
  a=evaluate(self.rows["GTCUSDT"])
  self.assertIn("15M_LH_5M_HH_IS_NOT_PARENT_BOS",a["flags"])
  self.assertLess(a["relative_strength"]["pp"]["15m"],0)
  self.assertGreater(a["relative_strength"]["pp"]["1h"],0)
 def test_gmx_positive_not_btc_reversal(self):
  a=evaluate(self.rows["GMXUSDT"])
  self.assertIn("BTC_POSITIVE_5M_RETURN_NOT_REVERSAL_PROOF",a["flags"])
  self.assertIsNone(a["btc"]["htf_regime_bearish"])
 def test_edu_unknown_resistance(self):
  self.assertIn("RESISTANCE_UNKNOWN_NOT_CLEAR",evaluate(self.rows["EDUUSDT"])["flags"])
 def test_micro_unknown_3m_not_fabricated(self):
  self.assertEqual(evaluate(self.rows["GTCUSDT"])["btc"]["micro_unknown"],["1m","3m","5m"])
 def test_orthogonal_regime_base_demand(self):
  s=self.rows["GTCUSDT"]
  a=evaluate(s,coin_timeframes={t:self.rec(s,t) for t in LANES["FAST"]})
  self.assertTrue(a["lane_lifecycle_complete"])
  self.assertEqual(a["coin_timeframes"]["15m"]["zone_type"],"DEMAND")
  self.assertEqual(a["coin_timeframes"]["15m"]["phase"],"BASE_FORMATION")
 def test_synthetic_btc_htf_down_micro_up_no_signal(self):
  s=self.rows["GTCUSDT"];a=evaluate(s,btc_timeframes={t:self.rec(s,t,btc=True,evt="REBOUND_CONFIRMED" if t in ("1m","5m") else None) for t in ("1h","4h","1m","5m")})
  self.assertTrue(a["btc"]["htf_regime_bearish"])
  self.assertIn("BTC_HTF_BEARISH_MICRO_REBOUND_REPORTED",a["flags"])
  self.assertEqual(a["btc"]["micro_unknown"],["3m"]);self.assertEqual(a["suggested_entry"],"NONE_RESEARCH_ONLY")
 def test_future_coin_rejected(self):
  s=self.rows["GTCUSDT"];r=self.rec(s,"15m");r["observed_at"]="2026-10-15T19:40:00Z"
  with self.assertRaisesRegex(ValueError,"FUTURE"):evaluate(s,coin_timeframes={"15m":r})
 def test_future_btc_rejected(self):
  s=self.rows["GTCUSDT"];r=self.rec(s,"5m",True,"REBOUND_CONFIRMED");r["observed_at"]="2026-10-15T19:40:00Z"
  with self.assertRaisesRegex(ValueError,"FUTURE"):evaluate(s,btc_timeframes={"5m":r})
 def test_wrong_generation(self):
  s=self.rows["GTCUSDT"];r=self.rec(s,"15m");r["generation_id"]="other"
  with self.assertRaisesRegex(ValueError,"GENERATION"):evaluate(s,coin_timeframes={"15m":r})
 def test_wrong_market_context(self):
  s=self.rows["GTCUSDT"];r=self.rec(s,"1m",True);r["market_context_id"]="other"
  with self.assertRaisesRegex(ValueError,"MARKET_CONTEXT"):evaluate(s,btc_timeframes={"1m":r})
 def test_missing_micro_event_id(self):
  s=self.rows["GTCUSDT"];r=self.rec(s,"1m",True,"REBOUND_CONFIRMED");r.pop("event_id")
  with self.assertRaisesRegex(ValueError,"BTC_MICRO_EVENT"):evaluate(s,btc_timeframes={"1m":r})
 def test_rs_future_rejected(self):
  s=copy.deepcopy(self.rows["GTCUSDT"]);s["plan"]["market_context"]["relative_strength"]["coin_closed_bar_cutoff_at"]="2026-10-15T19:50:00Z"
  with self.assertRaisesRegex(ValueError,"FUTURE_SOURCE"):evaluate(s)
 def test_corrupt_buyer_unavailable(self):
  s=copy.deepcopy(self.rows["GTCUSDT"]);s["plan"]["qualification"]["momentum_flow_gate"]["flow"]["source"]="UNVERIFIED"
  self.assertFalse(evaluate(s)["buyer_participation"]["available"])
 def test_lane_map(self):
  self.assertEqual(LANES["FAST"],("15m","5m","1m"))
  self.assertEqual(LANES["MEDIUM"],("4h","1h","15m"))
  self.assertEqual(LANES["SWING"],("1w","1d","4h"))
 if __name__=="__main__":unittest.main()
