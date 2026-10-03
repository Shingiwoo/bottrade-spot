#!/usr/bin/env python3
from __future__ import annotations
import argparse,json,sys
from pathlib import Path
ROOT_REPO=Path(__file__).resolve().parents[1]
if str(ROOT_REPO) not in sys.path: sys.path.insert(0,str(ROOT_REPO))
from screener_v33.spot_v4.binance_account_intelligence_security_v1 import CredentialConfigurationError,load_credentials_from_env
from screener_v33.spot_v4.binance_account_current_snapshot_v1 import AccountSnapshotError
from screener_v33.spot_v4.binance_account_trade_fill_ledger_v1 import TradeFillLedgerError
from screener_v33.spot_v4.binance_account_performance_v1 import MODEL,SCHEMA_VERSION,PASS_STATUS,AccountPerformanceError,build_account_performance
R=Path('/home/coin_screener_v4_0_0_rc1_1/research')
def load(p,label):
    try:d=json.loads(p.read_text())
    except Exception as exc: raise AccountPerformanceError(f'{label}_LOAD_FAILED:{p}') from exc
    if not isinstance(d,dict): raise AccountPerformanceError(f'{label}_NOT_OBJECT')
    return d
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--a2',type=Path,default=R/'spot_v4_binance_account_current_snapshot_v1/latest.json'); ap.add_argument('--a3-2',type=Path,default=R/'spot_v4_binance_account_trade_fill_ledger_v1/latest.json'); ap.add_argument('--output',type=Path,default=R/'spot_v4_binance_account_performance_v1/latest.json'); args=ap.parse_args()
    try:cred=load_credentials_from_env()
    except CredentialConfigurationError as exc: print(f'ERROR={exc}',file=sys.stderr); return 2
    if cred is None: print('ERROR=ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED',file=sys.stderr); return 3
    try:result=build_account_performance(cred,a2_payload=load(args.a2,'A2'),a32_payload=load(args.a3_2,'A3_2'))
    except (AccountPerformanceError,AccountSnapshotError,TradeFillLedgerError) as exc:
        result={'model':MODEL,'schema_version':SCHEMA_VERSION,'status':'FAIL_ACCOUNT_PERFORMANCE_V1','error':str(exc),'decision_authority':'NONE','execution_effect':'NONE','live_order_change':False}; rc=7
    else: rc=0 if result.get('status')==PASS_STATUS else 8
    args.output.parent.mkdir(parents=True,exist_ok=True); args.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    keys=['model','schema_version','status','report_end_wib','account_snapshot','trade_scope','periods','result_scope','trade_request_count','cashflow_request_count','decision_authority','execution_effect']
    print(json.dumps({k:result.get(k) for k in keys},indent=2,sort_keys=True)); print(f'OUTPUT={args.output}'); return rc
if __name__=='__main__': raise SystemExit(main())
