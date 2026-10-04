from __future__ import annotations
import argparse, json
from pathlib import Path
from screener_v33.spot_v4.binance_account_performance_v2_reconciliation import run_nightly_reconciliation
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store

def main() -> int:
    p=argparse.ArgumentParser()
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--as-of-ms",type=int)
    a=p.parse_args()
    with AccountPerformanceV2Store(a.db) as s:
        out=run_nightly_reconciliation(s,as_of_ms=a.as_of_ms)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=a.output.with_name(a.output.name+".tmp")
    tmp.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
    tmp.replace(a.output)
    print(json.dumps({"status":out["status"],"full_replay_required":out["full_replay_required"],"output":str(a.output)},sort_keys=True))
    return 0 if out["status"]=="PASS_NIGHTLY_BOUNDED_RECONCILIATION" else 3

if __name__=="__main__":
    raise SystemExit(main())
