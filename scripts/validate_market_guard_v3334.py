#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.market_guard import evaluate_frame_freshness, evaluate_live_ticker_guard
from screener_v33.support_resistance import merge_support_resistance



def zone_payload(timeframe: str, direction: str, bottom: float, top: float, zone_id: str) -> dict:
    return {
        "available": True,
        "timeframe": timeframe,
        "latest_close": 1.0,
        "zones": [{
            "zone_id": zone_id,
            "direction": direction,
            "bottom": bottom,
            "top": top,
            "state": "ACTIVE",
            "timeframe": timeframe,
            "method": "PIVOT",
            "strength_score": 10.0,
            "maturity_pass": True,
        }],
    }


def main() -> int:
    controls = json.loads((ROOT / "LOKA_MARKET_GUARD_CONTROL_V3334.json").read_text(encoding="utf-8"))
    now = pd.Timestamp("2026-08-01T03:20:00Z")
    loka = {
        "symbol": "LOKAUSDT",
        "lastPrice": "0.1237",
        "bidPrice": "0",
        "askPrice": "0",
        "bidQty": "0",
        "askQty": "0",
        "closeTime": int(pd.Timestamp("2025-07-28T02:59:59Z").timestamp() * 1000),
        "_market_guard_required": True,
        "exchange_status": "BREAK",
        "is_spot_trading_allowed": True,
        "quote_asset": "USDT",
        "order_types": ["LIMIT", "MARKET"],
    }
    guard = evaluate_live_ticker_guard(loka, validated_at=now)
    assert not guard["passed"], guard
    assert guard["reason"] == controls["expected"]["reason"], guard
    assert guard["failure_status"] == controls["expected"]["failure_status"], guard
    assert not BinancePublicClient._spot_symbol_is_active({
        "status": "BREAK",
        "quoteAsset": "USDT",
        "isSpotTradingAllowed": True,
        "orderTypes": ["LIMIT", "MARKET"],
    }, "USDT")

    stale = pd.DataFrame([{
        "close_time": pd.Timestamp("2025-07-28T02:59:59Z"),
        "open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0,
    }])
    freshness = evaluate_frame_freshness(stale, interval="5m", as_of=now)
    assert not freshness["passed"] and freshness["reason"] == "STALE_CLOSED_CANDLE"

    current = {"available": False, "by_timeframe": {}}
    existing = {
        "available": True,
        "by_timeframe": {
            "1h": zone_payload("1h", "RESISTANCE", 0.99, 1.01, "1h:R"),
        },
    }
    merged = merge_support_resistance(current, existing, refreshed_timeframes=(), entry_reference=1.0)
    assert merged["inside_active_resistance"] is True, merged
    assert merged["nearest_resistance_room_pct"] == 0.0, merged
    assert merged["room_gate_pass"] is False, merged

    print("LOKAUSDT_EXCHANGE_STATUS=BREAK")
    print("LOKAUSDT_MARKET_UNIVERSE_ADMITTED=NO")
    print("LOKAUSDT_LIVE_BOOK_EXECUTABLE=NO")
    print("LOKAUSDT_STALE_TRIGGER=BLOCKED")
    print("HTF_RESISTANCE_PARITY=PASS")
    print("PASS_MARKET_GUARD_CONTROLS_V3334")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
