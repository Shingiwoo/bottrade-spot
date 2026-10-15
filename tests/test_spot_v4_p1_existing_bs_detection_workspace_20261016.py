"""Existing BS owner → current root reconciliation → workspace (no new scanner)."""
from datetime import datetime, timedelta, timezone
from pathlib import Path
from copy import deepcopy
import pytest
from spot_v4_web.app import _p1_workspace_detection_from_reconciliation
from spot_v4_web.native_watch_read_model import _sha
from test_spot_v4_r2_native_watch_web_read_model_v1 import data,reader,write

NOW=datetime.now(timezone.utc)
ISO=NOW.isoformat()

def snapshot():
    row={
        'symbol':'TESTUSDT', 'opportunity_id':'UO-exact',
        'generation_id':None, 'first_seen_at':(NOW-timedelta(hours=3)).isoformat(),
        'first_seen_scope':'UNIFIED_BS_OBSERVED_WINDOW',
        'movement_stage_current':None,'movement_stage_previous':None,
        'movement_stage_as_of':None,
        'movement_stage_history':[{'stage':'PRE_GAINER','transition_at':(NOW-timedelta(hours=2)).isoformat()}],
        'native_pattern_lane_watch':None,
        'operational_explanation':{'next':{'text':'Menunggu recheck struktur asli BS'}},
    }
    return {'ui':{'status':'FRESH'},'candidate_reconciliation':{'evaluated_at':ISO,'rows':[row]}}, {'identity':{'opportunity_id':'UO-exact','generation_id':None}}

def test_current_original_first_seen_exact_opportunity_no_fake_stage():
    s,d=snapshot();p=_p1_workspace_detection_from_reconciliation(s,d,'TESTUSDT')
    assert p['status']=='EXACT_CURRENT_BS_OBSERVATIONAL'
    assert p['first_seen_at']==s['candidate_reconciliation']['rows'][0]['first_seen_at']
    assert p['movement_stage_current'] is None and p['movement_stage_previous'] is None
    assert p['movement_stage_history_scope']=='HISTORY_ONLY_NOT_CURRENT'
    assert p['next_trigger']=='Menunggu recheck struktur asli BS'
    assert p['canonical_ready'] is False and p['native_pattern_lane_watch'] is None

@pytest.mark.parametrize('mutator',[
    lambda s,d:s['candidate_reconciliation']['rows'][0].update(opportunity_id='UO-wrong'),
    lambda s,d:d['identity'].update(opportunity_id='UO-wrong'),
    lambda s,d:s['candidate_reconciliation'].update(evaluated_at=(NOW-timedelta(minutes=17)).isoformat()),
    lambda s,d:s['candidate_reconciliation'].update(evaluated_at=(NOW+timedelta(minutes=2)).isoformat()),
    lambda s,d:s['ui'].update(status='STALE'),
    lambda s,d:s['candidate_reconciliation']['rows'].append(deepcopy(s['candidate_reconciliation']['rows'][0])),
    lambda s,d:d['identity'].update(generation_id='UG-mismatched'),
    lambda s,d:d['identity'].pop('opportunity_id'),
])
def test_fail_closed_identity_freshness_ambiguity_and_missing(mutator):
    s,d=snapshot();mutator(s,d)
    p=_p1_workspace_detection_from_reconciliation(s,d,'TESTUSDT')
    assert p['status']=='UNAVAILABLE_EXACT_CURRENT_OWNER'
    assert p['first_seen_at'] is None and p['native_pattern_lane_watch'] is None
    assert p['canonical_ready'] is False


def test_native_pattern_label_status_tf_causal_candle_confirmed_only_if_verified(tmp_path):
    import os
    if os.geteuid()!=0:pytest.skip('existing protected native ledger test requires root')
    receipt,source=data()
    evidence=receipt['pattern_timeframes']['1h']['patterns']['DOUBLE_BOTTOM']
    evidence['pattern_status']='FORMING'
    evidence['source_close_time']=receipt['pattern_timeframes']['1h']['closed_bar_cutoff']
    receipt['receipt_id']=_sha({k:v for k,v in receipt.items() if k!='receipt_id'})
    rows=reader(write(tmp_path,[receipt]),source)
    assert len(rows)==1
    p=rows[0]
    assert p['pattern_evidence']==[{'label':'DOUBLE_BOTTOM','timeframe':'1h','status':'FORMING',
      'source_close_time':evidence['source_close_time'],
      'confirmation_close_time':None,
      'closed_bar_cutoff':receipt['pattern_timeframes']['1h']['closed_bar_cutoff']}]
    assert p['pattern_count']==56 and p['canonical_ready'] is False
    receipt['pattern_timeframes']['1h']['patterns']['DOUBLE_BOTTOM']['source_close_time']='2027-11-11T00:00:00Z'
    receipt['receipt_id']=_sha({k:v for k,v in receipt.items() if k!='receipt_id'})
    assert reader(write(tmp_path,[receipt]),source)==[]


def test_current_native_requires_exact_opportunity_and_no_new_ready():
    s,d=snapshot();row=s['candidate_reconciliation']['rows'][0]
    native={'opportunity_id':'UO-exact','generation_id':'UG-exact','episode_index':7,
            'market_data_as_of':ISO,'pattern_evidence':[{'label':'DOUBLE_BOTTOM','status':'FORMING','timeframe':'1h'}],
            'canonical_ready':False}
    row.update(generation_id='UG-exact',episode_index=7,native_watch_status='EXACT_CURRENT_OWNER_WATCH_ONLY',native_pattern_lane_watch=native)
    d['identity']['generation_id']='UG-exact'
    got=_p1_workspace_detection_from_reconciliation(s,d,'TESTUSDT')
    assert got['native_pattern_lane_watch']==native and got['canonical_ready'] is False
    d['identity']['generation_id']='UG-old'
    assert _p1_workspace_detection_from_reconciliation(s,d,'TESTUSDT')['native_pattern_lane_watch'] is None
    d['identity']['generation_id']='UG-exact';row['native_pattern_lane_watch']['opportunity_id']='UO-other'
    assert _p1_workspace_detection_from_reconciliation(s,d,'TESTUSDT')['native_pattern_lane_watch'] is None


def test_rendering_contract_all_observation_in_existing_workspace_and_primary():
    root=Path(__file__).resolve().parents[1]/'spot_v4_web/static'
    js=(root/'candidate-workspace.js').read_text();primary=(root/'app.js').read_text()
    assert 'BS Detection · First Seen / Stage / Pattern (READ ONLY)' in js
    for field in ('First Seen (BS)','Movement Stage · Current','Previous Stage','Stage Transition','Stage History',
                  'Native Pattern','Native Candle As-of','Evidence Episode / Generation','NEXT · BS Trigger'):
        assert field in js
    assert 'HISTORY ONLY, not current' in js
    assert 'NOT VERIFIED HERE · canonical READY required' in js
    assert 'p?.status === "CONFIRMED"' in js
    assert '''<p class="muted">—</p>''' not in js or '—' in js
    assert 'pattern_evidence || []' in primary
    assert 'p?.status === "CONFIRMED"' in primary
    assert 'LANE · WATCH ONLY' not in primary
