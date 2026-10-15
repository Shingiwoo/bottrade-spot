"""Canonical Web read-only native WATCH gate, never canonical READY or Stage."""
import copy
from datetime import datetime,timedelta,timezone
import json
import os
from pathlib import Path
import pytest

from spot_v4_web.native_watch_read_model import (
    LABELS,SCOPE,_sha,load_current_native_watch,
)
from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation

T0=datetime(2026,10,15,6,33,0,tzinfo=timezone.utc)

def data():
    at='2026-10-15T06:30:26.940737+00:00'
    when='2026-10-15T06:32:45.844563+00:00'
    oid='UO-checked';symbol='IOTXUSDT';mcid='MC-checked';gid='UG-active'
    opportunity={'symbol':symbol,'opportunity_id':oid,'episode_index':82,
                 'sources':['PURE_BS'],'pure_bs_selected':True}
    mc={'symbol':symbol,'opportunity_id':oid,'market_context_id':mcid,
        'market_data_as_of':at}
    p3={'symbol':symbol,'opportunity_id':oid,'market_context_id':mcid,
        'market_data_as_of':at}
    generation={'symbol':symbol,'opportunity_id':oid,'market_context_id':mcid,
        'generation_alive':True,'generation':{'generation_id':gid,'status':'ACTIVE_RESEARCH'}}
    frames={}
    for tf in ('15m','1h','4h','1d'):
        frames[tf]={'closed_bar_cutoff':'2026-10-15T05:59:59.999+00:00',
            'patterns':{label:{'pattern_status':'UNAVAILABLE','direction':'UNRESOLVED',
                'source_close_time':'2026-10-15T05:59:59.999+00:00',
                'confirmation_close_time':None} for label in LABELS}}
    lanes={lane:{'status':'PASS_OBSERVATIONAL','canonical_ready_authorized':False}
           for lane in ('FAST','MEDIUM','SWING')}
    rec={'model':'SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1','schema_version':'1.0.0',
         'status':'PASS_NATIVE_PATTERN_LANE_WATCH_ONLY','decision_authority':'NONE',
         'execution_effect':'NONE','canonical_ready_authorized':False,
         'stage_carryover_authorized':False,'historical_stage_promoted':False,
         'single_canonical_owner_preserved':True,'ready_mutation':False,
         'paper_mutation':False,'telegram_mutation':False,'be_mutation':False,
         'live_order_change':False,'opportunity_id':oid,'symbol':symbol,
         'episode_index':82,'market_context_id':mcid,'generation_id':gid,
         'market_data_as_of':at,'evaluated_at':when,'lane_watch_status':'PASS_ALL_LANES_WATCH_ONLY',
         'lanes':lanes,'pattern_timeframes':frames,
         'source_packet_sha256':dict(opportunity=_sha(opportunity),market_context=_sha(mc),
             phase3=_sha(p3),generation=_sha(generation),native_htf='a'*64,fast_15m='b'*64)}
    rec['receipt_id']=_sha(rec)
    packets=[{'model':model,kind:[row]} for model,kind,row in (
        ('SPOT_V4_UNIFIED_OPPORTUNITY_V1','opportunities',opportunity),
        ('SPOT_V4_UNIFIED_MARKET_CONTEXT_V1','contexts',mc),
        ('SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1','contexts',p3),
        ('SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1','contexts',generation))]
    return rec,packets


def write(tmp_path,rows):
    p=tmp_path/'native_pattern_lane_watch_receipts.jsonl'
    p.write_text(''.join(json.dumps(r)+'\n' for r in rows));p.chmod(0o600)
    return p


def reader(p,docs,*,at=None):
    return load_current_native_watch(p,opportunities=docs[0],market_context=docs[1],
        phase3=docs[2],generation=docs[3],evaluated_at=(at or T0).isoformat())


def test_exact_native_four_way_watch_source_is_not_ready(tmp_path):
    if os.geteuid()!=0:pytest.skip('trusted root-owner file test requires uid0')
    record,packets=data()
    rows=reader(write(tmp_path,[record]),packets)
    assert len(rows)==1,rows
    watch=rows[0]
    assert watch['native_watch_scope']==SCOPE
    assert watch['pattern_count']==56
    assert set(watch['patterns_by_timeframe'])=={'15m','1h','4h','1d'}
    assert set(watch['lane_watch_statuses'])=={'FAST','MEDIUM','SWING'}
    assert watch['canonical_ready'] is False
    out=build_candidate_reconciliation(
        unified_opportunities=packets[0]['opportunities'],canonical_contexts=[],
        ready_pending_positions=[],early_evidence_candidates=[],signal_history=[],
        market_movers={},evaluated_at=T0.isoformat(),native_watch_data=rows)
    assert out['native_watch_observations']==1
    candidate=next(r for r in out['rows'] if r['symbol']=='IOTXUSDT')
    assert candidate['native_watch_status']=='EXACT_CURRENT_OWNER_WATCH_ONLY'
    assert candidate['movement_stage_current'] is None
    assert candidate['patterns']==[]
    assert candidate['patterns_status']=='UNAVAILABLE_SOURCE_NOT_PUBLISHED'
    assert candidate['native_pattern_lane_watch']['canonical_ready'] is False
    assert candidate['canonical_ready'] is False

@pytest.mark.parametrize('kind',[
    'tamper','future','stale','wrong_episode','wrong_context','changed_generation',
    'changed_opportunity','bad_source_hash','bad_fast_hash','extra_5m',
    'wrong_pattern_vocab','trading_authority','duplicate','world_writable',
])
def test_reject_stale_incorrect_authority_or_forged_context(tmp_path,kind):
    if os.geteuid()!=0:pytest.skip('trusted root-owner file test requires uid0')
    record,packets=data();now=T0
    if kind=='tamper':record['lanes']['FAST']['status']='UNKNOWN'
    if kind=='future':record['evaluated_at']='2026-10-15T09:00:00+00:00'
    if kind=='stale':now=T0+timedelta(minutes=16)
    if kind=='wrong_episode':record['episode_index']=83
    if kind=='wrong_context':record['market_context_id']='MC-older'
    if kind=='changed_generation':packets[3]['contexts'][0]['generation']['generation_id']='UG-new'
    if kind=='changed_opportunity':packets[0]['opportunities'][0]['episode_index']=83
    if kind=='bad_source_hash':record['source_packet_sha256']['opportunity']='b'*64
    if kind=='bad_fast_hash':record['source_packet_sha256'].pop('fast_15m')
    if kind=='extra_5m':record['pattern_timeframes']['5m']=copy.deepcopy(record['pattern_timeframes']['15m'])
    if kind=='wrong_pattern_vocab':
        record['pattern_timeframes']['15m']['patterns'].pop('DOUBLE_BOTTOM')
        record['pattern_timeframes']['15m']['patterns']['UNKNOWN_LABEL']={'pattern_status':'UNAVAILABLE'}
    if kind=='trading_authority':record['ready_mutation']=True
    if kind not in ('tamper','stale'):
        record['receipt_id']=_sha({k:v for k,v in record.items() if k!='receipt_id'})
    path=write(tmp_path,[record,record] if kind=='duplicate' else [record])
    if kind=='world_writable':path.chmod(0o666)
    assert reader(path,packets,at=now)==[]


def test_absent_native_ledger_does_not_create_current_pattern(tmp_path):
    _,docs=data()
    assert reader(tmp_path/'unpublished.jsonl',docs)==[]
    out=build_candidate_reconciliation(
        unified_opportunities=docs[0]['opportunities'],canonical_contexts=[],
        ready_pending_positions=[],early_evidence_candidates=[],signal_history=[],
        market_movers={},evaluated_at=T0.isoformat(),native_watch_data=[])
    assert out['native_watch_observations']==0
    assert all(r['movement_stage_current'] is None and r['native_pattern_lane_watch'] is None
               for r in out['rows'])
