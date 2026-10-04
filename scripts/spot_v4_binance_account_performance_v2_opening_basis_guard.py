from __future__ import annotations
import argparse,json
from pathlib import Path
from screener_v33.spot_v4.binance_account_performance_v2_accounting import seed_opening_basis_guards_from_a2
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store
def main()->int:
 p=argparse.ArgumentParser(); p.add_argument('--db',type=Path,required=True); p.add_argument('--nav-file',type=Path,required=True); a=p.parse_args()
 nav=json.loads(a.nav_file.read_text())
 with AccountPerformanceV2Store(a.db) as s: out=seed_opening_basis_guards_from_a2(s,nav); out['counts']=s.counts()
 print(json.dumps(out,sort_keys=True,indent=2)); return 0
if __name__=='__main__': raise SystemExit(main())
