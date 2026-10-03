from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping

from .binance_account_current_snapshot_v1 import BinanceAccountReadOnlyClient
from .binance_account_intelligence_security_v1 import AccountIntelligenceCredentials, evaluate_permission_payload

MODEL='SPOT_V4_BINANCE_ACCOUNT_DIVIDEND_DUST_FORENSIC_V1'
SCHEMA_VERSION='1.0.0'
PASS_STATUS='PASS_A4_2_2_DIVIDEND_DUST_FORENSIC'
PASS_A40='PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE'
PASS_A41='PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE'
PASS_A42='PASS_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC'
PASS_A421='PASS_A4_2_1_PREWINDOW_CASHFLOW_FORENSIC'
TARGET='TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING'

DIVIDEND_PATH='/sapi/v1/asset/assetDividend'
DUST_PATH='/sapi/v1/asset/dribblet'
DIVIDEND_LIMIT=500
DIVIDEND_SEGMENT_DAYS=89
DAY_MS=24*60*60*1000
QTY_TOL=Decimal('0.00000001')

SAFETY={'decision_authority':'NONE','execution_effect':'NONE','order_create':'FORBIDDEN','order_cancel':'FORBIDDEN','transfer_create':'FORBIDDEN','withdraw_create':'FORBIDDEN','ready_mutation':False,'paper_mutation':False,'telegram_mutation':False,'be_mutation':False,'live_order_change':False,'realized_pnl_computation_enabled':False}

class DividendDustForensicError(RuntimeError):
    pass

def _dec(v,field):
    try: x=Decimal(str(v))
    except (InvalidOperation,TypeError,ValueError) as exc: raise DividendDustForensicError(f'INVALID_DECIMAL:{field}') from exc
    if not x.is_finite() or x < 0: raise DividendDustForensicError(f'INVALID_NONNEGATIVE_DECIMAL:{field}')
    return x

def _signed_dec(v,field):
    try: x=Decimal(str(v))
    except (InvalidOperation,TypeError,ValueError) as exc: raise DividendDustForensicError(f'INVALID_DECIMAL:{field}') from exc
    if not x.is_finite(): raise DividendDustForensicError(f'NONFINITE_DECIMAL:{field}')
    return x

def _fmt(x): return '0' if x==0 else format(x.normalize(),'f')

def _segments(start_ms,end_ms):
    out=[]; cursor=start_ms; span=DIVIDEND_SEGMENT_DAYS*DAY_MS
    while cursor<=end_ms:
        e=min(end_ms,cursor+span-1); out.append((cursor,e)); cursor=e+1
    return out

@dataclass(slots=True)
class BinanceDividendDustReadOnlyClient(BinanceAccountReadOnlyClient):
    def dividend_rows(self,asset,start_ms,end_ms):
        body=self._signed_get(DIVIDEND_PATH,(("asset",asset),("startTime",str(start_ms)),("endTime",str(end_ms)),("limit",str(DIVIDEND_LIMIT))))
        if not isinstance(body,Mapping): raise DividendDustForensicError('DIVIDEND_RESPONSE_NOT_OBJECT')
        rows=body.get('rows'); total=body.get('total')
        if not isinstance(rows,list): raise DividendDustForensicError('DIVIDEND_ROWS_NOT_LIST')
        try: total_i=int(total)
        except (TypeError,ValueError) as exc: raise DividendDustForensicError('DIVIDEND_TOTAL_INVALID') from exc
        return rows,{'rows':len(rows),'total':total_i,'complete':total_i<=len(rows) and len(rows)<DIVIDEND_LIMIT}

    def dust_rows(self,start_ms,end_ms):
        body=self._signed_get(DUST_PATH,(("accountType","SPOT"),("startTime",str(start_ms)),("endTime",str(end_ms))))
        if not isinstance(body,Mapping): raise DividendDustForensicError('DUST_RESPONSE_NOT_OBJECT')
        batches=body.get('userAssetDribblets'); total=body.get('total')
        if batches is None and int(total or 0)==0: batches=[]
        if not isinstance(batches,list): raise DividendDustForensicError('DUST_BATCHES_NOT_LIST')
        try: total_i=int(total)
        except (TypeError,ValueError) as exc: raise DividendDustForensicError('DUST_TOTAL_INVALID') from exc
        details=[]
        for batch in batches:
            if not isinstance(batch,Mapping): raise DividendDustForensicError('DUST_BATCH_NOT_OBJECT')
            items=batch.get('userAssetDribbletDetails')
            if not isinstance(items,list): raise DividendDustForensicError('DUST_DETAILS_NOT_LIST')
            details.extend(items)
        return details,{'batch_rows':len(batches),'detail_rows':len(details),'reported_total':total_i,'completeness':'PARTIAL_RECENT_100_RECORD_CAP'}

def _validate(a40,a41,a42,a421):
    if a40.get('status')!=PASS_A40: raise DividendDustForensicError('A4_0_DEPENDENCY_NOT_PASS')
    if a41.get('status')!=PASS_A41: raise DividendDustForensicError('A4_1_DEPENDENCY_NOT_PASS')
    if a41.get('schema_version')!='1.1.0': raise DividendDustForensicError('A4_1_SCHEMA_1_1_0_REQUIRED')
    if a42.get('status')!=PASS_A42: raise DividendDustForensicError('A4_2_DEPENDENCY_NOT_PASS')
    if a421.get('status')!=PASS_A421: raise DividendDustForensicError('A4_2_1_DEPENDENCY_NOT_PASS')
    cov=a421.get('coverage')
    if not isinstance(cov,Mapping): raise DividendDustForensicError('A4_2_1_COVERAGE_NOT_OBJECT')
    try: start=int(cov['requested_start_ms']); end=int(cov['scan_end_ms'])
    except (KeyError,TypeError,ValueError) as exc: raise DividendDustForensicError('A4_2_1_COVERAGE_WINDOW_INVALID') from exc
    if end<start: raise DividendDustForensicError('A4_2_1_COVERAGE_WINDOW_ORDER_INVALID')
    return start,end

def _candidate_assets(a41):
    rows=a41.get('asset_evidence')
    if not isinstance(rows,list): raise DividendDustForensicError('A4_1_ASSET_EVIDENCE_NOT_LIST')
    return sorted({str(r.get('asset') or '').upper() for r in rows if isinstance(r,Mapping) and r.get('evidence_status')==TARGET and r.get('asset')})

def _a421_map(a421):
    rows=a421.get('asset_results')
    if not isinstance(rows,list): raise DividendDustForensicError('A4_2_1_ASSET_RESULTS_NOT_LIST')
    return {str(r.get('asset') or '').upper():r for r in rows if isinstance(r,Mapping) and r.get('asset')}

def _parse_dividend_row(row,expected_asset):
    if not isinstance(row,Mapping): raise DividendDustForensicError('DIVIDEND_ROW_NOT_OBJECT')
    asset=str(row.get('asset') or '').upper(); rid=str(row.get('id') or row.get('tranId') or '')
    if not asset or not rid: raise DividendDustForensicError('DIVIDEND_IDENTITY_MISSING')
    if asset!=expected_asset: raise DividendDustForensicError(f'DIVIDEND_ASSET_MISMATCH:{asset}!={expected_asset}')
    amount=_dec(row.get('amount'),f'dividend:{rid}:amount')
    try: t=int(row.get('divTime')); direction=int(row.get('direction'))
    except (TypeError,ValueError) as exc: raise DividendDustForensicError(f'DIVIDEND_TIME_OR_DIRECTION_INVALID:{rid}') from exc
    return {'event_id':f'DIVIDEND:{rid}:{asset}','asset':asset,'amount':_fmt(amount),'event_time_ms':t,'direction':direction,'en_info':row.get('enInfo')}

def _parse_dust_row(row):
    if not isinstance(row,Mapping): raise DividendDustForensicError('DUST_DETAIL_NOT_OBJECT')
    rid=str(row.get('transId') or row.get('tranId') or '')
    source=str(row.get('fromAsset') or '').upper(); target=str(row.get('targetAsset') or '').upper()
    if not rid or not source or not target: raise DividendDustForensicError('DUST_IDENTITY_MISSING')
    amount=_dec(row.get('amount'),f'dust:{rid}:amount')
    transferred=_dec(row.get('transferedAmount',0),f'dust:{rid}:transfered')
    service=_dec(row.get('serviceChargeAmount',0),f'dust:{rid}:service')
    try:t=int(row.get('operateTime'))
    except (TypeError,ValueError) as exc: raise DividendDustForensicError(f'DUST_TIME_INVALID:{rid}') from exc
    return {'event_id':f'DUST:{rid}:{source}:{target}','from_asset':source,'target_asset':target,'source_amount':_fmt(amount),'target_transfered_amount':_fmt(transferred),'target_service_charge_amount':_fmt(service),'event_time_ms':t}

def build_dividend_dust_forensic(credentials:AccountIntelligenceCredentials,*,a40_payload:Mapping[str,Any],a41_payload:Mapping[str,Any],a42_payload:Mapping[str,Any],a421_payload:Mapping[str,Any],client:BinanceDividendDustReadOnlyClient|Any|None=None):
    start_ms,end_ms=_validate(a40_payload,a41_payload,a42_payload,a421_payload)
    assets=_candidate_assets(a41_payload); prior=_a421_map(a421_payload)
    active=client or BinanceDividendDustReadOnlyClient(credentials)
    permission=evaluate_permission_payload(active.permission_payload())
    if not permission['accepted']: return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':'FAIL_A4_2_2_A1_PERMISSION_RECHECK','permission_contract':permission,**SAFETY}
    dividend_events=[]; dividend_meta={}; incomplete_segments=0
    for asset in assets:
        rows=[]; metas=[]
        for s,e in _segments(start_ms,end_ms):
            raw,meta=active.dividend_rows(asset,s,e); metas.append(meta); rows.extend(_parse_dividend_row(r,asset) for r in raw)
            if not meta['complete']: incomplete_segments+=1
        dedup={r['event_id']:r for r in rows}; dividend_events.extend(dedup.values()); dividend_meta[asset]={'rows':len(dedup),'segments':len(metas),'complete_segments':sum(1 for m in metas if m['complete']),'incomplete_segments':sum(1 for m in metas if not m['complete'])}
    raw_dust,dust_meta=active.dust_rows(start_ms,end_ms)
    dust_events=list({_parse_dust_row(r)['event_id']:_parse_dust_row(r) for r in raw_dust}.values())
    div_by_asset=defaultdict(list); dust_out_by_asset=defaultdict(list); dust_target_by_asset=defaultdict(list)
    for e in dividend_events:
        if e['asset'] in assets: div_by_asset[e['asset']].append(e)
    for e in dust_events:
        if e['from_asset'] in assets: dust_out_by_asset[e['from_asset']].append(e)
        if e['target_asset'] in assets: dust_target_by_asset[e['target_asset']].append(e)
    results=[]; statuses=Counter(); direction_counts=Counter()
    for asset in assets:
        if asset not in prior: raise DividendDustForensicError(f'A4_2_1_ASSET_MISSING:{asset}')
        gap=_signed_dec(prior[asset].get('quantity_gap_after_prewindow_cashflow'),f'{asset}:prior_gap')
        dust_out=sum((_dec(e['source_amount'],f"{e['event_id']}:amount") for e in dust_out_by_asset.get(asset,[])),Decimal(0))
        adjusted_gap=gap+dust_out
        divs=div_by_asset.get(asset,[])
        for e in divs: direction_counts[str(e['direction'])]+=1
        if abs(adjusted_gap)<=QTY_TOL and dust_out>0:
            status='QUANTITY_MATCHED_BY_DUST_EVIDENCE_PARTIAL_COVERAGE'
        elif dust_out>0:
            status='DUST_EVIDENCE_FOUND_BUT_GAP_REMAINS'
        elif divs:
            status='DIVIDEND_EVIDENCE_FOUND_DIRECTION_UNRESOLVED'
        else:
            status='NO_DIVIDEND_DUST_EVIDENCE_GAP_REMAINS'
        statuses[status]+=1
        results.append({'asset':asset,'prior_quantity_gap':_fmt(gap),'dust_source_event_count':len(dust_out_by_asset.get(asset,[])),'dust_source_outflow_quantity':_fmt(dust_out),'dust_target_event_count':len(dust_target_by_asset.get(asset,[])),'dividend_event_count':len(divs),'dividend_direction_values':sorted({e['direction'] for e in divs}),'quantity_gap_after_dust_source_outflow':_fmt(adjusted_gap),'quantity_match_observed':abs(adjusted_gap)<=QTY_TOL,'forensic_status':status,'realized_pnl_ready':False,'realized_pnl':None})
    return {'model':MODEL,'schema_version':SCHEMA_VERSION,'status':PASS_STATUS,'candidate_asset_count':len(assets),'coverage':{'start_ms':start_ms,'end_ms':end_ms,'dividend_segment_days':DIVIDEND_SEGMENT_DAYS,'dividend_limit_per_asset_segment':DIVIDEND_LIMIT,'dividend_incomplete_segment_count':incomplete_segments,'dust_completeness':dust_meta['completeness'],'overall_completeness':'PARTIAL'},'source_counts':{'dividend_events':len(dividend_events),'dust_detail_events':len(dust_events),'candidate_dividend_events':sum(len(v) for v in div_by_asset.values()),'candidate_dust_source_events':sum(len(v) for v in dust_out_by_asset.values()),'candidate_dust_target_events':sum(len(v) for v in dust_target_by_asset.values())},'dividend_direction_counts':dict(sorted(direction_counts.items())),'dividend_asset_coverage':dividend_meta,'dust_request_meta':dust_meta,'asset_results':results,'forensic_status_counts':dict(sorted(statuses.items())),'overall_completeness':'PARTIAL','realized_pnl_ready':False,'realized_pnl_ready_asset_count':0,'realized_pnl':None,'next_gate':{'phase':'P6_A4_2_3_CONVERT_OR_OTHER_NONTRADE_FORENSIC_IF_GAPS_REMAIN','required':any(r['forensic_status']!='QUANTITY_MATCHED_BY_DUST_EVIDENCE_PARTIAL_COVERAGE' for r in results),'realized_pnl_claim_allowed':False},'permission_contract':permission,**SAFETY}
