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
        result[key]={
          'source':'ORIGINAL_BS_MARKET_CONTEXT_SAME_OPPORTUNITY_SNAPSHOT',
          'market_context_id':c['market_context_id'],
          'opportunity_id':key,'observed_at':c['observed_at'],
          'coin_closed_bar_cutoff_at':cutoffs['coin_closed_bar_cutoff_at'],
          'btc_closed_bar_cutoff_at':cutoffs['btc_closed_bar_cutoff_at'],
          'rs_vs_btc_1h_pp':vals[RS_KEYS[0]],
          'rs_vs_btc_4h_pp':vals[RS_KEYS[1]],
          'rs_vs_btc_24h_pp':vals[RS_KEYS[2]],
          'forward_rs_slope_1h_pp':vals[SLOPE_KEYS[0]],
          'btc_usdtd_observational':_verified_btc_usdtd_observation(c, observed, cutoffs),
          'generation_bound':False,'episode_bound':False,
          'ready_authority':False,'decision_authority':'NONE',
        }
    return result
