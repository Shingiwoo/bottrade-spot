#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
REPO_ROOT=Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path: sys.path.insert(0,str(REPO_ROOT))
from screener_v33.spot_v4.binance_account_intelligence_security_v1 import CredentialConfigurationError,load_credentials_from_env
from screener_v33.spot_v4.binance_account_reconciliation_root_cause_v1 import MODEL,SCHEMA_VERSION,PASS_STATUS,ReconciliationRootCauseError,build_reconciliation_root_cause
from screener_v33.spot_v4.binance_account_trade_fill_ledger_v1 import TradeFillLedgerError
ROOT=Path('/home/coin_screener_v4_0_0_rc1_1/research')
DEFAULT_A40=ROOT/'spot_v4_binance_account_accounting_reconciliation_gate_v1/latest.json'
DEFAULT_A41=ROOT/'spot_v4_binance_account_opening_basis_evidence_v1/latest.json'
DEFAULT_OUTPUT=ROOT/'spot_v4_binance_account_reconciliation_root_cause_v1/latest.json'
def load(path,label):
    try: d=json.loads(path.read_text())
    except Exception as exc: raise ReconciliationRootCauseError(f'{label}_LOAD_FAILED:{path}') from exc
    if not isinstance(d,dict): raise ReconciliationRootCauseError(f'{label}_NOT_OBJECT')
    return d
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--a4-0-artifact',type=Path,default=DEFAULT_A40); ap.add_argument('--a4-1-artifact',type=Path,default=DEFAULT_A41); ap.add_argument('--output',type=Path,default=DEFAULT_OUTPUT); args=ap.parse_args()
    try: cred=load_credentials_from_env()
    except CredentialConfigurationError as exc: print(f'ERROR={exc}',file=sys.stderr); return 2
    if cred is None: print('ERROR=ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED',file=sys.stderr); return 3
    try: result=build_reconciliation_root_cause(cred,a40_payload=load(args.a4_0_artifact,'A4_0'),a41_payload=load(args.a4_1_artifact,'A4_1'))
    except (ReconciliationRootCauseError, TradeFillLedgerError) as exc:
        result={'model':MODEL,'schema_version':SCHEMA_VERSION,'status':'FAIL_A4_2_RECONCILIATION_ROOT_CAUSE_FORENSIC','error':str(exc),'decision_authority':'NONE','execution_effect':'NONE','realized_pnl_computation_enabled':False,'live_order_change':False}; rc=7
    else: rc=0 if result.get('status')==PASS_STATUS else 8
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:result.get(k) for k in ['model','schema_version','status','candidate_asset_count','alternate_symbol_count','alternate_symbol_coverage_complete_count','alternate_symbol_coverage_incomplete_count','alternate_trade_event_count','trade_request_count','forensic_status_counts','realized_pnl_ready','decision_authority','execution_effect']},indent=2,sort_keys=True)); print(f'OUTPUT={args.output}'); return rc
if __name__=='__main__': raise SystemExit(main())
