import copy
import unittest
from research.bs_hhll_tv5x5_external_parity_v1 import audit_external_pine_labels, SAFETY

M = dict(symbol='GMXUSDT', generation_id='g1', timeframe='15m',
         decision_cutoff='2026-10-15T12:42:59Z', price_tick='0.01',
         source_ohlcv_sha256='a'*64, tv_script_sha256='b'*64)
POINT = dict(kind='LOW', label='HL', price=8.22, pivot_time='2026-10-15T10:00:00Z',
             available_at='2026-10-15T11:29:59Z', pivot_index=20, confirmed_index=25)
BS = dict(model='TV_HHLL_V6_5X5_CAUSAL_STATE_COMPARATOR', decision_authority='NONE',
          left=5, right=5, max_lookback=300, decision_cutoff=M['decision_cutoff'], points=[POINT])
TV = {**{k:M[k] for k in ('symbol','generation_id','timeframe','decision_cutoff','source_ohlcv_sha256','tv_script_sha256')},
      'origin': 'OPERATOR_CAPTURED_TRADINGVIEW_PINE', 'complete_labeled_events': True,
      'labeled_events': [{k:POINT[k] for k in ('kind','label','price','pivot_time','available_at')}]}

def audit(manifest=None, bs=None, tv=None):
    return audit_external_pine_labels(manifest=manifest or M, bs_comparator=bs or BS,
                                      tv_export=tv)

class ParityTests(unittest.TestCase):
    def test_missing_export_hard_block(self):
        self.assertEqual(audit()['status'], 'BLOCKED_EXTERNAL_TV_EXPORT_MISSING')
    def test_operator_claim_match_is_not_certification(self):
        r=audit(tv=TV)
        self.assertEqual(r['status'], 'PROVISIONAL_MATCH_ORIGIN_NOT_INDEPENDENTLY_VERIFIED')
        self.assertFalse(r['pass_claim_allowed'])
    def test_label_discrepancy_detected(self):
        t=copy.deepcopy(TV);t['labeled_events'][0]['label']='LL'
        self.assertEqual(audit(tv=t)['discrepancies'][0]['type'],'LABEL_MISMATCH')
    def test_price_discrepancy_detected(self):
        t=copy.deepcopy(TV);t['labeled_events'][0]['price']=8.3
        self.assertEqual(audit(tv=t)['discrepancies'][0]['type'],'PRICE_MISMATCH')
    def test_confirmation_time_discrepancy(self):
        t=copy.deepcopy(TV);t['labeled_events'][0]['available_at']='2026-10-15T11:44:59Z'
        self.assertEqual(audit(tv=t)['discrepancies'][0]['type'],'AVAILABLE_AT_MISMATCH')
    def test_missing_tv_event(self):
        t=copy.deepcopy(TV);t['labeled_events']=[]
        self.assertEqual(audit(tv=t)['discrepancies'][0]['type'],'BS_EVENT_ABSENT_IN_TV')
    def test_missing_bs_event(self):
        b=copy.deepcopy(BS);b['points']=[]
        self.assertEqual(audit(bs=b,tv=TV)['discrepancies'][0]['type'],'TV_EVENT_MISSING_IN_BS')
    def test_duplicate_event_rejected(self):
        t=copy.deepcopy(TV);t['labeled_events'].append(t['labeled_events'][0])
        with self.assertRaisesRegex(ValueError,'DUPLICATE'):audit(tv=t)
    def test_wrong_generation_rejected(self):
        t=copy.deepcopy(TV);t['generation_id']='OTHER'
        with self.assertRaisesRegex(ValueError,'TV_EXPORT_UNVERIFIED'):audit(tv=t)
    def test_incomplete_pine_export_rejected(self):
        t=copy.deepcopy(TV);t['complete_labeled_events']=False
        with self.assertRaisesRegex(ValueError,'TV_EXPORT_UNVERIFIED'):audit(tv=t)
    def test_future_pine_event_rejected(self):
        t=copy.deepcopy(TV);t['labeled_events'][0]['available_at']='2027-01-01T00:00:00Z'
        with self.assertRaisesRegex(ValueError,'POST_CUTOFF'):audit(tv=t)
    def test_not_5_confirmed_bars_rejected(self):
        b=copy.deepcopy(BS);b['points'][0]['confirmed_index']=24
        with self.assertRaisesRegex(ValueError,'5_RIGHT_BARS'):audit(bs=b,tv=TV)
    def test_lookback_not_300_rejected(self):
        b=copy.deepcopy(BS);b['max_lookback']=50
        with self.assertRaisesRegex(ValueError,'BS_COMPARATOR'):audit(bs=b,tv=TV)
    def test_wrong_label_kind_rejected(self):
        t=copy.deepcopy(TV);t['labeled_events'][0]['kind']='HIGH'
        with self.assertRaisesRegex(ValueError,'LABEL_KIND'):audit(tv=t)
    def test_future_bs_event_rejected(self):
        b=copy.deepcopy(BS);b['points'][0]['available_at']='2027-01-01T00:00:00Z'
        with self.assertRaisesRegex(ValueError,'BS_FUTURE'):audit(bs=b,tv=TV)
    def test_nonauthoritative(self):
        self.assertFalse(any(SAFETY.values()))

if __name__ == '__main__': unittest.main()
