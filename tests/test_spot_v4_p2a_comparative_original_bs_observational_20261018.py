"""P2-A exact BS comparison: no hypothetical win, score or READY inference."""
from copy import deepcopy
from spot_v4_web.comparative_selection import compare_current_candidates, _TRADE_COMPARISON_GAPS
from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation


def row(symbol='ACEUSDT', *, ready=False, slot=1):
    return {
        'symbol':symbol,'opportunity_id':'UO-'+symbol,'episode_index':7,
        'identity_quality':'EXACT_OPPORTUNITY','source_membership':['PURE_BS','CURRENT_CANONICAL_PLAN'],
        'current_disposition':'PRIORITY_NOW' if ready else 'NEAR_ENTRY',
        'canonical_ready':ready, 'current_ready_identity_source':('EXACT_ACTIVE_BS_AND_PAPER_READY' if ready else None),
        'current_plan_available':ready,'generation_id':'UG-GOOD' if ready else None,
        'signal_id':'BSP-GOOD' if ready else None,'plan_hash':'hash-good' if ready else None,
        'canonical_lane':'FAST','canonical_lane_source':'CURRENT_BS_EXACT_GENERATION',
        'included_in_primary_4':slot is not None,'primary4_slot':slot,
        'operational_explanation': {'why':{'text':'Original BS candidate waiting retest'},
            'blocker':{'code':'WAIT_GEOMETRY'},'next':{'condition':'VALID_PLAN_GEOMETRY'}},
        'source_freshness':{},'first_seen_at':'2026-10-17T01:00:00Z',
    }


def check_unauthorized(comparison):
    assert comparison['best_coin_now'] is None
    assert comparison['decision_authority']=='NONE'
    assert comparison['ready_mutation'] is False and comparison['paper_mutation'] is False
    assert comparison['be_mutation'] is False and comparison['live_order_change'] is False
    assert comparison['best_coin_reason']=='INSUFFICIENT_RS_FLOW_STRUCTURE_RISK_COMPARABILITY'


def test_near_entry_geometry_blocker_is_not_suggested_as_best_coin():
    x=compare_current_candidates([row()],evaluated_at='2026-10-17T22:00:00Z')
    check_unauthorized(x)
    assert x['exact_canonical_ready_count']==0
    assert x['primary4_discovery_not_trade_ranking'] is True
    assert x['primary4_compared'][0]['blocker_bs']=='WAIT_GEOMETRY'
    assert x['primary4_compared'][0]['next_bs']=='VALID_PLAN_GEOMETRY'
    assert x['primary4_compared'][0]['canonical_ready_identity_verified'] is False
    assert len(x['required_comparison_evidence_not_projected'])==5


def test_valid_exact_ready_is_visible_but_not_sold_as_best_without_rs_and_risk():
    x=compare_current_candidates([row(ready=True)],evaluated_at='2026-10-17T22:00:00Z')
    check_unauthorized(x)
    assert x['verified_ready_symbols']==['ACEUSDT']
    assert x['exact_canonical_ready_count']==1
    assert x['primary4_compared'][0]['canonical_lane']=='FAST'
    assert x['primary4_compared'][0]['entry_plan_authorized'] is False


def test_false_or_symbol_only_ready_is_never_eligible():
    variants=[
        lambda x:x.update(identity_quality='SYMBOL_ONLY'),
        lambda x:x.update(opportunity_id=None),
        lambda x:x.update(episode_index=None),
        lambda x:x.update(episode_index=True),
        lambda x:x.update(source_membership=['MARKET_MOVER']),
        lambda x:x.update(current_ready_identity_source=None),
        lambda x:x.update(generation_id=None),
        lambda x:x.update(signal_id=None),
        lambda x:x.update(plan_hash=None),
        lambda x:x.update(current_plan_available=False),
        lambda x:x.update(canonical_ready=False),
    ]
    for variant in variants:
        a=row(ready=True);variant(a)
        result=compare_current_candidates([a],evaluated_at='2026-10-17T22:00:00Z')
        check_unauthorized(result)
        assert result['exact_canonical_ready_count']==0
        assert result['verified_ready_symbols']==[]


def test_duplicate_current_symbol_invalidates_both_sources():
    a=row(ready=True);b=deepcopy(a);b['opportunity_id']='UO-OTHER'
    r=compare_current_candidates([a,b],evaluated_at='2026-10-17T22:00:00Z')
    assert r['exact_canonical_ready_count']==0
    assert all(x['identity_verified'] is False for x in r['primary4_compared'])
    check_unauthorized(r)


def test_only_primary4_selection_order_not_comparative_trade_rank():
    x=compare_current_candidates([row('BETAUSDT',slot=3),row('AAAUSDT',slot=1),row('OMEGAUSDT',slot=None)],
        evaluated_at='2026-10-17T22:00:00Z')
    assert [t['symbol'] for t in x['primary4_compared']]==['AAAUSDT','BETAUSDT']
    assert x['candidate_count']==3 and len(x['primary4_compared'])==2
    assert x['primary4_discovery_not_trade_ranking'] is True
    assert all(t['comparison_gaps']==list(_TRADE_COMPARISON_GAPS) for t in x['primary4_compared'])
    check_unauthorized(x)


def test_original_bs_pipeline_emits_only_additive_comparison_no_ready_promotion():
    result=build_candidate_reconciliation(unified_opportunities=[
        {'symbol':'NEARUSDT','opportunity_id':'UO-ACTIVE','episode_index':12,
         'sources':['PURE_BS'],'pure_bs_selected':True,'first_seen_at':'2026-10-17T21:20:00Z'}],
        canonical_contexts=[],ready_pending_positions=[],early_evidence_candidates=[],
        signal_history=[],market_movers={},evaluated_at='2026-10-17T22:00:00Z',
        enable_primary4=True)
    cmp=result['comparative_selection']
    assert cmp['candidate_count']==len(result['rows'])==1
    check_unauthorized(cmp)
    assert cmp['exact_canonical_ready_count']==0
    assert result['rows'][0]['canonical_ready'] is False
    assert cmp['primary4_compared']==[] or cmp['primary4_compared'][0]['entry_plan_authorized'] is False
    assert result['safety']['decision_authority']=='NONE'


def test_no_market_rank_or_native_pattern_is_mistaken_for_tradeable():
    a=row();a.update(market_rank=1,pure_bs_rank=1,fast_strength_state='EARLY_ARMED')
    a['native_pattern_lane_watch']={'pattern_evidence':[{'label':'DOUBLE_BOTTOM','status':'CONFIRMED'}]}
    a['native_watch_status']='EXACT_CURRENT_OWNER_WATCH_ONLY'
    x=compare_current_candidates([a],evaluated_at='2026-10-17T22:00:00Z')
    assert x['exact_canonical_ready_count']==0 and x['best_coin_now'] is None
    assert 'rank' not in x['primary4_compared'][0]
    check_unauthorized(x)
