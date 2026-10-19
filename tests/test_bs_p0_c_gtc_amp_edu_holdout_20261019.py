from __future__ import annotations
import json
from datetime import datetime,timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import pytest
from research.bs_p0_c_gtc_amp_edu_holdout_20261019 import (
    REPORT_MODEL,IDS,START,TF_MS,potential_ties,audit_ready_rows,millis)

R=Path(__file__).resolve().parents[1]
F=R/'research/fixtures/bs_p0_c_gtc_amp_edu_binance_ready_15m_20261019.json'
R7=R/'research/fixtures/bs_r7_original34_base_departure_part1_20261019.json'
SOURCE_SHA={
 'GTCUSDT':'99a7a8b69dfd1dcdf8dd94d87000606bc8eebe790d5bf5ecc1ddfe75ba1cdd0e',
 'AMPUSDT':'1f61b9ca95bb6d0c30720bbb79131c81ffbb59d96ddc3ff944aa843143bd443a',
 'EDUUSDT':'97bb683cf3cb0425eae2fd12503776808cec6ff6845f5500eb44c86819bc9c80',
}
EXPECTED={'GTCUSDT':(31,0,0),'AMPUSDT':(33,16,6),'EDUUSDT':(33,19,7)}
TITLES={'GTCUSDT':'19:33','AMPUSDT':'22:21','EDUUSDT':'22:47'}

def receipt():return json.loads(F.read_text())

def test_original_exact_three_ready_identifiers_locked():
    d=receipt()
    originals=json.loads(R7.read_text())['rows']
    known={x['signal_id']:x for x in originals}
    assert d['model']==REPORT_MODEL and d['original_ready_count']==3
    assert set(d['holdout_symbol_results'])==set(IDS)
    for sym,key in IDS.items():
        x=d['holdout_symbol_results'][sym];y=known[key]
        for field in ('signal_id','symbol','generation_id','opportunity_id','plan_hash','ready_at'):
            assert x['original_ready_at' if field=='ready_at' else field]==y[field]

def test_source_hashes_1000_bars_and_one_forming_excluded():
    d=receipt()
    for sym,x in d['holdout_symbol_results'].items():
        assert x['raw_source_sha256']==SOURCE_SHA[sym]
        assert x['raw_kline_count']==1000
        assert x['closed_kline_count']==999
        assert x['last_closed_kline_ms']<millis(x['original_ready_at'])
        assert x['source_venue']=='BINANCE_SPOT_PUBLIC_REST_KLINES'

def test_real_15m_holdout_and_tie_counts_are_only_BS():
    d=receipt()
    for sym,x in d['holdout_symbol_results'].items():
        assert (x['hhll_bs_event_count'],x['potential_tie_candidate_count'],
                x['potential_tie_exactly_on_labeled_pivot_count'])==EXPECTED[sym]
        assert len(x['hhll_bs_events'])==x['hhll_bs_event_count']
        assert len(x['potential_tie_candidates'])==x['potential_tie_candidate_count']
        assert x['independent_tradingview_logs_supplied'] is False
        assert x['parity_certification']=='NOT_TESTED_NO_INDEPENDENT_TV_PINE_LOGS'
        assert x['tie_parity']=='NOT_CERTIFIED'

def test_event_timestamps_and_ties_never_after_ready():
    d=receipt()
    for x in d['holdout_symbol_results'].values():
        lower=millis(START); upper=millis(x['original_ready_at'])
        for e in x['hhll_bs_events']:
            assert lower<=millis(e['available_at'])<=upper
            assert e['confirmed_index']-e['pivot_index']==5
            assert e['label'] in ('HH','HL','LH','LL')
        for e in x['potential_tie_candidates']:
            assert lower<=e['confirmed_close_ms']<=upper
            assert e['confirmed_close_ms']-e['pivot_open_ms']==6*TF_MS-1
            assert e['classification']=='TIE_CANDIDATE_NOT_TV_VALIDATED'
            assert e['kind'] in ('HIGH','LOW')
            assert all(-5<=j<=5 and j!=0 for j in e['equal_neighbor_relative_offsets'])

def test_three_independent_tie_capture_scripts_sha_and_safe_content():
    d=receipt()
    template=(R/'research/pine/bs_p0_hhll_full_history_global_logs_20261019.pine').read_text()
    formulas=[line for line in template.splitlines()
        if line.startswith(('bool _hh =','bool _hl =','bool _lh =','bool _ll ='))]
    assert len(formulas)==4
    for sym,meta in d['capture_sources'].items():
        f=R/meta['path'];txt=f.read_text()
        assert sha256(f.read_bytes()).hexdigest()==meta['sha256']
        assert all(line in txt for line in formulas)
        assert f'timestamp("15 Oct 2026 {TITLES[sym]} +0000")' in txt
        for needle in ('BS_P0_TIE','raw_pivot_selected=',
                       'ta.highest(high, lb + rb + 1)','ta.lowest(low, lb + rb + 1)',
                       'BS_P0_HHLL','BS_P0_SUMMARY','barstate.ishistory',
                       'barstate.isconfirmed'):
            assert needle in txt
        assert 'strategy.entry(' not in txt
        assert 'request.security(' not in txt

def test_synthetic_two_equal_extremes_are_not_auto_certified_pivots():
    def bar(i,hi,lo):
        o=i*TF_MS
        return [o,'1',str(hi),str(lo),'1','1',o+TF_MS-1,'1',0,'1','1','0']
    raw=[bar(i,10+i%4,3+i%2) for i in range(25)]
    raw[10]=bar(10,30,3);raw[11]=bar(11,30,4)
    a=potential_ties(raw,cutoff_ms=raw[-1][6],window_start_ms=0)
    assert {10*TF_MS,11*TF_MS}.issubset({
        e['pivot_open_ms'] for e in a if e['kind']=='HIGH'})
    assert all(e['classification']=='TIE_CANDIDATE_NOT_TV_VALIDATED' for e in a)
    earlier=potential_ties(raw,cutoff_ms=raw[13][6],window_start_ms=0)
    assert 10*TF_MS not in {e['pivot_open_ms'] for e in earlier}
    late=potential_ties(raw,cutoff_ms=raw[-1][6],
                        window_start_ms=raw[19][6])
    assert 10*TF_MS not in {e['pivot_open_ms'] for e in late}

def test_no_tv_parity_or_trading_claim():
    d=receipt()
    assert d['actual_independent_tradingview_csv_or_log_count']==0
    assert d['no_canonical_behavior_change'] is True
    assert d['preselection_locked_before_replay'] is True
    assert d['tv_capture_completed'] is False if 'tv_capture_completed' in d else True
    for x in d['holdout_symbol_results'].values():
        for key in ('original_ready_mutated','entry_sl_mutated','new_trade_veto',
                    'pine_c_warning_free_on_these_three_symbols_verified'):
            assert x[key] is False

def test_missing_original_ready_rejected():
    original=json.loads(R7.read_text())['rows']
    with pytest.raises(ValueError,match='EXACT_THREE_HOLDOUT_READY_REQUIRED'):
        audit_ready_rows([x for x in original if x['signal_id']!=IDS['EDUUSDT']],
                         fetch=lambda *_:None)
def test_duplicate_original_ready_rejected():
    original=json.loads(R7.read_text())['rows']
    item=next(x for x in original if x['signal_id']==IDS['GTCUSDT'])
    with pytest.raises(ValueError,match='UNEXPECTED_OR_DUPLICATE_HISTORIC_READY_ID'):
        audit_ready_rows(original+[item],fetch=lambda *_:None)
