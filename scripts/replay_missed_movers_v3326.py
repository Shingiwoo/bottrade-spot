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
from screener_v33.historical import replay_record_to_historical_ready
from screener_v33.snapshot import load_symbol_snapshot
from screener_v33.trade_plan import trade_plan_evidence


SCREENSHOT_AT = pd.Timestamp("2026-07-24T03:05:24.882092Z")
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


def locate_first_expansion(
    frame: pd.DataFrame,
    *,
    screenshot_at: pd.Timestamp,
    threshold_pct: float = 4.0,
    reference_hours: int = 24,
) -> dict[str, Any]:
    """Locate the current 24h mover episode and its first 4% touch.

    The v3.3.25 harness searched the first rolling 4% move in the entire
    lookback and could select an unrelated older impulse.  This version
    anchors the replay to the lowest closed 5m low inside the ranking's
    24-hour reference window, then finds the first threshold touch after
    that point.  The caller still fetches a wider history so checkpoints
    can be placed before the anchor.
    """
    if frame.empty:
        return {
            "available": False,
            "reason": "EMPTY_5M_HISTORY",
            "anchor_at": None,
            "first_threshold_touch_at": None,
        }
    sample = frame[
        pd.to_datetime(frame["close_time"], utc=True) <= screenshot_at
    ].copy().reset_index(drop=True)
    if sample.empty:
        return {
            "available": False,
            "reason": "NO_HISTORY_BEFORE_SCREENSHOT",
            "anchor_at": None,
            "first_threshold_touch_at": None,
        }
    reference_start = screenshot_at - pd.to_timedelta(
        reference_hours, unit="h"
    )
    reference = sample[
        pd.to_datetime(sample["close_time"], utc=True) >= reference_start
    ].copy().reset_index(drop=True)
    if reference.empty:
        reference = sample.copy().reset_index(drop=True)

    anchor_index = int(
        reference["low"].astype(float).to_numpy().argmin()
    )
    anchor = reference.iloc[anchor_index]
    anchor_price = float(anchor["low"])
    threshold_price = anchor_price * (1.0 + threshold_pct / 100.0)
    after_anchor = reference.iloc[anchor_index:].copy()
    touches = after_anchor[
        after_anchor["high"].astype(float) >= threshold_price
    ]
    observed = (
        float(after_anchor["high"].astype(float).max())
        / anchor_price
        - 1.0
    ) * 100.0
    touch_at = None
    touch_high = None
    if not touches.empty:
        touch = touches.iloc[0]
        touch_at = pd.Timestamp(touch["close_time"]).isoformat()
        touch_high = float(touch["high"])

    return {
        "available": True,
        "method": "CURRENT_24H_GLOBAL_LOW_TO_FIRST_THRESHOLD_TOUCH",
        "reference_hours": int(reference_hours),
        "threshold_pct": threshold_pct,
        "threshold_reached": touch_at is not None,
        "anchor_at": pd.Timestamp(anchor["close_time"]).isoformat(),
        "first_threshold_touch_at": touch_at,
        "anchor_price": anchor_price,
        "touch_high": touch_high,
        "observed_move_to_screenshot_pct": round(observed, 4),
    }


def build_adaptive_checkpoints(
    expansion: dict[str, Any],
    *,
    history_start: pd.Timestamp,
    screenshot_at: pd.Timestamp,
) -> list[pd.Timestamp]:
    """Build a compact coarse-to-fine sweep around the first expansion."""
    anchor_raw = expansion.get("anchor_at")
    touch_raw = expansion.get("first_threshold_touch_at")
    anchor = pd.Timestamp(anchor_raw) if anchor_raw else screenshot_at - pd.to_timedelta(6, unit="h")
    touch = pd.Timestamp(touch_raw) if touch_raw else screenshot_at
    offsets = [
        anchor - pd.to_timedelta(2, unit="h"),
        anchor - pd.to_timedelta(1, unit="h"),
        anchor,
        anchor + pd.to_timedelta(15, unit="min"),
        anchor + pd.to_timedelta(30, unit="min"),
        anchor + pd.to_timedelta(1, unit="h"),
        touch - pd.to_timedelta(1, unit="h"),
        touch - pd.to_timedelta(30, unit="min"),
        touch - pd.to_timedelta(15, unit="min"),
        touch,
        screenshot_at,
    ]
    if touch > anchor:
        span = touch - anchor
        offsets.extend([
            anchor + span * 0.25,
            anchor + span * 0.50,
            anchor + span * 0.75,
        ])
    normalized = {
        max(history_start, min(value, screenshot_at)).floor("5min")
        + pd.to_timedelta(4, unit="min")
        + pd.to_timedelta(59, unit="s")
        + pd.to_timedelta(999, unit="ms")
        for value in offsets
    }
    return sorted(value for value in normalized if history_start <= value <= screenshot_at)


def _main_payload(record: dict[str, Any] | None) -> dict[str, Any]:
    if record is None:
        return {"matched": False, "status": "NO_RECORD"}
    payload = {
        "matched": record.get("failed_stage") is None,
        "status": record.get("status"),
        "best_mode": record.get("best_mode"),
        "score": record.get("score"),
        "diagnostic_only": bool(record.get("diagnostic_only", False)),
        "failed_stage": record.get("failed_stage"),
        "blockers": record.get("blockers", []),
        "lane_results": record.get("lane_results", {}),
        "feature_snapshot": record.get("feature_snapshot", {}),
        "recent_impulse_phase": record.get("recent_impulse_phase", {}),
        "historical_replay": record.get("historical_replay", {}),
        "canonical_signal": record.get("canonical_signal", {}),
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
        "historical_replay": record.get("historical_replay", {}),
        "canonical_signal": record.get("canonical_signal", {}),
    }


def _replay_candidate(
    client: BinancePublicClient,
    record: dict[str, Any] | None,
    source_lane: str,
    checkpoint: pd.Timestamp,
    screenshot_at: pd.Timestamp,
) -> dict[str, Any] | None:
    if record is None or record.get("failed_stage") is not None:
        return record
    expiry = min(
        screenshot_at + pd.to_timedelta(2, unit="h"),
        checkpoint + pd.to_timedelta(18, unit="h"),
    )
    return replay_record_to_historical_ready(
        client=client,
        record=record,
        source_lane=source_lane,
        detection_at=checkpoint,
        plan_valid_until=expiry,
    )


def run_checkpoint(
    client: BinancePublicClient,
    symbol: str,
    checkpoint: pd.Timestamp,
    screenshot_at: pd.Timestamp,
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
            "source": "MISSED_MOVER_ADAPTIVE_DIAGNOSTIC_BYPASS",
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
    main = _replay_candidate(
        client, main, "MAIN", checkpoint, screenshot_at
    )
    pump = _replay_candidate(
        client, pump, "PUMP", checkpoint, screenshot_at
    )
    return {
        "checkpoint": checkpoint.isoformat(),
        "ticker_reference": {
            "lastPrice": ticker.get("lastPrice"),
            "priceChangePercent": ticker.get("priceChangePercent"),
            "quoteVolume": ticker.get("quoteVolume"),
            "count": ticker.get("count"),
        },
        "main_diagnostic": _main_payload(main),
        "pump_diagnostic": _pump_payload(pump),
    }


def _first_candidate_at(
    checkpoints: list[dict[str, Any]],
    *,
    lane: str,
    statuses: set[str],
) -> str | None:
    """Return the first checkpoint whose initial lane status is eligible."""
    key = "main_diagnostic" if lane == "MAIN" else "pump_diagnostic"
    for item in checkpoints:
        record = item.get(key, {})
        if record.get("status") in statuses:
            return str(item.get("checkpoint"))
    return None


def _first_ready_at(
    checkpoints: list[dict[str, Any]],
    *,
    lane: str,
) -> str | None:
    """Return the first canonical READY time produced by historical replay."""
    key = "main_diagnostic" if lane == "MAIN" else "pump_diagnostic"
    for item in checkpoints:
        record = item.get(key, {})
        historical = record.get("historical_replay", {})
        if (
            historical.get("status") == "READY_SIGNAL"
            or record.get("status") == "READY_SIGNAL"
        ):
            signal = record.get("canonical_signal", {})
            return str(signal.get("ready_at") or item.get("checkpoint"))
    return None


def run_case(
    client: BinancePublicClient,
    symbol: str,
    screenshot_change_pct: float,
    screenshot_at: pd.Timestamp,
    lookback_hours: int,
) -> dict[str, Any]:
    history_start = screenshot_at - pd.to_timedelta(lookback_hours, unit="h")
    history_end = screenshot_at + pd.to_timedelta(2, unit="h")
    frame = client.get_klines_between_paginated(
        symbol=symbol,
        interval="5m",
        start=history_start.floor("5min"),
        end=history_end.ceil("5min"),
    )
    expansion = locate_first_expansion(
        frame,
        screenshot_at=screenshot_at,
    )
    checkpoints = build_adaptive_checkpoints(
        expansion,
        history_start=history_start,
        screenshot_at=screenshot_at,
    )
    records: list[dict[str, Any]] = []
    for checkpoint in checkpoints:
        try:
            records.append(run_checkpoint(
                client, symbol, checkpoint, screenshot_at
            ))
        except Exception as exc:
            records.append({
                "checkpoint": checkpoint.isoformat(),
                "error": f"{type(exc).__name__}:{exc}",
            })
    first_ready = min(
        filter(None, [
            _first_ready_at(records, lane="MAIN"),
            _first_ready_at(records, lane="PUMP"),
        ]),
        default=None,
    )
    return {
        "symbol": symbol,
        "source": "USER_SCREENSHOT_2026_07_24_ADAPTIVE_BINANCE_SPOT_REPLAY",
        "domain_claim": "DIAGNOSTIC_ONLY_NO_EXACT_ADMISSION_SNAPSHOT",
        "screenshot_at": screenshot_at.isoformat(),
        "screenshot_change_pct": screenshot_change_pct,
        "expansion_evidence": expansion,
        "adaptive_checkpoint_count": len(checkpoints),
        "checkpoints": records,
        "summary": {
            "first_main_candidate_at": _first_candidate_at(
                records,
                lane="MAIN",
                statuses={
                    "WAIT_TRIGGER", "READY_CANDIDATE", "READY_SIGNAL",
                    "WAIT_TRIGGER_RISK", "BLOCKED_TRADE_PLAN",
                },
            ),
            "first_pump_candidate_at": _first_candidate_at(
                records,
                lane="PUMP",
                statuses={
                    "WAIT_TRIGGER", "WAIT_RETEST", "READY_CANDIDATE",
                    "READY_SIGNAL", "PUMP_WATCH_RISK",
                },
            ),
            "first_ready_at": first_ready,
            "ready_before_first_4pct_touch": bool(
                first_ready
                and expansion.get("first_threshold_touch_at")
                and pd.Timestamp(first_ready)
                < pd.Timestamp(expansion["first_threshold_touch_at"])
            ),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshot-at", default=SCREENSHOT_AT.isoformat())
    parser.add_argument("--lookback-hours", type=int, default=36)
    parser.add_argument(
        "--output",
        default=(
            "acceptance_v3326_MISSED_MOVERS/"
            "missed_movers_adaptive_v3326.json"
        ),
    )
    args = parser.parse_args()
    screenshot_at = pd.Timestamp(args.screenshot_at)
    client = BinancePublicClient()
    cases = []
    for symbol, screenshot_change in SPOT_CASES.items():
        try:
            cases.append(run_case(
                client,
                symbol,
                screenshot_change,
                screenshot_at,
                args.lookback_hours,
            ))
        except Exception as exc:
            cases.append({
                "symbol": symbol,
                "screenshot_at": screenshot_at.isoformat(),
                "error": f"{type(exc).__name__}:{exc}",
            })
    payload = {
        "schema_version": "2.0.0",
        "screener_version": "3.3.26",
        "screenshot_at": screenshot_at.isoformat(),
        "lookback_hours": args.lookback_hours,
        "spot_cases": cases,
        "non_spot_screenshot_symbols": NON_SPOT_SCREENSHOT,
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"MISSED_MOVERS_ADAPTIVE_JSON={output}")
    for case in cases:
        print(
            f"{case.get('symbol')}: "
            f"expansion={case.get('expansion_evidence', {}).get('observed_move_to_screenshot_pct')} "
            f"checkpoints={case.get('adaptive_checkpoint_count')} "
            f"ready={case.get('summary', {}).get('first_ready_at')}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
