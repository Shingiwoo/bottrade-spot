from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.binance_account_performance_v2_store import (
    AccountPerformanceV2Store,
)


def load_json(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise SystemExit(f"JSON_OBJECT_REQUIRED:{path}")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Initialize/bootstrap Account Performance V2 SQLite from accepted V1 evidence."
    )
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--trade-ledger", type=Path, required=True)
    parser.add_argument("--cashflow-ledger", type=Path, required=True)
    parser.add_argument("--performance", type=Path)
    parser.add_argument("--source-sha")
    args = parser.parse_args()

    trade = load_json(args.trade_ledger)
    cashflow = load_json(args.cashflow_ledger)
    performance = load_json(args.performance) if args.performance else None

    with AccountPerformanceV2Store(args.db) as store:
        result = store.bootstrap_from_v1_evidence(
            trade_ledger=trade,
            cashflow_ledger=cashflow,
            performance=performance,
            provenance={
                "source_sha": args.source_sha,
                "trade_ledger_file": args.trade_ledger.name,
                "cashflow_ledger_file": args.cashflow_ledger.name,
                "performance_file": args.performance.name if args.performance else None,
            },
        )
        out = {
            **result.as_dict(),
            "db_path": str(args.db),
            "schema": store.schema_snapshot(),
            "counts": store.counts(),
        }
    print(json.dumps(out, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
