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


def flow_qualification_fixture():
    """Existing original P6 research fixture, not live balance or execution."""
    m,o,rows=sample()
    observed=OBS
    late='2026-10-17T22:28:50Z'
    ctx={
        'model':'SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1',
        'market_context_id':m['contexts'][0]['market_context_id'],
        'opportunity_id':'UO-EXACT',
        'symbol':'ETHFIUSDT',
        'evaluated_at':late,
        'entry_policy_status':'ENTRYABLE_RESEARCH_CANDIDATE',
        'decision_authority':'RESEARCH_ONLY',
        'execution_effect':'NONE','shadow_only':True,
        'ready_mutation':False,'paper_mutation':False,'live_order_change':False,
        'future_source_read':False,'outcome_source_read':False,
        'retrospective_join':False,
        'entry_momentum_flow_guard':{
            'closed_bar_only':True,
            'flow':{'available':True,
                    'closed_bar_only':True,'literal_net_capital_flow':False,
                    'source':'BINANCE_SPOT_KLINE_TAKER_PROXY',
                    'taker_last3_complete':True,
                    'taker_buy_ratio_1h':0.57,
                    'rvol_1h_vs_prior3h':1.75,
                    'taker_positive_bars_last3':2,
                    'taker_negative_bars_last3':1}},
        'liquidity':{
            'observed_at':'2026-10-17T22:28:30Z',
            'bid_price':10.,'ask_price':10.01,
            'bid_qty':100.,'ask_qty':90.,
            'quote_volume_24h':900000.,
            'spread_pct':(10.01-10)/10.005*100,
            'exchange_status':'TRADING','is_spot_trading_allowed':True,
            'execution_filters_deferred_to_be':True},
    }
    f={
        'model':'SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1',
        'evaluated_at':late,'contexts':[ctx],
        'upstream':{'market_model':'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1'},
        'decision_authority':'RESEARCH_ONLY','execution_effect':'NONE',
        'shadow_only':True,'opportunity_identity_preserved':True,
        'ready_mutation':False,'paper_mutation':False,'live_order_change':False,
    }
    return m,o,rows,f


def test_p6_verified_flow_and_quote_remain_observational_and_nontrading():
    from spot_v4_web.comparative_market_rs import verified_source_flow_liquidity
    m,o,rows,f=flow_qualification_fixture()
    rs=projection(m,o,rows)
    out=verified_source_flow_liquidity(final_state=f,market_state=m,
            evaluated_at=NOW,verified_rs=rs)
    assert set(out)=={'UO-EXACT'}
    e=out['UO-EXACT']
    assert e['market_context_id']==rs['UO-EXACT']['market_context_id']
    assert e['closed_bar_flow_proxy']['source']=='BINANCE_SPOT_KLINE_TAKER_PROXY'
    assert e['closed_bar_flow_proxy']['literal_net_capital_flow'] is False
    assert e['spot_quote_liquidity']['spread_pct']>0
    assert e['spot_quote_liquidity']['depth_execution_not_verified'] is True
    assert e['immediate_flow_verified'] is False
    assert e['execution_liquidity_verified'] is False
    cmp=compare_current_candidates(rows,evaluated_at=NOW,
           observational_market_rs=rs,observational_flow_liquidity=out)
    z=cmp['primary4_compared'][0]
    assert z['closed_bar_flow_proxy_present'] is True
    assert z['spot_quote_liquidity_present'] is True
    assert 'IMMEDIATE_FLOW_AND_EXECUTION_LIQUIDITY_UNVERIFIED' in z['comparison_gaps']
    assert z['entry_plan_authorized'] is False
    assert cmp['best_coin_now'] is None
    assert all(cmp[k] is False for k in ('ready_mutation','paper_mutation','be_mutation','live_order_change'))


def test_p6_context_identity_authority_and_time_fail_closed():
    from spot_v4_web.comparative_market_rs import verified_source_flow_liquidity
    mutations=[
        lambda f:f.update(model='WRONG'),
        lambda f:f.update(decision_authority='READY'),
        lambda f:f.update(live_order_change=True),
        lambda f:f.update(evaluated_at='2026-10-17T22:27:00Z'),
        lambda f:f.update(evaluated_at='2026-10-17T22:32:00Z'),
        lambda f:f['upstream'].update(market_model='WRONG'),
        lambda f:f['contexts'][0].update(market_context_id='MC-FORGED'),
        lambda f:f['contexts'][0].update(opportunity_id='UO-OTHER'),
        lambda f:f['contexts'][0].update(symbol='BTCUSDT'),
        lambda f:f['contexts'][0].update(retrospective_join=True),
        lambda f:f['contexts'][0].update(future_source_read=True),
        lambda f:f['contexts'][0].update(paper_mutation=True),
        lambda f:f['contexts'].append(deepcopy(f['contexts'][0])),
    ]
    for change in mutations:
        m,o,rows,f=flow_qualification_fixture()
        change(f)
        rs=projection(m,o,rows)
        assert verified_source_flow_liquidity(final_state=f,market_state=m,
            evaluated_at=NOW,verified_rs=rs)=={},change


def test_p6_invalid_flow_suppressed_without_inventing_live_taker():
    from spot_v4_web.comparative_market_rs import verified_source_flow_liquidity
    mutations=[
      lambda g:g['flow'].update(source='BINANCE_LIVE_TAKER'),
      lambda g:g['flow'].update(taker_buy_ratio_1h=float('nan')),
      lambda g:g['flow'].update(rvol_1h_vs_prior3h=-1),
      lambda g:g['flow'].update(taker_buy_ratio_1h=2),
      lambda g:g['flow'].update(taker_last3_complete=False),
      lambda g:g['flow'].update(literal_net_capital_flow=True),
      lambda g:g['flow'].update(taker_positive_bars_last3=3,taker_negative_bars_last3=1),
    ]
    for change in mutations:
        m,o,rows,f=flow_qualification_fixture()
        change(f['contexts'][0]['entry_momentum_flow_guard'])
        rs=projection(m,o,rows)
        out=verified_source_flow_liquidity(final_state=f,market_state=m,
            evaluated_at=NOW,verified_rs=rs)
        assert out['UO-EXACT']['closed_bar_flow_proxy'] is None,change
        assert out['UO-EXACT']['spot_quote_liquidity'] is not None


def test_p6_bad_spread_nonspot_or_future_quote_suppressed_without_false_liquidity():
    from spot_v4_web.comparative_market_rs import verified_source_flow_liquidity
    mutations=[
       lambda l:l.update(ask_price=9.),
       lambda l:l.update(spread_pct=float('inf')),
       lambda l:l.update(spread_pct=5),
       lambda l:l.update(quote_volume_24h=None),
       lambda l:l.update(exchange_status='HALT'),
       lambda l:l.update(is_spot_trading_allowed=False),
       lambda l:l.update(observed_at='2026-10-17T22:29:50Z'),
       lambda l:l.update(observed_at='2026-10-17T22:24:00Z'),
    ]
    for change in mutations:
        m,o,rows,f=flow_qualification_fixture()
        change(f['contexts'][0]['liquidity'])
        rs=projection(m,o,rows)
        out=verified_source_flow_liquidity(final_state=f,market_state=m,
            evaluated_at=NOW,verified_rs=rs)
        assert out['UO-EXACT']['spot_quote_liquidity'] is None,change
        assert out['UO-EXACT']['closed_bar_flow_proxy'] is not None


def previous_p6_fixture():
    from spot_v4_web.comparative_market_rs import (
        verified_p6_previous_cycle_pending, verified_source_flow_liquidity)
    m,o,rows,f=flow_qualification_fixture()
    f['evaluated_at']='2026-10-17T22:27:45Z'
    f['contexts'][0]['evaluated_at']=f['evaluated_at']
    f['contexts'][0]['market_context_id']='MC-OLDER-CYCLE'
    rs=projection(m,o,rows)
    evidence=verified_source_flow_liquidity(final_state=f, market_state=m,
        evaluated_at=NOW, verified_rs=rs)
    pending=verified_p6_previous_cycle_pending(final_state=f,market_state=m,
        evaluated_at=NOW,verified_rs=rs)
    return m,o,rows,f,rs,evidence,pending


def test_p6_previous_cycle_is_wait_not_zero_flow_or_trade_signal():
    m,o,rows,f,rs,evidence,pending=previous_p6_fixture()
    assert set(rs)=={'UO-EXACT'}
    assert evidence=={}  # Never recycle prior P6 against current MC
    assert pending is True
    q=compare_current_candidates(rows,evaluated_at=NOW,
        observational_market_rs=rs,observational_flow_liquidity=evidence,
        p6_previous_cycle_pending=pending)
    z=q['primary4_compared'][0]
    assert z['p6_source_alignment_status']=='WAIT_P6_SAME_MARKET_CONTEXT'
    assert z['p6_previous_cycle_not_admitted'] is True
    assert z['closed_bar_flow_proxy_present'] is False
    assert z['spot_quote_liquidity_present'] is False
    assert z['flow_liquidity_source_observational'] is None
    assert 'WAIT_P6_SAME_MARKET_CONTEXT' in z['comparison_gaps']
    assert 'LIQUIDITY_FLOW_NOT_PROJECTED' in z['comparison_gaps']
    assert q['primary4_p6_source_status_counts']=={'WAIT_P6_SAME_MARKET_CONTEXT':1}
    assert q['best_coin_now'] is None
    assert z['entry_plan_authorized'] is False
    assert all(q[k] is False for k in ('ready_mutation','paper_mutation','be_mutation','live_order_change'))


def test_p6_current_matching_packet_is_partial_observation_not_wait():
    from spot_v4_web.comparative_market_rs import (
        verified_p6_previous_cycle_pending, verified_source_flow_liquidity)
    m,o,rows,f=flow_qualification_fixture()
    rs=projection(m,o,rows)
    pending=verified_p6_previous_cycle_pending(final_state=f,market_state=m,
        evaluated_at=NOW,verified_rs=rs)
    evidence=verified_source_flow_liquidity(final_state=f,market_state=m,
        evaluated_at=NOW,verified_rs=rs)
    assert pending is False
    assert evidence
    q=compare_current_candidates(rows,evaluated_at=NOW,
        observational_market_rs=rs,observational_flow_liquidity=evidence,
        p6_previous_cycle_pending=pending)
    z=q['primary4_compared'][0]
    assert z['p6_source_alignment_status']=='P6_PARTIAL_OBSERVATION'
    assert 'WAIT_P6_SAME_MARKET_CONTEXT' not in z['comparison_gaps']
    assert 'IMMEDIATE_FLOW_AND_EXECUTION_LIQUIDITY_UNVERIFIED' in z['comparison_gaps']
    assert q['best_coin_now'] is None


def test_malformed_absent_future_or_stale_p6_never_claimed_wait():
    from spot_v4_web.comparative_market_rs import verified_p6_previous_cycle_pending
    mutations=[
      lambda f:f.update(model='BOGUS'),
      lambda f:f.update(decision_authority='READY'),
      lambda f:f.update(live_order_change=True),
      lambda f:f.update(shadow_only=False),
      lambda f:f.update(contexts=[]),
      lambda f:f['contexts'][0].update(ready_mutation=True),
      lambda f:f['contexts'][0].update(market_context_id=None),
      lambda f:f['upstream'].update(market_model='INVALID'),
      lambda f:f.update(evaluated_at='2026-10-17T22:00:00Z'),
      lambda f:f.update(evaluated_at='2026-10-17T22:31:00Z'),
      lambda f:f.update(evaluated_at='WRONG'),
    ]
    for mutate in mutations:
        m,o,rows,f,rs,evidence,pending=previous_p6_fixture()
        mutate(f)
        assert verified_p6_previous_cycle_pending(final_state=f,
           market_state=m,evaluated_at=NOW,verified_rs=rs) is False,mutate
        q=compare_current_candidates(rows,evaluated_at=NOW,
           observational_market_rs=rs,observational_flow_liquidity={},
           p6_previous_cycle_pending=False)
        assert q['primary4_compared'][0]['p6_source_alignment_status']=='P6_EVIDENCE_UNAVAILABLE'
        assert q['best_coin_now'] is None


def test_unverified_market_identity_prevents_p6_wait_even_with_previous_packet():
    from spot_v4_web.comparative_market_rs import verified_p6_previous_cycle_pending
    m,o,rows,f,rs,_,_=previous_p6_fixture()
    rows[0]['identity_quality']='SYMBOL_ONLY'
    broken=projection(m,o,rows)
    assert broken=={}
    pending=verified_p6_previous_cycle_pending(final_state=f,market_state=m,
        evaluated_at=NOW,verified_rs=broken)
    assert pending is False
    q=compare_current_candidates(rows,evaluated_at=NOW,
        observational_market_rs=broken,p6_previous_cycle_pending=pending)
    assert q['primary4_compared'][0]['p6_source_alignment_status']=='MARKET_CONTEXT_UNVERIFIED'
    assert q['best_coin_now'] is None


def test_p6_matched_without_valid_taker_or_spot_quote_is_unavailable_not_wait():
    m,o,rows,f,rs,evidence,pending=previous_p6_fixture()
    q=compare_current_candidates(rows,evaluated_at=NOW,
        observational_market_rs=rs,observational_flow_liquidity={},
        p6_previous_cycle_pending=False)
    assert q['primary4_compared'][0]['p6_source_alignment_status']=='P6_EVIDENCE_UNAVAILABLE'
    assert q['primary4_compared'][0]['closed_bar_flow_proxy_present'] is False
    assert q['primary4_compared'][0]['entry_plan_authorized'] is False


def test_p6_quote_coverage_matches_original_entryable_only_sampling_policy():
    from spot_v4_web.comparative_market_rs import verified_source_flow_liquidity
    m,o,rows,f=flow_qualification_fixture()
    rs=projection(m,o,rows)
    states=[
        ('ENTRYABLE_RESEARCH_CANDIDATE', True,
            'TOP_OF_BOOK_OBSERVED_EXECUTION_UNVERIFIED', True),
        ('ENTRYABLE_RESEARCH_CANDIDATE', False,
            'ENTRYABLE_QUOTE_UNAVAILABLE', False),
        ('WAIT_RETEST', False,
            'NOT_REQUESTED_BY_P6_ENTRY_POLICY', False),
        ('WAIT_GEOMETRY', False,
            'NOT_REQUESTED_BY_P6_ENTRY_POLICY', False),
        ('WAIT_REQUALIFICATION', False,
            'NOT_REQUESTED_BY_P6_ENTRY_POLICY', False),
        ('WAIT_THESIS_RESET', False,
            'NOT_REQUESTED_BY_P6_ENTRY_POLICY', False),
        (None, False, 'P6_ENTRY_POLICY_UNVERIFIED', False),
        ('FUTURE_STATUS', False, 'P6_ENTRY_POLICY_UNVERIFIED', False),
        ('WAIT_RETEST', True, 'P6_POLICY_QUOTE_CONFLICT', False),
    ]
    for policy,quote_present,want,accepted_quote in states:
        x=deepcopy(f)
        x['contexts'][0]['entry_policy_status']=policy
        if not quote_present:x['contexts'][0]['liquidity']={}
        out=verified_source_flow_liquidity(final_state=x,market_state=m,
             evaluated_at=NOW,verified_rs=rs)
        assert 'UO-EXACT' in out,(policy,quote_present)
        e=out['UO-EXACT']
        assert e['spot_quote_collection_state']==want
        assert bool(e['spot_quote_liquidity']) is accepted_quote
        assert e['spot_quote_policy_source']=='ORIGINAL_P6_ENTRYABLE_ONLY'
        assert e['closed_bar_flow_evidence_class']=='CLOSED_BAR_TAKER_PROXY_ONLY'
        assert e['immediate_flow_verified'] is False
        assert e['execution_liquidity_verified'] is False
        z=compare_current_candidates(rows,evaluated_at=NOW,
            observational_market_rs=rs,observational_flow_liquidity=out)
        a=z['primary4_compared'][0]
        assert a['spot_quote_collection_state']==want
        assert a['spot_quote_liquidity_present'] is accepted_quote
        if want=='NOT_REQUESTED_BY_P6_ENTRY_POLICY':
            assert 'SPOT_QUOTE_NOT_SAMPLED_BY_P6_ENTRY_POLICY' in a['comparison_gaps']
            assert 'SPOT_QUOTE_LIQUIDITY_UNAVAILABLE' not in a['comparison_gaps']
        if want=='ENTRYABLE_QUOTE_UNAVAILABLE':
            assert 'SPOT_QUOTE_LIQUIDITY_UNAVAILABLE' in a['comparison_gaps']
        if want=='TOP_OF_BOOK_OBSERVED_EXECUTION_UNVERIFIED':
            assert 'SPOT_QUOTE_LIQUIDITY_UNAVAILABLE' not in a['comparison_gaps']
        assert a['immediate_flow_evidence_class']=='CLOSED_BAR_TAKER_PROXY_ONLY'
        assert z['primary4_quote_collection_counts']=={want:1}
        assert z['best_coin_now'] is None
        assert z['ready_mutation'] is False and z['live_order_change'] is False


def test_quote_sample_policy_never_substitutes_missing_previous_p6():
    m,o,rows,f,rs,evidence,pending=previous_p6_fixture()
    q=compare_current_candidates(rows,evaluated_at=NOW,
        observational_market_rs=rs,observational_flow_liquidity=evidence,
        p6_previous_cycle_pending=pending)
    x=q['primary4_compared'][0]
    assert x['p6_source_alignment_status']=='WAIT_P6_SAME_MARKET_CONTEXT'
    assert x['spot_quote_collection_state']=='P6_SOURCE_NOT_VERIFIED'
    assert x['immediate_flow_evidence_class']=='NO_SOURCE_BOUND_FLOW_EVIDENCE'
    assert x['spot_quote_liquidity_present'] is False
    assert q['primary4_quote_collection_counts']=={'P6_SOURCE_NOT_VERIFIED':1}
    assert q['best_coin_now'] is None


def test_no_closed_bar_proxy_never_becomes_verified_immediate_flow():
    from spot_v4_web.comparative_market_rs import verified_source_flow_liquidity
    m,o,rows,f=flow_qualification_fixture()
    rs=projection(m,o,rows)
    f['contexts'][0]['entry_momentum_flow_guard']['flow']['available']=False
    out=verified_source_flow_liquidity(final_state=f,market_state=m,
                                       evaluated_at=NOW,verified_rs=rs)
    e=out['UO-EXACT']
    assert e['closed_bar_flow_proxy'] is None
    assert e['closed_bar_flow_evidence_class']=='CLOSED_BAR_FLOW_PROXY_UNAVAILABLE'
    assert e['spot_quote_liquidity'] is not None
    z=compare_current_candidates(rows,evaluated_at=NOW,
        observational_market_rs=rs,observational_flow_liquidity=out)
    assert z['primary4_compared'][0]['immediate_flow_evidence_class']=='CLOSED_BAR_FLOW_PROXY_UNAVAILABLE'
    assert 'IMMEDIATE_FLOW_AND_EXECUTION_LIQUIDITY_UNVERIFIED' in z['primary4_compared'][0]['comparison_gaps']
    assert z['best_coin_now'] is None


def test_primary4_exact_coin_return_source_positive_and_negative_controls():
    m,o,rows=sample()
    ctx=m['contexts'][0]
    ctx['coin_context']={
        'closed_bar_cutoff_at':ctx['source_cutoffs']['coin_closed_bar_cutoff_at'],
        'bars_5m':100,'bars_15m':120,
        'ret_5m_pct':0.22,'ret_15m_pct':0.51,
        'ret_1h_pct':-0.4,'ret_4h_pct':-1.2,'ret_24h_pct':-4.5
    }
    good=projection(m,o,rows)['UO-EXACT']['coin_momentum']
    assert good['returns_pct']['5m']==0.22
    assert good['structural_trend_verified'] is False
    assert good['daily_24h_proxy_only'] is True
    assert good['ready_authority'] is False
    ctx['coin_context']['closed_bar_cutoff_at']='2026-10-17T22:10:00Z'
    assert projection(m,o,rows)['UO-EXACT']['coin_momentum'] is None
    ctx['coin_context']['closed_bar_cutoff_at']=ctx['source_cutoffs']['coin_closed_bar_cutoff_at']
    ctx['coin_context']['ret_4h_pct']=float('nan')
    assert projection(m,o,rows)['UO-EXACT']['coin_momentum'] is None
