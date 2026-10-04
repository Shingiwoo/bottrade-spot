from __future__ import annotations

import argparse
import json
from pathlib import Path

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import load_credentials_from_env
from screener_v33.spot_v4.binance_account_performance_v2_incremental_rest import (
    build_live_clients,
    run_cashflow_incremental_cycle,
    run_trade_incremental_cycle,
)
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--symbol", action="append", default=[])
    parser.add_argument("--mode", choices=("NORMAL", "GAP_RECOVERY"), default="NORMAL")
    parser.add_argument("--skip-trades", action="store_true")
    parser.add_argument("--skip-cashflow", action="store_true")
    parser.add_argument("--cashflow-end-ms", type=int)
    args = parser.parse_args()

    credentials = load_credentials_from_env()
    if credentials is None:
        raise SystemExit("ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED")
    trade_client, cashflow_client = build_live_clients(credentials)
    out = {}
    with AccountPerformanceV2Store(args.db) as store:
        if not args.skip_trades:
            out["trade"] = run_trade_incremental_cycle(
                store, client=trade_client, symbols=args.symbol or None, mode=args.mode
            )
        if not args.skip_cashflow:
            out["cashflow"] = run_cashflow_incremental_cycle(
                store, client=cashflow_client, end_ms=args.cashflow_end_ms
            )
        out["counts"] = store.counts()
        out["schema"] = store.schema_snapshot()
    print(json.dumps(out, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
