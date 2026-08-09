#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

SCHEMA_VERSION = "4.0.0"
MODEL = "SPOT_CONTINUATION_REARM_RESEARCH_V4"
V1_FILENAME = "spot_continuation_rearm_research_v1.py"
V2_FILENAME = "spot_continuation_rearm_research_v2.py"
V3_FILENAME = "spot_continuation_rearm_research_v3.py"
SUPPORTED_MAIN_MODES = {
    "PULLBACK", "BREAKOUT", "CONTINUATION_RECLAIM",
    "INITIAL_IMPULSE_15M", "PRE_PUMP_STRUCTURE_ARMED",
}
SUPPORTED_PUMP_MODES = {"FAST_RELOAD", "PUMP_SQUEEZE", "REVERSAL_WATCH"}
FRAME_LIMITS = {"5m": 240, "15m": 220, "1h": 260, "4h": 260}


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


v1 = _load_dep(V1_FILENAME, "spot_cont_rearm_v1_dep_v4")
v2 = _load_dep(V2_FILENAME, "spot_cont_rearm_v2_dep_v4")
v3 = _load_dep(V3_FILENAME, "spot_cont_rearm_v3_dep_v4")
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
    from screener_v33.indicators import calc_ema, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.market_guard import evaluate_frame_freshness  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore
    from screener_v33.trigger_contracts import main_trigger_contract, pump_trigger_contract  # type: ignore
    return {
        "BinancePublicClient": BinancePublicClient,
        "CONFIG": CONFIG,
        "calc_ema": calc_ema,
        "calc_ema_stack": calc_ema_stack,
        "detect_hhll": detect_hhll,
        "evaluate_frame_freshness": evaluate_frame_freshness,
        "extract_smc_confluence": extract_smc_confluence,
        "extract_support_resistance": extract_support_resistance,
        "main_trigger_contract": main_trigger_contract,
        "pump_trigger_contract": pump_trigger_contract,
    }


def classify_unsupported_mode(record: Mapping[str, Any], source: str) -> dict[str, Any]:
    source = str(source or "MAIN").upper()
    if source == "PUMP":
        mode = str(record.get("watch_lane") or "UNKNOWN").upper()
        if mode in SUPPORTED_PUMP_MODES:
            return {"class": "SUPPORTED", "mode": mode, "reason": "CANONICAL_PUMP_MODE"}
        return {
            "class": "INSUFFICIENT_MODE_EVIDENCE",
            "mode": mode,
            "reason": "UNKNOWN_PUMP_EXECUTION_OWNER",
        }

    mode = str(record.get("best_mode") or "UNKNOWN").upper()
    if mode in SUPPORTED_MAIN_MODES:
        return {"class": "SUPPORTED", "mode": mode, "reason": "CANONICAL_MAIN_MODE"}
    if mode == "VOL_ANOMALY":
        return {
            "class": "UNSUPPORTED_BY_DESIGN",
            "mode": mode,
            "reason": "VOL_ANOMALY_HAS_NO_EXECUTION_TRIGGER",
        }

    fs = amap(record.get("feature_snapshot"))
    evidence: list[tuple[str, str]] = []
    pre = amap(fs.get("pre_pump_structure"))
    if pre and (
        bool(pre.get("eligible", False))
        or fnum(pre.get("trigger_reference")) is not None
        or isinstance(pre.get("trigger_event"), Mapping)
    ):
        evidence.append(("PRE_PUMP_STRUCTURE_ARMED", "FEATURE_PRE_PUMP_STRUCTURE"))
    cont = amap(fs.get("continuation_reclaim"))
    if cont and (
        bool(cont.get("detected", False))
        or fnum(cont.get("micro_lh")) is not None
        or str(cont.get("status") or "").upper() in {"WAIT_TRIGGER", "ARMED", "WATCH"}
    ):
        evidence.append(("CONTINUATION_RECLAIM", "FEATURE_CONTINUATION_RECLAIM"))
    initial = amap(fs.get("initial_impulse_15m"))
    if initial and (
        bool(initial.get("detected", False))
        or fnum(initial.get("trigger_reference")) is not None
        or str(initial.get("status") or "").upper() in {"WAIT_RETEST", "WAIT_TRIGGER", "ARMED"}
    ):
        evidence.append(("INITIAL_IMPULSE_15M", "FEATURE_INITIAL_IMPULSE"))

    lane_results = amap(record.get("lane_results"))
    for lane in ("PRE_PUMP_STRUCTURE_ARMED", "CONTINUATION_RECLAIM", "INITIAL_IMPULSE_15M", "BREAKOUT", "PULLBACK"):
        lane_row = amap(lane_results.get(lane))
        if lane_row and bool(lane_row.get("eligible", False)):
            evidence.append((lane, "LANE_RESULTS_ELIGIBLE"))

    dedup: list[tuple[str, str]] = []
    seen = set()
    for item in evidence:
        if item[0] not in seen:
            seen.add(item[0])
            dedup.append(item)
    if len(dedup) == 1:
        return {
            "class": "RECONSTRUCTABLE_CONTINUATION",
            "mode": dedup[0][0],
            "reason": dedup[0][1],
        }
    if len(dedup) > 1:
        return {
            "class": "INSUFFICIENT_MODE_EVIDENCE",
            "mode": mode,
            "reason": "MULTIPLE_REARM_MODE_CANDIDATES",
            "candidates": [item[0] for item in dedup],
        }
    return {
        "class": "INSUFFICIENT_MODE_EVIDENCE",
        "mode": mode,
        "reason": "NO_EXECUTION_OWNER_EVIDENCE",
    }


def _mode_for_scan(record: Mapping[str, Any], source: str) -> tuple[Optional[str], dict[str, Any]]:
    canonical, mode_source = v3.infer_rearm_mode(record, source)
    if (str(source).upper() == "MAIN" and canonical in SUPPORTED_MAIN_MODES) or (
        str(source).upper() == "PUMP" and canonical in SUPPORTED_PUMP_MODES
    ):
        return canonical, {"class": "SUPPORTED", "mode": canonical, "reason": mode_source}
    classification = classify_unsupported_mode(record, source)
    if classification.get("class") == "RECONSTRUCTABLE_CONTINUATION":
        return str(classification.get("mode")), classification
    return None, classification


def _old_invalidation_touch(frame: Any, candidate_at: datetime, trigger_at: datetime, invalid: Optional[float]) -> dict[str, Any]:
    if invalid is None or invalid <= 0:
        return {"touched": False, "reason": "OLD_INVALID_UNAVAILABLE"}
    try:
        subset = frame[(frame["close_time"] > candidate_at) & (frame["close_time"] <= trigger_at)]
    except Exception:
        return {"touched": False, "reason": "FRAME_FILTER_FAILED"}
    for _, row in subset.iterrows():
        low = fnum(row.get("low"))
        if low is not None and low <= invalid:
            return {
                "touched": True,
                "reason": "OLD_STRUCTURAL_INVALIDATION_TOUCHED",
                "old_invalid": invalid,
                "at": _iso(row["close_time"].to_pydatetime() if hasattr(row["close_time"], "to_pydatetime") else row["close_time"]),
            }
    return {"touched": False, "reason": "OLD_INVALID_NOT_TOUCHED", "old_invalid": invalid}


def _fresh_local_reference(
    *,
    mode: str,
    contract: Mapping[str, Any],
    history: Any,
    config: Mapping[str, Any],
    calc_ema: Any,
) -> dict[str, Any]:
    evidence = amap(contract.get("evidence"))
    latest_close = fnum(evidence.get("latest_close"))
    legacy_reference = None
    for key in ("trigger_reference", "micro_lh", "resistance", "micro_high", "latest_ema13"):
        value = fnum(evidence.get(key))
        if value is not None and value > 0:
            legacy_reference = value
            break

    frame = history.copy().reset_index(drop=True) if history is not None else None
    fresh_micro_high = None
    fresh_ema13 = None
    if frame is not None and len(frame) >= 4:
        lookback = int(
            config.get("PRE_PUMP_TRIGGER_MICRO_LOOKBACK", 5)
            if mode == "PRE_PUMP_STRUCTURE_ARMED"
            else config.get("MAIN_CONTINUATION_MICRO_LOOKBACK", 5)
        )
        prior = frame.iloc[-(lookback + 1):-1]
        if not prior.empty and "high" in prior:
            fresh_micro_high = float(prior["high"].astype(float).max())
        if "close" in frame:
            ema = calc_ema(frame["close"].astype(float), int(config.get("EMA_FAST", 13)))
            if len(ema) and not math.isnan(float(ema.iloc[-1])):
                fresh_ema13 = float(ema.iloc[-1])

    source = "UNAVAILABLE"
    reference = None
    if mode in {"PRE_PUMP_STRUCTURE_ARMED", "CONTINUATION_RECLAIM", "INITIAL_IMPULSE_15M", "PUMP_SQUEEZE", "REVERSAL_WATCH", "FAST_RELOAD"}:
        if fresh_micro_high is not None and latest_close is not None and latest_close >= fresh_micro_high:
            reference = fresh_micro_high
            source = "TRIGGER_TIME_PRIOR_MICRO_HIGH"
        elif fresh_ema13 is not None:
            reference = fresh_ema13
            source = "TRIGGER_TIME_EMA13"
    elif mode == "PULLBACK":
        micro = fnum(evidence.get("micro_lh"))
        if bool(evidence.get("micro_lh_reclaim")) and micro is not None:
            reference = micro
            source = "TRIGGER_CONTRACT_MICRO_LH"
        elif fresh_ema13 is not None:
            reference = fresh_ema13
            source = "TRIGGER_TIME_EMA13"
    elif mode == "BREAKOUT":
        reference = fnum(evidence.get("resistance"))
        source = "TRIGGER_CONTRACT_RESISTANCE" if reference is not None else "UNAVAILABLE"

    if reference is None:
        reference = legacy_reference
        source = "CONTRACT_REFERENCE_FALLBACK" if reference is not None else "UNAVAILABLE"

    return {
        "reference": round(reference, 10) if reference is not None else None,
        "source": source,
        "legacy_reference": round(legacy_reference, 10) if legacy_reference is not None else None,
        "fresh_micro_high": round(fresh_micro_high, 10) if fresh_micro_high is not None else None,
        "fresh_ema13": round(fresh_ema13, 10) if fresh_ema13 is not None else None,
        "reference_shift_pct": pct(reference, legacy_reference),
    }


def _chase_limit(mode: str, source: str, config: Mapping[str, Any], candidate_snapshot: Mapping[str, Any]) -> float:
    explicit = fnum(candidate_snapshot.get("local_max_chase_pct"))
    if explicit is not None and explicit > 0:
        return explicit
    if str(source).upper() == "PUMP":
        return float(config.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5))
    if mode == "CONTINUATION_RECLAIM":
        return float(config.get("MAIN_CONTINUATION_EXTENSION_MAX_PCT", 3.0))
    if mode == "INITIAL_IMPULSE_15M":
        return float(config.get("INITIAL_IMPULSE_EXTENSION_MAX_PCT", 3.0))
    return float(config.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5))


def _synth_context_record(record: Mapping[str, Any], frames: Mapping[str, Any], calc_ema_stack: Any, detect_hhll: Any) -> dict[str, Any]:
    out = dict(record)
    for tf in ("1h", "4h"):
        frame = frames.get(tf)
        if frame is None or getattr(frame, "empty", True):
            continue
        out[f"ema_{tf}"] = calc_ema_stack(frame)
        out[f"hhll_{tf}"] = detect_hhll(frame)
    return out


def _room_state(snr: Mapping[str, Any]) -> str:
    if not bool(snr.get("room_gate_pass", False)):
        return "FAIL"
    if snr.get("nearest_resistance") is None:
        return "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    return "PASS"


def _fetch_point_in_time_frames(client: Any, symbol: str, trigger_at: datetime) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    import pandas as pd
    frames: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    for tf, limit in FRAME_LIMITS.items():
        try:
            frames[tf] = client.get_klines(symbol, tf, limit, as_of=pd.Timestamp(trigger_at))
        except Exception as exc:
            errors.append({"timeframe": tf, "error": f"{type(exc).__name__}:{exc}"})
    return frames, errors


def build_trigger_time_geometry(
    *,
    client: Any,
    symbol: str,
    trigger: Mapping[str, Any],
    trigger_interval: str,
    mode: str,
    source: str,
    original_record: Mapping[str, Any],
    candidate_snapshot: Mapping[str, Any],
    core: Mapping[str, Any],
) -> dict[str, Any]:
    import pandas as pd

    trigger_at = parse_ts(trigger.get("trigger_at"))
    entry = fnum(trigger.get("trigger_price"))
    if trigger_at is None or entry is None or entry <= 0:
        return {"state": "GEOMETRY_UNAVAILABLE", "reason": "TRIGGER_TIME_OR_PRICE_MISSING"}

    frames, fetch_errors = _fetch_point_in_time_frames(client, symbol, trigger_at)
    required_missing = [tf for tf in ("5m", "15m", "1h", "4h") if tf not in frames or getattr(frames[tf], "empty", True)]
    if required_missing:
        return {
            "state": "GEOMETRY_UNAVAILABLE",
            "reason": "POINT_IN_TIME_FRAME_MISSING",
            "missing_timeframes": required_missing,
            "fetch_errors": fetch_errors,
        }

    context_record = _synth_context_record(original_record, frames, core["calc_ema_stack"], core["detect_hhll"])
    snr = core["extract_support_resistance"](frames, entry_reference=float(entry))
    smc = core["extract_smc_confluence"](context_record, frames["5m"], frames["15m"])

    interval_frame = frames.get(trigger_interval)
    if interval_frame is None or getattr(interval_frame, "empty", True):
        interval_frame = frames["5m"]
    interval_fresh = core["evaluate_frame_freshness"](
        interval_frame,
        interval=trigger_interval if trigger_interval in frames else "5m",
        as_of=pd.Timestamp(trigger_at),
    )
    setup_fresh = core["evaluate_frame_freshness"](
        frames["15m"], interval="15m", as_of=pd.Timestamp(trigger_at)
    )

    # Use the exact trigger-time history to derive a local execution reference.
    trigger_history = interval_frame
    local = _fresh_local_reference(
        mode=mode,
        contract=amap(trigger.get("contract")),
        history=trigger_history,
        config=core["CONFIG"],
        calc_ema=core["calc_ema"],
    )
    chase_limit = _chase_limit(mode, source, core["CONFIG"], candidate_snapshot)
    smc_direction = bool(amap(smc.get("ready_direction_gate")).get("passed", False))
    support_mature = bool(snr.get("support_maturity_gate_pass", False))
    room_state = _room_state(snr)
    market_guard_pass = bool(candidate_snapshot.get("market_guard_pass", True))
    market_freshness_pass = bool(interval_fresh.get("passed", False) and setup_fresh.get("passed", False))

    plan = v3.build_research_plan(
        entry=entry,
        invalid=fnum(snr.get("structural_invalid")),
        mode=mode,
        source=source,
        config=core["CONFIG"],
        local_reference=fnum(local.get("reference")),
        local_max_chase_pct=chase_limit,
        room_state=room_state,
        support_mature=support_mature,
        smc_direction_pass=smc_direction,
        market_guard_pass=market_guard_pass,
        market_freshness_pass=market_freshness_pass,
    )
    return {
        "state": "TRIGGER_TIME_GEOMETRY_READY" if plan.get("state") == "COUNTERFACTUAL_READY" else "TRIGGER_TIME_GEOMETRY_BLOCKED",
        "trigger_at": _iso(trigger_at),
        "entry": round(entry, 10),
        "frames_latest_close": {tf: _iso(frame["close_time"].iloc[-1].to_pydatetime() if hasattr(frame["close_time"].iloc[-1], "to_pydatetime") else frame["close_time"].iloc[-1]) for tf, frame in frames.items() if not getattr(frame, "empty", True)},
        "fresh_local_reference": local,
        "fresh_local_chase_pct": pct(entry, fnum(local.get("reference"))),
        "fresh_chase_limit_pct": chase_limit,
        "support_resistance": snr,
        "room_state": room_state,
        "fresh_structural_invalid": snr.get("structural_invalid"),
        "smc": smc,
        "smc_direction_pass": smc_direction,
        "trigger_frame_freshness": interval_fresh,
        "setup_frame_freshness": setup_fresh,
        "market_guard_pass_source": "CANDIDATE_SNAPSHOT_HISTORICAL_MARKET_STATUS_NOT_RECONSTRUCTED",
        "market_guard_pass": market_guard_pass,
        "plan": plan,
        "fetch_errors": fetch_errors,
    }


def _trigger_contract_scan(
    *,
    frame: Any,
    candidate_at: datetime,
    wait_until: datetime,
    record: Mapping[str, Any],
    contract_fn: Any,
) -> dict[str, Any]:
    # V4 deliberately does not use the candidate-time invalidation as a hard
    # stop. Re-arm research must first establish whether a later fresh closed
    # trigger and fresh point-in-time structure exist. The old invalidation is
    # recorded separately as evidence, never silently discarded.
    return v3.scan_lane_trigger(
        frame=frame,
        candidate_at=candidate_at,
        wait_until=wait_until,
        invalid=None,
        record=record,
        source="RESEARCH_V4",
        contract_fn=contract_fn,
    )


def build_report(target: Path, symbols: set[str], macro_gap_hours: float, trigger_wait_hours: float, replay_horizon_hours: float) -> dict[str, Any]:
    import pandas as pd

    core = _load_core(target)
    _, v2_report, contexts = v3._candidate_contexts(target, symbols, macro_gap_hours)
    client = core["BinancePublicClient"]()

    prepared: list[dict[str, Any]] = []
    fetch_ranges: dict[tuple[str, str], tuple[datetime, datetime]] = {}
    unsupported_rows: list[dict[str, Any]] = []

    for ctx in contexts:
        audit = amap(ctx.get("audit")); snap = amap(ctx.get("snapshot")); record = amap(ctx.get("record"))
        symbol = str(audit.get("symbol") or "").upper()
        source = str(snap.get("source") or "MAIN").upper()
        base = {
            "symbol": symbol,
            "macro_episode_id": audit.get("macro_episode_id"),
            "candidate_at": audit.get("snapshot_at"),
            "candidate_price": audit.get("price"),
            "source_lane": source,
        }
        if not record:
            unsupported_rows.append({**base, "classification": {"class": "INSUFFICIENT_MODE_EVIDENCE", "reason": "ORIGINAL_RECORD_MISSING"}})
            continue
        mode, classification = _mode_for_scan(record, source)
        if mode is None:
            unsupported_rows.append({**base, "classification": classification})
            continue
        candidate_at = parse_ts(audit.get("snapshot_at"))
        if candidate_at is None:
            unsupported_rows.append({**base, "classification": {"class": "INSUFFICIENT_MODE_EVIDENCE", "reason": "CANDIDATE_TIME_INVALID"}})
            continue
        rebuilt = v3.record_for_mode(record, mode, source)
        interval = v3.trigger_interval(mode, source, core["CONFIG"])
        key = (symbol, interval)
        begin = candidate_at - timedelta(hours=24)
        finish = candidate_at + timedelta(hours=trigger_wait_hours)
        if key in fetch_ranges:
            old_start, old_end = fetch_ranges[key]
            fetch_ranges[key] = (min(old_start, begin), max(old_end, finish))
        else:
            fetch_ranges[key] = (begin, finish)
        prepared.append({
            **ctx,
            **base,
            "mode": mode,
            "mode_classification": classification,
            "record_for_contract": rebuilt,
            "interval": interval,
            "candidate_at_dt": candidate_at,
        })

    frame_cache: dict[tuple[str, str], Any] = {}
    fetch_errors: list[dict[str, Any]] = []
    for key, (start, end) in fetch_ranges.items():
        symbol, interval = key
        try:
            frame_cache[key] = client.get_klines_between_paginated(symbol, interval, pd.Timestamp(start), pd.Timestamp(end), max_rows=5000)
        except Exception as exc:
            fetch_errors.append({"symbol": symbol, "interval": interval, "error": f"{type(exc).__name__}:{exc}"})

    rows: list[dict[str, Any]] = []
    for ctx in prepared:
        symbol = str(ctx.get("symbol") or "")
        mode = str(ctx.get("mode") or "")
        source = str(ctx.get("source_lane") or "MAIN")
        interval = str(ctx.get("interval") or "5m")
        frame = frame_cache.get((symbol, interval))
        base = {
            "symbol": symbol,
            "macro_episode_id": ctx.get("macro_episode_id"),
            "candidate_at": ctx.get("candidate_at"),
            "candidate_price": ctx.get("candidate_price"),
            "source_lane": source,
            "mode": mode,
            "mode_classification": ctx.get("mode_classification"),
            "trigger_interval": interval,
        }
        if frame is None or getattr(frame, "empty", True):
            rows.append({**base, "trigger": {"state": "TRIGGER_DATA_UNAVAILABLE", "reason": "KLINE_FETCH_UNAVAILABLE"}})
            continue
        contract_fn = core["main_trigger_contract"] if source == "MAIN" else core["pump_trigger_contract"]
        trigger = _trigger_contract_scan(
            frame=frame,
            candidate_at=ctx["candidate_at_dt"],
            wait_until=ctx["candidate_at_dt"] + timedelta(hours=trigger_wait_hours),
            record=amap(ctx.get("record_for_contract")),
            contract_fn=contract_fn,
        )
        old_invalid = fnum(amap(ctx.get("audit")).get("structural_invalid")) or fnum(amap(ctx.get("snapshot")).get("structural_invalid"))
        old_touch = {"touched": False, "reason": "TRIGGER_NOT_CONFIRMED"}
        geometry = None
        if trigger.get("state") == "TRIGGER_CONFIRMED":
            trigger_at = parse_ts(trigger.get("trigger_at"))
            if trigger_at is not None:
                old_touch = _old_invalidation_touch(frame, ctx["candidate_at_dt"], trigger_at, old_invalid)
            try:
                geometry = build_trigger_time_geometry(
                    client=client,
                    symbol=symbol,
                    trigger=trigger,
                    trigger_interval=interval,
                    mode=mode,
                    source=source,
                    original_record=amap(ctx.get("record")),
                    candidate_snapshot=amap(ctx.get("snapshot")),
                    core=core,
                )
            except Exception as exc:
                geometry = {"state": "GEOMETRY_ERROR", "reason": f"{type(exc).__name__}:{exc}"}
        rows.append({**base, "trigger": trigger, "old_candidate_invalidation": old_touch, "trigger_time_geometry": geometry})

    # Earliest trigger-time research READY per macro episode.
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = str(row.get("macro_episode_id") or f"{row.get('symbol')}:{row.get('candidate_at')}")
        grouped[key].append(row)
    episode_ready: list[dict[str, Any]] = []
    for key, group in grouped.items():
        group.sort(key=lambda r: parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
        ready = next((r for r in group if amap(amap(r.get("trigger_time_geometry")).get("plan")).get("state") == "COUNTERFACTUAL_READY"), None)
        if ready:
            episode_ready.append(ready)

    replay_rows: list[dict[str, Any]] = []
    for ready in episode_ready:
        trig = amap(ready.get("trigger")); geom = amap(ready.get("trigger_time_geometry")); plan = amap(geom.get("plan"))
        at = parse_ts(trig.get("trigger_at"))
        try:
            replay = v3.ordered_replay(client=client, symbol=str(ready.get("symbol") or ""), signal_at=at, plan=plan, horizon_hours=replay_horizon_hours) if at else {"state": "REPLAY_UNAVAILABLE", "reason": "TRIGGER_TIME_MISSING"}
        except Exception as exc:
            replay = {"state": "REPLAY_UNAVAILABLE", "reason": f"{type(exc).__name__}:{exc}"}
        replay_rows.append({**ready, "ordered_replay": replay})

    trigger_counts = Counter(str(amap(r.get("trigger")).get("state") or "UNKNOWN") for r in rows)
    unsupported_counts = Counter(str(amap(r.get("classification")).get("class") or "UNKNOWN") for r in unsupported_rows)
    geometry_counts = Counter(str(amap(r.get("trigger_time_geometry")).get("state") or "NO_GEOMETRY") for r in rows)
    room_counts = Counter(str(amap(r.get("trigger_time_geometry")).get("room_state") or "NO_GEOMETRY") for r in rows)
    plan_counts = Counter(str(amap(amap(r.get("trigger_time_geometry")).get("plan")).get("state") or "NO_PLAN") for r in rows)
    plan_failure_counts = Counter(f for r in rows for f in alist(amap(amap(r.get("trigger_time_geometry")).get("plan")).get("failures")))
    old_invalid_counts = Counter("OLD_INVALID_TOUCHED" if bool(amap(r.get("old_candidate_invalidation")).get("touched", False)) else "OLD_INVALID_NOT_TOUCHED" for r in rows if amap(r.get("trigger")).get("state") == "TRIGGER_CONFIRMED")
    replay_counts = Counter(str(amap(r.get("ordered_replay")).get("state") or "UNKNOWN") for r in replay_rows)

    tut_candidates = [r for r in rows if r.get("symbol") == "TUTUSDT"]
    tut_candidates.sort(key=lambda r: parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
    tut = next((r for r in replay_rows if r.get("symbol") == "TUTUSDT"), None)
    if tut is None:
        tut = next((r for r in tut_candidates if amap(r.get("trigger")).get("state") == "TRIGGER_CONFIRMED"), None)
    if tut is None and tut_candidates:
        tut = tut_candidates[0]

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
            "supported_or_reconstructable_context_count": len(prepared),
            "unsupported_context_count": len(unsupported_rows),
            "kline_fetch_range_count": len(fetch_ranges),
            "kline_fetch_error_count": len(fetch_errors),
        },
        "unsupported_mode_classification": {
            "class_counts": dict(unsupported_counts),
            "rows": unsupported_rows,
        },
        "trigger_time_reconstruction": {
            "trigger_state_counts": dict(trigger_counts),
            "geometry_state_counts": dict(geometry_counts),
            "room_state_counts": dict(room_counts),
            "plan_state_counts": dict(plan_counts),
            "plan_failure_counts": dict(plan_failure_counts),
            "old_invalidation_counts": dict(old_invalid_counts),
            "rows": rows,
        },
        "ordered_replay": {
            "episode_ready_count": len(episode_ready),
            "state_counts": dict(replay_counts),
            "rows": replay_rows,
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
            "candidate_invalidation_is_diagnostic_only": True,
            "network_data": "BINANCE_PUBLIC_HISTORICAL_ONLY",
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    ins = amap(report.get("input_summary")); uns = amap(report.get("unsupported_mode_classification")); recon = amap(report.get("trigger_time_reconstruction")); replay = amap(report.get("ordered_replay"))
    print("SPOT_CONTINUATION_REARM_RESEARCH_V4")
    print("READ_ONLY=TRUE")
    print("GEOMETRY_POLICY=TRIGGER_TIME_POINT_IN_TIME")
    print("OLD_CANDIDATE_INVALIDATION=DIAGNOSTIC_ONLY_FOR_REARM_RESEARCH")
    print(f"REARM_PRE_READY_CONTEXT_COUNT={ins.get('rearm_pre_ready_context_count', 0)}")
    print(f"SUPPORTED_OR_RECONSTRUCTABLE_CONTEXT_COUNT={ins.get('supported_or_reconstructable_context_count', 0)}")
    print(f"UNSUPPORTED_CONTEXT_COUNT={ins.get('unsupported_context_count', 0)}")
    print(f"KLINE_FETCH_RANGE_COUNT={ins.get('kline_fetch_range_count', 0)}")
    print(f"KLINE_FETCH_ERROR_COUNT={ins.get('kline_fetch_error_count', 0)}")
    print("UNSUPPORTED_MODE_CLASS_COUNTS=" + json.dumps(amap(uns.get("class_counts")), sort_keys=True))
    print("TRIGGER_STATE_COUNTS=" + json.dumps(amap(recon.get("trigger_state_counts")), sort_keys=True))
    print("TRIGGER_TIME_GEOMETRY_STATE_COUNTS=" + json.dumps(amap(recon.get("geometry_state_counts")), sort_keys=True))
    print("TRIGGER_TIME_ROOM_STATE_COUNTS=" + json.dumps(amap(recon.get("room_state_counts")), sort_keys=True))
    print("TRIGGER_TIME_PLAN_STATE_COUNTS=" + json.dumps(amap(recon.get("plan_state_counts")), sort_keys=True))
    print("TRIGGER_TIME_PLAN_FAILURE_COUNTS=" + json.dumps(amap(recon.get("plan_failure_counts")), sort_keys=True))
    print("OLD_INVALIDATION_DIAGNOSTIC_COUNTS=" + json.dumps(amap(recon.get("old_invalidation_counts")), sort_keys=True))
    print(f"COUNTERFACTUAL_READY_EPISODE_COUNT={replay.get('episode_ready_count', 0)}")
    print("ORDERED_REPLAY_COUNTS=" + json.dumps(amap(replay.get("state_counts")), sort_keys=True))
    tut = amap(report.get("tut_positive_control"))
    if tut:
        trig = amap(tut.get("trigger")); geom = amap(tut.get("trigger_time_geometry")); plan = amap(geom.get("plan")); local = amap(geom.get("fresh_local_reference")); snr = amap(geom.get("support_resistance")); old = amap(tut.get("old_candidate_invalidation")); replay_row = amap(tut.get("ordered_replay"))
        print("TUT_V4_POSITIVE_CONTROL=FOUND")
        print(f"TUT_V4_MODE={tut.get('mode')}")
        print(f"TUT_V4_TRIGGER_STATE={trig.get('state')}")
        print(f"TUT_V4_TRIGGER_AT={trig.get('trigger_at')}")
        print(f"TUT_V4_TRIGGER_TF={tut.get('trigger_interval')}")
        print(f"TUT_V4_TRIGGER_REASON={trig.get('reason')}")
        print(f"TUT_V4_ENTRY={plan.get('entry_reference')}")
        print(f"TUT_V4_FRESH_LOCAL_REFERENCE={local.get('reference')}")
        print(f"TUT_V4_FRESH_LOCAL_REFERENCE_SOURCE={local.get('source')}")
        print(f"TUT_V4_LEGACY_LOCAL_REFERENCE={local.get('legacy_reference')}")
        print(f"TUT_V4_REFERENCE_SHIFT_PCT={local.get('reference_shift_pct')}")
        print(f"TUT_V4_FRESH_LOCAL_CHASE_PCT={geom.get('fresh_local_chase_pct')}")
        print(f"TUT_V4_FRESH_INVALID={plan.get('invalid_below')}")
        print(f"TUT_V4_FRESH_RISK_PCT={plan.get('risk_pct')}")
        print(f"TUT_V4_ROOM_STATE={geom.get('room_state')}")
        print(f"TUT_V4_ROOM_PCT={snr.get('nearest_resistance_room_pct')}")
        print(f"TUT_V4_SMC_DIRECTION_PASS={geom.get('smc_direction_pass')}")
        print(f"TUT_V4_OLD_INVALID_TOUCHED={old.get('touched')}")
        print(f"TUT_V4_PLAN_STATE={plan.get('state')}")
        print("TUT_V4_PLAN_FAILURES=" + ",".join(alist(plan.get("failures"))))
        print(f"TUT_V4_TP1={plan.get('tp1')}")
        print(f"TUT_V4_RR_TP1={plan.get('rr_tp1')}")
        print(f"TUT_V4_ORDERED_OUTCOME={replay_row.get('state')}")
        print(f"TUT_V4_OUTCOME_RESOLUTION={replay_row.get('resolution')}")
    print("READY_CREATION_CHANGED=NO")
    print("CORE_THRESHOLDS_CHANGED=NO")
    print("EXECUTOR_CHANGED=NO")


def parse_symbols(raw: str) -> set[str]:
    return v1.parse_symbols(raw)


def main() -> int:
    parser = argparse.ArgumentParser(description="Research-only continuation re-arm trigger-time geometry reconstruction V4")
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
