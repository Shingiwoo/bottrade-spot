"""P2-A optional source-exact original BS market context RS projection.

Never infer Generation or episode from a market context packet lacking them.
"""
from __future__ import annotations

from collections import Counter
from hashlib import sha256
from datetime import datetime, timezone
from math import isfinite

EXPECTED_MODEL = 'SPOT_V4_UNIFIED_MARKET_CONTEXT_V1'
OPPORTUNITY_MODEL = 'SPOT_V4_UNIFIED_OPPORTUNITY_V1'
MAX_AGE_SECONDS = 1200  # same existing UI read-only freshness limit
RS_KEYS = ('coin_vs_btc_1h_pct_points', 'coin_vs_btc_4h_pct_points',
           'coin_vs_btc_24h_pct_points')
SLOPE_KEYS = ('rs_slope_1h_pp',)


def _time(v):
    if not isinstance(v, str) or not v:
        return None
    try:
        t = datetime.fromisoformat(v.replace('Z','+00:00'))
    except ValueError:
        return None
    if t.tzinfo is None: return None
    return t.astimezone(timezone.utc)


def _context_id(opportunity_id: str, observed: datetime) -> str:
    # Match the original producer's _snapshot_id, not a symbol-only join.
    utc_iso = observed.isoformat().replace('+00:00', 'Z')
    raw = f'{EXPECTED_MODEL}|{opportunity_id}|{utc_iso}'.encode('utf-8')
    return 'MC-' + sha256(raw).hexdigest()[:20]


def _number(v):
    if isinstance(v, bool) or not isinstance(v, (int,float)):return None
    try:
        f = float(v)
    except (OverflowError,ValueError):
        return None
    return f if isfinite(f) else None



def _verified_btc_usdtd_observation(context, observed, cutoffs):
    """Optional BTC/USDT.D market evidence from the *already matched* MC identity.

    Missing, stale, partial or future inputs yield no market projection, not
    invented zeroes or inferred market permission. Macro completeness is
    explicit and does not relax BTC/USDT.D source rules.
    """
    btc = context.get('btc')
    usdt = context.get('usdt_d')
    if not isinstance(btc, dict) or not isinstance(usdt, dict):
        return None
    btc_time = _time(btc.get('btc_closed_bar_cutoff_at'))
    src_btc = _time(cutoffs.get('btc_closed_bar_cutoff_at'))
    sample = _time(usdt.get('usdt_d_sample_at'))
    src_sample = _time(cutoffs.get('usdt_d_sample_at'))
    if (btc.get('btc_context_complete') is not True or
        usdt.get('usdt_d_available') is not True or
        usdt.get('usdt_d_context_complete') is not True or
        usdt.get('usdt_d_freshness') != 'FRESH' or
        usdt.get('usdt_d_maturity') != 'FULL' or
        not isinstance(usdt.get('usdt_d_source'), str) or
        not usdt.get('usdt_d_source') or
        not isinstance(usdt.get('usdt_d_source_mode'), str) or
        not usdt.get('usdt_d_source_mode') or
        not all((btc_time, src_btc, sample, src_sample)) or
        btc_time != src_btc or sample != src_sample or
        not (0 <= (observed - btc_time).total_seconds() <= 901) or
        not (0 <= (observed - sample).total_seconds() <= 900)):
        return None
    keys = ('btc_ret_1h_pct','btc_ret_4h_pct','btc_ret_24h_pct')
    bvalues = {k:_number(btc.get(k)) for k in keys}
    ukeys = ('usdt_d_pct','usdt_d_delta_1h_pct_points',
             'usdt_d_delta_4h_pct_points')
    uvalues = {k:_number(usdt.get(k)) for k in ukeys}
    if any(v is None for v in (*bvalues.values(), *uvalues.values())):
        return None
    ref = context.get('macro_context_ref')
    macro = ref if isinstance(ref, dict) else {}
    macro_time = _time(macro.get('macro_context_as_of'))
    macro_identity_ok = (
        isinstance(macro.get('macro_context_id'),str) and
        bool(macro.get('macro_context_id')) and
        macro_time is not None and
        0 <= (observed - macro_time).total_seconds() <= MAX_AGE_SECONDS
    )
    return {
        'source':'ORIGINAL_BS_SAME_MARKET_CONTEXT_SNAPSHOT',
        'market_context_id':context['market_context_id'],
        'observed_at':context['observed_at'],
        'btc_closed_bar_cutoff_at':cutoffs['btc_closed_bar_cutoff_at'],
        'btc_stress_state':btc.get('btc_stress_state'),
        'btc_ret_1h_pct':bvalues['btc_ret_1h_pct'],
        'btc_ret_4h_pct':bvalues['btc_ret_4h_pct'],
        'btc_ret_24h_pct':bvalues['btc_ret_24h_pct'],
        'usdt_d_sample_at':cutoffs['usdt_d_sample_at'],
        'usdt_d_pct':uvalues['usdt_d_pct'],
        'usdt_d_delta_1h_pp':uvalues['usdt_d_delta_1h_pct_points'],
        'usdt_d_delta_4h_pp':uvalues['usdt_d_delta_4h_pct_points'],
        'usdt_d_transition_state':usdt.get('usdt_d_transition_state'),
        'usdt_d_source':usdt['usdt_d_source'],
        'usdt_d_source_mode':usdt['usdt_d_source_mode'],
        'macro_context_id':macro.get('macro_context_id') if macro_identity_ok else None,
        'macro_source_complete':(macro.get('source_complete') is True
                                 if macro_identity_ok else False),
        'macro_reaction_source_complete':(macro.get('reaction_source_complete') is True
                                          if macro_identity_ok else False),
        'macro_degraded':(not macro_identity_ok or
                          macro.get('source_complete') is not True or
                          macro.get('reaction_source_complete') is not True),
        'generation_bound':False,
        'episode_bound':False,
        'ready_authority':False,
        'decision_authority':'NONE',
        'execution_effect':'NONE',
    }

def verified_opportunity_market_rs(*, market_state, opportunity_state,
                                    evaluated_at, current_rows):
    """Read-only evidence index; packet must be same exact source cycle.

    Without Generation/episode in market producer, values are informational
    only and never support comparable READY/entry/suitability ranking.
    """
    if not isinstance(market_state, dict) or not isinstance(opportunity_state, dict):
        return {}
    if (market_state.get('model') != EXPECTED_MODEL or
        opportunity_state.get('model') != OPPORTUNITY_MODEL or
        market_state.get('decision_authority') != 'NONE' or
        market_state.get('execution_effect') != 'NONE' or
        market_state.get('ready_mutation') is not False or
        market_state.get('live_order_change') is not False):
        return {}
    upstream = market_state.get('upstream')
    if (not isinstance(upstream, dict) or
        upstream.get('model') != OPPORTUNITY_MODEL or
        _time(upstream.get('evaluated_at')) != _time(opportunity_state.get('evaluated_at'))):
        return {}
    observed = _time(market_state.get('observed_at'))
    source_time = _time(opportunity_state.get('evaluated_at'))
    now = _time(evaluated_at)
    if (not all((observed,source_time,now)) or
        source_time > observed or observed > now or
        (now-observed).total_seconds()>MAX_AGE_SECONDS):
        return {}
    source_rows = opportunity_state.get('opportunities')
    ctx_rows = market_state.get('contexts')
    if not isinstance(source_rows,list) or not isinstance(ctx_rows,list):
        return {}
    src_count = Counter(str(x.get('opportunity_id')) for x in source_rows if isinstance(x,dict))
    ctx_count = Counter(str(x.get('opportunity_id')) for x in ctx_rows if isinstance(x,dict))
    current_count = Counter(str(x.get('opportunity_id')) for x in current_rows if isinstance(x,dict))
    current_symbol_count = Counter(str(x.get('symbol')) for x in current_rows if isinstance(x,dict))
    source_map = {str(x.get('opportunity_id')):x for x in source_rows if isinstance(x,dict)}
    current_map = {str(x.get('opportunity_id')):x for x in current_rows if isinstance(x,dict)}
    result={}
    for c in ctx_rows:
        if not isinstance(c,dict):continue
        key = str(c.get('opportunity_id') or '')
        if not key or src_count[key]!=1 or ctx_count[key]!=1 or current_count[key]!=1:continue
        if current_symbol_count[str(c.get('symbol'))]!=1:continue
        src=source_map.get(key) or {};row=current_map.get(key) or {}
        if (row.get('identity_quality')!='EXACT_OPPORTUNITY' or
            not isinstance(row.get('episode_index'),int) or
            isinstance(row.get('episode_index'),bool) or row.get('episode_index')<=0 or
            'PURE_BS' not in (row.get('source_membership') or []) or
            c.get('opportunity_id')!=src.get('opportunity_id') or
            str(c.get('symbol') or '')!=str(src.get('symbol') or '') or
            str(row.get('symbol') or '')!=str(src.get('symbol') or '') or
            not isinstance(c.get('market_context_id'),str) or
            c.get('market_context_id') != _context_id(key,observed) or
            not _time(c.get('opportunity_first_seen_at')) or
            _time(c.get('opportunity_first_seen_at'))!=_time(src.get('first_seen_at')) or
            _time(c.get('opportunity_first_seen_at'))!=_time(row.get('first_seen_at')) or
            _time(c.get('source_opportunity_evaluated_at'))!=source_time or
            _time(c.get('observed_at'))!=observed or
            _time(c.get('market_data_as_of'))!=observed or
            c.get('causal_boundary_verified') is not True or
            c.get('context_complete') is not True or
            c.get('error_code') is not None or
            c.get('shadow_only') is not True or
            c.get('decision_authority')!='NONE' or
            c.get('execution_effect')!='NONE' or
            c.get('retrospective_join') is not False or
            c.get('future_source_read') is not False or
            c.get('outcome_source_read') is not False):
            continue
        cutoffs=c.get('source_cutoffs')
        if not isinstance(cutoffs,dict):continue
        coin_cutoff=_time(cutoffs.get('coin_closed_bar_cutoff_at'))
        btc_cutoff=_time(cutoffs.get('btc_closed_bar_cutoff_at'))
        if not coin_cutoff or not btc_cutoff or coin_cutoff>observed or btc_cutoff>observed:
            continue
        rs=c.get('relative_strength')
        if not isinstance(rs,dict):continue
        vals={k:_number(rs.get(k)) for k in RS_KEYS+SLOPE_KEYS}
        if any(vals[k] is None for k in RS_KEYS):continue
        # Original BS closed-candle changes are observational momentum only.
        # They are NOT D1/4H structure, CHoCH/BOS, or a READY qualification.
        coin=c.get('coin_context')
        coin_momentum=None
        if (isinstance(coin,dict) and
            _time(coin.get('closed_bar_cutoff_at'))==coin_cutoff and
            type(coin.get('bars_5m')) is int and coin['bars_5m']>=49 and
            type(coin.get('bars_15m')) is int and coin['bars_15m']>=97):
            horizons=('5m','15m','1h','4h','24h')
            returns={tf:_number(coin.get(f'ret_{tf}_pct')) for tf in horizons}
            if all(value is not None for value in returns.values()):
                coin_momentum={
                    'returns_pct':returns,
                    'as_of':cutoffs['coin_closed_bar_cutoff_at'],
                    'source':'ORIGINAL_BS_VERIFIED_CLOSED_CANDLE_RETURNS',
                    'structural_trend_verified':False,
                    'daily_24h_proxy_only':True,
                    'ready_authority':False,
                }
        result[key]={
          'source':'ORIGINAL_BS_MARKET_CONTEXT_SAME_OPPORTUNITY_SNAPSHOT',
          'market_context_id':c['market_context_id'],
          'opportunity_id':key,'observed_at':c['observed_at'],
          'coin_closed_bar_cutoff_at':cutoffs['coin_closed_bar_cutoff_at'],
          'btc_closed_bar_cutoff_at':cutoffs['btc_closed_bar_cutoff_at'],
          'rs_vs_btc_1h_pp':vals[RS_KEYS[0]],
          'rs_vs_btc_4h_pp':vals[RS_KEYS[1]],
          'rs_vs_btc_24h_pp':vals[RS_KEYS[2]],
          'coin_momentum':coin_momentum,
          'forward_rs_slope_1h_pp':vals[SLOPE_KEYS[0]],
          'btc_usdtd_observational':_verified_btc_usdtd_observation(c, observed, cutoffs),
          'generation_bound':False,'episode_bound':False,
          'ready_authority':False,'decision_authority':'NONE',
        }
    return result



def verified_source_flow_liquidity(*, final_state, market_state,
                                   evaluated_at, verified_rs):
    """Read-only Stage P6 source evidence; never authorize trade or infer live flow.

    Market Context identity was independently validated by verified_rs.
    The later P6 packet is allowed only when its provenance binds that same
    MC ID and its observations are causal, non-future and currently fresh.
    """
    if not isinstance(final_state, dict) or not isinstance(market_state, dict):
        return {}
    if (final_state.get('model') != 'SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1'
        or final_state.get('decision_authority') != 'RESEARCH_ONLY'
        or final_state.get('execution_effect') != 'NONE'
        or final_state.get('shadow_only') is not True
        or final_state.get('opportunity_identity_preserved') is not True
        or final_state.get('ready_mutation') is not False
        or final_state.get('paper_mutation') is not False
        or final_state.get('live_order_change') is not False):
        return {}
    up=final_state.get('upstream')
    if not isinstance(up,dict) or up.get('market_model') != EXPECTED_MODEL:
        return {}
    observed=_time(market_state.get('observed_at'))
    finish=_time(final_state.get('evaluated_at'))
    now=_time(evaluated_at)
    if (not all((observed,finish,now)) or
        not (observed <= finish <= now) or
        (now-finish).total_seconds()>MAX_AGE_SECONDS or
        (finish-observed).total_seconds()>MAX_AGE_SECONDS):
        return {}
    rows=final_state.get('contexts')
    contexts=market_state.get('contexts')
    if not isinstance(rows,list) or not isinstance(contexts,list):
        return {}
    source_count=Counter(x.get('opportunity_id') for x in rows if isinstance(x,dict))
    market_map={x.get('opportunity_id'):x for x in contexts if isinstance(x,dict)}
    result={}
    for row in rows:
        if not isinstance(row,dict):
            continue
        key=row.get('opportunity_id')
        anchor=verified_rs.get(key) if isinstance(verified_rs,dict) else None
        original=market_map.get(key)
        if (not isinstance(anchor,dict) or not isinstance(original,dict)
            or source_count[key]!=1
            or row.get('symbol')!=original.get('symbol')
            or row.get('market_context_id')!=anchor.get('market_context_id')
            or row.get('market_context_id')!=original.get('market_context_id')
            or _time(row.get('evaluated_at'))!=finish
            or row.get('decision_authority')!='RESEARCH_ONLY'
            or row.get('execution_effect')!='NONE'
            or row.get('shadow_only') is not True
            or row.get('ready_mutation') is not False
            or row.get('paper_mutation') is not False
            or row.get('live_order_change') is not False
            or row.get('retrospective_join') is not False
            or row.get('future_source_read') is not False
            or row.get('outcome_source_read') is not False):
            continue
        guard=row.get('entry_momentum_flow_guard')
        flow=guard.get('flow') if isinstance(guard,dict) else None
        proxy=None
        if (isinstance(flow,dict) and
            guard.get('closed_bar_only') is True and
            flow.get('available') is True and
            flow.get('closed_bar_only') is True and
            flow.get('literal_net_capital_flow') is False and
            flow.get('source')=='BINANCE_SPOT_KLINE_TAKER_PROXY' and
            flow.get('taker_last3_complete') is True):
            ratio=_number(flow.get('taker_buy_ratio_1h'))
            rvol=_number(flow.get('rvol_1h_vs_prior3h'))
            pos=flow.get('taker_positive_bars_last3')
            neg=flow.get('taker_negative_bars_last3')
            if (ratio is not None and 0<=ratio<=1 and
                rvol is not None and rvol>=0 and
                type(pos) is int and type(neg) is int and
                0<=pos<=3 and 0<=neg<=3 and pos+neg==3):
                proxy={
                    'source':'BINANCE_SPOT_KLINE_TAKER_PROXY',
                    'kind':'CLOSED_BAR_FLOW_PROXY_NOT_LIVE_NET_CAPITAL',
                    'taker_buy_ratio_1h':ratio,
                    'rvol_1h_vs_prior3h':rvol,
                    'taker_positive_bars_last3':pos,
                    'taker_negative_bars_last3':neg,
                    'closed_bar_only':True,
                    'literal_net_capital_flow':False,
                }
        liq=row.get('liquidity')
        book=None
        if isinstance(liq,dict):
            t=_time(liq.get('observed_at'))
            bid=_number(liq.get('bid_price'))
            ask=_number(liq.get('ask_price'))
            bq=_number(liq.get('bid_qty'))
            aq=_number(liq.get('ask_qty'))
            spread=_number(liq.get('spread_pct'))
            vol=_number(liq.get('quote_volume_24h'))
            if (t and 0<=(finish-t).total_seconds()<=180 and
                liq.get('exchange_status')=='TRADING' and
                liq.get('is_spot_trading_allowed') is True and
                liq.get('execution_filters_deferred_to_be') is True and
                all(v is not None for v in (bid,ask,bq,aq,spread,vol)) and
                0<bid<=ask and bq>0 and aq>0 and vol>0 and 0<=spread<=100 and
                abs(spread-(ask-bid)/((ask+bid)/2)*100)<=0.05
                and isfinite(bid*bq) and isfinite(ask*aq)):
                # P6 is a one-time 24hr-ticker top-of-book snapshot. Quote
                # *age* and displayed best-level base quantities are useful
                # operator evidence, but do not prove executable depth, fee,
                # exchange filter or order-size slippage suitability.
                book={
                    'source':'ORIGINAL_BS_FINAL_QUALIFICATION_SPOT_QUOTE',
                    'observed_at':liq['observed_at'],
                    'quote_age_at_p6_seconds':round((finish-t).total_seconds(),3),
                    'quote_age_at_read_model_seconds':round((now-t).total_seconds(),3),
                    'bid_price':bid,'ask_price':ask,
                    'bid_quantity_base':bq,'ask_quantity_base':aq,
                    'bid_best_level_notional_quote':bid*bq,
                    'ask_best_level_notional_quote':ask*aq,
                    'spread_pct':spread,
                    'quote_volume_24h':vol,
                    'quote_scope':'SINGLE_BEST_BID_ASK_24HR_TICKER_SNAPSHOT',
                    'quote_age_source_clock_only':True,
                    'exchange_quote_event_timestamp_unavailable':True,
                    'quote_is_not_depth':True,
                    'order_quantity_not_supplied':True,
                    'size_dependent_slippage_not_verified':True,
                    'fee_schedule_not_verified':True,
                    'exchange_filters_deferred_to_be':True,
                    'net_rr_after_costs_not_verified':True,
                    'executable_liquidity_verified':False,
                    'depth_execution_not_verified':True,
                }
        # Original P6 _liquidity_for_entryable() requests a public ticker
        # only for ENTRYABLE_RESEARCH_CANDIDATE. A missing quote on a WAIT
        # candidate therefore is *not* a measured failure of liquidity.
        # This is a source-policy interpretation, not a ticker request log.
        policy=row.get('entry_policy_status')
        nonentry={'WAIT_RETEST','WAIT_GEOMETRY',
                  'WAIT_REQUALIFICATION','WAIT_THESIS_RESET'}
        if policy=='ENTRYABLE_RESEARCH_CANDIDATE':
            quote_state=('TOP_OF_BOOK_OBSERVED_EXECUTION_UNVERIFIED' if book
                         else 'ENTRYABLE_QUOTE_UNAVAILABLE')
        elif policy in nonentry:
            quote_state=('P6_POLICY_QUOTE_CONFLICT' if book
                         else 'NOT_REQUESTED_BY_P6_ENTRY_POLICY')
        else:
            quote_state='P6_ENTRY_POLICY_UNVERIFIED'
        if quote_state=='P6_POLICY_QUOTE_CONFLICT':
            book=None  # never promote contradictory source metadata
        if proxy is None and book is None:
            continue
        result[key]={
            'spot_quote_collection_state':quote_state,
            'spot_quote_policy_source':'ORIGINAL_P6_ENTRYABLE_ONLY',
            'closed_bar_flow_evidence_class':(
                'CLOSED_BAR_TAKER_PROXY_ONLY' if proxy else
                'CLOSED_BAR_FLOW_PROXY_UNAVAILABLE'),
            'source':'ORIGINAL_BS_P6_EXACT_MARKET_CONTEXT_RESEARCH',
            'opportunity_id':key,
            'market_context_id':anchor['market_context_id'],
            'market_context_observed_at':anchor['observed_at'],
            'final_qualification_evaluated_at':final_state['evaluated_at'],
            'closed_bar_flow_proxy':proxy,
            'spot_quote_liquidity':book,
            'immediate_flow_verified':False,
            'execution_liquidity_verified':False,
            'generation_bound':False,'episode_bound':False,
            'ready_authority':False,'decision_authority':'NONE',
        }
    return result



def verified_p6_previous_cycle_pending(*, final_state, market_state,
                                       evaluated_at, verified_rs):
    """Only explain an existing P6 packet older than the verified current MC.

    No cross-cycle reuse, fabricated rank, trading permission or implied live
    processing guarantee. Absence/untrusted/future/stale P6 is NOT a WAIT.
    """
    if not isinstance(final_state, dict) or not isinstance(market_state, dict):
        return False
    if not isinstance(verified_rs,dict) or not verified_rs:
        return False
    if (market_state.get('model')!=EXPECTED_MODEL or
        final_state.get('model')!='SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1' or
        final_state.get('decision_authority')!='RESEARCH_ONLY' or
        final_state.get('execution_effect')!='NONE' or
        final_state.get('shadow_only') is not True or
        final_state.get('opportunity_identity_preserved') is not True or
        final_state.get('ready_mutation') is not False or
        final_state.get('paper_mutation') is not False or
        final_state.get('live_order_change') is not False):
        return False
    up=final_state.get('upstream')
    rows=final_state.get('contexts')
    if (not isinstance(up,dict) or up.get('market_model')!=EXPECTED_MODEL
        or not isinstance(rows,list) or not rows
        or any(not isinstance(x,dict) or
               not isinstance(x.get('opportunity_id'),str) or
               not isinstance(x.get('market_context_id'),str) or
               x.get('decision_authority')!='RESEARCH_ONLY' or
               x.get('shadow_only') is not True or
               x.get('ready_mutation') is not False or
               x.get('live_order_change') is not False
               for x in rows)):
        return False
    observed=_time(market_state.get('observed_at'))
    finish=_time(final_state.get('evaluated_at'))
    now=_time(evaluated_at)
    if not all((observed,finish,now)):
        return False
    return (0 < (observed-finish).total_seconds() <= MAX_AGE_SECONDS and
            0 <= (now-observed).total_seconds() <= MAX_AGE_SECONDS and
            0 <= (now-finish).total_seconds() <= MAX_AGE_SECONDS)

# P2-A: disclose current exact-generation P6 entry state strictly as research
def _p2a_original_p6_resistance_observation(geometry, observed):
    """P6 causal resistance/room source observation, never a new gate.

    The caller has already verified exact current BS Opportunity/Generation,
    original MarketContext, and causal P6 packet age. Every zone observation
    must itself have existed no later than its bound MarketContext snapshot.
    """
    if (not isinstance(geometry,dict)
        or geometry.get('available') is not True
        or geometry.get('causal_boundary_verified') is not True
        or geometry.get('policy')!='SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1'
        or geometry.get('source_policy')!='MERGED_POINT_IN_TIME_ZONE_ENGINE'
        or _time(geometry.get('market_data_as_of'))!=observed):
        return None
    gate=geometry.get('resistance_entry_gate')
    zone=geometry.get('nearest_resistance')
    if not isinstance(gate,dict) or not isinstance(zone,dict):
        return None
    if (gate.get('policy')!='CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1'
        or gate.get('gate_pass') not in (True, False)
        or type(gate.get('gate_pass')) is not bool
        or type(gate.get('inside_active_resistance')) is not bool
        or type(geometry.get('inside_active_resistance')) is not bool
        or gate['inside_active_resistance'] != geometry['inside_active_resistance']
        or type(gate.get('accepted_breakout_or_reclaim')) is not bool
        or type(geometry.get('room_gate_pass')) is not bool
        or zone.get('state')!='ACTIVE'
        or zone.get('direction')!='RESISTANCE'
        or not isinstance(zone.get('zone_id'),str)
        or not zone['zone_id']
        or not isinstance(zone.get('timeframe'),str)
        or not zone['timeframe']):
        return None
    entry=geometry.get('entry_reference')
    bottom=zone.get('bottom')
    top=zone.get('top')
    room=geometry.get('nearest_resistance_room_pct')
    gate_room=gate.get('nearest_resistance_room_pct')
    nums=(entry,bottom,top,room,gate_room)
    if (any(type(x) not in (int,float) or not isfinite(x) for x in nums)
        or not (0<entry and 0<bottom<=top and 0<=room<=100)
        or abs(room-gate_room)>0.001):
        return None
    available=_time(zone.get('available_at'))
    origin=_time(zone.get('origin_at'))
    touched=(_time(zone.get('last_touch_at'))
             if zone.get('last_touch_at') is not None else None)
    if (not available or not origin or available>observed or origin>observed
        or (zone.get('last_touch_at') is not None
            and (not touched or touched>observed))):
        return None
    return {
        'source':'ORIGINAL_BS_P6_CAUSAL_RESISTANCE_GEOMETRY_RESEARCH_ONLY',
        'market_data_as_of':geometry['market_data_as_of'],
        'entry_reference':entry,
        'nearest_resistance_zone_id':zone['zone_id'],
        'nearest_resistance_timeframe':zone['timeframe'],
        'nearest_resistance_bottom':bottom,
        'nearest_resistance_top':top,
        'nearest_resistance_room_pct':room,
        'inside_active_resistance':geometry['inside_active_resistance'],
        'original_resistance_gate_pass':gate['gate_pass'],
        'original_room_gate_pass':geometry['room_gate_pass'],
        'original_breakout_or_reclaim_accepted':gate['accepted_breakout_or_reclaim'],
        'resistance_zone_available_at':zone['available_at'],
        'room_scope':'5M_CAUSAL_ZONE_ROOM_OBSERVATION_NOT_EXPECTED_MOVE',
        'room_not_realistic_capture':True,
        'quote_liquidity_not_inferred':True,
        'source_gate_not_recomputed':True,
        'decision_authority':'NONE',
        'execution_effect':'NONE',
        'entry_plan_authorized':False,
    }


# evidence, not trading action/READY or a permission to join older market cycles.
def verified_source_p6_entry_context(*, final_state, market_state,
                                      evaluated_at, verified_rs, current_rows):
    if not isinstance(final_state, dict) or not isinstance(market_state, dict):
        return {}
    if (final_state.get('model') != 'SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1'
        or final_state.get('decision_authority') != 'RESEARCH_ONLY'
        or final_state.get('execution_effect') != 'NONE'
        or final_state.get('shadow_only') is not True
        or final_state.get('opportunity_identity_preserved') is not True
        or final_state.get('ready_mutation') is not False
        or final_state.get('paper_mutation') is not False
        or final_state.get('live_order_change') is not False
        or not isinstance(final_state.get('upstream'),dict)
        or final_state['upstream'].get('market_model') != EXPECTED_MODEL):
        return {}
    observed=_time(market_state.get('observed_at'))
    finish=_time(final_state.get('evaluated_at'))
    now=_time(evaluated_at)
    if (not all((observed,finish,now))
        or not (observed<=finish<=now)
        or (now-finish).total_seconds()>MAX_AGE_SECONDS
        or (finish-observed).total_seconds()>MAX_AGE_SECONDS):
        return {}
    rows=final_state.get('contexts')
    mc_rows=market_state.get('contexts')
    if not isinstance(rows,list) or not isinstance(mc_rows,list):
        return {}
    source_count=Counter(r.get('opportunity_id') for r in rows if isinstance(r,dict))
    market_count=Counter(r.get('opportunity_id') for r in mc_rows if isinstance(r,dict))
    current_count=Counter(r.get('opportunity_id') for r in current_rows if isinstance(r,dict))
    market_map={r.get('opportunity_id'):r for r in mc_rows if isinstance(r,dict)}
    current_map={r.get('opportunity_id'):r for r in current_rows if isinstance(r,dict)}
    permitted={'WAIT_RETEST','WAIT_GEOMETRY','WAIT_REQUALIFICATION',
               'WAIT_THESIS_RESET','ENTRYABLE_RESEARCH_CANDIDATE'}
    result={}
    for row in rows:
        if not isinstance(row,dict):
            continue
        key=row.get('opportunity_id')
        current=current_map.get(key)
        original=market_map.get(key)
        anchor=verified_rs.get(key) if isinstance(verified_rs,dict) else None
        gen=row.get('generation_id')
        policy=row.get('entry_policy_status')
        if (not isinstance(key,str) or not key
            or source_count[key]!=1 or market_count[key]!=1 or current_count[key]!=1
            or not all(isinstance(v,dict) for v in (current,original,anchor))
            or current.get('identity_quality')!='EXACT_OPPORTUNITY'
            or not isinstance(gen,str) or not gen
            or current.get('generation_id')!=gen
            or current.get('symbol')!=row.get('symbol')
            or original.get('symbol')!=row.get('symbol')
            or row.get('market_context_id')!=anchor.get('market_context_id')
            or _time(anchor.get('observed_at'))!=observed
            or row.get('market_context_id')!=original.get('market_context_id')
            or _time(row.get('evaluated_at'))!=finish
            or row.get('decision_authority')!='RESEARCH_ONLY'
            or row.get('execution_effect')!='NONE'
            or row.get('shadow_only') is not True
            or row.get('ready_mutation') is not False
            or row.get('paper_mutation') is not False
            or row.get('live_order_change') is not False
            or row.get('retrospective_join') is not False
            or row.get('future_source_read') is not False
            or row.get('outcome_source_read') is not False
            or policy not in permitted):
            continue
        execution=row.get('entry_execution_readiness')
        if (not isinstance(execution,dict)
            or execution.get('causal_boundary_verified') is not True
            or not isinstance(execution.get('state'),str)
            or not execution.get('state')):
            continue
        geometry=row.get('entry_support_resistance_geometry')
        if (not isinstance(geometry,dict)
            or geometry.get('causal_boundary_verified') is not True
            or _time(geometry.get('market_data_as_of'))!=observed):
            continue
        resistance_observation = _p2a_original_p6_resistance_observation(
            geometry, observed
        )
        # Original P6-qualified risk is source context, NOT a canonical stop or
        # executable plan. Do not fill it from P7/P8, an unrelated generation,
        # geometry inference, or later quote source.
        risk_observation=None
        if (row.get('qualification_pass') is True
            and row.get('qualification_status')=='QUALIFIED_RESEARCH_CANDIDATE'):
            invalidation=row.get('candidate_invalidation')
            risk_policy=row.get('risk_policy')
            entry=row.get('candidate_entry_reference')
            invalid_anchor=invalidation.get('anchor') if isinstance(invalidation,dict) else None
            stop=invalid_anchor.get('price') if isinstance(invalid_anchor,dict) else None
            risk=(risk_policy.get('selected_structural_risk_pct')
                  if isinstance(risk_policy,dict) else None)
            if (type(entry) in (int,float) and type(stop) in (int,float)
                and type(risk) in (int,float)
                and all(isfinite(v) for v in (entry,stop,risk))
                and 0<stop<entry and 0<risk<100
                and invalidation.get('causal_boundary_verified') is True
                and invalidation.get('stop_widening')=='FORBIDDEN'
                and invalidation.get('canonical_sl') is False
                and invalidation.get('role')=='EXECUTION_INVALIDATION'
                and risk_policy.get('stop_widening')=='FORBIDDEN'
                and abs((entry-stop)/entry*100-risk)<0.02):
                risk_observation={
                    'source':'ORIGINAL_BS_P6_QUALIFIED_RISK_RESEARCH_ONLY',
                    'entry_reference':entry,
                    'invalidation_reference':stop,
                    'selected_structural_risk_pct':risk,
                    'structural_timeframe':invalid_anchor.get('timeframe'),
                    'stop_widening':'FORBIDDEN',
                    'candidate_only':True,
                    'not_executable_sl':True,
                    'rr_not_established_by_p6':True,
                    'decision_authority':'NONE',
                    'execution_effect':'NONE',
                }
        result[key]={
            'source':'ORIGINAL_BS_P6_EXACT_GENERATION_SAME_MARKET_CONTEXT_RESEARCH',
            'opportunity_id':key,'generation_id':gen,
            'market_context_id':anchor['market_context_id'],
            'market_context_observed_at':anchor['observed_at'],
            'p6_evaluated_at':final_state['evaluated_at'],
            'entry_policy_status':policy,
            'entry_execution_readiness_state':execution['state'],
            'entry_structure_timeframe':execution.get('entry_structure_timeframe'),
            'execution_timeframe':execution.get('execution_timeframe'),
            'execution_readiness_pass':execution.get('gate_pass') is True,
            'qualification_status':row.get('qualification_status'),
            'qualification_id':row.get('qualification_id'),
            'qualification_pass':row.get('qualification_pass') is True,
            'qualified_structural_risk_source_observational':risk_observation,
            'resistance_geometry_source_observational':resistance_observation,
            'structural_risk_not_authorized':True,
            'evidence_only':True,'decision_authority':'NONE',
            'execution_effect':'NONE','ready_authority':False,
        }
    return result


def verified_p7_rr_room_proxy(*, target_state, p6_state, evaluated_at,
                              original_p6_entry):
    """Observational P7 TP1 RR versus Phase-2 room proxy, no decision authority.

    The P6 source has already been verified against the current Opportunity,
    Generation, original Market Context and causal geometry. P7 must also
    demonstrate exact source lineage; no later/current symbol-only association.
    """
    if not isinstance(target_state, dict) or not isinstance(p6_state, dict):
        return {}
    if (target_state.get('model') != 'SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1'
        or target_state.get('decision_authority') != 'RESEARCH_ONLY'
        or target_state.get('execution_effect') != 'NONE'
        or target_state.get('shadow_only') is not True
        or target_state.get('opportunity_identity_preserved') is not True
        or any(target_state.get(k) is not False for k in
               ('ready_mutation','paper_mutation','live_order_change'))):
        return {}
    now, p6_at, p7_at = (_time(evaluated_at), _time(p6_state.get('evaluated_at')),
                          _time(target_state.get('evaluated_at')))
    if (not all((now,p6_at,p7_at)) or not p6_at<=p7_at<=now
        or (now-p7_at).total_seconds()>MAX_AGE_SECONDS):
        return {}
    upstream=target_state.get('upstream')
    if (not isinstance(upstream,dict)
        or upstream.get('model')!='SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1'
        or _time(upstream.get('evaluated_at'))!=p6_at):
        return {}
    if not isinstance(original_p6_entry,dict):
        return {}
    contexts=target_state.get('contexts')
    p6_contexts=p6_state.get('contexts')
    if not isinstance(contexts,list) or not isinstance(p6_contexts,list):
        return {}
    counts=Counter(x.get('opportunity_id') for x in contexts if isinstance(x,dict))
    p6counts=Counter(x.get('opportunity_id') for x in p6_contexts if isinstance(x,dict))
    p6map={x.get('opportunity_id'):x for x in p6_contexts if isinstance(x,dict)}
    result={}
    for row in contexts:
        if not isinstance(row,dict):
            continue
        key=row.get('opportunity_id')
        prev=original_p6_entry.get(key)
        src=p6map.get(key)
        risk=(prev.get('qualified_structural_risk_source_observational')
              if isinstance(prev,dict) else None)
        if (not isinstance(key,str) or not key or counts[key]!=1 or p6counts[key]!=1
            or not isinstance(prev,dict) or not isinstance(src,dict)
            or not isinstance(risk,dict)
            or risk.get('source')!='ORIGINAL_BS_P6_QUALIFIED_RISK_RESEARCH_ONLY'
            or risk.get('decision_authority')!='NONE'
            or prev.get('generation_id')!=row.get('generation_id')
            or prev.get('market_context_id')!=row.get('market_context_id')
            or src.get('symbol')!=row.get('symbol')
            or src.get('qualification_id')!=row.get('qualification_id')
            or row.get('target_exit_status')!='TARGET_EXIT_PLAN_RESEARCH_CANDIDATE'
            or row.get('target_exit_complete') is not True
            or row.get('decision_authority')!='RESEARCH_ONLY'
            or row.get('execution_effect')!='NONE'
            or row.get('shadow_only') is not True
            or any(row.get(k) is not False for k in
                   ('symbol_only_join','retrospective_join','future_source_read',
                    'outcome_source_read','ready_mutation','paper_mutation',
                    'live_order_change'))
            or _time(row.get('evaluated_at'))!=p7_at
            or _time(row.get('upstream_evaluated_at'))!=p6_at):
            continue
        target=row.get('target_plan')
        room=row.get('room_evidence')
        if not isinstance(target,dict) or not isinstance(room,dict):
            continue
        ladder=target.get('targets')
        if not isinstance(ladder,list) or not ladder or not isinstance(ladder[0],dict):
            continue
        tp=ladder[0]
        entry=risk.get('entry_reference')
        stop=risk.get('invalidation_reference')
        risk_pct=risk.get('selected_structural_risk_pct')
        price=tp.get('price')
        rr=tp.get('rr')
        ret=tp.get('return_pct')
        room_pct=room.get('room_pct')
        minimum=target.get('minimum_tp1_pct')
        numbers=(entry,stop,risk_pct,price,rr,ret,room_pct,minimum,
                 row.get('selected_structural_risk_pct'),
                 row.get('candidate_entry_reference'),
                 target.get('entry_reference'),target.get('structural_invalidation'))
        if (any(type(x) not in (float,int) or not isfinite(x) for x in numbers)
            or not (0<stop<entry<price and 0<risk_pct<100 and 0<=room_pct<100
                    and 0<minimum<=ret<200 and 0<rr<1000)
            or any(abs(v-entry)>1e-8 for v in
                   (row['candidate_entry_reference'],target['entry_reference']))
            or abs(target['structural_invalidation']-stop)>1e-8
            or abs(row['selected_structural_risk_pct']-risk_pct)>0.02
            or abs((price-entry)/entry*100-ret)>0.1
            or abs((price-entry)/(entry-stop)-rr)>0.1
            or tp.get('level')!=1
            or room.get('authority')!='RESEARCH_ANNOTATION'
            or room.get('used_for_decision') is not False
            or target.get('room_used_for_decision') is not False
            or room.get('phase7_target_geometry_deferred') is not True):
            continue
        result[key]={
            'source':'ORIGINAL_BS_P7_EXACT_P6_QUALIFICATION_RESEARCH_ONLY',
            'opportunity_id':key,'generation_id':row['generation_id'],
            'market_context_id':row['market_context_id'],
            'p7_evaluated_at':target_state['evaluated_at'],
            'p6_evaluated_at':p6_state['evaluated_at'],
            'qualification_id':row['qualification_id'],
            'target_exit_plan_id':row.get('target_exit_plan_id'),
            'tp1_research_price':price,'tp1_research_return_pct':ret,
            'tp1_research_rr':rr,'room_proxy_pct':room_pct,
            'room_proxy_source':room.get('room_source'),
            'room_proxy_below_tp1':room_pct<ret,
            'room_research_annotation_only':True,
            'room_not_used_for_p7_decision':True,
            'tp1_not_executable':True,'rr_not_live_net_of_fees_slippage':True,
            'decision_authority':'NONE','execution_effect':'NONE',
            'entry_plan_authorized':False,
        }
    return result
