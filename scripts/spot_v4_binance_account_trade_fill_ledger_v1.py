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

from screener_v33.spot_v4.binance_account_current_snapshot_v1 import (
    AccountSnapshotError,
)
from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    CredentialConfigurationError,
    load_credentials_from_env,
)
from screener_v33.spot_v4.binance_account_trade_fill_ledger_v1 import (
    TradeFillLedgerError,
    build_trade_fill_ledger,
)

DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_binance_account_trade_fill_ledger_v1/latest.json"
)
DEFAULT_A2 = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_binance_account_current_snapshot_v1/latest.json"
)
DEFAULT_A31 = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_binance_account_cashflow_ledger_v1/latest.json"
)


def _load_json(path: Path, *, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise TradeFillLedgerError(f"{label}_MISSING:{path}")
    except Exception as exc:
        raise TradeFillLedgerError(f"{label}_INVALID_JSON:{path}") from exc
    if not isinstance(value, dict):
        raise TradeFillLedgerError(f"{label}_NOT_OBJECT:{path}")
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--a2-artifact", type=Path, default=DEFAULT_A2)
    parser.add_argument("--a3-1-artifact", type=Path, default=DEFAULT_A31)
    parser.add_argument("--lookback-days", type=int, default=29)
    parser.add_argument("--start-ms", type=int)
    parser.add_argument("--end-ms", type=int)
    parser.add_argument("--symbol", action="append", default=[])
    parser.add_argument("--quote-asset", action="append", default=[])
    parser.add_argument("--reset-progress", action="store_true")
    args = parser.parse_args()

    try:
        credentials = load_credentials_from_env()
    except CredentialConfigurationError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2
    if credentials is None:
        print("ERROR=ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED", file=sys.stderr)
        return 3

    existing_payload = {}
    if args.output.exists():
        try:
            loaded = json.loads(args.output.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                existing_payload = loaded
        except Exception:
            print("ERROR=EXISTING_TRADE_FILL_LEDGER_INVALID", file=sys.stderr)
            return 6

    now = datetime.now(UTC)
    resume_window = (
        not args.reset_progress
        and args.start_ms is None
        and args.end_ms is None
        and existing_payload.get("status") == "PARTIAL_A3_2_SYMBOL_BACKLOG"
        and isinstance(existing_payload.get("window"), dict)
    )
    if resume_window:
        try:
            start_ms = int(existing_payload["window"]["start_ms"])
            end_ms = int(existing_payload["window"]["end_ms"])
        except (KeyError, TypeError, ValueError):
            print("ERROR=EXISTING_PARTIAL_WINDOW_INVALID", file=sys.stderr)
            return 6
    elif args.start_ms is not None or args.end_ms is not None:
        if args.start_ms is None or args.end_ms is None:
            print("ERROR=START_AND_END_MS_REQUIRED_TOGETHER", file=sys.stderr)
            return 4
        start_ms, end_ms = args.start_ms, args.end_ms
    else:
        if args.lookback_days < 1 or args.lookback_days > 29:
            print("ERROR=LOOKBACK_DAYS_MUST_BE_1_TO_29", file=sys.stderr)
            return 4
        end_ms = int(now.timestamp() * 1000)
        start_ms = int((now - timedelta(days=args.lookback_days)).timestamp() * 1000)

    quote_assets = args.quote_asset or ["USDT"]

    try:
        a2_payload = _load_json(args.a2_artifact, label="A2_ARTIFACT")
        a31_payload = _load_json(args.a3_1_artifact, label="A3_1_ARTIFACT")
    except TradeFillLedgerError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 5

    existing_events = []
    existing_symbol_coverage = {}
    completed_symbols = []
    if resume_window:
        if isinstance(existing_payload.get("events"), list):
            existing_events = existing_payload["events"]
        if isinstance(existing_payload.get("symbol_coverage"), dict):
            existing_symbol_coverage = existing_payload["symbol_coverage"]
        progress = existing_payload.get("symbol_progress")
        if isinstance(progress, dict) and isinstance(progress.get("completed_symbols"), list):
            completed_symbols = progress["completed_symbols"]

    try:
        result = build_trade_fill_ledger(
            credentials,
            start_ms=start_ms,
            end_ms=end_ms,
            a2_payload=a2_payload,
            a31_payload=a31_payload,
            explicit_symbols=args.symbol,
            quote_assets=quote_assets,
            existing_events=existing_events,
            existing_symbol_coverage=existing_symbol_coverage,
            completed_symbols=completed_symbols,
        )
    except (TradeFillLedgerError, AccountSnapshotError) as exc:
        result = {
            "model": "SPOT_V4_BINANCE_ACCOUNT_TRADE_FILL_LEDGER_V1",
            "schema_version": "1.0.0",
            "status": "FAIL_A3_2_ACCOUNT_TRADE_FILL_LEDGER",
            "error": str(exc),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "order_create": "FORBIDDEN",
            "order_cancel": "FORBIDDEN",
            "transfer_create": "FORBIDDEN",
            "withdraw_create": "FORBIDDEN",
            "be_mutation": False,
            "live_order_change": False,
            "realized_pnl_computation_enabled": False,
        }
        exit_code = 7
    else:
        if result["status"] == "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER":
            exit_code = 0
        elif result["status"] == "PARTIAL_A3_2_SYMBOL_BACKLOG":
            exit_code = 9
        else:
            exit_code = 8

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    discovery = result.get("symbol_discovery")
    coverage = result.get("coverage")
    request_budget = result.get("request_budget")
    progress = result.get("symbol_progress")
    print(json.dumps({
        "model": result.get("model"),
        "schema_version": result.get("schema_version"),
        "status": result.get("status"),
        "window": result.get("window"),
        "candidate_symbol_count": (
            discovery.get("candidate_symbol_count")
            if isinstance(discovery, dict)
            else None
        ),
        "daily_snapshot_count": (
            discovery.get("daily_snapshot_count")
            if isinstance(discovery, dict)
            else None
        ),
        "fill_count": result.get("fill_count"),
        "buy_fill_count": result.get("buy_fill_count"),
        "sell_fill_count": result.get("sell_fill_count"),
        "fee_asset_count": result.get("fee_asset_count"),
        "candidate_symbol_trade_history_complete": (
            coverage.get("candidate_symbol_trade_history_complete")
            if isinstance(coverage, dict)
            else None
        ),
        "account_wide_trade_history_complete": (
            coverage.get("account_wide_trade_history_complete")
            if isinstance(coverage, dict)
            else None
        ),
        "trade_requests_used": (
            request_budget.get("trade_requests_used")
            if isinstance(request_budget, dict)
            else None
        ),
        "completed_symbol_count": (
            progress.get("completed_after_count")
            if isinstance(progress, dict)
            else None
        ),
        "remaining_symbol_count": (
            progress.get("remaining_count")
            if isinstance(progress, dict)
            else None
        ),
        "selected_this_run_count": (
            progress.get("selected_this_run_count")
            if isinstance(progress, dict)
            else None
        ),
        "resume_window": resume_window,
        "decision_authority": result.get("decision_authority"),
        "execution_effect": result.get("execution_effect"),
    }, indent=2, sort_keys=True))
    print(f"OUTPUT={args.output}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
