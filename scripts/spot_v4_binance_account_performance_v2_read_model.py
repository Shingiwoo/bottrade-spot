from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v2_daily import refresh_daily_summary
from screener_v33.spot_v4.binance_account_performance_v2_read_model import (
    build_read_model, ingest_nav_snapshot, write_read_model,
)
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store


def main() -> int:
    p=argparse.ArgumentParser()
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--nav-file",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--as-of-ms",type=int,required=True)
    a=p.parse_args()
    nav=json.loads(a.nav_file.read_text(encoding="utf-8"))
    with AccountPerformanceV2Store(a.db) as store:
        ingest_nav_snapshot(store,nav)
        refresh_daily_summary(store,as_of_ms=a.as_of_ms)
        result=build_read_model(store,as_of_ms=a.as_of_ms)
    write_read_model(a.output,result)
    print(json.dumps({
        "status":result["status"],
        "ui_status":result["ui"]["status"],
        "nav_age_seconds":result["ui"]["nav_age_seconds"],
        "output":str(a.output),
    },sort_keys=True))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
