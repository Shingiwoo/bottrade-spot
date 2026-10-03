from __future__ import annotations

from collections import Counter, defaultdict
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence

from .binance_account_current_snapshot_v1 import AccountSnapshotError
from .binance_account_intelligence_security_v1 import AccountIntelligenceCredentials, evaluate_permission_payload
from .binance_account_cashflow_ledger_v1 import (
    BinanceCashflowReadOnlyClient,
    CashflowLedgerError,
    SPOT_TRANSFER_TYPES,
    parse_deposits,
    parse_withdrawals,
    parse_transfers,
    dedupe_events,
)

MODEL='SPOT_V4_BINANCE_ACCOUNT_PREWINDOW_CASHFLOW_FORENSIC_V1'
SCHEMA_VERSION='1.0.0'
PASS_STATUS='PASS_A4_2_1_PREWINDOW_CASHFLOW_FORENSIC'
PASS_A40='PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE'
PASS_A41='PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE'
PASS_A42='PASS_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC'
TARGET='TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING'

DAY_MS=24*60*60*1000
PREWINDOW_LOOKBACK_DAYS=179
SEGMENT_DAYS=89
TRANSFER_RECENCY_DAYS=180
QTY_TOL=Decimal('0.00000001')

SAFETY={'decision_authority':'NONE','execution_effect':'NONE','order_create':'FORBIDDEN','order_cancel':'FORBIDDEN','transfer_create':'FORBIDDEN','withdraw_create':'FORBIDDEN','ready_mutation':False,'paper_mutation':False,'telegram_mutation':False,'be_mutation':False,'live_order_change':False,'realized_pnl_computation_enabled':False}

class PrewindowCashflowForensicError(RuntimeError):
    pass

def _dec(v,field):
    try: x=Decimal(str(v))
    except (InvalidOperation,TypeError,ValueError) as exc: raise PrewindowCashflowForensicError(f'INVALID_DECIMAL:{field}') from exc
    if not x.is_finite(): raise PrewindowCashflowForensicError(f'NONFINITE_DECIMAL:{field}')
    return x

def _fmt(x):
    return '0' if x==0 else format(x.normalize(),'f')

def _segments(start_ms,end_ms):
    if end_ms < start_ms: return []
    out=[]; cursor=start_ms; span=SEGMENT_DAYS*DAY_MS
    while cursor<=end_ms:
        seg_end=min(end_ms,cursor+span-1)
        out.append((cursor,seg_end))
        cursor=seg_end+1
    return out

def _validate(a40,a41,a42):
    if a40.get('status')!=PASS_A40: raise PrewindowCashflowForensicError('A4_0_DEPENDENCY_NOT_PASS')
    if a41.get('status')!=PASS_A41: raise PrewindowCashflowForensicError('A4_1_DEPENDENCY_NOT_PASS')
    if a41.get('schema_version')!='1.1.0': raise PrewindowCashflowForensicError('A4_1_SCHEMA_1_1_0_REQUIRED')
    if a41.get('prefix_coverage_incomplete_symbol_count')!=0: raise PrewindowCashflowForensicError('A4_1_PREFIX_INCOMPLETE')
    if a42.get('status')!=PASS_A42: raise PrewindowCashflowForensicError('A4_2_DEPENDENCY_NOT_PASS')
    w=a41.get('window')
    if not isinstance(w,Mapping): raise PrewindowCashflowForensicError('A4_1_WINDOW_NOT_OBJECT')
    try: start=int(w['start_ms']); end=int(w['end_ms'])
    except (KeyError,TypeError,ValueError) as exc: raise PrewindowCashflowForensicError('A4_1_WINDOW_INVALID') from exc
    if end<=start: raise PrewindowCashflowForensicError('A4_1_WINDOW_ORDER_INVALID')
    return start,end

def _candidates(a41):
    rows=a41.get('asset_evidence')
    if not isinstance(rows,list): raise PrewindowCashflowForensicError('A4_1_ASSET_EVIDENCE_NOT_LIST')
    return [r for r in rows if isinstance(r,Mapping) and r.get('evidence_status')==TARGET]

def _a40_map(a40):
    rows=a40.get('assets')
    if not isinstance(rows,list): raise PrewindowCashflowForensicError('A4_0_ASSETS_NOT_LIST')
    return {str(r.get('asset') or '').upper():r for r in rows if isinstance(r,Mapping) and r.get('asset')}

def _flow_delta(event):
    amount=_dec(event.get('amount',0),f"{event.get('event_id')}:amount")
    typ=event.get('event_type')
    if typ=='DEPOSIT':
        if int(event.get('status',-1))!=1: return Decimal(0),'IGNORED_NON_SUCCESS'
        return amount,'COUNTED'
    if typ=='WITHDRAWAL':
        if int(event.get('status',-1))!=6: return Decimal(0),'IGNORED_NON_SUCCESS'
        fee=_dec(event.get('fee_amount',0),f"{event.get('event_id')}:fee")
        return -(amount+fee),'COUNTED'
    if typ=='INTERNAL_TRANSFER':
        if str(event.get('status') or '').upper()!='CONFIRMED': return Decimal(0),'IGNORED_NON_SUCCESS'
        d=str(event.get('spot_direction') or '').upper()
        if d=='IN': return amount,'COUNTED'
        if d=='OUT': return -amount,'COUNTED'
        raise PrewindowCashflowForensicError('TRANSFER_DIRECTION_INVALID')
    raise PrewindowCashflowForensicError(f'UNEXPECTED_EVENT_TYPE:{typ}')

def build_prewindow_cashflow_forensic(credentials:AccountIntelligenceCredentials,*,a40_payload:Mapping[str,Any],a41_payload:Mapping[str,Any],a42_payload:Mapping[str,Any],client:BinanceCashflowReadOnlyClient|Any|None=None,evaluated_at:datetime|None=None):
    window_start,_=_validate(a40_payload,a41_payload,a42_payload)
    candidates=_candidates(a41_payload); cassets={str(r['asset']).upper() for r in candidates}; a40m=_a40_map(a40_payload)
    active=client or BinanceCashflowReadOnlyClient(credentials)
    perm=evaluate_permission_payload(active.permission_payload())
    if not perm['accepted']: return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':'FAIL_A4_2_1_A1_PERMISSION_RECHECK','permission_contract':perm,**SAFETY}
    now=evaluated_at or datetime.now(UTC); now_ms=int(now.astimezone(UTC).timestamp()*1000)
    scan_end=window_start-1; requested_start=max(0,window_start-PREWINDOW_LOOKBACK_DAYS*DAY_MS)
    transfer_start=max(requested_start,now_ms-TRANSFER_RECENCY_DAYS*DAY_MS)
    events=[]; source_counts=Counter(); segment_counts=Counter()
    for s,e in _segments(requested_start,scan_end):
        dr=active.deposit_rows(s,e); wr=active.withdrawal_rows(s,e)
        source_counts['deposit_rows']+=len(dr); source_counts['withdrawal_rows']+=len(wr); segment_counts['deposit_withdraw_segments']+=1
        events.extend(parse_deposits(dr)); events.extend(parse_withdrawals(wr))
    for s,e in _segments(transfer_start,scan_end):
        segment_counts['transfer_segments']+=1
        for t in SPOT_TRANSFER_TYPES:
            tr=active.transfer_rows(t,s,e); source_counts['transfer_rows']+=len(tr); source_counts[f'transfer:{t}']+=len(tr); events.extend(parse_transfers(tr))
    events=dedupe_events(events)
    candidate_events=[e for e in events if str(e.get('asset') or '').upper() in cassets]
    by_asset=defaultdict(list)
    for e in candidate_events: by_asset[str(e['asset']).upper()].append(e)
    rows=[]; statuses=Counter()
    for c in candidates:
        asset=str(c['asset']).upper(); residual=_dec(a40m[asset]['reconstructed_opening_residual_quantity'],f'{asset}:residual'); basis=_dec(c['trade_derived_opening_quantity'],f'{asset}:basis')
        net=Decimal(0); counted=0; ignored=0; type_counts=Counter()
        for e in by_asset.get(asset,[]):
            d,state=_flow_delta(e); type_counts[e['event_type']]+=1
            if state=='COUNTED': net+=d; counted+=1
            else: ignored+=1
        adjusted=basis+net; gap=residual-adjusted
        if abs(gap)<=QTY_TOL: status='QUANTITY_RECONCILED_BY_PREWINDOW_CASHFLOW'
        elif counted: status='PREWINDOW_CASHFLOW_FOUND_BUT_GAP_REMAINS'
        else: status='NO_PREWINDOW_CASHFLOW_EVIDENCE_GAP_REMAINS'
        statuses[status]+=1
        rows.append({'asset':asset,'prewindow_event_count':len(by_asset.get(asset,[])),'counted_event_count':counted,'ignored_non_success_event_count':ignored,'event_type_counts':dict(type_counts),'prewindow_net_quantity_delta':_fmt(net),'quantity_gap_after_prewindow_cashflow':_fmt(gap),'quantity_reconciled':abs(gap)<=QTY_TOL,'forensic_status':status,'realized_pnl_ready':False,'realized_pnl':None})
    coverage={'requested_start_ms':requested_start,'scan_end_ms':scan_end,'lookback_days':PREWINDOW_LOOKBACK_DAYS,'deposit_withdraw_coverage_start_ms':requested_start,'transfer_coverage_start_ms':transfer_start,'transfer_full_requested_window_covered':transfer_start<=requested_start,'transfer_recency_cap_days':TRANSFER_RECENCY_DAYS,'completeness':'PARTIAL'}
    return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':PASS_STATUS,'candidate_asset_count':len(candidates),'coverage':coverage,'source_counts':dict(source_counts),'segment_counts':dict(segment_counts),'all_event_count':len(events),'candidate_event_count':len(candidate_events),'asset_results':rows,'forensic_status_counts':dict(sorted(statuses.items())),'overall_completeness':'PARTIAL','realized_pnl_ready':False,'realized_pnl_ready_asset_count':0,'realized_pnl':None,'next_gate':{'phase':'P6_A4_2_2_ASSET_DIVIDEND_DUST_FORENSIC_IF_GAPS_REMAIN','required':any(not r['quantity_reconciled'] for r in rows),'realized_pnl_claim_allowed':False},'permission_contract':perm,**SAFETY}
