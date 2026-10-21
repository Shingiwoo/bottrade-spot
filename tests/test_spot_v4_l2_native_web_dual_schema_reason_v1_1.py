"""Original Bottrade presentation accepts v1.0 archive and future safe v1.1."""
from copy import deepcopy
from datetime import datetime,timezone
import unittest

from spot_v4_web.native_watch_read_model import (
    _project_receipt, _sha, LABELS,
)

T=datetime(2026,10,15,6,33,0,tzinfo=timezone.utc)
SOURCE_AT='2026-10-15T06:30:26.940737+00:00'
EVAL_AT='2026-10-15T06:32:45.844563+00:00'
CLOSED='2026-10-15T05:59:59.999+00:00'
OID='UO-L2TEST'


def fixture():
    op={'opportunity_id':OID,'symbol':'TESTUSDT','episode_index':3}
    mc={'opportunity_id':OID,'symbol':'TESTUSDT','market_context_id':'MC-L2',
        'market_data_as_of':SOURCE_AT}
    phase={'opportunity_id':OID,'symbol':'TESTUSDT','market_context_id':'MC-L2',
           'market_data_as_of':SOURCE_AT}
    gen={'opportunity_id':OID,'symbol':'TESTUSDT','market_context_id':'MC-L2',
         'generation_alive':True,
         'generation':{'generation_id':'UG-L2','status':'ACTIVE_RESEARCH'}}
    sources=({OID:op},{OID:mc},{OID:phase},{OID:gen})
    frames={tf:{
        'closed_bar_cutoff':CLOSED,
        'patterns':{label:{
            'pattern_status':'UNAVAILABLE',
            'source_close_time':CLOSED,'confirmation_close_time':None,
        } for label in LABELS},
    } for tf in ('15m','1h','4h','1d')}
    rows={
        'model':'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1',
        'schema_version':'1.0.0',
        'status':'PASS_NATIVE_PATTERN_LANE_WATCH_ONLY',
        'decision_authority':'NONE','execution_effect':'NONE',
        'canonical_ready_authorized':False,
        'stage_carryover_authorized':False,
        'historical_stage_promoted':False,
        'single_canonical_owner_preserved':True,
        'ready_mutation':False,'paper_mutation':False,
        'telegram_mutation':False,'be_mutation':False,
        'live_order_change':False,
        'symbol':'TESTUSDT','opportunity_id':OID,
        'episode_index':3,'generation_id':'UG-L2',
        'market_context_id':'MC-L2',
        'market_data_as_of':SOURCE_AT,'evaluated_at':EVAL_AT,
        'lanes':{k:{
            'status':'PASS_OBSERVATIONAL','canonical_ready_authorized':False,
        } for k in ('FAST','MEDIUM','SWING')},
        'pattern_timeframes':frames,
        'source_packet_sha256':{
            'opportunity':_sha(op),'market_context':_sha(mc),
            'phase3':_sha(phase),'generation':_sha(gen),
            'native_htf':'a'*64,'fast_15m':'b'*64,
        },
    }
    return rows,sources


def signed(row):
    row=deepcopy(row)
    row.pop('receipt_id',None)
    row['receipt_id']=_sha(row)
    return row


class WebDualSchemaTests(unittest.TestCase):
    def test_original_v1_0_current_watch_unchanged(self):
        row,src=fixture()
        result=_project_receipt(signed(row),src,T)
        self.assertIsNotNone(result)
        self.assertEqual(result['pattern_count'],56)
        self.assertIs(result['canonical_ready'],False)
        self.assertEqual(result['pattern_evidence'],[])

    def test_future_v1_1_bounded_reasons_do_not_create_buy(self):
        row,src=fixture()
        row['schema_version']='1.1.0'
        for frame in row['pattern_timeframes'].values():
            for item in frame['patterns'].values():
                item['status_reason']=None
            frame['patterns']['CUP_AND_HANDLE']['status_reason']='NO_CONFIRMED_ROUNDED_CUP_HANDLE_GEOMETRY'
            frame['patterns']['SYMMETRICAL_PENNANT']['status_reason']='NO_CONFIRMED_SYMMETRICAL_GEOMETRY'
        result=_project_receipt(signed(row),src,T)
        self.assertIsNotNone(result)
        self.assertEqual(result['pattern_count'],56)
        self.assertEqual(result['native_watch_scope'],'EXACT_CURRENT_NATIVE_BS_WATCH_NOT_READY')
        self.assertEqual(result['pattern_evidence'],[])
        self.assertIs(result['canonical_ready'],False)

    def test_bad_signed_new_reason_fails_closed(self):
        for reason in ('BUY_NOW!',{'plan':'READY'},False,'a'*120,''):
            row,src=fixture()
            row['schema_version']='1.1.0'
            for frame in row['pattern_timeframes'].values():
                for item in frame['patterns'].values():
                    item['status_reason']=None
                frame['patterns']['CUP_AND_HANDLE']['status_reason']=reason
            self.assertIsNone(_project_receipt(signed(row),src,T))

    def test_missing_v1_1_reason_or_wrong_generation_fails_closed(self):
        row,src=fixture()
        row['schema_version']='1.1.0'
        for frame in row['pattern_timeframes'].values():
            for item in frame['patterns'].values():
                item['status_reason']=None
        del row['pattern_timeframes']['1d']['patterns']['CUP_AND_HANDLE']['status_reason']
        self.assertIsNone(_project_receipt(signed(row),src,T))
        row['pattern_timeframes']['1d']['patterns']['CUP_AND_HANDLE']['status_reason']=None
        src[3][OID]['generation']['generation_id']='UG-DIFFERENT'
        self.assertIsNone(_project_receipt(signed(row),src,T))


if __name__=='__main__':
    unittest.main()
