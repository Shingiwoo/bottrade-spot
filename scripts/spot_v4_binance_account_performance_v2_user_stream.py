from __future__ import annotations

import argparse
import time
from pathlib import Path

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import load_credentials_from_env
from screener_v33.spot_v4.binance_account_performance_v2_incremental_rest import build_live_clients
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store
from screener_v33.spot_v4.binance_account_performance_v2_user_stream import (
    WebSocketApiUserStreamTransport,
    run_stream_session,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run Account Performance V2 read-only Binance Spot User Data Stream."
    )
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--max-events", type=int, default=1000)
    parser.add_argument("--max-reconnects", type=int, default=3)
    args = parser.parse_args()

    credentials = load_credentials_from_env()
    if credentials is None:
        raise SystemExit("ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED")

    last_error = None
    for attempt in range(args.max_reconnects + 1):
        trade_client, cashflow_client = build_live_clients(credentials)
        transport = WebSocketApiUserStreamTransport(credentials)
        try:
            with AccountPerformanceV2Store(args.db) as store:
                result = run_stream_session(
                    store,
                    transport=transport,
                    trade_client=trade_client,
                    cashflow_client=cashflow_client,
                    max_events=args.max_events,
                )
            print(result)
            return 0
        except Exception as exc:
            last_error = exc
            if attempt >= args.max_reconnects:
                break
            time.sleep(min(2 ** attempt, 30))
    raise SystemExit(f"USER_STREAM_FAILED:{type(last_error).__name__}")


if __name__ == "__main__":
    raise SystemExit(main())
