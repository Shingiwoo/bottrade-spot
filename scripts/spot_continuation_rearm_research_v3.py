#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Optional

SCHEMA_VERSION = "3.0.0"
MODEL = "SPOT_CONTINUATION_REARM_RESEARCH_V3"
V1_FILENAME = "spot_continuation_rearm_research_v1.py"
V2_FILENAME = "spot_continuation_rearm_research_v2.py"
SUPPORTED_MAIN_MODES = {
    "PULLBACK", "BREAKOUT", "CONTINUATION_RECLAIM",
    "INITIAL_IMPULSE_15M", "PRE_PUMP_STRUCTURE_ARMED",
}
SUPPORTED_PUMP_MODES = {"FAST_RELOAD", "PUMP_SQUEEZE", "REVERSAL_WATCH"}


def _load_dep(filename: str, module_name: str):
    path = Path(__file__).resolve().with_name(filename)
    if not path.exists():
        raise RuntimeError(f"RESEARCH_DEPENDENCY_MISSING:{path}")
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"RESEARCH_DEPENDENCY_IMPORT_FAILED:{filename}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v1 = _load_dep(V1_FILENAME, "spot_cont_rearm_v1_dep_v3")
v2 = _load_dep(V2_FILENAME, "spot_cont_rearm_v2_dep_v3")
DEFAULT_POSITIVE_CONTROLS = tuple(v1.DEFAULT_POSITIVE_CONTROLS)


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    return v1.fnum(value)


def parse_ts(value: Any) -> Optional[datetime]:
    return v1.parse_ts(value)


def pct(current: Optional[float], reference: Optional[float]) -> Optional[float]:
    return v1.pct(current, reference)


def _iso(value: Any) -> Optional[str]:
    dt = value if isinstance(value, datetime) else parse_ts(value)
    return dt.astimezone(UTC).isoformat() if dt else None


def _load_core(target: Path):
    root = str(target.resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from screener_v33.client import BinancePublicClient  # type: ignore
    from screener_v33.config import CONFIG  # type: ignore
    from screener_v33.trigger_contracts import main_trigger_contract, pump_trigger_contract  # type: ignore
    return BinancePublicClient, CONFIG, main_trigger_contract, pump_trigger_contract


def infer_rearm_mode(record: Mapping[str, Any], source: str) -> tuple[str, str]:
    source = str(source or "MAIN").upper()
    if source == "PUMP":
        mode = str(record.get("watch_lane") or "UNKNOWN").upper()
        return mode, "CANONICAL_PUMP_MODE" if mode in SUPPORTED_PUMP_MODES else "UNSUPPORTED_PUMP_MODE"

    mode = str(record.get("best_mode") or "UNKNOWN").upper()
    if mode in SUPPORTED_MAIN_MODES:
        return mode, "CANONICAL_MAIN_MODE"

    fs = amap(record.get("feature_snapshot"))
    pre = amap(fs.get("pre_pump_structure"))
    initial = amap(fs.get("initial_impulse_15m"))
    continuation = amap(fs.get("continuation_reclaim"))
    if bool(pre.get("eligible", False)):
        return "PRE_PUMP_STRUCTURE_ARMED", "RECONSTRUCTED_FROM_FEATURE_PRE_PUMP"
    if bool(initial.get("detected", False)):
        return "INITIAL_IMPULSE_15M", "RECONSTRUCTED_FROM_FEATURE_INITIAL_IMPULSE"
    if bool(continuation.get("detected", False)):
        return "CONTINUATION_RECLAIM", "RECONSTRUCTED_FROM_FEATURE_CONTINUATION"
    return mode, "NO_SUPPORTED_REARM_MODE_EVIDENCE"


def record_for_mode(record: Mapping[str, Any], mode: str, source: str) -> dict[str, Any]:
    out = dict(record)
    fs = amap(out.get("feature_snapshot"))
    if str(source).upper() == "MAIN":
        out["best_mode"] = mode
        mapping = {
            "PRE_PUMP_STRUCTURE_ARMED": "pre_pump_structure",
            "INITIAL_IMPULSE_15M": "initial_impulse_15m",
            "CONTINUATION_RECLAIM": "continuation_reclaim",
            "PULLBACK": "pullback_trigger",
        }
        key = mapping.get(mode)
        if key and key not in out and isinstance(fs.get(key), Mapping):
            out[key] = dict(amap(fs.get(key)))
    else:
        out["watch_lane"] = mode
    return out


def trigger_interval(mode: str, source: str, config: Mapping[str, Any]) -> str:
    if str(source).upper() == "PUMP":
        mapping = amap(config.get("TRIGGER_INTERVALS_PUMP"))
    else:
        mapping = amap(config.get("TRIGGER_INTERVALS_MAIN"))
    return str(mapping.get(mode, config.get("HISTORICAL_TRIGGER_DEFAULT_INTERVAL", "5m")))


def match_snapshot(audit: Mapping[str, Any], snapshots: Iterable[Mapping[str, Any]]) -> Optional[dict[str, Any]]:
    symbol = str(audit.get("symbol") or "").upper()
    at = str(audit.get("snapshot_at") or "")
    p = fnum(audit.get("price"))
    candidates = [dict(s) for s in snapshots if str(s.get("symbol") or "").upper() == symbol and str(s.get("snapshot_as_of") or "") == at]
    if p is not None:
        exact = [s for s in candidates if fnum(s.get("price")) is not None and abs(float(fnum(s.get("price"))) - p) <= max(1e-12, abs(p) * 1e-9)]
        if exact:
            candidates = exact
    return candidates[0] if candidates else None


def find_original_record(snapshot: Mapping[str, Any]) -> tuple[Optional[dict[str, Any]], Optional[dict[str, Any]], Optional[str]]:
    run_dir = Path(str(snapshot.get("run_dir") or ""))
    if not run_dir.is_dir():
        return None, None, "RUN_DIR_MISSING"
    symbol = str(snapshot.get("symbol") or "").upper()
    source = str(snapshot.get("source") or "MAIN").lower()
    at = str(snapshot.get("snapshot_as_of") or "")
    price = fnum(snapshot.get("price"))
    relaxed: Optional[tuple[dict[str, Any], dict[str, Any]]] = None
    for row in v1.iter_scan_rows(run_dir):
        if str(row.get("symbol") or "").upper() != symbol:
            continue
        rec = amap(row.get(source))
        if not rec:
            continue
        recd = dict(rec)
        if relaxed is None:
            relaxed = (recd, dict(row))
        same_at = str(recd.get("snapshot_as_of") or row.get("screened_at") or row.get("finalized_at") or "") == at
        rp = fnum(recd.get("price"))
        same_price = price is None or (rp is not None and abs(rp - price) <= max(1e-12, abs(price) * 1e-9))
        if same_at and same_price:
            return recd, dict(row), None
    if relaxed:
        return relaxed[0], relaxed[1], "RELAXED_SYMBOL_SOURCE_MATCH"
    return None, None, "ORIGINAL_RECORD_NOT_FOUND"


def _frame_rows(frame: Any) -> int:
    try:
        return int(len(frame))
    except Exception:
        return 0


def _frame_slice_until(frame: Any, close_time: Any, history_bars: int = 180):
    subset = frame[frame["close_time"] <= close_time]
    return subset.tail(history_bars).reset_index(drop=True)


def _first_closed_after(frame: Any, at: datetime, end: datetime):
    return frame[(frame["close_time"] > at) & (frame["close_time"] <= end)].reset_index(drop=True)


def scan_lane_trigger(
    *,
    frame: Any,
    candidate_at: datetime,
    wait_until: datetime,
    invalid: Optional[float],
    record: Mapping[str, Any],
    source: str,
    contract_fn: Callable[[dict[str, Any], Any], Mapping[str, Any]],
    history_bars: int = 180,
) -> dict[str, Any]:
    future = _first_closed_after(frame, candidate_at, wait_until)
    if _frame_rows(future) == 0:
        return {"state": "TRIGGER_DATA_UNAVAILABLE", "reason": "NO_CLOSED_CANDLES_IN_TRIGGER_WINDOW"}
    evaluated = 0
    last_contract: dict[str, Any] = {}
    for _, bar in future.iterrows():
        bar_close = bar["close_time"]
        low = fnum(bar.get("low"))
        if invalid is not None and low is not None and low <= invalid:
            return {
                "state": "INVALIDATED_BEFORE_TRIGGER",
                "reason": "STRUCTURAL_INVALIDATION_TOUCHED",
                "invalid": invalid,
                "invalidated_at": _iso(bar_close.to_pydatetime() if hasattr(bar_close, "to_pydatetime") else bar_close),
                "evaluated_closed_candles": evaluated,
            }
        history = _frame_slice_until(frame, bar_close, history_bars)
        try:
            contract = dict(contract_fn(dict(record), history))
        except Exception as exc:
            return {
                "state": "TRIGGER_RECONSTRUCTION_ERROR",
                "reason": f"{type(exc).__name__}:{exc}",
                "evaluated_closed_candles": evaluated,
            }
        evaluated += 1
        last_contract = contract
        if bool(contract.get("passed", False)):
            evidence = dict(amap(contract.get("evidence")))
            trigger_price = fnum(evidence.get("latest_close")) or fnum(bar.get("close"))
            return {
                "state": "TRIGGER_CONFIRMED",
                "reason": contract.get("reason"),
                "trigger_at": _iso(bar_close.to_pydatetime() if hasattr(bar_close, "to_pydatetime") else bar_close),
                "trigger_price": trigger_price,
                "contract": contract,
                "evaluated_closed_candles": evaluated,
            }
    return {
        "state": "TRIGGER_PENDING",
        "reason": last_contract.get("reason") or "NO_LANE_TRIGGER_CONFIRMED_IN_WINDOW",
        "last_contract": last_contract,
        "evaluated_closed_candles": evaluated,
        "window_end": _iso(wait_until),
    }


def build_research_plan(
    *,
    entry: Optional[float],
    invalid: Optional[float],
    mode: str,
    source: str,
    config: Mapping[str, Any],
    local_reference: Optional[float],
    local_max_chase_pct: Optional[float],
    room_state: str,
    support_mature: bool,
    smc_direction_pass: bool,
    market_guard_pass: bool,
    market_freshness_pass: bool,
) -> dict[str, Any]:
    failures: list[str] = []
    if entry is None or entry <= 0:
        failures.append("ENTRY_UNAVAILABLE")
    if invalid is None or invalid <= 0 or entry is None or invalid >= entry:
        failures.append("STRUCTURAL_INVALIDATION_INVALID")
    local_chase = pct(entry, local_reference) if entry is not None else None
    chase_limit = local_max_chase_pct if local_max_chase_pct is not None else float(config.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5))
    if local_chase is None:
        failures.append("LOCAL_CHASE_REFERENCE_UNAVAILABLE")
    elif local_chase > chase_limit + 1e-9:
        failures.append("LOCAL_CHASE_EXCEEDED")
    if room_state not in {"PASS", "OPEN_ROOM_NO_ACTIVE_RESISTANCE"}:
        failures.append("ROOM_NOT_OPEN")
    if not support_mature:
        failures.append("SUPPORT_NOT_MATURE")
    if not smc_direction_pass:
        failures.append("SMC_DIRECTION_NOT_CONFIRMED")
    if not market_guard_pass:
        failures.append("MARKET_GUARD_FAIL")
    if not market_freshness_pass:
        failures.append("MARKET_FRESHNESS_FAIL")

    risk_pct = None
    tp1 = None
    rr = None
    zone = None
    if entry is not None and invalid is not None and 0 < invalid < entry:
        risk = entry - invalid
        risk_pct = risk / entry * 100.0
        if str(source).upper() == "MAIN":
            cap = fnum(amap(config.get("MAIN_MODE_RISK_MAX_PCT")).get(mode))
            if cap is not None and risk_pct > cap + 1e-9:
                failures.append("MODE_RISK_CAP_EXCEEDED")
        min_pct = float(config.get("PUMP_TP1_MIN_PCT", 4.0))
        min_rr = float(config.get("PUMP_MIN_RR", 2.0))
        floor = max(entry * (1.0 + min_pct / 100.0), entry + risk * min_rr)
        if str(source).upper() == "MAIN":
            cap_pct = fnum(amap(config.get("MAIN_MODE_TP1_MAX_PCT")).get(mode)) or float(config.get("TP1_MAX_PCT", 12.0))
        else:
            cap_pct = float(config.get("PUMP_TP1_MAX_PCT", 12.0))
        cap_price = entry * (1.0 + cap_pct / 100.0)
        if floor > cap_price + 1e-12:
            failures.append("TP1_FLOOR_ABOVE_MODE_CAP")
        else:
            tp1 = floor
            rr = (tp1 - entry) / risk if risk > 0 else None
        zone_pct = float(config.get("ENTRY_ZONE_PCT", 0.30)) / 100.0
        zone = [entry * (1.0 - zone_pct), entry * (1.0 + zone_pct)]

    return {
        "state": "COUNTERFACTUAL_READY" if not failures else "COUNTERFACTUAL_NOT_READY",
        "failures": sorted(set(failures)),
        "entry_reference": round(entry, 10) if entry is not None else None,
        "entry_zone": [round(x, 10) for x in zone] if zone else None,
        "invalid_below": round(invalid, 10) if invalid is not None else None,
        "risk_pct": round(risk_pct, 6) if risk_pct is not None else None,
        "tp1": round(tp1, 10) if tp1 is not None else None,
        "rr_tp1": round(rr, 6) if rr is not None else None,
        "local_chase_pct_at_trigger": local_chase,
        "local_chase_limit_pct": chase_limit,
        "room_state": room_state,
    }


def _bar_touches_zone(bar: Mapping[str, Any], lower: float, upper: float) -> bool:
    low, high = fnum(bar.get("low")), fnum(bar.get("high"))
    return low is not None and high is not None and low <= upper and high >= lower


def fill_proxy_from_bar(bar: Mapping[str, Any], entry: float, lower: float, upper: float) -> tuple[Optional[float], str]:
    if not _bar_touches_zone(bar, lower, upper):
        return None, "NO_ZONE_TOUCH"
    op = fnum(bar.get("open"))
    low, high = fnum(bar.get("low")), fnum(bar.get("high"))
    if op is not None and lower <= op <= upper:
        return op, "BAR_OPEN_IN_ENTRY_ZONE"
    if low is not None and high is not None and low <= entry <= high:
        return entry, "ENTRY_REFERENCE_TRADED"
    if op is not None and op < lower:
        return lower, "LOWER_ZONE_BOUNDARY_PROXY"
    if op is not None and op > upper:
        return upper, "UPPER_ZONE_BOUNDARY_PROXY"
    return entry, "ENTRY_REFERENCE_PROXY"


def resolve_order_from_prices(prices: Iterable[tuple[Any, float]], *, start_index: int, tp1: float, stop: float) -> tuple[str, Optional[Any]]:
    for idx, (ts, price) in enumerate(prices):
        if idx < start_index:
            continue
        if price >= tp1:
            return "TP1_FIRST", ts
        if price <= stop:
            return "STOP_FIRST", ts
    return "NO_EVENT", None


def ordered_replay(
    *,
    client: Any,
    symbol: str,
    signal_at: datetime,
    plan: Mapping[str, Any],
    horizon_hours: float,
) -> dict[str, Any]:
    import pandas as pd

    entry = fnum(plan.get("entry_reference"))
    zone = alist(plan.get("entry_zone"))
    stop = fnum(plan.get("invalid_below"))
    tp1 = fnum(plan.get("tp1"))
    if entry is None or len(zone) != 2 or stop is None or tp1 is None:
        return {"state": "REPLAY_UNAVAILABLE", "reason": "PLAN_INCOMPLETE"}
    lower, upper = float(zone[0]), float(zone[1])
    start = pd.Timestamp(signal_at) + pd.to_timedelta(1, unit="ms")
    end = pd.Timestamp(signal_at + timedelta(hours=horizon_hours))
    frame = client.get_klines_between_paginated(symbol, "5m", start, end, max_rows=3000)
    if frame.empty:
        return {"state": "REPLAY_UNAVAILABLE", "reason": "NO_5M_HISTORY"}

    filled = False
    fill_price = None
    fill_at = None
    fill_reason = None
    mfe = None
    mae = None
    observed_high = -math.inf
    observed_low = math.inf

    for _, row in frame.iterrows():
        bar = row.to_dict()
        if not filled:
            fp, fr = fill_proxy_from_bar(bar, entry, lower, upper)
            if fp is None:
                continue
            filled, fill_price, fill_reason = True, fp, fr
            fill_at = row["open_time"]

        observed_high = max(observed_high, float(row["high"]))
        observed_low = min(observed_low, float(row["low"]))
        tp_touch = float(row["high"]) >= tp1
        stop_touch = float(row["low"]) <= stop
        if not tp_touch and not stop_touch:
            continue
        event_at = row["close_time"]
        state = "TP1_FIRST" if tp_touch and not stop_touch else "STOP_FIRST" if stop_touch and not tp_touch else "AMBIGUOUS_SAME_CANDLE"
        resolution = "5M_RANGE"
        if tp_touch and stop_touch:
            try:
                trades = client.get_aggregate_trades_between_paginated(symbol, row["open_time"], row["close_time"], max_rows=100000)
                if not trades.empty:
                    start_idx = 0
                    if fill_at is not None and row["open_time"] == fill_at:
                        in_zone = trades[(trades["price"] >= lower) & (trades["price"] <= upper)]
                        if not in_zone.empty:
                            first_id = int(in_zone.iloc[0]["agg_id"])
                            idxs = trades.index[trades["agg_id"] == first_id].tolist()
                            start_idx = int(idxs[0]) if idxs else 0
                    prices = list(zip(trades["time"].tolist(), trades["price"].astype(float).tolist()))
                    ordered, exact_at = resolve_order_from_prices(prices, start_index=start_idx, tp1=tp1, stop=stop)
                    if ordered in {"TP1_FIRST", "STOP_FIRST"}:
                        state = ordered
                        event_at = exact_at
                        resolution = "AGG_TRADES_ORDERED"
            except Exception as exc:
                resolution = f"AGG_TRADES_UNAVAILABLE:{type(exc).__name__}"
        mfe = (observed_high / float(fill_price) - 1.0) * 100.0 if fill_price else None
        mae = (observed_low / float(fill_price) - 1.0) * 100.0 if fill_price else None
        return {
            "state": state,
            "fill_at": _iso(fill_at.to_pydatetime() if hasattr(fill_at, "to_pydatetime") else fill_at),
            "fill_price_proxy": round(float(fill_price), 10) if fill_price is not None else None,
            "fill_reason": fill_reason,
            "event_at": _iso(event_at.to_pydatetime() if hasattr(event_at, "to_pydatetime") else event_at),
            "resolution": resolution,
            "mfe_pct_until_event": round(mfe, 6) if mfe is not None else None,
            "mae_pct_until_event": round(mae, 6) if mae is not None else None,
        }

    if not filled:
        return {"state": "NO_FILL", "reason": "ENTRY_ZONE_NOT_TOUCHED_WITHIN_HORIZON"}
    mfe = (observed_high / float(fill_price) - 1.0) * 100.0 if fill_price and observed_high > -math.inf else None
    mae = (observed_low / float(fill_price) - 1.0) * 100.0 if fill_price and observed_low < math.inf else None
    return {
        "state": "UNRESOLVED",
        "fill_at": _iso(fill_at.to_pydatetime() if hasattr(fill_at, "to_pydatetime") else fill_at),
        "fill_price_proxy": round(float(fill_price), 10) if fill_price is not None else None,
        "fill_reason": fill_reason,
        "mfe_pct": round(mfe, 6) if mfe is not None else None,
        "mae_pct": round(mae, 6) if mae is not None else None,
    }


def _candidate_contexts(target: Path, symbols: set[str], macro_gap_hours: float):
    v2_report = v2.build_report(target, symbols, macro_gap_hours)
    audited = [dict(x) for x in alist(amap(v2_report.get("point_in_time_revalidation")).get("audited_snapshots")) if isinstance(x, Mapping)]
    rearm = [a for a in audited if a.get("primary_classification") == "REARM_PRE_READY"]
    v1_report = v1.build_report(target, symbols, macro_gap_hours)
    macros = alist(amap(v1_report.get("macro_episode")).get("episodes"))
    earliest = min((parse_ts(m.get("checkpoint_start")) for m in macros if isinstance(m, Mapping) and parse_ts(m.get("checkpoint_start"))), default=None)
    snapshots = v2.read_enriched_snapshots(target / "shadow_acceptance_v3335", symbols, earliest)
    contexts = []
    for a in rearm:
        snap = match_snapshot(a, snapshots)
        if not snap:
            contexts.append({"audit": a, "error": "ENRICHED_SNAPSHOT_NOT_FOUND"})
            continue
        record, row, match_note = find_original_record(snap)
        contexts.append({"audit": a, "snapshot": snap, "record": record, "row": row, "match_note": match_note})
    return v1_report, v2_report, contexts


def build_report(target: Path, symbols: set[str], macro_gap_hours: float, trigger_wait_hours: float, replay_horizon_hours: float) -> dict[str, Any]:
    import pandas as pd

    BinancePublicClient, CONFIG, main_trigger_contract, pump_trigger_contract = _load_core(target)
    v1_report, v2_report, contexts = _candidate_contexts(target, symbols, macro_gap_hours)
    client = BinancePublicClient()

    prepared = []
    fetch_ranges: dict[tuple[str, str], tuple[datetime, datetime]] = {}
    for ctx in contexts:
        a = amap(ctx.get("audit"))
        snap = amap(ctx.get("snapshot"))
        rec = amap(ctx.get("record"))
        if not rec:
            prepared.append({**ctx, "prepare_error": ctx.get("error") or "ORIGINAL_RECORD_MISSING"})
            continue
        source = str(snap.get("source") or "MAIN").upper()
        mode, mode_source = infer_rearm_mode(rec, source)
        rebuilt = record_for_mode(rec, mode, source)
        interval = trigger_interval(mode, source, CONFIG)
        at = parse_ts(a.get("snapshot_at"))
        if at is None:
            prepared.append({**ctx, "prepare_error": "SNAPSHOT_TIME_INVALID"})
            continue
        key = (str(a.get("symbol") or "").upper(), interval)
        begin = at - timedelta(hours=24)
        finish = at + timedelta(hours=trigger_wait_hours)
        if key in fetch_ranges:
            old_start, old_end = fetch_ranges[key]
            fetch_ranges[key] = (min(old_start, begin), max(old_end, finish))
        else:
            fetch_ranges[key] = (begin, finish)
        prepared.append({**ctx, "source_lane": source, "mode": mode, "mode_source": mode_source, "record_for_contract": rebuilt, "interval": interval, "candidate_at": at})

    frame_cache: dict[tuple[str, str], Any] = {}
    fetch_errors = []
    for key, (start, end) in fetch_ranges.items():
        symbol, interval = key
        try:
            frame_cache[key] = client.get_klines_between_paginated(symbol, interval, pd.Timestamp(start), pd.Timestamp(end), max_rows=5000)
        except Exception as exc:
            fetch_errors.append({"symbol": symbol, "interval": interval, "error": f"{type(exc).__name__}:{exc}"})

    reconstructed = []
    for ctx in prepared:
        a = dict(amap(ctx.get("audit")))
        snap = dict(amap(ctx.get("snapshot")))
        symbol = str(a.get("symbol") or "").upper()
        base = {
            "symbol": symbol,
            "macro_episode_id": a.get("macro_episode_id"),
            "candidate_at": a.get("snapshot_at"),
            "candidate_price": a.get("price"),
            "source_lane": ctx.get("source_lane"),
            "mode": ctx.get("mode"),
            "mode_source": ctx.get("mode_source"),
            "trigger_interval": ctx.get("interval"),
            "original_record_match_note": ctx.get("match_note"),
        }
        if ctx.get("prepare_error"):
            reconstructed.append({**base, "trigger": {"state": "TRIGGER_DATA_UNAVAILABLE", "reason": ctx.get("prepare_error")}})
            continue
        key = (symbol, str(ctx.get("interval")))
        frame = frame_cache.get(key)
        if frame is None or getattr(frame, "empty", True):
            reconstructed.append({**base, "trigger": {"state": "TRIGGER_DATA_UNAVAILABLE", "reason": "KLINE_FETCH_UNAVAILABLE"}})
            continue
        mode = str(ctx.get("mode") or "UNKNOWN")
        source = str(ctx.get("source_lane") or "MAIN")
        if (source == "MAIN" and mode not in SUPPORTED_MAIN_MODES) or (source == "PUMP" and mode not in SUPPORTED_PUMP_MODES):
            reconstructed.append({**base, "trigger": {"state": "UNSUPPORTED_MODE", "reason": str(ctx.get("mode_source"))}})
            continue
        contract_fn = main_trigger_contract if source == "MAIN" else pump_trigger_contract
        candidate_at = ctx["candidate_at"]
        trigger = scan_lane_trigger(
            frame=frame,
            candidate_at=candidate_at,
            wait_until=candidate_at + timedelta(hours=trigger_wait_hours),
            invalid=fnum(a.get("structural_invalid")) or fnum(snap.get("structural_invalid")),
            record=amap(ctx.get("record_for_contract")),
            source=source,
            contract_fn=contract_fn,
        )
        room_state = str(amap(a.get("room")).get("state") or "NOT_AVAILABLE")
        plan = None
        if trigger.get("state") == "TRIGGER_CONFIRMED":
            plan = build_research_plan(
                entry=fnum(trigger.get("trigger_price")),
                invalid=fnum(a.get("structural_invalid")) or fnum(snap.get("structural_invalid")),
                mode=mode,
                source=source,
                config=CONFIG,
                local_reference=fnum(snap.get("local_reference")),
                local_max_chase_pct=fnum(snap.get("local_max_chase_pct")),
                room_state=room_state,
                support_mature=bool(snap.get("support_mature", False)),
                smc_direction_pass=bool(snap.get("smc_direction_pass", False)),
                market_guard_pass=bool(snap.get("market_guard_pass", False)),
                market_freshness_pass=bool(snap.get("market_freshness_pass", False)),
            )
        reconstructed.append({
            **base,
            "candidate_macro_move_pct": a.get("macro_move_pct"),
            "candidate_local_chase_pct": a.get("local_chase_pct"),
            "candidate_room_state": room_state,
            "trigger": trigger,
            "plan": plan,
        })

    # One earliest research-ready signal per macro episode; this avoids hindsight denominator inflation.
    episode_candidates: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in reconstructed:
        key = str(r.get("macro_episode_id") or f"{r.get('symbol')}:{r.get('candidate_at')}")
        episode_candidates[key].append(r)
    episode_ready = []
    for key, rows in episode_candidates.items():
        rows.sort(key=lambda r: parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
        ready = next((r for r in rows if amap(r.get("plan")).get("state") == "COUNTERFACTUAL_READY"), None)
        if ready:
            episode_ready.append(ready)

    replay_rows = []
    for ready in episode_ready:
        trig = amap(ready.get("trigger"))
        plan = amap(ready.get("plan"))
        at = parse_ts(trig.get("trigger_at"))
        if at is None:
            replay = {"state": "REPLAY_UNAVAILABLE", "reason": "TRIGGER_TIME_MISSING"}
        else:
            try:
                replay = ordered_replay(
                    client=client,
                    symbol=str(ready.get("symbol") or ""),
                    signal_at=at,
                    plan=plan,
                    horizon_hours=replay_horizon_hours,
                )
            except Exception as exc:
                replay = {"state": "REPLAY_UNAVAILABLE", "reason": f"{type(exc).__name__}:{exc}"}
        replay_rows.append({**ready, "ordered_replay": replay})

    trigger_counts = Counter(str(amap(r.get("trigger")).get("state") or "UNKNOWN") for r in reconstructed)
    plan_counts = Counter(str(amap(r.get("plan")).get("state") or "NO_PLAN") for r in reconstructed)
    replay_counts = Counter(str(amap(r.get("ordered_replay")).get("state") or "UNKNOWN") for r in replay_rows)
    trigger_reason_counts = Counter(str(amap(r.get("trigger")).get("reason") or "UNKNOWN") for r in reconstructed)
    not_ready_failures = Counter(f for r in reconstructed for f in alist(amap(r.get("plan")).get("failures")))

    tut_rows = [r for r in reconstructed if r.get("symbol") == "TUTUSDT"]
    tut_rows.sort(key=lambda r: parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
    tut = next((r for r in replay_rows if r.get("symbol") == "TUTUSDT"), None)
    if tut is None:
        tut = next((r for r in tut_rows if amap(r.get("trigger")).get("state") == "TRIGGER_CONFIRMED"), None)
    if tut is None and tut_rows:
        tut = tut_rows[0]

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "target": str(target),
        "symbols": sorted(symbols),
        "parameters": {
            "macro_gap_hours": macro_gap_hours,
            "trigger_wait_hours": trigger_wait_hours,
            "replay_horizon_hours": replay_horizon_hours,
        },
        "input_summary": {
            "v2_audited_pre_ready_snapshot_count": len(alist(amap(v2_report.get("point_in_time_revalidation")).get("audited_snapshots"))),
            "rearm_pre_ready_context_count": len(contexts),
            "prepared_context_count": len(prepared),
            "kline_fetch_range_count": len(fetch_ranges),
            "kline_fetch_error_count": len(fetch_errors),
        },
        "trigger_reconstruction": {
            "state_counts": dict(trigger_counts),
            "reason_counts": dict(trigger_reason_counts),
            "plan_state_counts": dict(plan_counts),
            "plan_failure_counts": dict(not_ready_failures),
            "rows": reconstructed,
        },
        "ordered_replay": {
            "episode_ready_count": len(episode_ready),
            "state_counts": dict(replay_counts),
            "rows": replay_rows,
            "warning": "Historical signal uses closed-candle lane contract and entry-zone proxy. Same-candle TP1/SL is resolved with ordered Binance aggregate trades when available.",
        },
        "fetch_errors": fetch_errors,
        "tut_positive_control": tut,
        "safety": {
            "core_strategy_changed": False,
            "core_thresholds_changed": False,
            "ready_creation_changed": False,
            "executor_changed": False,
            "telegram_state_touched": False,
            "lifecycle_state_touched": False,
            "network_data": "BINANCE_PUBLIC_HISTORICAL_ONLY",
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    ins = amap(report.get("input_summary"))
    trig = amap(report.get("trigger_reconstruction"))
    replay = amap(report.get("ordered_replay"))
    print("SPOT_CONTINUATION_REARM_RESEARCH_V3")
    print("READ_ONLY=TRUE")
    print("HISTORICAL_DATA_SOURCE=BINANCE_PUBLIC_CLOSED_KLINES")
    print(f"REARM_PRE_READY_CONTEXT_COUNT={ins.get('rearm_pre_ready_context_count', 0)}")
    print(f"KLINE_FETCH_RANGE_COUNT={ins.get('kline_fetch_range_count', 0)}")
    print(f"KLINE_FETCH_ERROR_COUNT={ins.get('kline_fetch_error_count', 0)}")
    for key, value in sorted(amap(trig.get("state_counts")).items()):
        print(f"TRIGGER_{key}={value}")
    print("PLAN_STATE_COUNTS=" + json.dumps(amap(trig.get("plan_state_counts")), sort_keys=True))
    print("PLAN_FAILURE_COUNTS=" + json.dumps(amap(trig.get("plan_failure_counts")), sort_keys=True))
    print(f"COUNTERFACTUAL_READY_EPISODE_COUNT={replay.get('episode_ready_count', 0)}")
    print("ORDERED_REPLAY_COUNTS=" + json.dumps(amap(replay.get("state_counts")), sort_keys=True))
    tut = amap(report.get("tut_positive_control"))
    if tut:
        t = amap(tut.get("trigger")); p = amap(tut.get("plan")); o = amap(tut.get("ordered_replay"))
        print("TUT_V3_POSITIVE_CONTROL=FOUND")
        print(f"TUT_V3_MODE={tut.get('mode')}")
        print(f"TUT_V3_MODE_SOURCE={tut.get('mode_source')}")
        print(f"TUT_V3_TRIGGER_STATE={t.get('state')}")
        print(f"TUT_V3_TRIGGER_AT={t.get('trigger_at')}")
        print(f"TUT_V3_TRIGGER_TF={tut.get('trigger_interval')}")
        print(f"TUT_V3_TRIGGER_REASON={t.get('reason')}")
        print(f"TUT_V3_ENTRY={p.get('entry_reference')}")
        print(f"TUT_V3_INVALID={p.get('invalid_below')}")
        print(f"TUT_V3_TP1={p.get('tp1')}")
        print(f"TUT_V3_RR_TP1={p.get('rr_tp1')}")
        print(f"TUT_V3_LOCAL_CHASE_AT_TRIGGER_PCT={p.get('local_chase_pct_at_trigger')}")
        print(f"TUT_V3_PLAN_STATE={p.get('state')}")
        print("TUT_V3_PLAN_FAILURES=" + ",".join(alist(p.get("failures"))))
        print(f"TUT_V3_ORDERED_OUTCOME={o.get('state')}")
        print(f"TUT_V3_OUTCOME_RESOLUTION={o.get('resolution')}")
        print(f"TUT_V3_FILL_AT={o.get('fill_at')}")
        print(f"TUT_V3_FILL_PRICE_PROXY={o.get('fill_price_proxy')}")
    print("READY_CREATION_CHANGED=NO")
    print("CORE_THRESHOLDS_CHANGED=NO")
    print("EXECUTOR_CHANGED=NO")


def parse_symbols(raw: str) -> set[str]:
    return v1.parse_symbols(raw)


def main() -> int:
    parser = argparse.ArgumentParser(description="Research-only continuation re-arm final-trigger reconstruction and ordered replay V3")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--symbols", default=",".join(DEFAULT_POSITIVE_CONTROLS))
    parser.add_argument("--macro-gap-hours", type=float, default=12.0)
    parser.add_argument("--trigger-wait-hours", type=float, default=6.0)
    parser.add_argument("--replay-horizon-hours", type=float, default=96.0)
    parser.add_argument("--json-out")
    parser.add_argument("--full-json", action="store_true")
    args = parser.parse_args()
    target = Path(args.target).resolve()
    if not target.is_dir():
        print(json.dumps({"error": "TARGET_NOT_FOUND", "target": str(target)}, indent=2))
        return 2
    report = build_report(
        target,
        parse_symbols(args.symbols),
        max(1.0, args.macro_gap_hours),
        max(0.25, args.trigger_wait_hours),
        max(1.0, args.replay_horizon_hours),
    )
    if args.json_out:
        out = Path(args.json_out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        print(f"FULL_REPORT={out}")
    if args.full_json:
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
    else:
        print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
