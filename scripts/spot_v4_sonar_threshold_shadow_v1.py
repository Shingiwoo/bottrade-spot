#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.sonar_threshold_shadow_v1 import (
    MAX_EMA_FETCH_PER_CYCLE,
    MODEL,
    build_snapshot,
    symbols_requiring_ema,
)

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_FRESH_ROTATION = Path(
    "/home/market-intelligence-research/fresh_rotation_top10_latest.json"
)


def load_json(path: Path) -> Mapping[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, Mapping) else {}


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2.0 / (period + 1.0)
    result = float(values[0])
    for item in values[1:]:
        result = alpha * float(item) + (1.0 - alpha) * result
    return result


def fetch_ema50(
    symbols: list[str],
    *,
    client: BinancePublicClient,
) -> tuple[dict[str, float], list[dict[str, str]]]:
    values: dict[str, float] = {}
    errors: list[dict[str, str]] = []
    for symbol in symbols[:MAX_EMA_FETCH_PER_CYCLE]:
        try:
            frame = client.get_klines(symbol, "1d", 70)
            closes = [float(value) for value in frame["close"].tolist()]
            if len(closes) < 50:
                raise RuntimeError("D1_HISTORY_LT_50")
            value = ema(closes, 50)
            if value <= 0:
                raise RuntimeError("EMA50_NON_POSITIVE")
            values[symbol] = value
        except Exception as exc:
            errors.append(
                {
                    "symbol": symbol,
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:240],
                }
            )
    return values, errors


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    p.add_argument("--fresh-rotation-latest", type=Path, default=DEFAULT_FRESH_ROTATION)
    p.add_argument("--state-root", type=Path)
    return p


def main() -> int:
    args = parser().parse_args()
    runtime_root = args.runtime_root
    state_root = args.state_root or (
        runtime_root / "research" / "spot_v4_sonar_threshold_shadow_v1"
    )
    sonar_path = (
        runtime_root
        / "research"
        / "spot_v4_unified_attention_sonar_v1"
        / "latest.json"
    )
    micro_path = (
        runtime_root
        / "research"
        / "spot_v4_micro_sonar_observer_v1"
        / "latest.json"
    )
    state_path = state_root / "state.json"
    latest_path = state_root / "latest.json"

    sonar = load_json(sonar_path)
    fresh = load_json(args.fresh_rotation_latest)
    micro = load_json(micro_path)
    prior_state = load_json(state_path)
    if not sonar or not fresh:
        print("ERROR=REQUIRED_SOURCE_UNAVAILABLE")
        return 2

    missing = symbols_requiring_ema(
        sonar,
        fresh,
        prior_state=prior_state or None,
        micro_payload=micro or None,
    )
    requested = missing[:MAX_EMA_FETCH_PER_CYCLE]
    client = BinancePublicClient()
    overrides, errors = fetch_ema50(requested, client=client) if requested else ({}, [])

    snapshot, state = build_snapshot(
        sonar,
        fresh,
        prior_state=prior_state or None,
        micro_payload=micro or None,
        ema50_overrides=overrides,
    )
    snapshot["fetch_telemetry"] = {
        "ema50_missing_detected": len(missing),
        "ema50_requested": len(requested),
        "ema50_fetched": len(overrides),
        "ema50_errors": errors,
        "global_deep_scan": False,
        "detected_symbols_only": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }

    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)

    baseline = snapshot["matrix"]["EMA10_CHANGE24_10"]
    midpoint = snapshot["matrix"]["EMA15_CHANGE24_15"]
    maximum = snapshot["matrix"]["EMA20_CHANGE24_20"]
    print(f"MODEL={MODEL}")
    print(f"SONAR_DETECTED={snapshot['counts']['sonar_detected']}")
    print(f"METRICS_COMPLETE={snapshot['counts']['metrics_complete']}")
    print(f"EMA_FETCHED={len(overrides)}")
    print(f"BASELINE_10_10={baseline['eligible_now']}")
    print(f"MIDPOINT_15_15={midpoint['eligible_now']}")
    print(f"MIDPOINT_RECAPTURED={midpoint['recaptured_vs_10_10_now']}")
    print(f"MAX_20_20={maximum['eligible_now']}")
    print(f"MAX_RECAPTURED={maximum['recaptured_vs_10_10_now']}")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    print(f"LATEST={latest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
