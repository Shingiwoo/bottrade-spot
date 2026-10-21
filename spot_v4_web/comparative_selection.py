"""P2-A read-only BS candidate comparison, not a trading ranking/owner.

Consumes only existing validated reconciliation rows; never fuses market data
using symbols, derives a score, creates READY or modifies the existing Primary4.
"""
from __future__ import annotations

from collections import Counter
from math import isfinite
from typing import Any

MODEL = 'SPOT_V4_P2A_CURRENT_COMPARATIVE_EVIDENCE_V1'
_TRADE_COMPARISON_GAPS = (
    'RELATIVE_STRENGTH_1H_4H_24H_NOT_PROJECTED',
    'FORWARD_RS_SLOPE_NOT_PROJECTED',
    'LIQUIDITY_FLOW_NOT_PROJECTED',
    'STRUCTURAL_ENTRY_INVALIDATION_RR_NOT_PROJECTED',
    'BTC_USDTD_CONTEXT_ID_NOT_BOUND_TO_COMPARISON',
)


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ''


def compare_current_candidates(rows: list[dict], *, evaluated_at: str,
                               primary4_selection: dict | None = None,
                               observational_market_rs: dict | None = None,
                               observational_flow_liquidity: dict | None = None,
                               observational_p6_entry_context: dict | None = None,
                               observational_p7_rr_room: dict | None = None,
                               p6_previous_cycle_pending: bool = False) -> dict:
    """Interpret evidence from a single existing BS reconciliation snapshot.

    Any duplicate symbol is ambiguous regardless of displayed shortlist order.
    This cannot identify a best trading coin without comparable RS/flow/risk.
    """
    valid_rows = [x for x in rows if isinstance(x, dict) and _text(x.get('symbol'))]
    by_symbol = Counter(_text(x.get('symbol')) for x in valid_rows)
    items = []
    for row in valid_rows:
        sym = _text(row.get('symbol'))
        identity = (_text(row.get('opportunity_id')) and
                    row.get('identity_quality') == 'EXACT_OPPORTUNITY' and
                    type(row.get('episode_index')) is int and row['episode_index'] > 0 and
                    'PURE_BS' in (row.get('source_membership') or []) and
                    by_symbol[sym] == 1)
        exact_ready = bool(
            identity and row.get('canonical_ready') is True and
            row.get('current_ready_identity_source') == 'EXACT_ACTIVE_BS_AND_PAPER_READY' and
            row.get('current_plan_available') is True and
            _text(row.get('generation_id')) and _text(row.get('signal_id')) and
            _text(row.get('plan_hash'))
        )
        explanation = row.get('operational_explanation') or {}
        if not isinstance(explanation, dict): explanation = {}
        blocker = explanation.get('blocker') or {}
        nxt = explanation.get('next') or {}
        why = explanation.get('why') or {}
        if not isinstance(blocker, dict): blocker = {}
        if not isinstance(nxt, dict): nxt = {}
        if not isinstance(why, dict): why = {}
        lane = row.get('canonical_lane') if (
            identity and row.get('canonical_lane_source') == 'CURRENT_BS_EXACT_GENERATION'
            and row.get('canonical_lane') in ('FAST','MEDIUM','SWING')) else 'UNCLASSIFIED'
        rs_market = (observational_market_rs or {}).get(_text(row.get('opportunity_id'))) if identity else None
        if (not isinstance(rs_market,dict) or
            rs_market.get('opportunity_id') != row.get('opportunity_id') or
            rs_market.get('decision_authority') != 'NONE' or
            rs_market.get('generation_bound') is not False or
            rs_market.get('episode_bound') is not False):
            rs_market = None
        market_obs = (rs_market.get('btc_usdtd_observational')
                      if isinstance(rs_market, dict) else None)
        if (not isinstance(market_obs,dict) or
            market_obs.get('market_context_id') != rs_market.get('market_context_id') or
            market_obs.get('decision_authority') != 'NONE' or
            market_obs.get('generation_bound') is not False or
            market_obs.get('episode_bound') is not False):
            market_obs = None
        flow_liq = ((observational_flow_liquidity or {}).get(_text(row.get('opportunity_id')))
                    if isinstance(rs_market,dict) else None)
        if (not isinstance(flow_liq,dict) or
            flow_liq.get('opportunity_id')!=row.get('opportunity_id') or
            flow_liq.get('market_context_id')!=rs_market.get('market_context_id') or
            flow_liq.get('decision_authority')!='NONE' or
            flow_liq.get('generation_bound') is not False or
            flow_liq.get('episode_bound') is not False):
            flow_liq=None
        p6_entry = (observational_p6_entry_context or {}).get(
            _text(row.get('opportunity_id'))) if identity else None
        if (not isinstance(p6_entry,dict)
            or p6_entry.get('decision_authority')!='NONE'
            or p6_entry.get('evidence_only') is not True
            or p6_entry.get('generation_id')!=row.get('generation_id')
            or p6_entry.get('source')!='ORIGINAL_BS_P6_EXACT_GENERATION_SAME_MARKET_CONTEXT_RESEARCH'
            or p6_entry.get('opportunity_id')!=row.get('opportunity_id')
            or rs_market is None
            or p6_entry.get('market_context_id')!=rs_market.get('market_context_id')):
            p6_entry=None
        p7_rr_room = (observational_p7_rr_room or {}).get(
            _text(row.get('opportunity_id'))) if p6_entry is not None else None
        if (not isinstance(p7_rr_room,dict)
            or p7_rr_room.get('decision_authority')!='NONE'
            or p7_rr_room.get('entry_plan_authorized') is not False
            or p7_rr_room.get('source')!='ORIGINAL_BS_P7_EXACT_P6_QUALIFICATION_RESEARCH_ONLY'
            or p7_rr_room.get('opportunity_id')!=row.get('opportunity_id')
            or p7_rr_room.get('generation_id')!=row.get('generation_id')
            or p7_rr_room.get('market_context_id')!=p6_entry.get('market_context_id')
            or p7_rr_room.get('room_research_annotation_only') is not True):
            p7_rr_room=None
        # Source availability state only; does not alter rankings or policy.
        if rs_market is None:
            p6_status = 'MARKET_CONTEXT_UNVERIFIED'
        elif flow_liq is not None:
            p6_status = 'P6_PARTIAL_OBSERVATION'
        elif p6_entry is not None:
            p6_status = 'P6_ENTRY_OBSERVED_FLOW_UNVERIFIED'
        elif p6_previous_cycle_pending is True:
            p6_status = 'WAIT_P6_SAME_MARKET_CONTEXT'
        else:
            p6_status = 'P6_EVIDENCE_UNAVAILABLE'
        missing_evidence = list(_TRADE_COMPARISON_GAPS)
        if p6_status == 'WAIT_P6_SAME_MARKET_CONTEXT':
            missing_evidence.append('WAIT_P6_SAME_MARKET_CONTEXT')
        if rs_market is not None:
            missing_evidence.remove('RELATIVE_STRENGTH_1H_4H_24H_NOT_PROJECTED')
            slope = rs_market.get('forward_rs_slope_1h_pp')
            if type(slope) in (int,float) and isfinite(slope):
                missing_evidence.remove('FORWARD_RS_SLOPE_NOT_PROJECTED')
        if market_obs is not None:
            missing_evidence.remove('BTC_USDTD_CONTEXT_ID_NOT_BOUND_TO_COMPARISON')
            if market_obs.get('macro_degraded') is True:
                missing_evidence.append('MACRO_CONTEXT_SOURCE_INCOMPLETE')
        if flow_liq is not None:
            missing_evidence.remove('LIQUIDITY_FLOW_NOT_PROJECTED')
            missing_evidence.append('IMMEDIATE_FLOW_AND_EXECUTION_LIQUIDITY_UNVERIFIED')
            if flow_liq.get('closed_bar_flow_proxy') is None:
                missing_evidence.append('CLOSED_BAR_FLOW_PROXY_UNAVAILABLE')
            if flow_liq.get('spot_quote_liquidity') is None:
                qstate=flow_liq.get('spot_quote_collection_state')
                if qstate=='NOT_REQUESTED_BY_P6_ENTRY_POLICY':
                    missing_evidence.append('SPOT_QUOTE_NOT_SAMPLED_BY_P6_ENTRY_POLICY')
                elif qstate=='P6_POLICY_QUOTE_CONFLICT':
                    missing_evidence.append('P6_ENTRY_POLICY_QUOTE_CONFLICT')
                elif qstate=='P6_ENTRY_POLICY_UNVERIFIED':
                    missing_evidence.append('P6_ENTRY_POLICY_SOURCE_UNVERIFIED')
                else:
                    missing_evidence.append('SPOT_QUOTE_LIQUIDITY_UNAVAILABLE')
        items.append({
            'symbol': sym, 'opportunity_id': row.get('opportunity_id') if identity else None,
            'episode_index': row.get('episode_index') if identity else None,
            'identity_verified': bool(identity),
            'generation_id': row.get('generation_id') if identity else None,
            'canonical_lane': lane,
            'discovery_disposition': row.get('current_disposition'),
            'primary4_slot': row.get('primary4_slot') if row.get('included_in_primary_4') is True else None,
            'source_membership': sorted(row.get('source_membership') or []),
            'why_bs': _text(why.get('text')) or None,
            'blocker_bs': _text(blocker.get('code')) or None,
            'next_bs': _text(nxt.get('condition')) or None,
            'canonical_ready_identity_verified': exact_ready,
            'relative_strength_vs_btc_source_observational': dict(rs_market) if rs_market else None,
            'relative_strength_source_present': bool(rs_market),
            'btc_usdtd_source_observational': dict(market_obs) if market_obs else None,
            'btc_usdtd_source_present': bool(market_obs),
            'p6_entry_evidence_source_observational': dict(p6_entry) if p6_entry else None,
            'p7_rr_room_source_observational': dict(p7_rr_room) if p7_rr_room else None,
            'p6_resistance_geometry_source_observational': (
                dict(p6_entry['resistance_geometry_source_observational'])
                if p6_entry
                and isinstance(p6_entry.get('resistance_geometry_source_observational'),dict)
                and p6_entry['resistance_geometry_source_observational'].get('source')
                    == 'ORIGINAL_BS_P6_CAUSAL_RESISTANCE_GEOMETRY_RESEARCH_ONLY'
                and p6_entry['resistance_geometry_source_observational'].get(
                    'decision_authority')=='NONE'
                and p6_entry['resistance_geometry_source_observational'].get(
                    'entry_plan_authorized') is False
                else None),
            'p6_entry_evidence_exact_current_generation': bool(p6_entry),
            'p6_qualified_structural_risk_source_observational': (
                dict(p6_entry['qualified_structural_risk_source_observational'])
                if p6_entry and isinstance(
                    p6_entry.get('qualified_structural_risk_source_observational'),dict
                ) and p6_entry['qualified_structural_risk_source_observational'].get(
                    'decision_authority')=='NONE'
                and p6_entry['qualified_structural_risk_source_observational'].get(
                    'not_executable_sl') is True else None),
            'p6_source_alignment_status': p6_status,
            'p6_previous_cycle_not_admitted': p6_status == 'WAIT_P6_SAME_MARKET_CONTEXT',
            'flow_liquidity_source_observational': dict(flow_liq) if flow_liq else None,
            'closed_bar_flow_proxy_present': bool(flow_liq and flow_liq.get('closed_bar_flow_proxy')),
            'spot_quote_liquidity_present': bool(flow_liq and flow_liq.get('spot_quote_liquidity')),
            'spot_quote_collection_state': (
                flow_liq.get('spot_quote_collection_state')
                if flow_liq else 'P6_SOURCE_NOT_VERIFIED'),
            'immediate_flow_evidence_class': (
                flow_liq.get('closed_bar_flow_evidence_class')
                if flow_liq else 'NO_SOURCE_BOUND_FLOW_EVIDENCE'),
            'comparable_rs_flow_risk_available': False,
            'comparison_gaps': missing_evidence,
            'decision_authority': 'NONE', 'entry_plan_authorized': False,
        })
    # Preserve the original K2 primary order; do not create new rank semantics.
    focus = sorted((x for x in items if x['primary4_slot'] is not None),
                   key=lambda x: (x['primary4_slot'], x['symbol']))
    eligible = [x for x in items if x['canonical_ready_identity_verified']]
    return {
        'model': MODEL, 'schema_version': '1.0.0',
        'evaluated_at': evaluated_at,
        'candidate_count': len(items),
        'exact_current_opportunity_count': sum(x['identity_verified'] for x in items),
        'exact_canonical_ready_count': len(eligible),
        'primary4_discovery_not_trade_ranking': True,
        'primary4_compared': focus,
        'primary4_p6_source_status_counts': dict(sorted(
            Counter(x['p6_source_alignment_status'] for x in focus).items())),
        'primary4_quote_collection_counts': dict(sorted(
            Counter(x['spot_quote_collection_state'] for x in focus).items())),
        'disposition_counts': dict(sorted(Counter(
            str(x.get('current_disposition') or 'UNKNOWN') for x in valid_rows).items())),
        'verified_ready_symbols': sorted(x['symbol'] for x in eligible),
        'best_coin_now': None,
        'best_coin_reason': 'INSUFFICIENT_RS_FLOW_STRUCTURE_RISK_COMPARABILITY',
        'required_comparison_evidence_not_projected': list(dict.fromkeys(
            gap for item in items for gap in item['comparison_gaps'])),
        'decision_authority': 'NONE', 'ready_mutation': False,
        'paper_mutation': False, 'be_mutation': False, 'live_order_change': False,
    }
