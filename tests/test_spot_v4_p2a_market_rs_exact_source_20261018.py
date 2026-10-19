"""Adversarial original BS Market Context RS observational source binding tests."""
from copy import deepcopy
import math
from datetime import datetime,timezone

from spot_v4_web.comparative_market_rs import verified_opportunity_market_rs, _context_id
from spot_v4_web.comparative_selection import compare_current_candidates
from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation

NOW = '2026-10-17T22:30:00Z'
SRC = '2026-10-17T22:26:00Z'
OBS = '2026-10-17T22:28:00Z'
FIRST = '2026-10-17T22:05:00Z'

def sample():
    original={'model':'SPOT_V4_UNIFIED_OPPORTUNITY_V1','evaluated_at':SRC,
              'opportunities':[{'symbol':'ETHFIUSDT','opportunity_id':'UO-EXACT',
                                 'episode_index':45,'first_seen_at':FIRST,
                                 'sources':['PURE_BS'],'pure_bs_selected':True}]}
    row={'symbol':'ETHFIUSDT','opportunity_id':'UO-EXACT','episode_index':45,
         'identity_quality':'EXACT_OPPORTUNITY','source_membership':['PURE_BS'],
         'first_seen_at':FIRST,'current_disposition':'NEAR_ENTRY',
         'canonical_ready':False,'current_ready_identity_source':None,
         'canonical_lane':None,'canonical_lane_source':None,
         'included_in_primary_4':True,'primary4_slot':1,
         'current_plan_available':False,
         'operational_explanation':{'why':{'text':'watch'},'blocker':{'code':'WAIT_RETEST'},
                                    'next':{'condition':'ACCEPTED_RETEST'}}}
    context={
        'model':'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1',
        'market_context_id':_context_id('UO-EXACT',datetime.fromisoformat(OBS.replace('Z','+00:00'))),
        'opportunity_id':'UO-EXACT','symbol':'ETHFIUSDT',
        'opportunity_first_seen_at':FIRST,'source_opportunity_evaluated_at':SRC,
        'observed_at':OBS,'market_data_as_of':OBS,'causal_boundary_verified':True,
        'context_complete':True,'error_code':None,'shadow_only':True,
        'retrospective_join':False,'future_source_read':False,'outcome_source_read':False,
        'decision_authority':'NONE','execution_effect':'NONE',
        'source_cutoffs':{'btc_closed_bar_cutoff_at':'2026-10-17T22:15:00Z',
                          'coin_closed_bar_cutoff_at':'2026-10-17T22:15:00Z'},
        'relative_strength':{'coin_vs_btc_1h_pct_points':2.2,
                             'coin_vs_btc_4h_pct_points':-0.5,
                             'coin_vs_btc_24h_pct_points':1.25,
                             'rs_slope_1h_pp':0.8},
    }
    market={'model':'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1','observed_at':OBS,
            'upstream':{'model':'SPOT_V4_UNIFIED_OPPORTUNITY_V1','evaluated_at':SRC},
            'decision_authority':'NONE','execution_effect':'NONE',
            'ready_mutation':False,'live_order_change':False,
            'contexts':[context]}
    return market,original,[row]

def projection(market,original,rows,now=NOW):
    return verified_opportunity_market_rs(market_state=market,opportunity_state=original,
                                           evaluated_at=now,current_rows=rows)

def test_closed_bar_source_bound_market_rs_remains_non_authoritative():
    m,o,rows=sample()
    rs=projection(m,o,rows)
    assert set(rs)=={'UO-EXACT'}
    assert rs['UO-EXACT']['rs_vs_btc_1h_pp']==2.2
    assert rs['UO-EXACT']['rs_vs_btc_4h_pp']==-0.5
    assert rs['UO-EXACT']['rs_vs_btc_24h_pp']==1.25
    assert rs['UO-EXACT']['forward_rs_slope_1h_pp']==0.8
    assert rs['UO-EXACT']['generation_bound'] is False
    assert rs['UO-EXACT']['episode_bound'] is False
    compared=compare_current_candidates(rows,evaluated_at=NOW,observational_market_rs=rs)
    assert compared['primary4_compared'][0]['relative_strength_source_present'] is True
    assert compared['primary4_compared'][0]['entry_plan_authorized'] is False
    assert compared['best_coin_now'] is None
    assert compared['ready_mutation'] is False and compared['live_order_change'] is False

def test_fail_closed_packet_identity_mutations():
    mutations=[
      lambda m,o,r: m.update(model='WRONG_MODEL'),
      lambda m,o,r: m.update(decision_authority='TRADE'),
      lambda m,o,r: m.update(ready_mutation=True),
      lambda m,o,r: m['upstream'].update(evaluated_at='2026-10-17T22:20:00Z'),
      lambda m,o,r: m.update(observed_at='2026-10-17T22:31:00Z'),
      lambda m,o,r: m['contexts'][0].update(symbol='BTCUSDT'),
      lambda m,o,r: m['contexts'][0].update(opportunity_id='UO-OTHER'),
      lambda m,o,r: m['contexts'][0].update(opportunity_first_seen_at='2026-10-17T22:04:00Z'),
      lambda m,o,r: m['contexts'][0].update(source_opportunity_evaluated_at='2026-10-17T22:18:00Z'),
      lambda m,o,r: m['contexts'][0].update(context_complete=False),
      lambda m,o,r: m['contexts'][0].update(causal_boundary_verified=False),
      lambda m,o,r: m['contexts'][0].update(future_source_read=True),
      lambda m,o,r: m['contexts'][0].update(retrospective_join=True),
      lambda m,o,r: m['contexts'][0].update(decision_authority='READY'),
      lambda m,o,r: m['contexts'][0]['source_cutoffs'].update(coin_closed_bar_cutoff_at='2026-10-17T22:31:00Z'),
      lambda m,o,r: m['contexts'][0]['relative_strength'].update(coin_vs_btc_1h_pct_points=float('nan')),
      lambda m,o,r: m['contexts'][0]['relative_strength'].update(coin_vs_btc_24h_pct_points=None),
      lambda m,o,r: r[0].update(identity_quality='SYMBOL_ONLY'),
      lambda m,o,r: r[0].update(episode_index=0),
      lambda m,o,r: r[0].update(episode_index=True),
      lambda m,o,r: r[0].update(source_membership=['MARKET_MOVER']),
      lambda m,o,r: r[0].update(first_seen_at=None),
      lambda m,o,r: m['contexts'].append(deepcopy(m['contexts'][0])),
      lambda m,o,r: o['opportunities'].append(deepcopy(o['opportunities'][0])),
      lambda m,o,r: r.append(deepcopy(r[0])),
    ]
    for mutate in mutations:
        m,o,rows=sample();mutate(m,o,rows)
        assert projection(m,o,rows)=={},mutate

def test_stale_and_future_market_packets_do_not_project():
    m,o,rows=sample()
    assert projection(m,o,rows,now='2026-10-17T22:49:00Z')=={}
    assert projection(m,o,rows,now='2026-10-17T22:26:00Z')=={}

def test_packet_missing_generation_cannot_promote_exact_ready_or_best_coin():
    m,o,rows=sample()
    rows[0].update(canonical_ready=True,current_ready_identity_source='EXACT_ACTIVE_BS_AND_PAPER_READY',
                   current_plan_available=True,generation_id='UG-EXACT',
                   signal_id='BSP-EXACT',plan_hash='SHA-EXACT')
    valid=projection(m,o,rows)
    assert valid['UO-EXACT']['generation_bound'] is False
    q=compare_current_candidates(rows,evaluated_at=NOW,observational_market_rs=valid)
    assert q['exact_canonical_ready_count']==1
    assert q['best_coin_now'] is None
    assert q['primary4_compared'][0]['entry_plan_authorized'] is False

def test_default_existing_reconciliation_has_no_market_rs_and_remains_backwards_compatible():
    r=build_candidate_reconciliation(unified_opportunities=sample()[1]['opportunities'],
        canonical_contexts=[],ready_pending_positions=[],early_evidence_candidates=[],
        signal_history=[],market_movers={},evaluated_at=NOW,enable_primary4=True)
    c=r['comparative_selection']
    assert c['candidate_count']==1
    assert c['primary4_compared'][0]['relative_strength_source_present'] is False if c['primary4_compared'] else True
    assert c['best_coin_now'] is None

def test_equivalent_utc_timestamp_encodings_are_not_false_negative():
    m,o,rows=sample()
    m['upstream']['evaluated_at']='2026-10-17T22:26:00+00:00'
    m['contexts'][0]['source_opportunity_evaluated_at']='2026-10-17T22:26:00+00:00'
    m['contexts'][0]['opportunity_first_seen_at']='2026-10-17T22:05:00+00:00'
    assert projection(m,o,rows)['UO-EXACT']['market_context_id']==_context_id('UO-EXACT',datetime.fromisoformat(OBS.replace('Z','+00:00')))

def test_both_same_symbol_different_opportunity_rejected_for_comparison_source():
    m,o,rows=sample()
    rows.append(dict(rows[0],opportunity_id='UO-OTHER',episode_index=46))
    assert projection(m,o,rows)=={}

def test_existing_candidate_reconciliation_integrates_verified_source_without_ranking():
    m,o,rows=sample()
    o['opportunities'][0]['fast_strength_evidence']={'qualification_status':'EARLY_ARMED'}
    result=build_candidate_reconciliation(
        unified_opportunities=o['opportunities'],canonical_contexts=[],
        ready_pending_positions=[],early_evidence_candidates=[],signal_history=[],
        market_movers={},evaluated_at=NOW,enable_primary4=True,
        market_context_state=m,opportunity_source_state=o,market_context_as_of=NOW)
    cmp=result['comparative_selection']
    assert cmp['candidate_count']==1 and len(cmp['primary4_compared'])==1
    x=cmp['primary4_compared'][0]
    assert x['relative_strength_source_present'] is True
    assert x['relative_strength_vs_btc_source_observational']['rs_vs_btc_1h_pp']==2.2
    assert x['relative_strength_vs_btc_source_observational']['generation_bound'] is False
    assert result['rows'][0]['canonical_ready'] is False
    assert cmp['best_coin_now'] is None
    assert cmp['ready_mutation'] is False and cmp['paper_mutation'] is False


def test_market_context_id_must_match_original_producer_snapshot_digest():
    m,o,rows=sample()
    m['contexts'][0]['market_context_id']='MC-FAKE-FROM-OTHER-CYCLE'
    assert projection(m,o,rows)=={}

def test_market_context_id_independent_of_timestamp_spelling_but_bound_to_instant():
    m,o,rows=sample()
    m['contexts'][0]['observed_at']=OBS.replace('Z','+00:00')
    assert projection(m,o,rows)['UO-EXACT']['opportunity_id']=='UO-EXACT'
    m['contexts'][0]['observed_at']='2026-10-17T22:29:00Z'
    assert projection(m,o,rows)=={}


def market_snapshot_with_btc_usdtd():
    m,o,rows=sample()
    c=m['contexts'][0]
    c['source_cutoffs']['usdt_d_sample_at']='2026-10-17T22:27:00Z'
    c['btc']={
        'btc_context_complete':True,
        'btc_closed_bar_cutoff_at':'2026-10-17T22:15:00Z',
        'btc_stress_state':'NEUTRAL',
        'btc_ret_1h_pct':0.5,
        'btc_ret_4h_pct':1.5,
        'btc_ret_24h_pct':2.5,
    }
    c['usdt_d']={
        'usdt_d_available':True,'usdt_d_context_complete':True,
        'usdt_d_freshness':'FRESH','usdt_d_maturity':'FULL',
        'usdt_d_sample_at':'2026-10-17T22:27:00Z',
        'usdt_d_pct':6.4,
        'usdt_d_delta_1h_pct_points':-0.02,
        'usdt_d_delta_4h_pct_points':-0.03,
        'usdt_d_transition_state':'CONFIRMED_DOWN',
        'usdt_d_source':'coingecko_global_market_cap_percentage_usdt',
        'usdt_d_source_mode':'FALLBACK',
    }
    c['macro_context_ref']={
        'macro_context_id':'CMC-TEST','macro_context_as_of':'2026-10-17T22:27:00Z',
        'status':'AVAILABLE','source_complete':False,
        'reaction_source_complete':False,
        'degraded_sources':['MACRO_CALENDAR_PARTIAL'],
    }
    return m,o,rows


def test_btc_usdtd_verified_only_on_exact_current_market_context():
    m,o,rows=market_snapshot_with_btc_usdtd()
    p=projection(m,o,rows)
    obs=p['UO-EXACT']['btc_usdtd_observational']
    assert obs['market_context_id']==p['UO-EXACT']['market_context_id']
    assert obs['btc_ret_24h_pct']==2.5
    assert obs['usdt_d_delta_1h_pp']==-0.02
    assert obs['usdt_d_source_mode']=='FALLBACK'
    assert obs['usdt_d_sample_at']=='2026-10-17T22:27:00Z'
    assert obs['macro_context_id']=='CMC-TEST'
    assert obs['macro_degraded'] is True
    assert obs['macro_source_complete'] is False
    assert obs['macro_reaction_source_complete'] is False
    assert obs['generation_bound'] is False and obs['episode_bound'] is False
    q=compare_current_candidates(rows,evaluated_at=NOW,observational_market_rs=p)
    first=q['primary4_compared'][0]
    assert first['btc_usdtd_source_present'] is True
    assert first['btc_usdtd_source_observational']==obs
    assert 'BTC_USDTD_CONTEXT_ID_NOT_BOUND_TO_COMPARISON' not in first['comparison_gaps']
    assert 'RELATIVE_STRENGTH_1H_4H_24H_NOT_PROJECTED' not in first['comparison_gaps']
    assert 'FORWARD_RS_SLOPE_NOT_PROJECTED' not in first['comparison_gaps']
    assert 'MACRO_CONTEXT_SOURCE_INCOMPLETE' in first['comparison_gaps']
    assert 'MACRO_CONTEXT_SOURCE_INCOMPLETE' in q['required_comparison_evidence_not_projected']
    assert q['best_coin_now'] is None
    assert first['entry_plan_authorized'] is False
    assert q['ready_mutation'] is False and q['paper_mutation'] is False
    assert q['be_mutation'] is False and q['live_order_change'] is False


def test_invalid_btc_usdtd_data_suppresses_only_market_telemetry_not_rs():
    mutations=[
        lambda c: c['btc'].update(btc_context_complete=False),
        lambda c: c['btc'].update(btc_ret_24h_pct=None),
        lambda c: c['btc'].update(btc_ret_1h_pct=float('inf')),
        lambda c: c['btc'].update(btc_closed_bar_cutoff_at='2026-10-17T22:14:59Z'),
        lambda c: c['btc'].update(btc_closed_bar_cutoff_at='2026-10-17T22:29:00Z'),
        lambda c: c['usdt_d'].update(usdt_d_maturity='IMMATURE'),
        lambda c: c['usdt_d'].update(usdt_d_freshness='STALE'),
        lambda c: c['usdt_d'].update(usdt_d_available=False),
        lambda c: c['usdt_d'].update(usdt_d_source=''),
        lambda c: c['usdt_d'].update(usdt_d_sample_at='2026-10-17T22:29:00Z'),
        lambda c: c['source_cutoffs'].update(usdt_d_sample_at='2026-10-17T22:26:00Z'),
        lambda c: c['usdt_d'].update(usdt_d_pct=float('nan')),
        lambda c: c['usdt_d'].update(usdt_d_delta_4h_pct_points=None),
    ]
    for mutate in mutations:
        m,o,rows=market_snapshot_with_btc_usdtd()
        mutate(m['contexts'][0])
        p=projection(m,o,rows)
        assert set(p)=={'UO-EXACT'}
        assert p['UO-EXACT']['rs_vs_btc_24h_pp']==1.25
        assert p['UO-EXACT']['btc_usdtd_observational'] is None,mutate
        first=compare_current_candidates(rows,evaluated_at=NOW,observational_market_rs=p)['primary4_compared'][0]
        assert first['btc_usdtd_source_present'] is False
        assert 'BTC_USDTD_CONTEXT_ID_NOT_BOUND_TO_COMPARISON' in first['comparison_gaps']


def test_incomplete_or_unproven_macro_never_marked_complete():
    for modify in [
        lambda c:c.pop('macro_context_ref'),
        lambda c:c['macro_context_ref'].update(macro_context_as_of='2026-10-17T22:29:00Z'),
        lambda c:c['macro_context_ref'].update(macro_context_id=''),
        lambda c:c['macro_context_ref'].update(source_complete=None),
    ]:
        m,o,rows=market_snapshot_with_btc_usdtd()
        modify(m['contexts'][0])
        x=projection(m,o,rows)['UO-EXACT']['btc_usdtd_observational']
        assert x['macro_degraded'] is True
        assert x['macro_source_complete'] is False or x['macro_context_id'] is None


def test_market_source_rejects_non_current_context_identity_even_with_good_btc_usdtd():
    m,o,rows=market_snapshot_with_btc_usdtd()
    m['contexts'][0]['market_context_id']='MC-WRONG'
    assert projection(m,o,rows)=={}
    m,o,rows=market_snapshot_with_btc_usdtd()
    rows[0]['identity_quality']='SYMBOL_ONLY'
    assert projection(m,o,rows)=={}


def test_missing_slope_remains_explicit_comparison_gap():
    m,o,rows=market_snapshot_with_btc_usdtd()
    m['contexts'][0]['relative_strength']['rs_slope_1h_pp']=None
    r=projection(m,o,rows)
    q=compare_current_candidates(rows,evaluated_at=NOW,observational_market_rs=r)
    x=q['primary4_compared'][0]
    assert x['btc_usdtd_source_present'] is True
    assert x['relative_strength_source_present'] is True
    assert 'FORWARD_RS_SLOPE_NOT_PROJECTED' in x['comparison_gaps']
    assert 'RELATIVE_STRENGTH_1H_4H_24H_NOT_PROJECTED' not in x['comparison_gaps']
    assert q['best_coin_now'] is None
