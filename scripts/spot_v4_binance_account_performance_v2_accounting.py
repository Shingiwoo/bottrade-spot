from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v2_accounting import run_accounting_cycle
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Apply persistent WAC accounting to new Account Performance V2 trade events."
    )
    parser.add_argument("--db", type=Path, required=True)
    args = parser.parse_args()

    with AccountPerformanceV2Store(args.db) as store:
        result = run_accounting_cycle(store)
        result["counts"] = store.counts()
        result["schema"] = store.schema_snapshot()

    print(json.dumps(result, sort_keys=True, indent=2))
    return 0 if result["status"] == "PASS_P4_ACCOUNTING" else 2


if __name__ == "__main__":
    raise SystemExit(main())
