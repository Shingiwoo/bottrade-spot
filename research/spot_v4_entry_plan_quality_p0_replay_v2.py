#!/usr/bin/env python3
from __future__ import annotations

"""Spot V4 Entry Plan Quality P0 Replay V2.

Research-only successor-entry replay.  Strategy qualification stays frozen.
The replay separates:

    5M structure permission
      -> 1M confirmed-HL precision
      -> next causal open execution

Two routes are evaluated:
1. RESOLVED_NATIVE_AT_DECISION:
   an existing native 5M CHoCH->BOS sequence is fresh at signal decision.
2. PENDING_FRESH_SEQUENCE:
   an early signal waits for a new post-decision 5M CHoCH->BOS sequence.

Future outcome is used only after the successor plan is frozen, for scoring.
No backdated fill is allowed.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import Any, Mapping

import pandas as pd

for _root in (Path(__file__).resolve().parents[1], Path("/home/coin_screener_v4_0_0_rc1_1/app")):
    if (_root / "screener_v33" / "config.py").is_file():
        if str(_root) not in sys.path:
            sys.path.insert(0, str(_root))
        break

from screener_v33 import smc
from screener_v33.client import BinancePublicClient
from screener_v33.config import is_excluded_spot_symbol

_RESEARCH_DIR = Path(__file__).resolve().parent
if str(_RESEARCH_DIR) not in sys.path:
    sys.path.insert(0, str(_RESEARCH_DIR))

from spot_v4_replay_integrity_guard_v1 import (
    ClosedCandleClient,
    ReplayHorizonIncomplete,
    fixed_observation_now,
    require_complete_horizon,
)

MODEL = "SPOT_V4_ENTRY_PLAN_QUALITY_P0_REPLAY_V2"
SCHEMA_VERSION = "2.0.0"
AUTHORITY = "RESEARCH_REPLAY_ONLY"

RUNTIME = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_SIGNALS = RUNTIME / "research/spot_v4_multi_strategy_paper_v1/signals"
DEFAULT_OUTPUT = RUNTIME / "research/spot_v4_entry_plan_quality_p0_replay_v2"

POLICY = {
    "internal_tf": "5m",
    "precision_tf": "1m",
    "precision_pivot_left": 5,
    "precision_pivot_right": 5,
    "native_choch_bos_max_minutes": 90.0,
    "native_bos_age_max_minutes": 75.0,
    "forward_choch_bos_max_minutes": 90.0,
    "forward_wait_max_hours": 12.0,
    "precision_hl_lookback_minutes": 30.0,
    "precision_stop_buffer_atr": 0.25,
    "max_execution_risk_pct": 4.0,
    "outcome_horizon_hours": 24.0,
}

SAFETY = {
    "execution_effect": "NONE",
    "ready_allowed": False,
    "canonical_ready_eligible": False,
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "be_authority": "NO_CHANGE",
    "selection_uses_outcome": False,
    "entry_backdating_allowed": False,
}


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.astimezone(UTC).isoformat().replace("+00:00", "Z") if stamp else None


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _load(path: Path) -> dict[str, Any] | None:
    try:
        raw = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return dict(raw) if isinstance(raw, Mapping) else None


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n")
    tmp.replace(path)


def _prepare(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    result = frame.copy()
    for col in ("open", "high", "low", "close", "volume"):
        result[col] = pd.to_numeric(result[col], errors="coerce")
    result["open_time"] = pd.to_datetime(result["open_time"], utc=True)
    result["close_time"] = pd.to_datetime(result["close_time"], utc=True)
    result = result.dropna(subset=["open", "high", "low", "close", "open_time", "close_time"]).reset_index(drop=True)
    result["ema13"] = result["close"].ewm(span=13, adjust=False).mean()
    previous = result["close"].shift(1)
    tr = pd.concat(
        [
            result["high"] - result["low"],
            (result["high"] - previous).abs(),
            (result["low"] - previous).abs(),
        ],
        axis=1,
    ).max(axis=1)
    result["atr14"] = tr.rolling(14, min_periods=5).mean()
    return result


def _baseline_outcome(signal: Mapping[str, Any]) -> str:
    tp = int(signal.get("highest_tp_hit") or 0)
    if str(signal.get("state") or "") == "INVALID" and tp == 0:
        return "STOP_FIRST"
    if tp >= 1:
        return "TP1_FIRST"
    return "INCOMPLETE"


def _tp1(signal: Mapping[str, Any]) -> float | None:
    for target in signal.get("targets") or []:
        if isinstance(target, Mapping) and int(target.get("level") or 0) == 1:
            return _float(target.get("price"))
    return None


def _native_internal_pair(signal: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any], datetime, datetime] | None:
    provenance = signal.get("structure_provenance")
    if not isinstance(provenance, Mapping):
        return None
    for channel in provenance.get("channels") or []:
        if not isinstance(channel, Mapping):
            continue
        if str(channel.get("channel") or "") != "internal_execution":
            continue
        if str(channel.get("timeframe") or "").lower() != "5m":
            continue
        choch = channel.get("bullish_choch")
        bos = channel.get("bullish_bos_after_choch")
        if not isinstance(choch, Mapping) or not isinstance(bos, Mapping):
            continue
        if channel.get("fresh_bullish_choch_then_bos") is not True:
            continue
        choch_at = _ts(choch.get("event_at"))
        bos_at = _ts(bos.get("event_at"))
        if choch_at and bos_at:
            return dict(choch), dict(bos), choch_at, bos_at
    return None


def _forward_pair(frame5: pd.DataFrame, decision: datetime) -> tuple[dict[str, Any], dict[str, Any], datetime, datetime] | None:
    events = smc.structure_events(frame5, left=2, right=2).get("events") or []
    last_choch: dict[str, Any] | None = None
    deadline = decision + timedelta(hours=float(POLICY["forward_wait_max_hours"]))
    for event in events:
        event_at = _ts(event.get("event_at"))
        if event_at is None or event_at <= decision:
            continue
        if event_at > deadline:
            break
        if event.get("direction") == "BEARISH":
            last_choch = None
            continue
        if event.get("direction") == "BULLISH" and event.get("kind") == "CHOCH":
            last_choch = dict(event)
            continue
        if event.get("direction") == "BULLISH" and event.get("kind") == "BOS" and last_choch is not None:
            choch_at = _ts(last_choch.get("event_at"))
            if choch_at and (event_at - choch_at).total_seconds() / 60.0 <= float(POLICY["forward_choch_bos_max_minutes"]):
                return last_choch, dict(event), choch_at, event_at
            last_choch = None
    return None


def _precision_hls(frame1: pd.DataFrame) -> list[Any]:
    _, lows = smc.confirmed_pivots(
        frame1,
        left=int(POLICY["precision_pivot_left"]),
        right=int(POLICY["precision_pivot_right"]),
    )
    previous_low: float | None = None
    hls: list[Any] = []
    for pivot in lows:
        price = float(pivot.price)
        if previous_low is not None and price > previous_low:
            hls.append(pivot)
        previous_low = price
    return hls


def _latest_precision_hl(
    client: BinancePublicClient,
    *,
    symbol: str,
    sequence_start: datetime,
    execution_cutoff: datetime,
) -> tuple[Any | None, pd.DataFrame]:
    start = sequence_start - timedelta(minutes=float(POLICY["precision_hl_lookback_minutes"]))
    frame1 = _prepare(
        client.get_klines_between(
            symbol,
            "1m",
            pd.Timestamp(start),
            pd.Timestamp(execution_cutoff),
            limit=1000,
        )
    )
    eligible = []
    for pivot in _precision_hls(frame1):
        pivot_at = _ts(pivot.time)
        confirmed_at = _ts(pivot.confirmed_at)
        if pivot_at and confirmed_at and pivot_at >= sequence_start and confirmed_at <= execution_cutoff:
            eligible.append(pivot)
    return (eligible[-1] if eligible else None), frame1


def _atr_at(frame: pd.DataFrame, cutoff: datetime) -> float | None:
    if frame.empty:
        return None
    rows = frame[frame["close_time"] <= pd.Timestamp(cutoff)].tail(1)
    return _float(rows.iloc[0]["atr14"]) if not rows.empty else None


def _build_plan_from_hl(
    client: BinancePublicClient,
    *,
    symbol: str,
    precision_hl: Any,
    frame1: pd.DataFrame,
    execution_after: datetime,
    archetype: str,
) -> dict[str, Any] | None:
    candidates = frame1[frame1["open_time"] > pd.Timestamp(execution_after)].head(1)
    if candidates.empty:
        extension = _prepare(
            client.get_klines_between(
                symbol,
                "1m",
                pd.Timestamp(execution_after) - pd.to_timedelta(5, unit="min"),
                pd.Timestamp(execution_after) + pd.to_timedelta(10, unit="min"),
                limit=30,
            )
        )
        candidates = extension[extension["open_time"] > pd.Timestamp(execution_after)].head(1)
        if candidates.empty:
            return None
        frame1 = pd.concat([frame1, extension], ignore_index=True).drop_duplicates("open_time").sort_values("open_time")

    entry_at = _ts(candidates.iloc[0]["open_time"])
    entry = float(candidates.iloc[0]["open"])
    if entry_at is None:
        return None
    atr = _atr_at(frame1, execution_after)
    if atr is None or atr <= 0:
        return None
    stop = float(precision_hl.price) - float(POLICY["precision_stop_buffer_atr"]) * atr
    risk_pct = (entry - stop) / entry * 100.0 if 0 < stop < entry else float("inf")
    if risk_pct > float(POLICY["max_execution_risk_pct"]):
        return None
    return {
        "state": "EXECUTABLE",
        "archetype": archetype,
        "entry_at": entry_at,
        "entry_price": entry,
        "execution_invalid": stop,
        "precision_hl_price": float(precision_hl.price),
        "precision_hl_at": _iso(precision_hl.time),
        "precision_hl_confirmed_at": _iso(precision_hl.confirmed_at),
        "risk_pct": risk_pct,
    }


def _score_1m(
    client: BinancePublicClient,
    *,
    symbol: str,
    plan: Mapping[str, Any],
    tp1: float,
    horizon_end: datetime,
) -> dict[str, Any]:
    if plan.get("state") != "EXECUTABLE":
        return {"successor_outcome": "NO_TRADE", "successor_mfe_pct": None, "successor_mae_pct": None}
    entry_at = _ts(plan.get("entry_at"))
    entry = _float(plan.get("entry_price"))
    stop = _float(plan.get("execution_invalid"))
    if entry_at is None or entry is None or stop is None:
        return {"successor_outcome": "NO_DATA", "successor_mfe_pct": None, "successor_mae_pct": None}
    frame = client.get_klines_between_paginated(
        symbol,
        "1m",
        pd.Timestamp(entry_at),
        pd.Timestamp(horizon_end),
        max_rows=1600,
    )
    if frame.empty:
        return {"successor_outcome": "NO_DATA", "successor_mfe_pct": None, "successor_mae_pct": None}
    outcome = "HORIZON"
    first_at = None
    for _, bar in frame.iterrows():
        tp_hit = float(bar["high"]) >= tp1
        sl_hit = float(bar["low"]) <= stop
        if tp_hit and sl_hit:
            outcome = "AMBIGUOUS_SAME_1M"
            first_at = _iso(bar["close_time"])
            break
        if sl_hit:
            outcome = "STOP_FIRST"
            first_at = _iso(bar["close_time"])
            break
        if tp_hit:
            outcome = "TP1_FIRST"
            first_at = _iso(bar["close_time"])
            break
    return {
        "successor_outcome": outcome,
        "successor_first_at": first_at,
        "successor_mfe_pct": round((float(frame["high"].max()) / entry - 1.0) * 100.0, 6),
        "successor_mae_pct": round((float(frame["low"].min()) / entry - 1.0) * 100.0, 6),
    }


def evaluate_signal(
    signal: Mapping[str, Any],
    client: BinancePublicClient,
    *,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    symbol = str(signal.get("symbol") or "").upper()
    decision = _ts(signal.get("decision_at"))
    target = _tp1(signal)
    if decision is None or target is None:
        return {
            "symbol": symbol,
            "signal_id": signal.get("signal_id"),
            "integrity": "FAIL",
            "errors": ["BASELINE_SOURCE_FIELDS_MISSING"],
        }

    observation = observed_at or fixed_observation_now()
    try:
        horizon_end_ts = require_complete_horizon(
            decision_at=decision,
            horizon_hours=float(POLICY["outcome_horizon_hours"]),
            observed_at=observation,
        )
    except ReplayHorizonIncomplete as exc:
        return {
            "symbol": symbol,
            "signal_id": signal.get("signal_id"),
            "integrity": "FAIL",
            "errors": ["OUTCOME_HORIZON_INCOMPLETE"],
            "integrity_detail": str(exc),
            "replay_observed_at": _iso(observation),
            "closed_candle_guard": True,
        }

    horizon_end = horizon_end_ts.to_pydatetime()
    client = ClosedCandleClient(client, observation)
    frame5 = _prepare(
        client.get_klines_between(
            symbol,
            "5m",
            pd.Timestamp(decision - timedelta(hours=24)),
            pd.Timestamp(horizon_end),
            limit=1000,
        )
    )
    if frame5.empty:
        return {
            "symbol": symbol,
            "signal_id": signal.get("signal_id"),
            "integrity": "FAIL",
            "errors": ["KLINE_5M_FRAME_EMPTY"],
        }

    plan: dict[str, Any] | None = None
    route_state = "NO_RESOLVED_ENTRY"

    native = _native_internal_pair(signal)
    if native is not None:
        _, _, choch_at, bos_at = native
        pair_minutes = (bos_at - choch_at).total_seconds() / 60.0
        bos_age_minutes = (decision - bos_at).total_seconds() / 60.0
        if (
            bos_at <= decision
            and pair_minutes <= float(POLICY["native_choch_bos_max_minutes"])
            and 0 <= bos_age_minutes <= float(POLICY["native_bos_age_max_minutes"])
        ):
            hl, frame1 = _latest_precision_hl(
                client,
                symbol=symbol,
                sequence_start=choch_at,
                execution_cutoff=decision,
            )
            if hl is not None:
                plan = _build_plan_from_hl(
                    client,
                    symbol=symbol,
                    precision_hl=hl,
                    frame1=frame1,
                    execution_after=decision,
                    archetype="RESOLVED_NATIVE_5M_WITH_1M_HL",
                )
                route_state = "RESOLVED_AT_DECISION"

    if plan is None:
        forward = _forward_pair(frame5, decision)
        if forward is not None:
            _, _, choch_at, bos_at = forward
            hl, frame1 = _latest_precision_hl(
                client,
                symbol=symbol,
                sequence_start=choch_at,
                execution_cutoff=bos_at,
            )
            if hl is not None:
                plan = _build_plan_from_hl(
                    client,
                    symbol=symbol,
                    precision_hl=hl,
                    frame1=frame1,
                    execution_after=bos_at,
                    archetype="PENDING_FRESH_5M_WITH_1M_HL",
                )
                route_state = "WAITED_FOR_FRESH_SEQUENCE"

    if plan is None:
        plan = {"state": "NO_TRADE", "reason": "NO_1M_HL_RESOLVED_EXECUTION"}

    entry_at = _ts(plan.get("entry_at"))
    if entry_at is not None and entry_at < decision:
        raise RuntimeError("BACKDATED_ENTRY_FORBIDDEN")

    score = _score_1m(client, symbol=symbol, plan=plan, tp1=target, horizon_end=horizon_end)

    after_decision = frame5[
        (frame5["close_time"] >= pd.Timestamp(decision))
        & (frame5["close_time"] <= pd.Timestamp(horizon_end))
    ]
    old_tp1_reached = bool(not after_decision.empty and float(after_decision["high"].max()) >= target)
    baseline = _baseline_outcome(signal)
    defect_closed = False
    positive_retained = None
    if baseline == "STOP_FIRST":
        defect_closed = score["successor_outcome"] == "TP1_FIRST" or (
            score["successor_outcome"] == "NO_TRADE" and not old_tp1_reached
        )
    elif baseline == "TP1_FIRST":
        positive_retained = score["successor_outcome"] == "TP1_FIRST"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "integrity": "PASS",
        "symbol": symbol,
        "signal_id": signal.get("signal_id"),
        "strategy_id": signal.get("strategy_id"),
        "decision_at": _iso(decision),
        "replay_observed_at": _iso(observation),
        "outcome_horizon_end": _iso(horizon_end),
        "closed_candle_guard": True,
        "baseline_outcome": baseline,
        "baseline_entry_price": _float(signal.get("fill_price") or signal.get("entry_reference")),
        "baseline_execution_invalid": _float(signal.get("invalid_below")),
        "baseline_tp1": target,
        "route_state": route_state,
        "successor_state": plan.get("state"),
        "successor_archetype": plan.get("archetype"),
        "successor_entry_at": _iso(plan.get("entry_at")),
        "successor_entry_price": _float(plan.get("entry_price")),
        "successor_execution_invalid": _float(plan.get("execution_invalid")),
        "precision_hl_price": _float(plan.get("precision_hl_price")),
        "precision_hl_at": plan.get("precision_hl_at"),
        "precision_hl_confirmed_at": plan.get("precision_hl_confirmed_at"),
        "successor_risk_pct": round(float(plan["risk_pct"]), 6) if _float(plan.get("risk_pct")) is not None else None,
        "successor_reason": plan.get("reason"),
        "old_tp1_reached_after_decision": old_tp1_reached,
        "defect_closed": defect_closed,
        "positive_control_retained": positive_retained,
        **score,
        **SAFETY,
    }


def run(
    *,
    signal_dir: Path,
    output_root: Path,
    start_at: datetime,
    end_at: datetime,
    client: BinancePublicClient | None = None,
    observed_at: datetime | None = None,
) -> dict[str, Any]:
    client = client or BinancePublicClient()
    observation = observed_at or fixed_observation_now()
    rows: list[dict[str, Any]] = []
    excluded: list[str] = []
    incomplete = 0

    for path in sorted(signal_dir.glob("*.json")):
        signal = _load(path)
        if not signal or not signal.get("structure_provenance"):
            continue
        decision = _ts(signal.get("decision_at"))
        if decision is None or not (start_at <= decision < end_at):
            continue
        baseline = _baseline_outcome(signal)
        if baseline == "INCOMPLETE":
            incomplete += 1
            continue
        symbol = str(signal.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            excluded.append(symbol)
            continue
        try:
            row = evaluate_signal(signal, client, observed_at=observation)
        except Exception as exc:
            row = {
                "symbol": symbol,
                "signal_id": signal.get("signal_id"),
                "integrity": "FAIL",
                "errors": [f"{type(exc).__name__}:{exc}"],
            }
        rows.append(row)
        _atomic_json(output_root / "evidence" / f"{signal.get('signal_id')}.json", row)

    good = [row for row in rows if row.get("integrity") == "PASS"]
    defects = [row for row in good if row.get("baseline_outcome") == "STOP_FIRST"]
    controls = [row for row in good if row.get("baseline_outcome") == "TP1_FIRST"]
    closed = [row for row in defects if row.get("defect_closed") is True]
    retained = [row for row in controls if row.get("positive_control_retained") is True]
    executable = [row for row in good if row.get("successor_state") == "EXECUTABLE"]

    closure_rate = len(closed) / len(defects) if defects else 0.0
    retention_rate = len(retained) / len(controls) if controls else 0.0

    per_strategy: dict[str, dict[str, Any]] = {}
    for strategy in sorted({str(row.get("strategy_id") or "UNKNOWN") for row in good}):
        group = [row for row in good if str(row.get("strategy_id") or "UNKNOWN") == strategy]
        group_defects = [row for row in group if row.get("baseline_outcome") == "STOP_FIRST"]
        group_controls = [row for row in group if row.get("baseline_outcome") == "TP1_FIRST"]
        group_closed = [row for row in group_defects if row.get("defect_closed") is True]
        group_retained = [row for row in group_controls if row.get("positive_control_retained") is True]
        per_strategy[strategy] = {
            "row_count": len(group),
            "defect_stop_first_count": len(group_defects),
            "defect_closed_count": len(group_closed),
            "defect_closure_rate": round(len(group_closed) / len(group_defects), 6) if group_defects else None,
            "positive_tp1_first_count": len(group_controls),
            "positive_control_retained_count": len(group_retained),
            "positive_control_retention_rate": round(len(group_retained) / len(group_controls), 6) if group_controls else None,
            "successor_executable_count": sum(row.get("successor_state") == "EXECUTABLE" for row in group),
            "successor_tp1_first_count": sum(row.get("successor_outcome") == "TP1_FIRST" for row in group),
        }

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "authority": AUTHORITY,
        "observed_at": _iso(datetime.now(UTC)),
        "replay_observed_at": _iso(observation),
        "closed_candle_guard": True,
        "complete_horizon_required": True,
        "cohort_start_at": _iso(start_at),
        "cohort_end_at": _iso(end_at),
        "policy": dict(POLICY),
        "integrity": "PASS" if len(good) == len(rows) else "PARTIAL",
        "replay_row_count": len(rows),
        "replay_integrity_pass_count": len(good),
        "replay_integrity_fail_count": len(rows) - len(good),
        "excluded_legacy_symbol_count": len(excluded),
        "excluded_legacy_symbols": sorted(set(excluded)),
        "incomplete_signal_count": incomplete,
        "defect_stop_first_count": len(defects),
        "positive_tp1_first_count": len(controls),
        "defect_closed_count": len(closed),
        "defect_closure_rate": round(closure_rate, 6),
        "positive_control_retained_count": len(retained),
        "positive_control_retention_rate": round(retention_rate, 6),
        "successor_executable_count": len(executable),
        "successor_no_trade_count": len(good) - len(executable),
        "successor_tp1_first_count": sum(row.get("successor_outcome") == "TP1_FIRST" for row in executable),
        "successor_stop_first_count": sum(row.get("successor_outcome") == "STOP_FIRST" for row in executable),
        "successor_archetype_counts": dict(
            Counter(str(row.get("successor_archetype") or "NO_TRADE") for row in good)
        ),
        "per_strategy": per_strategy,
        "acceptance": {
            "minimum_defect_closure_rate": 0.80,
            "target_defect_closure_rate": 0.90,
            "minimum_positive_control_retention_rate": 0.80,
            "historical_replay_pass": closure_rate >= 0.80 and retention_rate >= 0.80,
            "promotion_allowed": False,
            "fresh_forward_required_after_replay": True,
        },
        "rows": rows,
        **SAFETY,
    }
    summary["snapshot_sha256"] = _sha({k: v for k, v in summary.items() if k != "snapshot_sha256"})
    _atomic_json(output_root / "latest.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--signal-dir", type=Path, default=DEFAULT_SIGNALS)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--start-at", default="2026-09-07T00:00:00Z")
    parser.add_argument("--end-at", default="2026-09-18T00:00:00Z")
    parser.add_argument(
        "--observed-at",
        default=None,
        help="UTC replay observation cutoff. Defaults to one fixed current UTC timestamp.",
    )
    args = parser.parse_args()

    start = _ts(args.start_at)
    end = _ts(args.end_at)
    observation = _ts(args.observed_at) if args.observed_at else fixed_observation_now()
    if start is None or end is None or end <= start:
        raise SystemExit("invalid replay window")

    result = run(
        signal_dir=args.signal_dir,
        output_root=args.output_root,
        start_at=start,
        end_at=end,
        observed_at=observation,
    )
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
