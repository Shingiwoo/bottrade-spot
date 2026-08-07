#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from screener_v33.admission import (
    build_main_admission_policy,
    ticker_spread_pct,
)
from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG


TICKER_FIELDS = (
    "lastPrice",
    "priceChangePercent",
    "quoteVolume",
    "volume",
    "count",
    "highPrice",
    "lowPrice",
    "bidPrice",
    "askPrice",
)


def compact_ticker(ticker: dict[str, Any]) -> dict[str, Any]:
    return {
        field: ticker[field]
        for field in TICKER_FIELDS
        if field in ticker
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--symbols",
        default="ZKCUSDT,ZAMAUSDT",
        help="Comma-separated symbols whose exact ticker evidence is stored.",
    )
    parser.add_argument(
        "--output",
        default="admission_evidence_v3325.json",
    )
    parser.add_argument(
        "--max-core-symbols",
        type=int,
        default=0,
        help="Use 0 for the uncapped production core universe.",
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append/deduplicate this checkpoint in an existing artifact.",
    )
    args = parser.parse_args()

    symbols = [
        value.strip().upper()
        for value in args.symbols.split(",")
        if value.strip()
    ]
    client = BinancePublicClient()
    tickers = client.get_all_tickers(CONFIG["QUOTE_ASSET"])
    policy, _ = build_main_admission_policy(
        tickers,
        args.max_core_symbols or None,
    )
    by_symbol = {str(item["symbol"]): item for item in tickers}
    missing = [symbol for symbol in symbols if symbol not in by_symbol]
    if missing:
        print("FAIL_SYMBOL_TICKER_MISSING=" + ",".join(missing))
        return 10

    as_of = pd.Timestamp.now(tz="UTC")
    evidence_symbols: dict[str, Any] = {}
    for symbol in symbols:
        ticker = by_symbol[symbol]
        spread = ticker_spread_pct(ticker)
        if spread is None:
            print(f"FAIL_EXACT_SPREAD_UNAVAILABLE={symbol}")
            return 20
        evidence_symbols[symbol] = {
            "ticker": compact_ticker(ticker),
            "spread_pct": spread,
            "provenance": "BINANCE_SPOT_TICKER_24HR_LIVE_EXACT",
        }

    checkpoint = {
        "as_of": as_of.isoformat(),
        "exact": True,
        "market_total": policy.market_total,
        "market_eligible": policy.market_eligible,
        "core_threshold_usdt": policy.core_threshold_usdt,
        "promotion_threshold_usdt": policy.promotion_threshold_usdt,
        "core_eligible": policy.core_eligible,
        "core_admitted": policy.core_admitted,
        "core_truncated": policy.core_truncated,
        "rejected_liquidity": policy.rejected_liquidity,
        "core_symbols": list(policy.core_symbols),
        "universe_metrics": policy.universe_metrics(),
        "symbols": evidence_symbols,
    }
    output = Path(args.output)
    prior: dict[str, Any] = {}
    if args.append and output.exists():
        prior = json.loads(output.read_text(encoding="utf-8"))
    checkpoints = [
        item for item in prior.get("checkpoints", [])
        if str(item.get("as_of")) != as_of.isoformat()
    ]
    checkpoints.append(checkpoint)
    checkpoints.sort(key=lambda item: str(item.get("as_of", "")))
    payload = {
        "schema_version": "1.1.0",
        "captured_at": as_of.isoformat(),
        "checkpoints": checkpoints,
    }
    # universe_metrics carries runtime counter defaults; only policy fields are
    # retained by the reader. Keeping the complete snapshot helps audit parity.
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"ADMISSION_EVIDENCE_JSON={output}")
    print(f"AS_OF={as_of.isoformat()}")
    print(f"MARKET_TOTAL={policy.market_total}")
    print(f"CORE_ADMITTED={policy.core_admitted}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
