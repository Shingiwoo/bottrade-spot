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

from screener_v33.client import BinancePublicClient
from screener_v33.config import VERSION, ensure_utc_timestamp


def classify_ordered_trades(trades: pd.DataFrame, control: dict[str, Any]) -> dict[str, Any]:
    zone = control.get("entry_zone")
    invalid = control.get("invalid_below")
    target = control.get("tp1")
    if not zone or invalid is None or target is None:
        return {"outcome": "PENDING_PLAN_GEOMETRY", "exact": False}
    lower, upper = sorted(float(x) for x in zone)
    invalid = float(invalid)
    target = float(target)
    filled = False
    fill_time = None
    fill_price = None
    for _, trade in trades.sort_values(["time", "agg_id"]).iterrows():
        price = float(trade["price"])
        stamp = trade["time"].isoformat()
        if not filled:
            # A canonical READY is executable inside its zone. A trade above
            # the zone does not back-fill a missed entry.
            if price <= invalid:
                return {
                    "outcome": "INVALID_BEFORE_FILL",
                    "exact": True,
                    "event_time": stamp,
                    "event_price": price,
                }
            if lower <= price <= upper:
                filled = True
                fill_time = stamp
                fill_price = price
                continue
            continue
        if price <= invalid:
            return {
                "outcome": "STOP_FIRST",
                "exact": True,
                "fill_time": fill_time,
                "fill_price": fill_price,
                "event_time": stamp,
                "event_price": price,
            }
        if price >= target:
            return {
                "outcome": "TARGET_FIRST",
                "exact": True,
                "fill_time": fill_time,
                "fill_price": fill_price,
                "event_time": stamp,
                "event_price": price,
            }
    return {
        "outcome": "FILLED_NO_EVENT" if filled else "NO_FILL",
        "exact": True,
        "fill_time": fill_time,
        "fill_price": fill_price,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--registry", default=str(ROOT / "EPISODE_CONTROLS_V3332.json"))
    parser.add_argument("--output-dir", default="acceptance_v3332_EPISODE_CONTROLS")
    args = parser.parse_args()
    registry = json.loads(Path(args.registry).read_text(encoding="utf-8"))
    client = BinancePublicClient()
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    results = []
    failures = []
    for control in registry.get("controls", []):
        item = dict(control)
        expected = str(item.get("expected_outcome"))
        if expected in {"NO_READY", "PENDING_PLAN_GEOMETRY"}:
            item["replay"] = {"outcome": expected, "exact": expected == "NO_READY", "skipped": True}
            results.append(item)
            continue
        start = ensure_utc_timestamp(item["trigger_closed_at"]) + pd.to_timedelta(1, unit="ms")
        end = start + pd.to_timedelta(float(item.get("replay_hours", 18)), unit="h")
        trades = client.get_aggregate_trades_between_paginated(
            item["symbol"], start=start, end=end, max_rows=250_000
        )
        replay = classify_ordered_trades(trades, item)
        replay["trade_count"] = int(len(trades))
        replay["window_start"] = start.isoformat()
        replay["window_end"] = end.isoformat()
        item["replay"] = replay
        item["passed"] = replay.get("outcome") == expected
        if not item["passed"]:
            failures.append(item["control_id"])
        results.append(item)
        print(f"EPISODE_CONTROL={item['control_id']} outcome={replay.get('outcome')} expected={expected} pass={item['passed']}")

    pump_positive = [
        x for x in results
        if x.get("lane") == "PUMP_SQUEEZE"
        and x.get("role") == "POSITIVE_CANDIDATE"
        and x.get("replay", {}).get("outcome") == "TARGET_FIRST"
    ]
    summary = {
        "schema_version": "1.0.0",
        "screener_version": VERSION,
        "result_count": len(results),
        "failure_count": len(failures),
        "failures": failures,
        "pump_squeeze_target_first_controls": [x["control_id"] for x in pump_positive],
        "pump_squeeze_production_control_pass": len(pump_positive) >= 2,
        "results": results,
    }
    path = output / "episode_controls_v3332.json"
    path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"EPISODE_CONTROLS_JSON={path}")
    print(f"PUMP_SQUEEZE_TARGET_FIRST_CONTROLS={len(pump_positive)}")
    if len(pump_positive) >= 2:
        print("PASS_PUMP_SQUEEZE_REAL_MARKET_POSITIVE_CONTROLS")
    else:
        print("FAIL_PUMP_SQUEEZE_REAL_MARKET_POSITIVE_CONTROLS")
    return 0 if not failures and len(pump_positive) >= 2 else 20


if __name__ == "__main__":
    raise SystemExit(main())
