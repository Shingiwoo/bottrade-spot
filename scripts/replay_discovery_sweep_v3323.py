#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any

# Direct execution uses scripts/ as sys.path[0]. Insert the package root
# before importing screener_v33 so the harness works from any cwd.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import EvaluationContext
from screener_v33.engine import scan_one_symbol


CASES = {
    "ZKCUSDT": {
        "search_start": "2026-07-23T02:00:00Z",
        "search_end": "2026-07-23T14:00:00Z",
        "required_lane": None,
    },
    "ZAMAUSDT": {
        "search_start": "2026-07-22T12:00:00Z",
        "search_end": "2026-07-23T14:00:00Z",
        "required_lane": "CONTINUATION_RECLAIM",
    },
}


def compact_record(
    checkpoint: pd.Timestamp,
    record: dict[str, Any],
) -> dict[str, Any]:
    replay = record.get("historical_replay", {})
    signal = record.get("canonical_signal", {})
    return {
        "checkpoint": checkpoint.isoformat(),
        "status": record.get("status"),
        "best_mode": record.get("best_mode"),
        "diagnostic_only": record.get(
            "diagnostic_only",
            False,
        ),
        "failed_stage": record.get("failed_stage"),
        "blockers": record.get("blockers", []),
        "lane_results": record.get("lane_results", {}),
        "historical_status": replay.get("status"),
        "historical_reason": replay.get("reason"),
        "ready_signal_produced": replay.get(
            "ready_signal_produced",
            False,
        ),
        "before_pump_complete": replay.get(
            "before_pump_complete"
        ),
        "severe_chase": replay.get("severe_chase"),
        "outcome": (
            replay.get("replay_outcome", {}) or {}
        ).get("outcome"),
        "signal": {
            "lane": signal.get("lane"),
            "ready_at": signal.get("ready_at"),
            "entry_zone": signal.get("entry_zone"),
            "invalid_below": signal.get("invalid_below"),
            "targets": signal.get("targets"),
        },
        "phase": record.get(
            "recent_impulse_phase",
            record.get(
                "feature_snapshot",
                {},
            ).get("recent_impulse_phase", {}),
        ),
    }


def checkpoints(
    frame: pd.DataFrame,
    peak_at: pd.Timestamp,
) -> list[pd.Timestamp]:
    pre_start = peak_at - pd.to_timedelta(6, unit="h")
    post_end = peak_at + pd.to_timedelta(12, unit="h")
    values: list[pd.Timestamp] = []

    pre = frame[
        (frame["close_time"] >= pre_start)
        & (frame["close_time"] <= peak_at)
    ]
    values.extend(
        pd.Timestamp(value)
        for value in pre["close_time"].tolist()
    )

    post = frame[
        (frame["close_time"] > peak_at)
        & (frame["close_time"] <= post_end)
    ]
    for index, value in enumerate(post["close_time"].tolist()):
        # Hourly post-peak sampling is enough to prove that the
        # episode memory does not disappear after eight hours.
        if index % 4 == 3:
            values.append(pd.Timestamp(value))
    return sorted(set(values))


def run_case(
    client: BinancePublicClient,
    symbol: str,
    spec: dict[str, Any],
) -> dict[str, Any]:
    start = pd.Timestamp(spec["search_start"])
    end = pd.Timestamp(spec["search_end"])
    frame = client.get_klines_between_paginated(
        symbol=symbol,
        interval="15m",
        start=start,
        end=end,
    )
    if frame.empty:
        return {
            "symbol": symbol,
            "status": "FAIL_NO_MARKET_DATA",
            "records": [],
        }

    peak_index = frame["high"].astype(float).idxmax()
    peak_row = frame.loc[peak_index]
    peak_at = pd.Timestamp(peak_row["close_time"])
    peak_price = float(peak_row["high"])
    records = []

    for checkpoint in checkpoints(frame, peak_at):
        replay_end = peak_at + pd.to_timedelta(4, unit="h")
        replay_hours = max(
            1,
            int(math.ceil(
                (replay_end - checkpoint).total_seconds()
                / 3600.0
            )),
        )
        context = EvaluationContext(
            as_of=checkpoint,
            historical=True,
        )
        main_rows, _ = scan_one_symbol(
            client=client,
            symbol=symbol,
            context=context,
            run_main=True,
            run_pump=False,
            replay_hours=replay_hours,
        )
        if not main_rows:
            records.append({
                "checkpoint": checkpoint.isoformat(),
                "status": "ARTIFACT_MISSING_IN_MEMORY",
            })
            continue
        records.append(
            compact_record(checkpoint, main_rows[0])
        )

    return {
        "symbol": symbol,
        "required_lane": spec["required_lane"],
        "search_start": start.isoformat(),
        "search_end": end.isoformat(),
        "peak_at": peak_at.isoformat(),
        "peak_price": peak_price,
        "records": records,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        default=(
            "acceptance_v3322_ZKC_ZAMA/"
            "discovery_sweep_v3322.json"
        ),
    )
    args = parser.parse_args()

    client = BinancePublicClient()
    cases = [
        run_case(client, symbol, spec)
        for symbol, spec in CASES.items()
    ]
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(cases, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"DISCOVERY_SWEEP_JSON={output}")
    for case in cases:
        print(
            f"{case['symbol']}: "
            f"peak={case.get('peak_price')} "
            f"at={case.get('peak_at')} "
            f"checkpoints={len(case.get('records', []))}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
