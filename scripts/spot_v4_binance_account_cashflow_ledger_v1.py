#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    CredentialConfigurationError,
    load_credentials_from_env,
)
from screener_v33.spot_v4.binance_account_cashflow_ledger_v1 import (
    CashflowLedgerError,
    build_cashflow_ledger,
)

DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_binance_account_cashflow_ledger_v1/latest.json"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--lookback-days", type=int, default=30)
    parser.add_argument("--start-ms", type=int)
    parser.add_argument("--end-ms", type=int)
    args = parser.parse_args()

    try:
        credentials = load_credentials_from_env()
    except CredentialConfigurationError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2
    if credentials is None:
        print("ERROR=ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED", file=sys.stderr)
        return 3

    now = datetime.now(UTC)
    if args.start_ms is not None or args.end_ms is not None:
        if args.start_ms is None or args.end_ms is None:
            print("ERROR=START_AND_END_MS_REQUIRED_TOGETHER", file=sys.stderr)
            return 4
        start_ms, end_ms = args.start_ms, args.end_ms
    else:
        if args.lookback_days < 1 or args.lookback_days > 89:
            print("ERROR=LOOKBACK_DAYS_MUST_BE_1_TO_89", file=sys.stderr)
            return 4
        end_ms = int(now.timestamp() * 1000)
        start_ms = int((now - timedelta(days=args.lookback_days)).timestamp() * 1000)

    existing_events = []
    if args.output.exists():
        try:
            existing = json.loads(args.output.read_text(encoding="utf-8"))
            if isinstance(existing, dict) and isinstance(existing.get("events"), list):
                existing_events = existing["events"]
        except Exception:
            print("ERROR=EXISTING_LEDGER_INVALID", file=sys.stderr)
            return 5

    try:
        result = build_cashflow_ledger(
            credentials,
            start_ms=start_ms,
            end_ms=end_ms,
            existing_events=existing_events,
        )
    except CashflowLedgerError as exc:
        result = {
            "model": "SPOT_V4_BINANCE_ACCOUNT_CASHFLOW_LEDGER_V1",
            "schema_version": "1.0.0",
            "status": "FAIL_A3_1_CASHFLOW_LEDGER",
            "error": str(exc),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "order_create": "FORBIDDEN",
            "order_cancel": "FORBIDDEN",
            "transfer_create": "FORBIDDEN",
            "withdraw_create": "FORBIDDEN",
            "be_mutation": False,
            "live_order_change": False,
        }
        exit_code = 6
    else:
        exit_code = 0 if result["status"] == "PASS_A3_1_CASHFLOW_LEDGER" else 7

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "model": result.get("model"),
        "schema_version": result.get("schema_version"),
        "status": result.get("status"),
        "window": result.get("window"),
        "coverage": result.get("coverage"),
        "source_counts": result.get("source_counts"),
        "event_count": result.get("event_count"),
        "decision_authority": result.get("decision_authority"),
        "execution_effect": result.get("execution_effect"),
    }, indent=2, sort_keys=True))
    print(f"OUTPUT={args.output}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
