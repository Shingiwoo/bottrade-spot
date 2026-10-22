"""Exact-source 14-pattern/3-lane WATCH data without current Stage or READY."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
import hashlib,json
import pytest
from screener_v33.spot_v4.native_pattern_lane_watch_source_v1 import (
    build_native_pattern_lane_watch_source_v1 as build,
)
from test_spot_v4_l4_three_lane_pattern_confluence_watch_v1 import packet

ASOF='2026-10-12T01:00:00Z'
NOW='2026-10-12T01:00:08Z'
MC='MC-123'
OID='UO-123'
SYMBOL='TESTUSDT'

def source():
    opp={'symbol':SYMBOL,'opportunity_id':OID,'episode_index':3}
    mc={'model':'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1',
        'symbol':SYMBOL,'opportunity_id':OID,'market_context_id':MC,
        'market_data_as_of':ASOF}
    phase={'model':'SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1',
        'symbol':SYMBOL,'opportunity_id':OID,'market_context_id':MC,
        'market_data_as_of':NOW}
    gen={'model':'SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1',
        'symbol':SYMBOL,'opportunity_id':OID,'market_context_id':MC,
        'generation_alive':True,
        'generation':{'generation_id':'UG-active-current','status':'ACTIVE_RESEARCH'}}
    native=packet()
    native['decision_authority']='NONE'
    native['ready_mutation']=False
    return dict(opportunity=opp,market_context=mc,phase3=phase,generation=gen,
                native_htf=native,fast_15m=None,evaluated_at=NOW)

def run(**changes):
    kw=source();kw.update(changes)
    return build(**kw)

def test_true_native_14_labels_each_tf_and_all_three_lanes_history_only():
    d=run()
    assert d['status']=='PASS_NATIVE_PATTERN_LANE_WATCH_ONLY',d
    assert set(d['lanes'])=={'FAST','MEDIUM','SWING'}
    assert d['lane_watch_status']=='PARTIAL_LANE_PATTERN_WATCH_ONLY'
    assert set(d['pattern_timeframes'])=={'1h','4h','1d'}
    assert all(len(v['patterns'])==14 for v in d['pattern_timeframes'].values())
    assert set(d['source_packet_sha256'])=={'opportunity','market_context','phase3','generation','native_htf'}
    assert all(len(v)==64 for v in d['source_packet_sha256'].values())
    assert d['lanes']['FAST']['status']=='PARTIAL'
    assert d['lanes']['FAST']['missing_or_invalid']==['15m:DATA_UNAVAILABLE']
    assert d['lanes']['SWING']['confirmed_bullish']==1
    assert d['lanes']['MEDIUM']['confirmed_bearish_risk_watch']==1
    assert d['canonical_ready_authorized'] is False
    assert d['historical_stage_promoted'] is False
    assert d['stage_carryover_authorized'] is False
    for key in ('ready_mutation','paper_mutation','be_mutation','telegram_mutation','live_order_change'):
        assert d[key] is False
    raw=dict(d);signed=raw.pop('receipt_id')
    assert hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()==signed

@pytest.mark.parametrize('field,value,expected',[('opportunity',{'episode_index':0},'IDENTITY_OR_TIME_INVALID'),
('market_context',{'market_context_id':'MC-other'},'EXACT_OWNER_LINEAGE_MISMATCH'),
('phase3',{'opportunity_id':'UO-forged'},'EXACT_OWNER_LINEAGE_MISMATCH'),
('generation',{'generation_alive':False},'CURRENT_GENERATION_MISSING'),
('generation',{'generation':None},'CURRENT_GENERATION_MISSING'),
('native_htf',{'status':'WAIT_HTF_FETCH'},'NATIVE_HTF_CAUSAL_SOURCE_NOT_COMPLETE'),
('native_htf',{'ready_mutation':True},'NATIVE_HTF_CAUSAL_SOURCE_NOT_COMPLETE'),
('market_context',{'market_data_as_of':'2026-10-13T01:00:00Z'},'IDENTITY_OR_TIME_INVALID'),
])
def test_mismatched_or_unverified_owner_native_rejected(field,value,expected):
    kw=source()
    kw[field].update(value)
    r=build(**kw)
    assert r['reason']==expected,r
    assert r['lanes']=={} and r['pattern_timeframes']=={}
    assert r['canonical_ready_authorized'] is False


def test_native_future_1d_candle_partial_not_fake_swing_confirmation():
    kw=source()
    native=kw['native_htf']
    native['timeframes']['1d']['closed_bar_cutoff']='2026-10-14T00:00:00Z'
    d=build(**kw)
    assert d['status']=='PASS_NATIVE_PATTERN_LANE_WATCH_ONLY'
    assert d['lanes']['SWING']['status']=='PARTIAL'
    assert '1d' not in d['pattern_timeframes'] # future source is not exported
    assert d['lanes']['SWING']['confirmed_bullish']==0
    assert d['lanes']['MEDIUM']['status']=='PASS_OBSERVATIONAL'
    assert d['canonical_ready_authorized'] is False


def test_actual_fast_15m_separate_exact_source_can_fill_fast_without_ready():
    kw=source()
    fast=deepcopy(kw['native_htf']['timeframes']['1h'])
    fast['closed_bar_cutoff']='2026-10-12T00:45:00Z'
    for item in fast['pattern_evidence'].values():
        item['timeframe']='15m';item['source_close_time']='2026-10-12T00:45:00Z'
        if item['confirmation_close_time']:
            item['confirmation_close_time']='2026-10-12T00:45:00Z'
    kw['fast_15m']={'model':'SPOT_V4_FAST_15M_PATTERN_EVIDENCE_V1',
        'status':'PASS_FAST_15M_WATCH_ONLY','symbol':SYMBOL,'opportunity_id':OID,
        'market_context_id':MC,'episode_index':3,'market_data_as_of':ASOF,
        'snapshot':fast,'causal_boundary_verified':True,
        'decision_authority':'NONE','execution_effect':'NONE','ready_mutation':False,
        'paper_mutation':False,'telegram_mutation':False,'be_mutation':False,
        'live_order_change':False}
    r=build(**kw)
    assert r['lane_watch_status']=='PASS_ALL_LANES_WATCH_ONLY'
    assert len(r['pattern_timeframes']['15m']['patterns'])==14
    assert r['lanes']['FAST']['status']=='PASS_OBSERVATIONAL'
    assert r['canonical_ready_authorized'] is False
    kw['fast_15m']['episode_index']=999
    r=build(**kw)
    assert r['lanes']['FAST']['status']=='PARTIAL'
    assert r['canonical_ready_authorized'] is False


def test_actual_native_builder_simulated_closed_bars_gives_hashable_watch_packet():
    # Exercise real 14 shape detectors and json provenance, not just a hand-
    # authored packet. This is a synthetic unit fixture, NOT market evidence.
    from test_spot_v4_native_htf_structure_v1 import HTFClient, AS_OF
    from screener_v33.spot_v4.native_htf_structure_v1 import build_native_htf_structure
    asof=AS_OF.isoformat()
    now=(AS_OF+timedelta(seconds=10)).isoformat()
    kw=source()
    kw['market_context']['market_data_as_of']=asof
    kw['phase3']['market_data_as_of']=now
    kw['evaluated_at']=now
    kw['native_htf']=build_native_htf_structure(client=HTFClient(),symbol=SYMBOL,as_of=AS_OF)
    result=build(**kw)
    assert result['status']=='PASS_NATIVE_PATTERN_LANE_WATCH_ONLY',result
    assert set(result['pattern_timeframes'])=={'1h','4h','1d'}
    assert len(result['source_packet_sha256']['native_htf'])==64
    assert result['canonical_ready_authorized'] is False


def test_unattested_htf_injected_15m_never_appears_in_fast_or_pattern_projection():
    """Prevent imported HTF[15m] from bypassing FAST current Generation provenance."""
    kw=source()
    native=kw['native_htf']
    forged=deepcopy(native['timeframes']['1h'])
    forged['closed_bar_cutoff']='2026-10-12T00:45:00Z'
    for row in forged['pattern_evidence'].values():
        row['timeframe']='15m'
        row['source_close_time']='2026-10-12T00:45:00Z'
        if row['pattern_status']=='CONFIRMED':
            row['confirmation_close_time']='2026-10-12T00:45:00Z'
    native['timeframes']['15m']=forged
    output=build(**kw)
    assert output['status']=='PASS_NATIVE_PATTERN_LANE_WATCH_ONLY'
    assert output['lane_watch_status']=='PARTIAL_LANE_PATTERN_WATCH_ONLY'
    assert output['lanes']['FAST']['status']=='PARTIAL'
    assert output['lanes']['FAST']['missing_or_invalid']==['15m:DATA_UNAVAILABLE']
    assert '15m' not in output['pattern_timeframes']
    assert output['lanes']['SWING']['confirmed_bullish']==1
    assert output['lanes']['MEDIUM']['confirmed_bearish_risk_watch']==1
    assert output['canonical_ready_authorized'] is False
