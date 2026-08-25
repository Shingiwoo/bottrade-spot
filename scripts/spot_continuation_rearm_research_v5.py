#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import gc
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Mapping, Optional

SCHEMA_VERSION = "1.0.1"
MODEL = "SPOT_CONTINUATION_REARM_TRIGGER_LOCAL_STOP_RESEARCH_V5_R1"
LOCAL_STOP_POLICY = "CONFIRMED_POINT_IN_TIME_LOCAL_SWING_SUPPORT"


def _load_dep(filename: str, module_name: str):
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


v4 = _load_dep("spot_continuation_rearm_research_v4.py", "spot_continuation_rearm_research_v4_dep")


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def parse_ts(value: Any) -> Optional[datetime]:
    return v4.parse_ts(value)


def _iso(value: Any) -> Optional[str]:
    return v4._iso(value)


def pct_risk(entry: Optional[float], invalid: Optional[float]) -> Optional[float]:
    if entry is None or invalid is None or entry <= 0 or invalid <= 0 or invalid >= entry:
        return None
    return (entry - invalid) / entry * 100.0


def confirmed_swing_lows(frame: Any, *, left: int, right: int) -> list[dict[str, Any]]:
    """Closed-candle confirmed pivot lows. No right-side future bars are used."""
    if frame is None or getattr(frame, "empty", True):
        return []
    if not {"low", "close"}.issubset(set(frame.columns)):
        return []

    data = frame.copy().reset_index(drop=True)
    lows = data["low"].astype(float).tolist()
    out: list[dict[str, Any]] = []

    if len(lows) < left + right + 1:
        return out

    pivot_indexes: list[int] = []

    for idx in range(left, len(data) - right):
        window = lows[idx - left : idx + right + 1]
        current = float(lows[idx])

        if (
            current != min(window)
            or
            sum(
                1
                for x in window
                if float(x) == current
            )
            != 1
        ):
            continue

        pivot_indexes.append(idx)

    if not pivot_indexes:
        return out

    time_col = (
        "close_time"
        if "close_time" in data.columns
        else "open_time"
    )

    time_values = data[time_col].tolist()

    earliest_post_start = (
        pivot_indexes[0]
        + right
        + 1
    )

    suffix_min = [
        float("inf")
    ] * (len(data) + 1)

    if earliest_post_start < len(data):

        post_closes = (
            data["close"]
            .iloc[earliest_post_start:]
            .astype(float)
            .tolist()
        )

        running_min = float("inf")

        for offset in range(
            len(post_closes) - 1,
            -1,
            -1,
        ):
            value = float(
                post_closes[offset]
            )

            # Preserve original pandas comparison semantics:
            # NaN < current evaluates False.
            if (
                value == value
                and value < running_min
            ):
                running_min = value

            suffix_min[
                earliest_post_start
                + offset
            ] = running_min

    for idx in pivot_indexes:

        current = float(lows[idx])
        confirmed_idx = idx + right

        close_broken = bool(
            suffix_min[
                confirmed_idx + 1
            ]
            < current
        )

        out.append(
            {
                "pivot_index":
                    idx,

                "confirmed_index":
                    confirmed_idx,

                "price":
                    current,

                "pivot_at":
                    _iso(
                        time_values[idx]
                    ),

                "confirmed_at":
                    _iso(
                        time_values[
                            confirmed_idx
                        ]
                    ),

                "close_broken_after_confirmation":
                    close_broken,

                "bars_since_confirmation":
                    (
                        len(data)
                        - 1
                        - confirmed_idx
                    ),
            }
        )

    return out



def _atr_value(frame: Any, calc_atr: Any, period: int = 14) -> Optional[float]:
    if frame is None or getattr(frame, "empty", True):
        return None
    try:
        value = calc_atr(frame, period=period)
    except TypeError:
        value = calc_atr(frame, period)
    return fnum(value)


def _stop_buffer(
    *,
    mode: str,
    pivot_price: float,
    atr: float,
    config: Mapping[str, Any],
) -> tuple[float, str]:
    if mode == "PRE_PUMP_STRUCTURE_ARMED":
        atr_mult = float(config.get("PRE_PUMP_MIN_STOP_ATR_MULT", 0.35))
        pct_min = float(config.get("PRE_PUMP_MIN_STOP_FROM_ENTRY_LOW_PCT", 0.20)) / 100.0
        buffer = max(atr * atr_mult, pivot_price * pct_min)
        return buffer, "PRE_PUMP_ATR_OR_MIN_PCT_BUFFER_NO_HISTORICAL_SPREAD"
    atr_mult = float(config.get("CONTINUATION_LOCAL_ATR_MULT", 0.75))
    return atr * atr_mult, "CONTINUATION_LOCAL_ATR_BUFFER"


def local_stop_candidates(
    *,
    frames: Mapping[str, Any],
    entry: float,
    mode: str,
    config: Mapping[str, Any],
    calc_atr: Any,
) -> list[dict[str, Any]]:
    """Build research-only local structural stops from confirmed 5m/15m swing lows."""
    result: list[dict[str, Any]] = []
    settings = [
        (
            "15m",
            int(config.get("SMC_SETUP_PIVOT_LEFT", 3)),
            int(config.get("SMC_SETUP_PIVOT_RIGHT", 2)),
            2,
        ),
        (
            "5m",
            int(config.get("SMC_INTERNAL_PIVOT_LEFT", 2)),
            int(config.get("SMC_INTERNAL_PIVOT_RIGHT", 2)),
            1,
        ),
    ]
    for tf, left, right, priority in settings:
        frame = frames.get(tf)
        atr = _atr_value(frame, calc_atr)
        if atr is None or atr <= 0:
            continue
        swings = confirmed_swing_lows(frame, left=left, right=right)
        for swing in reversed(swings):
            price = fnum(swing.get("price"))
            if price is None or not (0 < price < entry):
                continue
            if bool(swing.get("close_broken_after_confirmation", False)):
                continue
            buffer, buffer_policy = _stop_buffer(
                mode=mode,
                pivot_price=price,
                atr=atr,
                config=config,
            )
            invalid = price - buffer
            if not (0 < invalid < entry):
                continue
            result.append(
                {
                    "timeframe": tf,
                    "priority": priority,
                    "source": f"{tf.upper()}_CONFIRMED_SWING_LOW",
                    "pivot_price": round(price, 10),
                    "pivot_at": swing.get("pivot_at"),
                    "confirmed_at": swing.get("confirmed_at"),
                    "bars_since_confirmation": swing.get("bars_since_confirmation"),
                    "atr": round(atr, 10),
                    "buffer": round(buffer, 10),
                    "buffer_policy": buffer_policy,
                    "invalid": round(invalid, 10),
                    "risk_pct": round(pct_risk(entry, invalid) or 0.0, 6),
                    "closed_candle_only": True,
                    "support_unbroken_by_close": True,
                    "historical_spread_buffer_reconstructed": False,
                }
            )
            # Only the latest still-valid confirmed swing on each timeframe is used.
            break
    return result


def mode_risk_cap(mode: str, source: str, config: Mapping[str, Any]) -> Optional[float]:
    if source.upper() != "MAIN":
        return None
    return fnum(amap(config.get("MAIN_MODE_RISK_MAX_PCT")).get(mode))


def choose_local_stop(
    candidates: list[dict[str, Any]],
    *,
    entry: float,
    mode: str,
    source: str,
    config: Mapping[str, Any],
) -> dict[str, Any]:
    """Prefer 15m structure; 5m may salvage only when the higher-TF stop breaches the mode cap."""
    cap = mode_risk_cap(mode, source, config)
    enriched: list[dict[str, Any]] = []
    for item in candidates:
        row = dict(item)
        risk = fnum(row.get("risk_pct"))
        row["mode_risk_cap_pct"] = cap
        row["within_mode_risk_cap"] = bool(risk is not None and (cap is None or risk <= cap + 1e-9))
        enriched.append(row)

    eligible = [x for x in enriched if bool(x.get("within_mode_risk_cap"))]
    eligible.sort(key=lambda x: (-int(x.get("priority", 0)), -float(x.get("invalid", 0.0))))
    selected = eligible[0] if eligible else None
    return {
        "candidates": enriched,
        "selected": selected,
        "state": "LOCAL_STOP_SELECTED" if selected else ("LOCAL_STOP_OUTSIDE_RISK_CAP" if enriched else "LOCAL_STOP_EVIDENCE_UNAVAILABLE"),
        "selection_policy": "PREFER_15M_THEN_5M_IF_WITHIN_UNCHANGED_MODE_RISK_CAP",
        "mode_risk_cap_pct": cap,
    }


def _market_freshness_pass(geometry: Mapping[str, Any]) -> bool:
    return bool(
        amap(geometry.get("trigger_frame_freshness")).get("passed", False)
        and amap(geometry.get("setup_frame_freshness")).get("passed", False)
    )


def build_local_stop_plan(
    *,
    row: Mapping[str, Any],
    selected: Mapping[str, Any],
    config: Mapping[str, Any],
) -> dict[str, Any]:
    geometry = amap(row.get("trigger_time_geometry"))
    local = amap(geometry.get("fresh_local_reference"))
    mode = str(row.get("mode") or "")
    source = str(row.get("source_lane") or "MAIN")
    entry = fnum(geometry.get("entry")) or fnum(amap(row.get("trigger")).get("trigger_price"))
    invalid = fnum(selected.get("invalid"))
    chase_limit = fnum(geometry.get("fresh_chase_limit_pct"))
    plan = v4.v3.build_research_plan(
        entry=entry,
        invalid=invalid,
        mode=mode,
        source=source,
        config=config,
        local_reference=fnum(local.get("reference")),
        local_max_chase_pct=chase_limit,
        room_state=str(geometry.get("room_state") or "FAIL"),
        support_mature=True,
        smc_direction_pass=bool(geometry.get("smc_direction_pass", False)),
        market_guard_pass=bool(geometry.get("market_guard_pass", False)),
        market_freshness_pass=_market_freshness_pass(geometry),
    )
    plan = dict(plan)
    plan["research_support_policy"] = LOCAL_STOP_POLICY
    plan["local_stop_source"] = selected.get("source")
    plan["historical_spread_buffer_reconstructed"] = False
    plan["state"] = "LOCAL_STOP_RESEARCH_READY" if plan.get("state") == "COUNTERFACTUAL_READY" else "LOCAL_STOP_RESEARCH_NOT_READY"
    return plan


def _fetch_local_frames(client: Any, symbol: str, trigger_at: datetime) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    import pandas as pd

    frames: dict[str, Any] = {}
    errors: list[dict[str, Any]] = []
    for tf, limit in (("5m", 180), ("15m", 180)):
        try:
            frames[tf] = client.get_klines(symbol, tf, limit, as_of=pd.Timestamp(trigger_at))
        except Exception as exc:
            errors.append({"symbol": symbol, "timeframe": tf, "error": f"{type(exc).__name__}:{exc}"})
    return frames, errors


def _latest_v4_report(target: Path, explicit: str = "") -> Path:
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = (target / path).resolve()
        if not path.is_file():
            raise RuntimeError(f"V4_REPORT_NOT_FOUND:{path}")
        return path
    root = target / "research" / "continuation_rearm_v4"
    candidates = sorted(root.glob("report_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise RuntimeError(f"V4_REPORT_NOT_FOUND:{root}")
    return candidates[0]


def _load_v4_report(path: Path) -> dict[str, Any]:
    # json.load(file) avoids creating a second full-size UTF-8 string via read_text().
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise RuntimeError("V4_REPORT_INVALID_ROOT")
    model = str(payload.get("model") or "")
    if "V4" not in model:
        raise RuntimeError(f"V4_REPORT_MODEL_MISMATCH:{model}")
    return payload


def _compact_v4_row(row: Mapping[str, Any]) -> dict[str, Any]:
    """Keep only V5 inputs; discard heavy S/R zones, SMC internals and parent audit trees."""
    trigger = dict(amap(row.get("trigger")))
    geometry = amap(row.get("trigger_time_geometry"))
    compact_geometry = {
        "state": geometry.get("state"),
        "entry": geometry.get("entry"),
        "fresh_structural_invalid": geometry.get("fresh_structural_invalid"),
        "fresh_local_reference": dict(amap(geometry.get("fresh_local_reference"))),
        "fresh_chase_limit_pct": geometry.get("fresh_chase_limit_pct"),
        "fresh_local_chase_pct": geometry.get("fresh_local_chase_pct"),
        "room_state": geometry.get("room_state"),
        "smc_direction_pass": geometry.get("smc_direction_pass"),
        "market_guard_pass": geometry.get("market_guard_pass"),
        "trigger_frame_freshness": dict(amap(geometry.get("trigger_frame_freshness"))),
        "setup_frame_freshness": dict(amap(geometry.get("setup_frame_freshness"))),
        "plan": dict(amap(geometry.get("plan"))),
    }
    return {
        "symbol": row.get("symbol"),
        "macro_episode_id": row.get("macro_episode_id"),
        "candidate_at": row.get("candidate_at"),
        "candidate_price": row.get("candidate_price"),
        "source_lane": row.get("source_lane"),
        "mode": row.get("mode"),
        "trigger_interval": row.get("trigger_interval"),
        "trigger": trigger,
        "trigger_time_geometry": compact_geometry,
    }


def _clear_client_kline_cache(client: Any) -> None:
    cache = getattr(client, "_kline_cache", None)
    if isinstance(cache, dict):
        cache.clear()


def build_report(
    target: Path,
    symbols: set[str],
    macro_gap_hours: float,
    trigger_wait_hours: float,
    replay_horizon_hours: float,
    v4_report_path: str = "",
) -> dict[str, Any]:
    # R1 deliberately consumes the already-persisted V4 artifact instead of
    # recursively running V1->V4 again. The recursive path caused avoidable
    # peak RSS and was killed by the VPS OOM killer after all tests passed.
    persisted_v4 = _latest_v4_report(target, v4_report_path)
    v4_report_bytes = persisted_v4.stat().st_size
    v4_report = _load_v4_report(persisted_v4)
    recon = amap(v4_report.get("trigger_time_reconstruction"))
    source_rows = [
        _compact_v4_row(r)
        for r in alist(recon.get("rows"))
        if isinstance(r, Mapping)
        and amap(r.get("trigger")).get("state") == "TRIGGER_CONFIRMED"
        and (not symbols or str(r.get("symbol") or "").upper() in symbols)
    ]
    # Release the large persisted V4 object before importing core/pandas and
    # fetching any historical frames.
    del v4_report
    gc.collect()

    core = v4._load_core(target)
    root = str(target.resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from screener_v33.indicators import calc_atr  # type: ignore

    client = core["BinancePublicClient"]()
    config = core["CONFIG"]
    frame_errors: list[dict[str, Any]] = []
    local_frame_set_count = 0
    rows: list[dict[str, Any]] = []

    for row in source_rows:
        symbol = str(row.get("symbol") or "")
        trigger = amap(row.get("trigger"))
        trigger_at = parse_ts(trigger.get("trigger_at"))
        geometry = amap(row.get("trigger_time_geometry"))
        entry = fnum(geometry.get("entry")) or fnum(trigger.get("trigger_price"))
        if not symbol or trigger_at is None or entry is None:
            rows.append({**row, "local_stop_audit": {"state": "LOCAL_STOP_AUDIT_UNAVAILABLE", "reason": "TRIGGER_CONTEXT_MISSING"}})
            continue

        frames, errors = _fetch_local_frames(client, symbol, trigger_at)
        local_frame_set_count += 1
        frame_errors.extend(errors)
        candidates = local_stop_candidates(
            frames=frames,
            entry=entry,
            mode=str(row.get("mode") or ""),
            config=config,
            calc_atr=calc_atr,
        )
        choice = choose_local_stop(
            candidates,
            entry=entry,
            mode=str(row.get("mode") or ""),
            source=str(row.get("source_lane") or "MAIN"),
            config=config,
        )
        selected = amap(choice.get("selected"))
        plan = build_local_stop_plan(row=row, selected=selected, config=config) if selected else None

        baseline_plan = amap(geometry.get("plan"))
        audit = {
            "state": choice.get("state"),
            "policy": LOCAL_STOP_POLICY,
            "baseline_invalid": geometry.get("fresh_structural_invalid"),
            "baseline_risk_pct": baseline_plan.get("risk_pct"),
            "baseline_plan_state": baseline_plan.get("state"),
            "baseline_plan_failures": baseline_plan.get("failures"),
            "choice": choice,
            "local_stop_plan": plan,
            "spread_buffer_caveat": "Historical executable spread was not reconstructed; PRE_PUMP local stop uses ATR/minimum-percent buffer only and remains research-only.",
        }
        rows.append({**row, "local_stop_audit": audit})

        # Frames are point-in-time scratch data. Keep neither local references
        # nor BinancePublicClient's kline cache alive across candidates.
        frames.clear()
        _clear_client_kline_cache(client)
        gc.collect()

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = str(row.get("macro_episode_id") or f"{row.get('symbol')}:{row.get('candidate_at')}")
        grouped[key].append(row)
    episode_ready: list[dict[str, Any]] = []
    for group in grouped.values():
        group.sort(key=lambda r: parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
        ready = next(
            (r for r in group if amap(amap(r.get("local_stop_audit")).get("local_stop_plan")).get("state") == "LOCAL_STOP_RESEARCH_READY"),
            None,
        )
        if ready:
            episode_ready.append(ready)

    replay_rows: list[dict[str, Any]] = []
    for ready in episode_ready:
        trigger = amap(ready.get("trigger"))
        at = parse_ts(trigger.get("trigger_at"))
        plan = amap(amap(ready.get("local_stop_audit")).get("local_stop_plan"))
        try:
            replay = (
                v4.v3.ordered_replay(
                    client=client,
                    symbol=str(ready.get("symbol") or ""),
                    signal_at=at,
                    plan=plan,
                    horizon_hours=replay_horizon_hours,
                )
                if at
                else {"state": "REPLAY_UNAVAILABLE", "reason": "TRIGGER_TIME_MISSING"}
            )
        except Exception as exc:
            replay = {"state": "REPLAY_UNAVAILABLE", "reason": f"{type(exc).__name__}:{exc}"}
        replay_rows.append({**ready, "local_stop_ordered_replay": replay})
        _clear_client_kline_cache(client)
        gc.collect()

    state_counts = Counter(str(amap(r.get("local_stop_audit")).get("state") or "UNKNOWN") for r in rows)
    plan_counts = Counter(str(amap(amap(r.get("local_stop_audit")).get("local_stop_plan")).get("state") or "NO_PLAN") for r in rows)
    failure_counts = Counter(
        str(f)
        for r in rows
        for f in alist(amap(amap(r.get("local_stop_audit")).get("local_stop_plan")).get("failures"))
    )
    stop_source_counts = Counter(
        str(amap(amap(amap(r.get("local_stop_audit")).get("choice")).get("selected")).get("source") or "NONE")
        for r in rows
    )
    replay_counts = Counter(str(amap(r.get("local_stop_ordered_replay")).get("state") or "UNKNOWN") for r in replay_rows)
    baseline_risk_blocked = sum(
        1 for r in rows
        if "MODE_RISK_CAP_EXCEEDED" in alist(amap(amap(r.get("trigger_time_geometry")).get("plan")).get("failures"))
    )
    rescued_risk = sum(
        1 for r in rows
        if "MODE_RISK_CAP_EXCEEDED" in alist(amap(amap(r.get("trigger_time_geometry")).get("plan")).get("failures"))
        and amap(amap(r.get("local_stop_audit")).get("local_stop_plan")).get("state") == "LOCAL_STOP_RESEARCH_READY"
    )

    tut_rows = [r for r in rows if r.get("symbol") == "TUTUSDT"]
    tut_rows.sort(key=lambda r: parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
    tut = next((r for r in replay_rows if r.get("symbol") == "TUTUSDT"), None)
    if tut is None and tut_rows:
        tut = tut_rows[0]

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "target": str(target),
        "parameters": {
            "macro_gap_hours": macro_gap_hours,
            "trigger_wait_hours": trigger_wait_hours,
            "replay_horizon_hours": replay_horizon_hours,
        },
        "input_summary": {
            "v4_persisted_report": str(persisted_v4),
            "v4_persisted_report_bytes": v4_report_bytes,
            "v4_recomputed": False,
            "v4_trigger_confirmed_context_count": len(source_rows),
            "baseline_mode_risk_cap_exceeded_count": baseline_risk_blocked,
            "trigger_time_local_frame_set_count": local_frame_set_count,
            "trigger_time_local_frame_error_count": len(frame_errors),
        },
        "local_structural_stop_audit": {
            "policy": LOCAL_STOP_POLICY,
            "state_counts": dict(state_counts),
            "plan_state_counts": dict(plan_counts),
            "plan_failure_counts": dict(failure_counts),
            "selected_stop_source_counts": dict(stop_source_counts),
            "baseline_risk_block_rescued_to_research_ready_count": rescued_risk,
            "rows": rows,
        },
        "ordered_replay": {
            "episode_ready_count": len(episode_ready),
            "state_counts": dict(replay_counts),
            "rows": replay_rows,
        },
        "tut_positive_control": tut,
        "frame_errors": frame_errors,
        "safety": {
            "core_strategy_changed": False,
            "core_thresholds_changed": False,
            "risk_caps_changed": False,
            "room_threshold_changed": False,
            "ready_creation_changed": False,
            "executor_changed": False,
            "telegram_state_touched": False,
            "lifecycle_state_touched": False,
            "historical_spread_buffer_reconstructed": False,
            "network_data": "BINANCE_PUBLIC_HISTORICAL_ONLY",
            "memory_policy": "PERSISTED_V4_INPUT_COMPACT_ROWS_STREAMED_LOCAL_FRAMES",
        },
    }

def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("input_summary"))
    audit = amap(report.get("local_structural_stop_audit"))
    replay = amap(report.get("ordered_replay"))
    print("SPOT_CONTINUATION_REARM_RESEARCH_V5")
    print("READ_ONLY=TRUE")
    print(f"LOCAL_STOP_POLICY={LOCAL_STOP_POLICY}")
    print("RISK_CAP_POLICY=UNCHANGED")
    print("HISTORICAL_SPREAD_BUFFER_RECONSTRUCTED=NO")
    print("MEMORY_POLICY=PERSISTED_V4_INPUT_COMPACT_ROWS_STREAMED_LOCAL_FRAMES")
    print(f"V4_RECOMPUTED={str(bool(summary.get('v4_recomputed', False))).upper()}")
    print(f"V4_PERSISTED_REPORT={summary.get('v4_persisted_report')}")
    print(f"V4_PERSISTED_REPORT_BYTES={summary.get('v4_persisted_report_bytes', 0)}")
    print(f"V4_TRIGGER_CONFIRMED_CONTEXT_COUNT={summary.get('v4_trigger_confirmed_context_count', 0)}")
    print(f"BASELINE_MODE_RISK_CAP_EXCEEDED_COUNT={summary.get('baseline_mode_risk_cap_exceeded_count', 0)}")
    print(f"LOCAL_FRAME_SET_COUNT={summary.get('trigger_time_local_frame_set_count', 0)}")
    print(f"LOCAL_FRAME_ERROR_COUNT={summary.get('trigger_time_local_frame_error_count', 0)}")
    print("LOCAL_STOP_STATE_COUNTS=" + json.dumps(amap(audit.get("state_counts")), sort_keys=True))
    print("LOCAL_STOP_PLAN_STATE_COUNTS=" + json.dumps(amap(audit.get("plan_state_counts")), sort_keys=True))
    print("LOCAL_STOP_PLAN_FAILURE_COUNTS=" + json.dumps(amap(audit.get("plan_failure_counts")), sort_keys=True))
    print("LOCAL_STOP_SOURCE_COUNTS=" + json.dumps(amap(audit.get("selected_stop_source_counts")), sort_keys=True))
    print(f"BASELINE_RISK_BLOCK_RESCUED_TO_RESEARCH_READY_COUNT={audit.get('baseline_risk_block_rescued_to_research_ready_count', 0)}")
    print(f"LOCAL_STOP_READY_EPISODE_COUNT={replay.get('episode_ready_count', 0)}")
    print("LOCAL_STOP_ORDERED_REPLAY_COUNTS=" + json.dumps(amap(replay.get("state_counts")), sort_keys=True))

    tut = amap(report.get("tut_positive_control"))
    if tut:
        trigger = amap(tut.get("trigger"))
        geometry = amap(tut.get("trigger_time_geometry"))
        baseline = amap(geometry.get("plan"))
        local_audit = amap(tut.get("local_stop_audit"))
        choice = amap(local_audit.get("choice"))
        selected = amap(choice.get("selected"))
        plan = amap(local_audit.get("local_stop_plan"))
        replay_row = amap(tut.get("local_stop_ordered_replay"))
        print("TUT_V5_POSITIVE_CONTROL=FOUND")
        print(f"TUT_V5_TRIGGER_AT={trigger.get('trigger_at')}")
        print(f"TUT_V5_ENTRY={geometry.get('entry')}")
        print(f"TUT_V5_BASELINE_INVALID={geometry.get('fresh_structural_invalid')}")
        print(f"TUT_V5_BASELINE_RISK_PCT={baseline.get('risk_pct')}")
        print(f"TUT_V5_LOCAL_STOP_STATE={choice.get('state')}")
        print(f"TUT_V5_LOCAL_STOP_SOURCE={selected.get('source')}")
        print(f"TUT_V5_LOCAL_SWING_PRICE={selected.get('pivot_price')}")
        print(f"TUT_V5_LOCAL_SWING_CONFIRMED_AT={selected.get('confirmed_at')}")
        print(f"TUT_V5_LOCAL_STOP_BUFFER={selected.get('buffer')}")
        print(f"TUT_V5_LOCAL_INVALID={selected.get('invalid')}")
        print(f"TUT_V5_LOCAL_RISK_PCT={selected.get('risk_pct')}")
        print(f"TUT_V5_PLAN_STATE={plan.get('state')}")
        print("TUT_V5_PLAN_FAILURES=" + ",".join(str(x) for x in alist(plan.get("failures"))))
        print(f"TUT_V5_TP1={plan.get('tp1')}")
        print(f"TUT_V5_RR_TP1={plan.get('rr_tp1')}")
        print(f"TUT_V5_ORDERED_OUTCOME={replay_row.get('state')}")
        print(f"TUT_V5_OUTCOME_RESOLUTION={replay_row.get('resolution')}")
        print(f"TUT_V5_FILL_AT={replay_row.get('fill_at')}")
        print(f"TUT_V5_FILL_PRICE_PROXY={replay_row.get('fill_price_proxy')}")
    else:
        print("TUT_V5_POSITIVE_CONTROL=NOT_FOUND")


def parse_symbols(raw: str) -> set[str]:
    return {x.strip().upper() for x in raw.split(",") if x.strip()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Research-only trigger-local structural stop audit V5")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--symbols", default="")
    parser.add_argument("--macro-gap-hours", type=float, default=12.0)
    parser.add_argument("--trigger-wait-hours", type=float, default=6.0)
    parser.add_argument("--replay-horizon-hours", type=float, default=48.0)
    parser.add_argument("--json-out", default="")
    parser.add_argument("--v4-report", default="")
    args = parser.parse_args()
    report = build_report(
        Path(args.target),
        parse_symbols(args.symbols),
        args.macro_gap_hours,
        args.trigger_wait_hours,
        args.replay_horizon_hours,
        args.v4_report,
    )
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
