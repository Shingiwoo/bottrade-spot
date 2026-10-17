"""Causal, adversarial fixtures: no retrospective entry and no BUY authority."""
import unittest
from screener_v33.spot_v4.timing_recheck_advisory_v22 import timing_recheck

NOW = '2026-10-09T05:30:15Z'  # 12.30.15 WIB, after 12.25-12.30 5M bar closed
CLOSED = '2026-10-09T05:30:00Z'


def ctsi(**overrides):
    x = {
        # Spot closed-bar flow/RS values from Binance as of 12:30 WIB.
        # Status/stage/risk/room-authority fields are synthetic for rule isolation.
        'symbol': 'CTSIUSDT', 'qualification_status': 'WAIT_RETEST',
        'candidate_stage': 'HEALTHY_CONTINUATION',
        'decision_snapshot': {'breakout_5m': True, 'reclaim_5m': False},
        'relative_strength': {'rs_15m_vs_btc_pp': 8.296064},
        'flow': {'taker_buy_ratio_5m_3bar': 0.575358, 'volume_ratio_5m': 6.048296},
        'btc_context': {'verdict': 'MIXED'},
        'support_resistance': {
            'inside_active_resistance': False, 'nearest_resistance_room_pct': 5.2,
            'fast_resistance_authority': {'state': 'BREAKOUT_ACCEPTED'},
        },
        'target_feasibility': {'structural_risk_pct': 2.9, 'status': 'STRUCTURALLY_FEASIBLE'},
        'fast_strength_context': {'episode_id': 'frozen-20261009-ctsi'},
    }
    x.update(overrides)
    return x


class TimingAdvisoryTests(unittest.TestCase):
    def call(self, row=None, **kw):
        return timing_recheck(row or ctsi(), trading_lane='FAST', evaluated_at=NOW, closed_bar_at=kw.pop('closed_bar_at', CLOSED), **kw)

    def test_ctsi_fast_breakout_not_held_for_1h_15m(self):
        x = self.call()
        self.assertEqual(x['event'], 'RECHECK_ENTRY_NOW')
        self.assertNotIn('BUY', x['event'])
        self.assertFalse(x['actionable_entry_shadow'])
        self.assertFalse(x['canonical_ready'])
        self.assertEqual(x['existing_qualification_status'], 'WAIT_RETEST')

    def test_requires_actual_closed_candle(self):
        x = timing_recheck(ctsi(), trading_lane='FAST', evaluated_at=NOW)
        self.assertEqual(x['event'], 'MOMENTUM_OBSERVED')
        self.assertIsNone(x['event_id'])

    def test_future_candle_is_not_accepted(self):
        x = self.call(closed_bar_at='2026-10-09T05:35:00Z')
        self.assertEqual(x['event'], 'MOMENTUM_OBSERVED')

    def test_stale_candle_is_not_promoted(self):
        x = self.call(closed_bar_at='2026-10-09T05:05:00Z')
        self.assertEqual(x['event'], 'MOMENTUM_OBSERVED')

    def test_fake_breakout_wick_only_no_closed_trigger(self):
        row = ctsi(decision_snapshot={'breakout_5m': False, 'reclaim_5m': False})
        self.assertEqual(self.call(row)['event'], 'WAIT_SETUP')

    def test_low_buyer_flow_not_recheck(self):
        row = ctsi(flow={'taker_buy_ratio_5m_3bar': 0.48, 'volume_ratio_5m': 6.0})
        self.assertEqual(self.call(row)['event'], 'MOMENTUM_OBSERVED')

    def test_room_below_four_pct_stays_informational(self):
        row = ctsi(support_resistance={'inside_active_resistance': False, 'nearest_resistance_room_pct': 1.2, 'fast_resistance_authority': {'state': 'BREAKOUT_ACCEPTED'}})
        self.assertEqual(self.call(row)['event'], 'MOMENTUM_OBSERVED')

    def test_missing_room_stays_informational(self):
        row = ctsi(support_resistance={'inside_active_resistance': False, 'fast_resistance_authority': {'state': 'BREAKOUT_ACCEPTED'}})
        self.assertEqual(self.call(row)['event'], 'MOMENTUM_OBSERVED')

    def test_negative_rs_not_recheck(self):
        row = ctsi(relative_strength={'rs_15m_vs_btc_pp': -0.2})
        self.assertEqual(self.call(row)['event'], 'MOMENTUM_OBSERVED')

    def test_resistance_not_accepted_not_recheck(self):
        row = ctsi(support_resistance={'inside_active_resistance': True, 'fast_resistance_authority': {'state': 'UNTESTED'}})
        self.assertEqual(self.call(row)['event'], 'MOMENTUM_OBSERVED')

    def test_chase_and_failed_reclaim_are_blocked(self):
        for stage in ('VERTICAL_CHASE', 'FAILED_RECLAIM', 'POST_EXPANSION_RETEST'):
            with self.subTest(stage=stage):
                self.assertEqual(self.call(ctsi(candidate_stage=stage))['event'], 'DO_NOT_CHASE')

    def test_old_expansion_invalid_does_not_blind_discovery(self):
        row = ctsi(qualification_status='INVALID', decision_snapshot={
            'breakout_5m': True, 'deep_pullback_from_prior_expansion': True,
            'structural_invalidation_broken': False,
        })
        advisory = self.call(row)
        self.assertEqual(advisory['event'], 'MOMENTUM_OBSERVED')
        self.assertFalse(advisory['actionable_entry_shadow'])
        self.assertEqual(advisory['existing_qualification_status'], 'INVALID')

    def test_structural_invalid_cannot_be_overridden(self):
        row = ctsi(qualification_status='INVALID', decision_snapshot={
            'breakout_5m': True, 'deep_pullback_from_prior_expansion': True,
            'structural_invalidation_broken': True,
        })
        self.assertEqual(self.call(row)['event'], 'DO_NOT_CHASE')

    def test_btc_fail_and_risk_block(self):
        self.assertEqual(self.call(ctsi(btc_context={'verdict': 'FAIL'}))['event'], 'WAIT_MARKET')
        self.assertEqual(self.call(ctsi(target_feasibility={'structural_risk_pct': 6.1, 'status': 'STRUCTURALLY_FEASIBLE'}))['event'], 'WAIT_RISK')

    def test_no_invalidation_risk_data_never_recheck(self):
        row = ctsi(target_feasibility={'status': 'STRUCTURALLY_FEASIBLE'})
        self.assertEqual(self.call(row)['event'], 'WAIT_RISK')

    def test_idempotent_event_key(self):
        self.assertEqual(self.call()['event_id'], self.call()['event_id'])

    def test_medium_cannot_use_only_fast_evidence(self):
        x = timing_recheck(ctsi(), trading_lane='MEDIUM', evaluated_at=NOW, closed_bar_at=CLOSED)
        self.assertEqual(x['event'], 'WAIT_SETUP')
        x = timing_recheck(ctsi(), trading_lane='MEDIUM', evaluated_at=NOW, closed_bar_at=CLOSED, evidence={'accepted_15m': True, 'structure_1h_intact': True, 'flow_confirmed': True, 'rs_positive': True})
        self.assertEqual(x['event'], 'RECHECK_ENTRY_NOW')

    def test_swing_requires_native_one_hour(self):
        a = timing_recheck(ctsi(), trading_lane='SWING', evaluated_at=NOW, closed_bar_at=CLOSED)
        self.assertEqual(a['event'], 'WAIT_SETUP')
        b = timing_recheck(ctsi(), trading_lane='SWING', evaluated_at=NOW, closed_bar_at=CLOSED, evidence={'accepted_1h': True, 'structure_4h_intact': True, 'flow_confirmed': True, 'rs_positive': True})
        self.assertEqual(b['event'], 'RECHECK_ENTRY_NOW')

    def test_outputs_no_mutations(self):
        row = ctsi()
        original = dict(row)
        result = self.call(row)
        self.assertEqual(row, original)
        for name in ('ready_mutation', 'paper_mutation', 'telegram_mutation', 'be_mutation', 'live_order_change', 'canonical_ready'):
            self.assertIs(result[name], False)


if __name__ == '__main__':
    unittest.main()