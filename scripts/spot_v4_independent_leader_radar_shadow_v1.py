"""One-shot additive research artifact; no scheduler or order integration."""
from __future__ import annotations
import argparse
from datetime import datetime
import json
from pathlib import Path
from screener_v33.spot_v4.independent_leader_radar_shadow_v1 import build_snapshot

def main() -> int:
    parser=argparse.ArgumentParser(description="read-only leader radar, no orders")
    parser.add_argument("--market-movers",type=Path,required=True)
    parser.add_argument("--sonar",type=Path)
    parser.add_argument("--btc-1h-pct",type=float)
    parser.add_argument("--btc-observed-at")
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args()
    mover=json.loads(args.market_movers.read_text(encoding="utf-8"))
    sonar=json.loads(args.sonar.read_text(encoding="utf-8")) if args.sonar else {}
    btc_time=datetime.fromisoformat(args.btc_observed_at.replace("Z","+00:00")) if args.btc_observed_at else None
    snapshot=build_snapshot(mover,sonar=sonar,btc_change_1h_pct=args.btc_1h_pct,btc_observed_at=btc_time)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    tmp=args.output.with_name("."+args.output.name+".tmp")
    tmp.write_text(json.dumps(snapshot,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    tmp.replace(args.output)
    print("LEADER_RADAR_ROWS",snapshot["rows_total"],"SOURCE_FRESH",snapshot["source_fresh"])
    return 0

if __name__=="__main__":
    raise SystemExit(main())
