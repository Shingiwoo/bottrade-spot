"""Original P6 causal zone room visibility never grants READY or liquidity."""
from copy import deepcopy
import importlib.util
from pathlib import Path

from spot_v4_web.comparative_market_rs import (
    verified_source_p6_entry_context, _p2a_original_p6_resistance_observation,
)
from spot_v4_web.comparative_selection import compare_current_candidates

FIXTURE=Path(__file__).resolve().with_name('test_p2a_p6_exact_entry_20261020.py')
S=importlib.util.spec_from_file_location('p6_zone_fixture',FIXTURE)
F=importlib.util.module_from_spec(S)
S.loader.exec_module(F)

def sample():
    row, market, p6, rs=F.fixture()
    geom=p6['contexts'][0]['entry_support_resistance_geometry']
    geom.update({
        'policy':'SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1',
        'source_policy':'MERGED_POINT_IN_TIME_ZONE_ENGINE',
        'available':True,
        'entry_reference':0.65,
        'nearest_resistance_room_pct':1.2,
        'inside_active_resistance':False,
        'room_gate_pass':True,
        'resistance_entry_gate':{
            'policy':'CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1',
            'gate_pass':True,'inside_active_resistance':False,
            'accepted_breakout_or_reclaim':True,
            'nearest_resistance_room_pct':1.2,
        },
        'nearest_resistance':{
            'zone_id':'5m:RESISTANCE:PIVOT:112:0.66',
            'timeframe':'5m','direction':'RESISTANCE','state':'ACTIVE',
            'top':0.661,'bottom':0.6578,
            'available_at':'2026-10-20T11:20:00Z',
            'origin_at':'2026-10-20T11:18:00Z',
            'last_touch_at':None,
        }
    })
    return row,market,p6,rs

def project(data):
    row,market,p6,rs=data
    return verified_source_p6_entry_context(
        final_state=p6,market_state=market,evaluated_at=F.NOW,
        verified_rs=rs,current_rows=[row]
    )

def test_exact_current_p6_resistance_projection_is_observational():
    data=sample()
    original=deepcopy(data)
    p=project(data)
    zone=p[F.KEY]['resistance_geometry_source_observational']
    assert zone['nearest_resistance_room_pct']==1.2
    assert zone['nearest_resistance_timeframe']=='5m'
    assert zone['nearest_resistance_bottom']==0.6578
    assert zone['original_resistance_gate_pass'] is True
    assert zone['room_not_realistic_capture']
    assert zone['quote_liquidity_not_inferred']
    assert zone['source_gate_not_recomputed']
    assert zone['decision_authority']=='NONE'
    assert zone['entry_plan_authorized'] is False
    view=compare_current_candidates([data[0]],evaluated_at=F.NOW,
        observational_market_rs=data[3],observational_p6_entry_context=p)
    focus=view['primary4_compared'][0]
    assert focus['p6_resistance_geometry_source_observational']==zone
    assert view['best_coin_now'] is None
    assert focus['entry_plan_authorized'] is False
    assert focus['comparable_rs_flow_risk_available'] is False
    assert data==original

def test_nearest_zone_absent_leaves_other_original_p6_evidence():
    data=sample()
    data[2]['contexts'][0]['entry_support_resistance_geometry']['nearest_resistance']=None
    result=project(data)[F.KEY]
    assert result['resistance_geometry_source_observational'] is None
    assert result['evidence_only'] is True

def test_future_zone_or_touch_cannot_retroactively_appear():
    for key in ('available_at','origin_at','last_touch_at'):
        data=sample()
        data[2]['contexts'][0]['entry_support_resistance_geometry']['nearest_resistance'][key]='2026-10-20T11:30:00Z'
        assert project(data)[F.KEY]['resistance_geometry_source_observational'] is None

def test_wrong_original_gate_or_mismatched_room_fail_closed():
    for changed in [
        ('resistance_entry_gate','policy','FORGED_GATE'),
        ('resistance_entry_gate','nearest_resistance_room_pct',33.0),
        ('resistance_entry_gate','inside_active_resistance',True),
        ('resistance_entry_gate','gate_pass','True'),
        ('resistance_entry_gate','accepted_breakout_or_reclaim',None),
        ('nearest_resistance','state','EXPIRED'),
        ('nearest_resistance','direction','SUPPORT'),
    ]:
        data=sample()
        data[2]['contexts'][0]['entry_support_resistance_geometry'][changed[0]][changed[1]]=changed[2]
        assert project(data)[F.KEY]['resistance_geometry_source_observational'] is None

def test_wrong_zone_prices_and_nonfinite_room_fail_closed():
    for fld,bad in [('nearest_resistance_room_pct',float('nan')),
                    ('entry_reference',0.0),('nearest_resistance_room_pct',200.0)]:
        data=sample()
        data[2]['contexts'][0]['entry_support_resistance_geometry'][fld]=bad
        assert project(data)[F.KEY]['resistance_geometry_source_observational'] is None
    data=sample()
    data[2]['contexts'][0]['entry_support_resistance_geometry']['nearest_resistance']['bottom']=0.666
    assert project(data)[F.KEY]['resistance_geometry_source_observational'] is None

def test_wrong_original_zone_policy_disables_projection():
    data=sample()
    data[2]['contexts'][0]['entry_support_resistance_geometry']['source_policy']='PROXY_FUTURE'
    assert project(data)[F.KEY]['resistance_geometry_source_observational'] is None

def test_wrong_generation_or_mc_blocks_entire_original_p6_projection():
    data=sample()
    data[0]['generation_id']='UG-OTHER'
    assert project(data)=={}
    data=sample()
    data[2]['contexts'][0]['market_context_id']='MC-OTHER'
    assert project(data)=={}

def test_wait_inside_resistance_retains_wait_and_zero_room():
    data=sample()
    geo=data[2]['contexts'][0]['entry_support_resistance_geometry']
    geo['inside_active_resistance']=True
    geo['resistance_entry_gate']['inside_active_resistance']=True
    geo['room_gate_pass']=False
    geo['resistance_entry_gate']['gate_pass']=False
    geo['resistance_entry_gate']['accepted_breakout_or_reclaim']=False
    geo['nearest_resistance_room_pct']=0.0
    geo['resistance_entry_gate']['nearest_resistance_room_pct']=0.0
    obs=project(data)[F.KEY]['resistance_geometry_source_observational']
    assert obs['inside_active_resistance'] is True
    assert obs['nearest_resistance_room_pct']==0.0
    assert obs['original_resistance_gate_pass'] is False
    assert obs['entry_plan_authorized'] is False

def test_direct_helper_unknown_zone_time_is_not_inferred():
    data=sample()
    geom=data[2]['contexts'][0]['entry_support_resistance_geometry']
    geom['nearest_resistance']['available_at']='bad'
    from datetime import datetime,timezone
    assert _p2a_original_p6_resistance_observation(
        geom,datetime(2026,10,20,11,26,33,tzinfo=timezone.utc)
    ) is None
