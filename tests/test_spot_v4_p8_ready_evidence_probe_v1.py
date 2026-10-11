"""S27 QA probe: ensure fake/historical READY never grants trading authority."""
import importlib.util
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
import subprocess
import sys

SOURCE = Path(__file__).parent / 'qa/spot_v4_p8_ready_evidence_probe_v1.py'
loader = importlib.util.spec_from_file_location('spot_p8_ready_probe_tested', SOURCE)
probe = importlib.util.module_from_spec(loader)
loader.loader.exec_module(probe)
NOW = datetime.now(timezone.utc)


def fresh(): return NOW.isoformat()


def fixture():
    ident = {'opportunity_id':'UO-real-shape','generation_id':'UG-current',
             'signal_id':'BSP-current','plan_hash':'sha-current'}
    p = {**ident,'symbol':'TESTUSDT','position_state':'READY',
         'entry_reference':10,'entry_zone_low':9.9,'entry_zone_high':10.1,
         'invalid_below':9.75,'targets':[{'price':10.6}]}
    owner={**ident,'symbol':'TESTUSDT','canonical_ready':True,
           'current_plan_available':True,'plan_status':'CANONICAL_READY',
           'current_ready_identity_source':'EXACT_ACTIVE_BS_AND_PAPER_READY',
           'canonical_lane_source':'CURRENT_BS_EXACT_GENERATION','canonical_lane':'FAST',
           'identity_quality':'EXACT_OPPORTUNITY','source_membership':['CURRENT_CANONICAL_PLAN'],
           'evaluated_at':fresh()}
    r={'ui':{'source_evaluated_at':fresh()},'ready_pending_positions':[p],
       'open_positions':[],'candidate_reconciliation':{'rows':[owner]},
       'canonical_ready_count':2557}
    return r


def decision(r): return probe.inspect_ready(r,NOW)[0]


def test_absent_current_ready_overrides_historical_count_and_reconciliation_flag():
    r=fixture();r['ready_pending_positions']=[]
    assert decision(r)['reason']=='NO_ACTIVE_PAPER_READY'
    assert decision(r)['counts']['reconciliation_ready_flags']==1
    assert decision(r)['counts']['cumulative_canonical_ready_count_not_active']==2557
    assert decision(r)['execution_authority']=='NONE'


def test_failclosed_malformed_feeds_and_no_plan():
    for k in ('ready_pending_positions','open_positions'):
        r=fixture();r[k]=None
        assert decision(r)['reason']=='CURRENT_POSITION_FEEDS_MALFORMED'
    r=fixture();r['candidate_reconciliation']['rows']=None
    assert decision(r)['reason']=='RECONCILIATION_FEED_MALFORMED'
    assert decision(None)['reason']=='ROOT_NOT_OBJECT'


def test_failclosed_ambiguous_ready_and_open_duplicate():
    r=fixture();r['ready_pending_positions'].append(r['ready_pending_positions'][0].copy())
    assert decision(r)['reason']=='MULTIPLE_READY_REQUIRE_EXACT_SYMBOL_OR_UNIQUE_PLAN'
    r=fixture();r['open_positions']=[{'symbol':'TESTUSDT','position_state':'OPEN'}]
    assert decision(r)['reason']=='DUPLICATE_OPEN_SYMBOL'


def test_failclosed_incomplete_identity_and_mismatched_owner():
    r=fixture();r['ready_pending_positions'][0]['plan_hash']=None
    assert decision(r)['reason']=='IMMUTABLE_IDENTITY_INCOMPLETE'
    r=fixture();r['candidate_reconciliation']['rows'][0]['generation_id']='UG-stale'
    assert decision(r)['reason']=='OWNER_IDENTITY_MISMATCH'
    r=fixture();r['candidate_reconciliation']['rows'][0]['current_ready_identity_source']=None
    assert decision(r)['reason']=='CURRENT_OWNER_AUTHORITY_UNVERIFIED'


def test_failclosed_stale_and_malformed_geometry():
    r=fixture();r['ui']['source_evaluated_at']=(NOW-timedelta(minutes=20)).isoformat()
    assert decision(r)['reason']=='SOURCE_OR_OWNER_STALE'
    r=fixture();r['ready_pending_positions'][0]['entry_zone_low']=None
    assert decision(r)['reason']=='IMMUTABLE_ENTRY_GEOMETRY_UNVERIFIED'
    r=fixture();r['ready_pending_positions'][0]['highest_tp_hit']=1
    assert decision(r)['reason']=='PLAN_TERMINAL_OR_TP_CONSUMED'
    r=fixture();r['ready_pending_positions'][0]['highest_tp_hit']='abc'
    assert decision(r)['reason']=='MALFORMED_TP_LIFECYCLE'
    r=fixture();r['ui']=None
    assert decision(r)['reason']=='SOURCE_OR_OWNER_STALE'


def test_full_synthetic_identity_pass_never_authorizes_order():
    d=decision(fixture())
    assert d['verdict']=='NEEDS_INDEPENDENT_SPOT_QUOTE_AND_SIZE'
    assert d['execution_authority']=='NONE'
    assert d['be_order_authorized'] is False
    assert d['natural_ready_executable_verified'] is False


def test_missing_explicit_size_slippage_fee_blocks_public_book():
    p=fixture()['ready_pending_positions'][0]
    assert probe.quote_depth_audit(p,now=datetime.now(timezone.utc),order_quote_usdt=None,max_slippage_bps='50',fee_bps='5')['reason']=='SIZING_SLIPPAGE_FEE_POLICY_REQUIRED'


def sample_fetch(path,symbol,**args):
    assert symbol=='TESTUSDT'
    if path.endswith('bookTicker'):return {'symbol':'TESTUSDT','askPrice':'10','askQty':'100'}
    assert path=='/api/v3/depth' and args['limit']==100
    return {'lastUpdateId':123,'asks':[['10','100'],['10.01','100']], 'bids':[['9.99','100']]}


def test_synthetic_public_quote_pass_is_qa_evidence_only():
    p=fixture()['ready_pending_positions'][0]
    out=probe.quote_depth_audit(p,now=datetime.now(timezone.utc),order_quote_usdt='100',max_slippage_bps='30',fee_bps='5',fetcher=sample_fetch)
    assert out['verdict']=='PUBLIC_QUOTE_DEPTH_QA_ONLY',out
    assert out['be_order_authorized'] is False
    assert out['natural_ready_executable_verified'] is False
    assert out['execution_authority']=='NONE'


def test_public_quote_depth_disagreement_is_hard_stop():
    def bogus(path,symbol,**kwargs):
        if path.endswith('bookTicker'): return {'symbol':'TESTUSDT','askPrice':'11','askQty':'100'}
        return sample_fetch(path,symbol,**kwargs)
    p=fixture()['ready_pending_positions'][0]
    d=probe.quote_depth_audit(p,now=datetime.now(timezone.utc),order_quote_usdt='100',max_slippage_bps='30',fee_bps='5',fetcher=bogus)
    assert d['reason']=='SPOT_ASK_DEPTH_DISAGREE'


def test_inadequate_public_book_size_is_hard_stop():
    p=fixture()['ready_pending_positions'][0]
    def tiny(path,symbol,**kwargs):
        if path.endswith('bookTicker'):return {'symbol':'TESTUSDT','askPrice':'10','askQty':'0.1'}
        return {'lastUpdateId':123,'asks':[['10','0.1']], 'bids':[['9.99','1']]}
    d=probe.quote_depth_audit(p,now=datetime.now(timezone.utc),order_quote_usdt='100',max_slippage_bps='30',fee_bps='5',fetcher=tiny)
    assert d['reason']=='PUBLIC_L2_INSUFFICIENT_FOR_SIZE'


def test_bad_slippage_or_tp_room_is_hard_stop():
    p=fixture()['ready_pending_positions'][0]
    def slip(path,symbol,**kwargs):
        if path.endswith('bookTicker'):return {'symbol':'TESTUSDT','askPrice':'10','askQty':'0.1'}
        return {'lastUpdateId':123,'asks':[['10','0.1'],['10.15','100']], 'bids':[['9.99','1']]}
    d=probe.quote_depth_audit(p,now=datetime.now(timezone.utc),order_quote_usdt='100',max_slippage_bps='10',fee_bps='5',fetcher=slip)
    assert d['reason']=='SLIPPAGE_EXCEEDS_OPERATOR_BUDGET'
    low=fixture()['ready_pending_positions'][0];low['targets']=[{'price':10.1}]
    d=probe.quote_depth_audit(low,now=datetime.now(timezone.utc),order_quote_usdt='100',max_slippage_bps='10',fee_bps='5',fetcher=sample_fetch)
    assert d['reason']=='NET_TP1_OR_2R_ROOM_INSUFFICIENT'


def test_offline_cli_absent_ready_does_not_call_binance(tmp_path):
    data=fixture();data['ready_pending_positions']=[]
    f=tmp_path/'source.json';f.write_text(json.dumps(data))
    result=subprocess.run([sys.executable,str(SOURCE),'--root-json',str(f),'--public-spot',
                           '--order-quote-usdt','100','--max-slippage-bps','30','--fee-bps','5'],
                          capture_output=True,text=True,timeout=8)
    assert result.returncode==2
    out=json.loads(result.stdout)
    assert out['reason']=='NO_ACTIVE_PAPER_READY'
    assert 'public_spot_evidence' not in out
    assert out['be_order_authorized'] is False


def test_offline_cli_synthetic_valid_plan_still_nonzero_and_no_orders(tmp_path):
    f=tmp_path/'plan.json';f.write_text(json.dumps(fixture()))
    result=subprocess.run([sys.executable,str(SOURCE),'--root-json',str(f)],capture_output=True,text=True,timeout=8)
    assert result.returncode==2
    out=json.loads(result.stdout)
    assert out['verdict']=='NEEDS_INDEPENDENT_SPOT_QUOTE_AND_SIZE'
    assert out['public_spot_evidence']['reason']=='PUBLIC_SPOT_QUOTE_NOT_REQUESTED'
    assert out['be_order_authorized'] is False


def test_crossed_public_book_fails_closed():
    p=fixture()['ready_pending_positions'][0]
    def cross(path,symbol,**kwargs):
        if path.endswith('bookTicker'):return {'symbol':'TESTUSDT','askPrice':'10','askQty':'100'}
        return {'lastUpdateId':123,'asks':[['10','100']], 'bids':[['10.01','1']]}
    d=probe.quote_depth_audit(p,now=datetime.now(timezone.utc),order_quote_usdt='100',max_slippage_bps='30',fee_bps='5',fetcher=cross)
    assert d['reason']=='SPOT_BOOK_CROSSED_OR_BID_MISSING'


def test_multiple_ready_symbols_require_selection_without_faking_owner():
    r=fixture()
    other=dict(r['ready_pending_positions'][0],symbol='OTHERUSDT',opportunity_id='UO-other',generation_id='UG-other',signal_id='BSP-other',plan_hash='sha-other')
    r['ready_pending_positions'].append(other)
    own=dict(r['candidate_reconciliation']['rows'][0],symbol='OTHERUSDT',opportunity_id='UO-other',generation_id='UG-other',signal_id='BSP-other',plan_hash='sha-other')
    r['candidate_reconciliation']['rows'].append(own)
    assert decision(r)['reason']=='MULTIPLE_READY_REQUIRE_EXACT_SYMBOL_OR_UNIQUE_PLAN'
    d,_=probe.inspect_ready(r,NOW,selected_symbol='TESTUSDT')
    assert d['verdict']=='NEEDS_INDEPENDENT_SPOT_QUOTE_AND_SIZE'
    assert d['be_order_authorized'] is False
    d,_=probe.inspect_ready(r,NOW,selected_symbol='NOTHEREUSDT')
    assert d['reason']=='NO_MATCHING_CURRENT_READY'


def test_public_book_request_timestamp_outside_five_seconds_blocks():
    p=fixture()['ready_pending_positions'][0]
    d=probe.quote_depth_audit(p,now=datetime.now(timezone.utc)-timedelta(seconds=15),
                              order_quote_usdt='100',max_slippage_bps='30',fee_bps='5',fetcher=sample_fetch)
    assert d['reason']=='SPOT_SNAPSHOT_STALE'
