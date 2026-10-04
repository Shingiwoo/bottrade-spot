from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v2_daily import refresh_daily_summary
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--as-of-ms", type=int, required=True)
    args = parser.parse_args()
    with AccountPerformanceV2Store(args.db) as store:
        result = refresh_daily_summary(store, as_of_ms=args.as_of_ms)
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
