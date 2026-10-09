"""Protect canonical action against observational timing advisory regression."""
from datetime import datetime, timezone
import unittest
from screener_v33.spot_v4.sonar_entry_decision_v1 import build_decision_snapshot

class TimingSonarIntegrationTests(unittest.TestCase):
    def test_ctsi_closed_fast_recheck_does_not_promote_buy(self):
        # Real 12:30 WIB closed-bar spot flow/RS; stage, risk and status simulated.
        raw = {
            'symbol':'CTSIUSDT', 'qualification_status':'WAIT_RETEST',
            'candidate_stage':'HEALTHY_CONTINUATION',
            'decision_snapshot':{
                'price_at_decision':0.03668, 'breakout_5m':True,
                'verified_closed_5m_at':'2026-10-09T05:30:00+00:00',
            },
            'relative_strength':{'rs_15m_vs_btc_pp':8.296064},
            'flow':{'taker_buy_ratio_5m_3bar':0.575358,'volume_ratio_5m':6.048296},
            'btc_context':{'verdict':'MIXED'},
            'support_resistance':{
                'inside_active_resistance':False,
                'nearest_resistance_room_pct':5.207,
                'fast_resistance_authority':{'state':'BREAKOUT_ACCEPTED'},
            },
            'target_feasibility':{
                'structural_risk_pct':2.9,'status':'STRUCTURALLY_FEASIBLE',
            },
        }
        when=datetime(2026,10,9,5,30,15,tzinfo=timezone.utc)
        snapshot,state,events=build_decision_snapshot(
            {'model':'FROZEN_TEST_INPUT','rows':[raw]},evaluated_at=when)
        row=snapshot['rows'][0]
        self.assertEqual(row['action'],'WAIT_RETEST')
        self.assertEqual(row['decision_lane'],'FRESH')
        self.assertEqual(row['trading_lane'],'FAST')
        self.assertEqual(row['timing_advisory_v22']['event'],'RECHECK_ENTRY_NOW')
        self.assertFalse(row['timing_advisory_v22']['canonical_ready'])
        self.assertFalse(row['actionable_entry_shadow'])
        self.assertEqual(row['decision_authority'],'NONE')
        self.assertEqual(len(events),1)
        self.assertFalse(row['paper_mutation'])
        self.assertFalse(row['telegram_mutation'])
        self.assertFalse(row['live_order_change'])

if __name__=='__main__':
    unittest.main()
