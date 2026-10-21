"""P2-A: P6 top-book quantities/age are non-executable observations only."""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from spot_v4_web.comparative_market_rs import verified_source_flow_liquidity
from spot_v4_web.comparative_selection import compare_current_candidates

TEST = Path(__file__).resolve().with_name('test_spot_v4_p2a_market_rs_exact_source_20261018.py')
SPEC = spec_from_file_location('p2a_flow_fixture_quote', TEST)
FIX = module_from_spec(SPEC)
SPEC.loader.exec_module(FIX)


def inputs():
    m, o, rows, final = FIX.flow_qualification_fixture()
    rs = FIX.projection(m, o, rows)
    return m, rows, final, rs


def output(m, rows, f, rs, now=FIX.NOW):
    return verified_source_flow_liquidity(
        final_state=f, market_state=m, verified_rs=rs, evaluated_at=now
    )


def book(evidence):
    return evidence['UO-EXACT']['spot_quote_liquidity']


def test_source_quoted_base_quantities_and_ages_are_visible_without_entry():
    m, rows, f, rs = inputs()
    before = deepcopy((m, rows, f, rs))
    out = output(m, rows, f, rs)
    q = book(out)
    assert q['bid_quantity_base'] == 100.
    assert q['ask_quantity_base'] == 90.
    assert q['bid_best_level_notional_quote'] == 1000.
    assert abs(q['ask_best_level_notional_quote'] - 900.9) < 1e-9
    assert q['quote_age_at_p6_seconds'] == 20.
    assert q['quote_age_at_read_model_seconds'] == 90.
    assert q['source'] == 'ORIGINAL_BS_FINAL_QUALIFICATION_SPOT_QUOTE'
    assert q['quote_scope'] == 'SINGLE_BEST_BID_ASK_24HR_TICKER_SNAPSHOT'
    assert all(q[k] is True for k in (
        'quote_is_not_depth', 'order_quantity_not_supplied',
        'size_dependent_slippage_not_verified', 'fee_schedule_not_verified',
        'exchange_filters_deferred_to_be', 'net_rr_after_costs_not_verified',
        'depth_execution_not_verified',
    ))
    assert q['quote_age_source_clock_only'] is True
    assert q['exchange_quote_event_timestamp_unavailable'] is True
    assert q['executable_liquidity_verified'] is False
    compared = compare_current_candidates(
        rows, evaluated_at=FIX.NOW,
        observational_market_rs=rs, observational_flow_liquidity=out)
    item = compared['primary4_compared'][0]
    assert item['flow_liquidity_source_observational']['spot_quote_liquidity'] == q
    assert 'IMMEDIATE_FLOW_AND_EXECUTION_LIQUIDITY_UNVERIFIED' in item['comparison_gaps']
    assert item['entry_plan_authorized'] is False
    assert item['comparable_rs_flow_risk_available'] is False
    assert compared['best_coin_now'] is None
    assert (m,rows,f,rs) == before


def test_quote_age_tracks_read_time_and_is_not_fresh_execution_claim():
    m, rows, f, rs = inputs()
    a=book(output(m,rows,f,rs,now='2026-10-17T22:29:00Z'))
    b=book(output(m,rows,f,rs,now='2026-10-17T22:33:00Z'))
    assert a['quote_age_at_read_model_seconds'] == 30
    assert b['quote_age_at_read_model_seconds'] == 270
    assert a['quote_age_at_p6_seconds'] == b['quote_age_at_p6_seconds'] == 20
    assert b['executable_liquidity_verified'] is False


def test_wait_policy_does_not_claim_quote_sampling_or_failed_liquidity():
    m, rows, f, rs = inputs()
    f['contexts'][0]['entry_policy_status'] = 'WAIT_RETEST'
    f['contexts'][0]['liquidity'] = {}
    x=output(m,rows,f,rs)['UO-EXACT']
    assert x['spot_quote_collection_state']=='NOT_REQUESTED_BY_P6_ENTRY_POLICY'
    assert x['spot_quote_liquidity'] is None
    assert x['execution_liquidity_verified'] is False


def test_policy_conflict_ignores_forged_wait_quote():
    m, rows, f, rs = inputs()
    f['contexts'][0]['entry_policy_status'] = 'WAIT_RETEST'
    x=output(m,rows,f,rs)['UO-EXACT']
    assert x['spot_quote_collection_state']=='P6_POLICY_QUOTE_CONFLICT'
    assert x['spot_quote_liquidity'] is None


def test_bad_bid_or_ask_base_quantity_is_not_projected():
    for field,bad in [
        ('ask_qty',0), ('bid_qty',0),
        ('ask_qty',float('nan')), ('bid_qty',float('inf')),
        ('ask_qty',-5), ('bid_qty',None),
    ]:
        m, rows, f, rs=inputs()
        f['contexts'][0]['liquidity'][field]=bad
        x=output(m,rows,f,rs)['UO-EXACT']
        assert x['spot_quote_liquidity'] is None, (field,bad)
        assert x['closed_bar_flow_proxy'] is not None


def test_invalid_big_best_level_notional_does_not_emit_infinity():
    for field in ('bid_qty','ask_qty'):
        m, rows, f, rs=inputs()
        f['contexts'][0]['liquidity'][field]=1e308
        x=output(m,rows,f,rs)['UO-EXACT']
        assert x['spot_quote_liquidity'] is None
        assert x['closed_bar_flow_proxy'] is not None


def test_source_identity_or_future_quote_remains_fail_closed():
    for mutation in [
        lambda m,f:f['contexts'][0].update(market_context_id='FORGED-MC'),
        lambda m,f:f['contexts'][0]['liquidity'].update(
            observed_at='2026-10-17T22:29:30Z'),
        lambda m,f:f['contexts'][0]['liquidity'].update(
            observed_at='2026-10-17T22:24:00Z'),
    ]:
        m, rows, f, rs=inputs()
        mutation(m,f)
        e=output(m,rows,f,rs)
        if 'UO-EXACT' in e:
            assert e['UO-EXACT']['spot_quote_liquidity'] is None
        else:
            assert e == {}


def test_source_spread_and_trading_allowlist_still_required():
    for key,bad in [
        ('spread_pct',50.0),('exchange_status','BREAK'),
        ('is_spot_trading_allowed',False),
        ('execution_filters_deferred_to_be',False),
    ]:
        m, rows, f, rs=inputs()
        f['contexts'][0]['liquidity'][key]=bad
        assert book(output(m,rows,f,rs)) is None
