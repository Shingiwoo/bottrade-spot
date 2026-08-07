#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from screener_v33.client import BinancePublicClient, ticker_from_history
from screener_v33.config import EvaluationContext
from screener_v33.engine import analyze_coin, analyze_pump_watch
from screener_v33.snapshot import load_symbol_snapshot
from screener_v33.trade_plan import trade_plan_evidence


CHECKPOINT = pd.Timestamp("2026-07-24T03:05:24.882092Z")
SPOT_CASES = {
    "ESPUSDT": 39.31,
    "PUMPUSDT": 19.86,
    "CUSDT": 9.52,
    "SIGNUSDT": 8.61,
    "AEVOUSDT": 6.91,
    "KITEUSDT": 5.84,
    "GUNUSDT": 5.80,
    "TOWNSUSDT": 5.17,
    "MAVUSDT": 3.17,
}
NON_SPOT_SCREENSHOT = {
    "YALAUSDT": "BINANCE_ALPHA_OR_NON_SPOT",
    "ATHUSDT": "BINANCE_ALPHA_OR_NON_SPOT",
    "STBLUSDT": "BINANCE_ALPHA_OR_NON_SPOT",
    "RIVERUSDT": "BINANCE_ALPHA_OR_NON_SPOT",
    "TAGUSDT": "BINANCE_ALPHA_OR_NON_SPOT",
    "ROAMUSDT": "BINANCE_ALPHA_OR_NON_SPOT",
    "LABUSDT": "BINANCE_ALPHA_OR_NON_SPOT",
}


def _future_evidence(
    client: BinancePublicClient,
    symbol: str,
    checkpoint: pd.Timestamp,
    future_hours: int,
    reference: float,
) -> dict[str, Any]:
    end = checkpoint + pd.to_timedelta(future_hours, unit="h")
    frame = client.get_klines_between_paginated(
        symbol=symbol,
        interval="5m",
        start=checkpoint.floor("5min"),
        end=end,
    )
    future = frame[frame["close_time"] > checkpoint].copy()
    if future.empty or reference <= 0:
        return {
            "available": False,
            "requested_end": end.isoformat(),
            "available_end": None,
            "max_future_gain_pct": None,
            "max_future_drawdown_pct": None,
            "first_4pct_touch_at": None,
        }
    high = future["high"].astype(float)
    low = future["low"].astype(float)
    threshold = reference * 1.04
    touched = future[high >= threshold]
    return {
        "available": True,
        "requested_end": end.isoformat(),
        "available_end": pd.Timestamp(future["close_time"].max()).isoformat(),
        "max_future_gain_pct": round((float(high.max()) / reference - 1.0) * 100.0, 4),
        "max_future_drawdown_pct": round((float(low.min()) / reference - 1.0) * 100.0, 4),
        "first_4pct_touch_at": (
            pd.Timestamp(touched.iloc[0]["close_time"]).isoformat()
            if not touched.empty else None
        ),
    }


def _main_payload(record: dict[str, Any] | None) -> dict[str, Any]:
    if record is None:
        return {"matched": False, "status": "NO_RECORD"}
    payload = {
        "matched": not bool(record.get("diagnostic_only", False)),
        "status": record.get("status"),
        "best_mode": record.get("best_mode"),
        "score": record.get("score"),
        "diagnostic_only": record.get("diagnostic_only", False),
        "failed_stage": record.get("failed_stage"),
        "blockers": record.get("blockers", []),
        "lane_results": record.get("lane_results", {}),
        "feature_snapshot": record.get("feature_snapshot", {}),
        "recent_impulse_phase": record.get("recent_impulse_phase", {}),
    }
    payload.update(trade_plan_evidence(record))
    return payload


def _pump_payload(record: dict[str, Any] | None) -> dict[str, Any]:
    if record is None:
        return {"matched": False, "status": "PUMP_NO_MATCH"}
    return {
        "matched": True,
        "status": record.get("status"),
        "watch_lane": record.get("watch_lane"),
        "sendable": record.get("sendable"),
        "risk_flags": record.get("risk_flags", []),
        "hard_blockers": record.get("hard_blockers", []),
        "warning_flags": record.get("warning_flags", []),
        "core_score": record.get("core_score"),
        "core_score_max": record.get("core_score_max"),
        "fast_reload": record.get("fast_reload", {}),
        "trade_plan": record.get("trade_plan", {}),
    }


def run_case(
    client: BinancePublicClient,
    symbol: str,
    screenshot_change_pct: float,
    checkpoint: pd.Timestamp,
    future_hours: int,
) -> dict[str, Any]:
    context = EvaluationContext(as_of=checkpoint, historical=True)
    ticker = ticker_from_history(client, symbol, checkpoint)
    snapshot = load_symbol_snapshot(
        client=client,
        symbol=symbol,
        ticker=ticker,
        context=context,
        need_main=True,
        need_pump=True,
    )
    main = analyze_coin(
        client,
        symbol,
        ticker,
        context,
        snapshot=snapshot,
        admission={
            "source": "MISSED_MOVER_DIAGNOSTIC_BYPASS",
            "volume_threshold_usdt": 0.0,
            "production_eligible": False,
        },
        diagnostic=True,
    )
    pump = analyze_pump_watch(
        client,
        symbol,
        ticker,
        context,
        snapshot=snapshot,
    )
    reference = float(ticker.get("lastPrice", 0.0) or 0.0)
    return {
        "symbol": symbol,
        "checkpoint": checkpoint.isoformat(),
        "source": "USER_SCREENSHOT_2026_07_24_PLUS_BINANCE_SPOT_REPLAY",
        "screenshot_change_pct": screenshot_change_pct,
        "ticker_reference": {
            "lastPrice": ticker.get("lastPrice"),
            "priceChangePercent": ticker.get("priceChangePercent"),
            "quoteVolume": ticker.get("quoteVolume"),
            "count": ticker.get("count"),
        },
        "main_diagnostic": _main_payload(main),
        "pump_diagnostic": _pump_payload(pump),
        "future_evidence": _future_evidence(
            client,
            symbol,
            checkpoint,
            future_hours,
            reference,
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--as-of",
        default=CHECKPOINT.isoformat(),
    )
    parser.add_argument("--future-hours", type=int, default=12)
    parser.add_argument(
        "--output",
        default="acceptance_v3325_MISSED_MOVERS/missed_movers_v3325.json",
    )
    args = parser.parse_args()
    checkpoint = pd.Timestamp(args.as_of)
    client = BinancePublicClient()
    cases = []
    for symbol, screenshot_change in SPOT_CASES.items():
        try:
            cases.append(run_case(
                client,
                symbol,
                screenshot_change,
                checkpoint,
                args.future_hours,
            ))
        except Exception as exc:
            cases.append({
                "symbol": symbol,
                "checkpoint": checkpoint.isoformat(),
                "error": f"{type(exc).__name__}:{exc}",
            })
    payload = {
        "schema_version": "1.0.0",
        "screener_version": "3.3.25",
        "checkpoint": checkpoint.isoformat(),
        "spot_cases": cases,
        "non_spot_screenshot_symbols": NON_SPOT_SCREENSHOT,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"MISSED_MOVERS_JSON={output}")
    for case in cases:
        print(
            f"{case.get('symbol')}: "
            f"main={case.get('main_diagnostic', {}).get('status')} "
            f"pump={case.get('pump_diagnostic', {}).get('status')} "
            f"gain={case.get('future_evidence', {}).get('max_future_gain_pct')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
