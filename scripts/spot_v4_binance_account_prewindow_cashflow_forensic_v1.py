#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT_REPO=Path(__file__).resolve().parents[1]
if str(ROOT_REPO) not in sys.path: sys.path.insert(0,str(ROOT_REPO))
from screener_v33.spot_v4.binance_account_intelligence_security_v1 import CredentialConfigurationError,load_credentials_from_env
from screener_v33.spot_v4.binance_account_current_snapshot_v1 import AccountSnapshotError
from screener_v33.spot_v4.binance_account_cashflow_ledger_v1 import CashflowLedgerError
from screener_v33.spot_v4.binance_account_prewindow_cashflow_forensic_v1 import MODEL,SCHEMA_VERSION,PASS_STATUS,PrewindowCashflowForensicError,build_prewindow_cashflow_forensic
R=Path('/home/coin_screener_v4_0_0_rc1_1/research')
def load(p,label):
    try:d=json.loads(p.read_text())
    except Exception as exc: raise PrewindowCashflowForensicError(f'{label}_LOAD_FAILED') from exc
    if not isinstance(d,dict): raise PrewindowCashflowForensicError(f'{label}_NOT_OBJECT')
    return d
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--a4-0',type=Path,default=R/'spot_v4_binance_account_accounting_reconciliation_gate_v1/latest.json'); ap.add_argument('--a4-1',type=Path,default=R/'spot_v4_binance_account_opening_basis_evidence_v1/latest.json'); ap.add_argument('--a4-2',type=Path,default=R/'spot_v4_binance_account_reconciliation_root_cause_v1/latest.json'); ap.add_argument('--output',type=Path,default=R/'spot_v4_binance_account_prewindow_cashflow_forensic_v1/latest.json'); args=ap.parse_args()
    try: cred=load_credentials_from_env()
    except CredentialConfigurationError as exc: print(f'ERROR={exc}',file=sys.stderr); return 2
    if cred is None: print('ERROR=ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED',file=sys.stderr); return 3
    try: result=build_prewindow_cashflow_forensic(cred,a40_payload=load(args.a4_0,'A4_0'),a41_payload=load(args.a4_1,'A4_1'),a42_payload=load(args.a4_2,'A4_2'))
    except (PrewindowCashflowForensicError,CashflowLedgerError,AccountSnapshotError) as exc:
        result={'model':MODEL,'schema_version':SCHEMA_VERSION,'status':'FAIL_A4_2_1_PREWINDOW_CASHFLOW_FORENSIC','error':str(exc),'decision_authority':'NONE','execution_effect':'NONE','realized_pnl_computation_enabled':False,'live_order_change':False}; rc=7
    else: rc=0 if result.get('status')==PASS_STATUS else 8
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    keys=['model','schema_version','status','candidate_asset_count','coverage','source_counts','segment_counts','all_event_count','candidate_event_count','forensic_status_counts','realized_pnl_ready','decision_authority','execution_effect']
    print(json.dumps({k:result.get(k) for k in keys},indent=2,sort_keys=True)); print(f'OUTPUT={args.output}'); return rc
if __name__=='__main__': raise SystemExit(main())
