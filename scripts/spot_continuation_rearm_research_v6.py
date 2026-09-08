#!/usr/bin/env python3
from __future__ import annotations

"""Research-only multi-generation continuation re-arm replay V6.

V6 starts from the persisted V5 audit and asks a narrower question than a
production strategy change: after an initial trigger was correctly rejected,
did a later, *fresh* continuation generation become structurally executable
under the unchanged Spot risk/room/chase/SMC contracts?

The script is intentionally read-only.  It does not mutate scanner state,
READY lifecycle, Telegram delivery, paper execution, or the 168h acceptance
run.  Historical book spread / exchange-status executability cannot be
reconstructed exactly, so V6 reports strategy executability separately from
full live-book executability.
"""

import argparse
import gc
import hashlib
import importlib.util
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Mapping, Optional

SCHEMA_VERSION = "1.0.0"
MODEL = "SPOT_CONTINUATION_EXECUTION_REARM_REPLAY_V6"
SUPPORT_POLICY = "TRIGGER_TIME_ACCEPTED_EXECUTION_SUPPORT_HIERARCHY_V1"
GENERATION_POLICY = "POINT_IN_TIME_BOS_HL_EMA_ACCEPTANCE_REARM_V1"
EXECUTABILITY_POLICY = "STRATEGY_READY_SEPARATE_FROM_LIVE_BOOK_EXACTNESS_V1"

SUPPORT_PRIORITY = {
    "ACCEPTED_ROLE_REVERSAL_SUPPORT": 70,
    "ACCEPTED_RETEST_SUPPORT": 60,
    "CONFIRMED_HIGHER_LOW_15M": 55,
    "CONFIRMED_HIGHER_LOW_5M": 50,
    "EMA13_15M_ACCEPTED_SUPPORT": 45,
    "EMA21_15M_ACCEPTED_SUPPORT": 40,
    "CONFIRMED_SWING_LOW_15M": 30,
    "CONFIRMED_SWING_LOW_5M": 20,
}


def _load_dep(filename: str, module_name: str):
    path = Path(__file__).resolve().parent / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{filename}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


v5 = _load_dep(
    "spot_continuation_rearm_research_v5.py",
    "spot_continuation_rearm_research_v5_dep_v6",
)


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def parse_ts(value: Any) -> Optional[datetime]:
    return v5.parse_ts(value)


def iso(value: Any) -> Optional[str]:
    return v5._iso(value)


def stable_id(prefix: str, *parts: Any, size: int = 20) -> str:
    payload = "|".join(str(part) for part in parts).encode("utf-8")
    return f"{prefix}-{hashlib.sha256(payload).hexdigest()[:size]}"


def pct_risk(entry: Optional[float], invalid: Optional[float]) -> Optional[float]:
    if entry is None or invalid is None or not (0 < invalid < entry):
        return None
    return (entry - invalid) / entry * 100.0


def _latest_v5_report(target: Path, explicit: str = "") -> Path:
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = (target / path).resolve()
        if not path.is_file():
            raise RuntimeError(f"V5_REPORT_NOT_FOUND:{path}")
        return path
    root = target / "research" / "continuation_rearm_v5"
    candidates = sorted(root.glob("report_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise RuntimeError(f"V5_REPORT_NOT_FOUND:{root}")
    return candidates[0]


def _load_v5_report(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise RuntimeError("V5_REPORT_INVALID_ROOT")
    model = str(payload.get("model") or "")
    if "V5" not in model:
        raise RuntimeError(f"V5_REPORT_MODEL_MISMATCH:{model}")
    return payload


def _compact_baseline(row: Mapping[str, Any]) -> dict[str, Any]:
    geometry = amap(row.get("trigger_time_geometry"))
    trigger = amap(row.get("trigger"))
    local = amap(row.get("local_stop_audit"))
    return {
        "symbol": str(row.get("symbol") or ""),
        "macro_episode_id": str(row.get("macro_episode_id") or ""),
        "candidate_at": row.get("candidate_at"),
        "source_lane": str(row.get("source_lane") or "MAIN"),
        "mode": str(row.get("mode") or "PRE_PUMP_STRUCTURE_ARMED"),
        "trigger_interval": str(row.get("trigger_interval") or "5m"),
        "trigger": dict(trigger),
        "baseline_entry": geometry.get("entry") or trigger.get("trigger_price"),
        "baseline_invalid": geometry.get("fresh_structural_invalid"),
        "baseline_room_state": geometry.get("room_state"),
        "baseline_smc_direction_pass": geometry.get("smc_direction_pass"),
        "baseline_local_chase_pct": geometry.get("fresh_local_chase_pct"),
        "baseline_plan": dict(amap(geometry.get("plan"))),
        "v5_local_stop_state": local.get("state"),
    }


def _earliest_baseline_by_macro(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        macro = str(row.get("macro_episode_id") or f"{row.get('symbol')}:{row.get('candidate_at')}")
        grouped[macro].append(row)
    out: list[dict[str, Any]] = []
    for macro, group in grouped.items():
        group.sort(key=lambda r: parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC))
        chosen = dict(group[0])
        chosen["macro_episode_id"] = macro
        out.append(chosen)
    out.sort(key=lambda r: (str(r.get("symbol")), parse_ts(amap(r.get("trigger")).get("trigger_at")) or datetime.max.replace(tzinfo=UTC)))
    return out


def _closed(frame: Any, at: Any, *, tail: int = 0):
    import pandas as pd

    if frame is None or getattr(frame, "empty", True):
        return pd.DataFrame()
    stamp = pd.Timestamp(at)
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
    time_col = "close_time" if "close_time" in frame.columns else "open_time"
    out = frame[pd.to_datetime(frame[time_col], utc=True) <= stamp].copy()
    out = out.sort_values(time_col).reset_index(drop=True)
    return out.tail(tail).reset_index(drop=True) if tail else out


def _latest_higher_low(frame: Any, *, left: int, right: int) -> Optional[dict[str, Any]]:
    swings = [
        item for item in v5.confirmed_swing_lows(frame, left=left, right=right)
        if not bool(item.get("close_broken_after_confirmation", False))
    ]
    if len(swings) < 2:
        return None
    previous, latest = swings[-2], swings[-1]
    previous_price = fnum(previous.get("price"))
    latest_price = fnum(latest.get("price"))
    if previous_price is None or latest_price is None or latest_price <= previous_price:
        return None
    return {
        "price": latest_price,
        "pivot_at": latest.get("pivot_at"),
        "confirmed_at": latest.get("confirmed_at"),
        "previous_price": previous_price,
        "higher_low": True,
    }


def _ema_acceptance(frame: Any, period: int, *, hold_bars: int = 3) -> Optional[dict[str, Any]]:
    import pandas as pd

    if frame is None or getattr(frame, "empty", True) or len(frame) < period + hold_bars + 2:
        return None
    close = pd.to_numeric(frame["close"], errors="coerce")
    ema = close.ewm(span=period, min_periods=period, adjust=False).mean()
    if ema.tail(hold_bars + 2).isna().any():
        return None
    latest_ema = float(ema.iloc[-1])
    rising = bool(float(ema.iloc[-1]) > float(ema.iloc[-3]))
    hold = bool((close.tail(hold_bars).to_numpy(float) > ema.tail(hold_bars).to_numpy(float)).all())
    if not (rising and hold):
        return None
    return {
        "period": period,
        "price": latest_ema,
        "rising": rising,
        "hold_bars": hold_bars,
        "hold_pass": hold,
        "accepted": True,
    }


def _volume_acceleration(frame: Any, lookback: int) -> Optional[float]:
    import pandas as pd

    if frame is None or getattr(frame, "empty", True) or len(frame) < lookback + 1:
        return None
    volume = pd.to_numeric(frame["volume"], errors="coerce").fillna(0.0)
    baseline = float(volume.iloc[-(lookback + 1):-1].mean())
    if baseline <= 0:
        return None
    return float(volume.iloc[-1]) / baseline


def detect_generation_triggers(
    frame5: Any,
    frame15: Any,
    *,
    start_at: datetime,
    config: Mapping[str, Any],
    max_generations: int,
) -> list[dict[str, Any]]:
    """Detect fresh closed-candle continuation generations without look-ahead."""
    import pandas as pd

    if frame5 is None or getattr(frame5, "empty", True):
        return []
    data = frame5.copy().sort_values("close_time").reset_index(drop=True)
    close = pd.to_numeric(data["close"], errors="coerce")
    high = pd.to_numeric(data["high"], errors="coerce")
    ema13 = close.ewm(span=13, min_periods=13, adjust=False).mean()
    micro_lookback = int(config.get("PRE_PUMP_TRIGGER_MICRO_LOOKBACK", 5))
    volume_lookback = int(config.get("PRE_PUMP_TRIGGER_VOLUME_LOOKBACK", 8))
    volume_min = float(config.get("PRE_PUMP_TRIGGER_VOLUME_ACCEL_MIN", 1.05))
    chase_limit = float(config.get("PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT", 2.5))
    cooldown = float(config.get("PRE_PUMP_REARM_COOLDOWN_MINUTES", 30.0))
    start = pd.Timestamp(start_at)
    if start.tzinfo is None:
        start = start.tz_localize("UTC")
    else:
        start = start.tz_convert("UTC")

    generations: list[dict[str, Any]] = []
    last_at: Optional[pd.Timestamp] = None
    last_breakout: Optional[float] = None
    for idx in range(max(20, micro_lookback + 3), len(data)):
        at = pd.Timestamp(data.iloc[idx]["close_time"])
        if at <= start:
            continue
        if last_at is not None and (at - last_at).total_seconds() < cooldown * 60.0:
            continue
        prior = data.iloc[max(0, idx - micro_lookback):idx]
        if prior.empty:
            continue
        breakout = float(pd.to_numeric(prior["high"], errors="coerce").max())
        current_close = float(close.iloc[idx])
        previous_close = float(close.iloc[idx - 1])
        if not (math.isfinite(breakout) and current_close > breakout and previous_close <= breakout):
            continue
        if last_breakout is not None and breakout <= last_breakout * (1.0 + 1e-9):
            continue

        hist5 = data.iloc[: idx + 1].copy().reset_index(drop=True)
        hl = _latest_higher_low(
            hist5,
            left=int(config.get("SMC_INTERNAL_PIVOT_LEFT", 2)),
            right=int(config.get("SMC_INTERNAL_PIVOT_RIGHT", 2)),
        )
        ema5_hold = bool(
            pd.notna(ema13.iloc[idx])
            and idx >= 2
            and current_close > float(ema13.iloc[idx])
            and float(ema13.iloc[idx]) > float(ema13.iloc[idx - 2])
            and all(float(close.iloc[j]) > float(ema13.iloc[j]) for j in range(idx - 1, idx + 1))
        )
        hist15 = _closed(frame15, at, tail=80)
        ema15 = _ema_acceptance(hist15, 13, hold_bars=2)
        if ema15 is not None and hist15 is not None and not hist15.empty:
            ema15 = dict(ema15)
            ema15["observed_at"] = iso(hist15.iloc[-1].get("close_time"))
            ema15["timeframe"] = "15m"
        vol_accel = _volume_acceleration(hist5, volume_lookback)
        local_chase = (current_close / breakout - 1.0) * 100.0 if breakout > 0 else None

        structure_valid = bool(hl and ema5_hold and ema15)
        trigger_valid = bool(
            structure_valid
            and vol_accel is not None
            and vol_accel + 1e-12 >= volume_min
            and local_chase is not None
            and local_chase <= chase_limit + 1e-9
        )
        generations.append(
            {
                "trigger_at": at.isoformat(),
                "entry_reference": round(current_close, 10),
                "breakout_level": round(breakout, 10),
                "local_chase_pct": round(local_chase, 6) if local_chase is not None else None,
                "local_chase_limit_pct": chase_limit,
                "volume_accel": round(vol_accel, 6) if vol_accel is not None else None,
                "volume_accel_min": volume_min,
                "higher_low": hl,
                "ema13_5m_hold": ema5_hold,
                "ema13_15m_acceptance": ema15,
                "structure_valid": structure_valid,
                "trigger_valid": trigger_valid,
                "closed_candle_only": True,
                "no_lookahead": True,
            }
        )
        last_at = at
        last_breakout = breakout
        if len(generations) >= max_generations:
            break
    return generations


def _zone_candidates(snr: Mapping[str, Any], entry: float) -> list[dict[str, Any]]:
    result: list[dict[str, Any]] = []
    for tf, payload in amap(snr.get("by_timeframe")).items():
        for zone in alist(amap(payload).get("zones")):
            if not isinstance(zone, Mapping):
                continue
            if str(zone.get("direction")) != "SUPPORT" or str(zone.get("state", "ACTIVE")) != "ACTIVE":
                continue
            if not bool(zone.get("maturity_pass", True)):
                continue
            price = fnum(zone.get("bottom")) or fnum(zone.get("base_price"))
            if price is None or not (0 < price < entry):
                continue
            role_reversal = bool(zone.get("role_reversal")) or "ROLE_REVERSAL" in str(zone.get("method", ""))
            if role_reversal and bool(zone.get("accepted_retest", False)):
                source = "ACCEPTED_ROLE_REVERSAL_SUPPORT"
            elif int(zone.get("touch_episodes", 0) or 0) >= 1:
                source = "ACCEPTED_RETEST_SUPPORT"
            else:
                continue
            result.append(
                {
                    "source": source,
                    "timeframe": str(tf),
                    "support_price": price,
                    "observed_at": zone.get("last_touch_at") or zone.get("available_at"),
                    "confirmed_at": zone.get("available_at"),
                    "provenance": str(zone.get("method") or "CANONICAL_SNR"),
                    "acceptance_pass": True,
                    "maturity_pass": True,
                    "canonical_zone_id": zone.get("zone_id"),
                }
            )
    return result


def build_execution_support_candidates(
    *,
    frames: Mapping[str, Any],
    snr: Mapping[str, Any],
    entry: float,
    mode: str,
    config: Mapping[str, Any],
    calc_atr: Any,
) -> list[dict[str, Any]]:
    result = _zone_candidates(snr, entry)

    for tf, source in (("15m", "CONFIRMED_HIGHER_LOW_15M"), ("5m", "CONFIRMED_HIGHER_LOW_5M")):
        frame = frames.get(tf)
        if tf == "15m":
            left = int(config.get("SMC_SETUP_PIVOT_LEFT", 3)); right = int(config.get("SMC_SETUP_PIVOT_RIGHT", 2))
        else:
            left = int(config.get("SMC_INTERNAL_PIVOT_LEFT", 2)); right = int(config.get("SMC_INTERNAL_PIVOT_RIGHT", 2))
        hl = _latest_higher_low(frame, left=left, right=right)
        if hl and 0 < float(hl["price"]) < entry:
            result.append({
                "source": source,
                "timeframe": tf,
                "support_price": float(hl["price"]),
                "observed_at": hl.get("pivot_at"),
                "confirmed_at": hl.get("confirmed_at"),
                "provenance": "CONFIRMED_PIVOT_HIGHER_LOW",
                "acceptance_pass": True,
                "maturity_pass": True,
            })

    frame15 = frames.get("15m")
    for period, source in ((13, "EMA13_15M_ACCEPTED_SUPPORT"), (21, "EMA21_15M_ACCEPTED_SUPPORT")):
        evidence = _ema_acceptance(frame15, period, hold_bars=3)
        if evidence and 0 < float(evidence["price"]) < entry:
            result.append({
                "source": source,
                "timeframe": "15m",
                "support_price": float(evidence["price"]),
                "observed_at": iso(frame15.iloc[-1].get("close_time")) if frame15 is not None and not frame15.empty else None,
                "confirmed_at": iso(frame15.iloc[-1].get("close_time")) if frame15 is not None and not frame15.empty else None,
                "provenance": f"EMA{period}_RISING_CLOSED_CANDLE_HOLD",
                "acceptance_pass": True,
                "maturity_pass": True,
            })

    for tf, source in (("15m", "CONFIRMED_SWING_LOW_15M"), ("5m", "CONFIRMED_SWING_LOW_5M")):
        frame = frames.get(tf)
        if tf == "15m":
            left = int(config.get("SMC_SETUP_PIVOT_LEFT", 3)); right = int(config.get("SMC_SETUP_PIVOT_RIGHT", 2))
        else:
            left = int(config.get("SMC_INTERNAL_PIVOT_LEFT", 2)); right = int(config.get("SMC_INTERNAL_PIVOT_RIGHT", 2))
        swings = [x for x in v5.confirmed_swing_lows(frame, left=left, right=right) if not bool(x.get("close_broken_after_confirmation", False))]
        if swings:
            swing = swings[-1]
            price = fnum(swing.get("price"))
            if price is not None and 0 < price < entry:
                result.append({
                    "source": source,
                    "timeframe": tf,
                    "support_price": price,
                    "observed_at": swing.get("pivot_at"),
                    "confirmed_at": swing.get("confirmed_at"),
                    "provenance": "CONFIRMED_POINT_IN_TIME_SWING_LOW",
                    "acceptance_pass": True,
                    "maturity_pass": True,
                })

    enriched: list[dict[str, Any]] = []
    seen: set[tuple[str, str, float]] = set()
    for item in result:
        source = str(item.get("source") or "")
        tf = str(item.get("timeframe") or "5m")
        support = fnum(item.get("support_price"))
        if source not in SUPPORT_PRIORITY or support is None:
            continue
        key = (source, tf, round(support, 10))
        if key in seen:
            continue
        seen.add(key)
        frame = frames.get(tf)
        atr = v5._atr_value(frame, calc_atr)
        if atr is None or atr <= 0:
            continue
        buffer, buffer_policy = v5._stop_buffer(
            mode=mode,
            pivot_price=support,
            atr=atr,
            config=config,
        )
        invalid = support - buffer
        risk = pct_risk(entry, invalid)
        if invalid <= 0 or risk is None:
            continue
        row = dict(item)
        row.update({
            "priority": SUPPORT_PRIORITY[source],
            "atr": round(atr, 10),
            "buffer": round(buffer, 10),
            "buffer_policy": buffer_policy,
            "invalid_below": round(invalid, 10),
            "risk_pct": round(risk, 6),
            "historical_spread_buffer_reconstructed": False,
            "no_lookahead": True,
        })
        enriched.append(row)
    return enriched


def select_execution_support(
    candidates: list[dict[str, Any]],
    *,
    mode: str,
    source_lane: str,
    config: Mapping[str, Any],
) -> dict[str, Any]:
    cap = v5.mode_risk_cap(mode, source_lane, config)
    enriched: list[dict[str, Any]] = []
    for item in candidates:
        row = dict(item)
        risk = fnum(row.get("risk_pct"))
        row["mode_risk_cap_pct"] = cap
        row["within_mode_risk_cap"] = bool(risk is not None and (cap is None or risk <= cap + 1e-9))
        enriched.append(row)
    eligible = [x for x in enriched if x.get("acceptance_pass") and x.get("maturity_pass") and x.get("within_mode_risk_cap")]
    eligible.sort(key=lambda x: (-int(x.get("priority", 0)), -float(x.get("support_price", 0.0))))
    selected = eligible[0] if eligible else None
    return {
        "policy": SUPPORT_POLICY,
        "mode_risk_cap_pct": cap,
        "state": "EXECUTION_SUPPORT_SELECTED" if selected else ("EXECUTION_SUPPORT_OUTSIDE_RISK_CAP" if enriched else "EXECUTION_SUPPORT_UNAVAILABLE"),
        "selected": selected,
        "candidates": enriched,
    }


def _record_for_smc(frames: Mapping[str, Any], calc_ema_stack: Any, detect_hhll: Any) -> dict[str, Any]:
    record: dict[str, Any] = {}
    for tf in ("1h", "4h"):
        frame = frames.get(tf)
        if frame is None or getattr(frame, "empty", True):
            continue
        record[f"ema_{tf}"] = calc_ema_stack(frame)
        record[f"hhll_{tf}"] = detect_hhll(frame)
    return record


def _room_state(snr: Mapping[str, Any]) -> str:
    if snr.get("nearest_resistance") is None:
        return "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
    return "PASS" if bool(snr.get("room_gate_pass", False)) else "FAIL"


def kline_multi_target_replay(
    frame5: Any,
    *,
    signal_at: datetime,
    plan: Mapping[str, Any],
    targets: list[Mapping[str, Any]],
) -> dict[str, Any]:
    """Bounded kline replay for target depth; TP1 order remains audited separately."""
    entry = fnum(plan.get("entry_reference")); stop = fnum(plan.get("invalid_below"))
    zone = alist(plan.get("entry_zone"))
    if entry is None or stop is None or len(zone) != 2:
        return {"state": "REPLAY_UNAVAILABLE", "reason": "PLAN_INCOMPLETE"}
    lower, upper = float(zone[0]), float(zone[1])
    data = _closed(frame5, datetime.max.replace(tzinfo=UTC))
    if data.empty:
        return {"state": "REPLAY_UNAVAILABLE", "reason": "NO_5M_HISTORY"}
    data = data[data["open_time"] > signal_at].reset_index(drop=True)
    filled = False; fill_price = None; highest = 0
    observed_high = -math.inf; observed_low = math.inf
    ambiguity = False
    for _, row in data.iterrows():
        bar = row.to_dict()
        if not filled:
            fp, _reason = v5.v4.v3.fill_proxy_from_bar(bar, entry, lower, upper)
            if fp is None:
                continue
            filled = True; fill_price = float(fp)
        observed_high = max(observed_high, float(row["high"])); observed_low = min(observed_low, float(row["low"]))
        stop_touch = float(row["low"]) <= stop
        hit_levels = [int(t.get("level") or i + 1) for i, t in enumerate(targets) if fnum(t.get("price")) is not None and float(row["high"]) >= float(t["price"])]
        if hit_levels:
            highest = max(highest, max(hit_levels))
        if stop_touch:
            if hit_levels:
                ambiguity = True
            break
    if not filled:
        return {"state": "NO_FILL", "highest_tp_hit": 0}
    return {
        "state": "TERMINAL_STOP_OR_WINDOW_END",
        "highest_tp_hit": highest,
        "same_candle_target_stop_ambiguity": ambiguity,
        "mfe_pct": round((observed_high / fill_price - 1.0) * 100.0, 6) if observed_high > -math.inf else None,
        "mae_pct": round((observed_low / fill_price - 1.0) * 100.0, 6) if observed_low < math.inf else None,
        "resolution": "5M_RANGE_TARGET_DEPTH",
    }


def _fetch_frames(client: Any, symbol: str, start_at: datetime, end_at: datetime) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    import pandas as pd

    start = pd.Timestamp(start_at - timedelta(hours=120))
    end = pd.Timestamp(end_at)
    frames: dict[str, Any] = {}; errors: list[dict[str, Any]] = []
    for tf, max_rows in (("5m", 5000), ("15m", 2500), ("1h", 1000)):
        try:
            frames[tf] = client.get_klines_between_paginated(symbol, tf, start, end, max_rows=max_rows)
        except Exception as exc:
            errors.append({"symbol": symbol, "timeframe": tf, "error": f"{type(exc).__name__}:{exc}"})
    try:
        frame4 = client.get_klines(symbol, "4h", 600, as_of=pd.Timestamp(end_at))
        frames["4h"] = frame4[frame4["open_time"] >= start].reset_index(drop=True)
    except Exception as exc:
        errors.append({"symbol": symbol, "timeframe": "4h", "error": f"{type(exc).__name__}:{exc}"})
    return frames, errors


def build_report(
    target: Path,
    symbols: set[str],
    replay_horizon_hours: float,
    max_generations: int,
    extension_cap_pct: float,
    v5_report_path: str = "",
) -> dict[str, Any]:
    persisted_v5 = _latest_v5_report(target, v5_report_path)
    v5_bytes = persisted_v5.stat().st_size
    v5_report = _load_v5_report(persisted_v5)
    raw_rows = [
        _compact_baseline(row)
        for row in alist(amap(v5_report.get("local_structural_stop_audit")).get("rows"))
        if isinstance(row, Mapping)
        and (not symbols or str(row.get("symbol") or "").upper() in symbols)
    ]
    baselines = _earliest_baseline_by_macro(raw_rows)
    del v5_report; gc.collect()

    core = v5.v4._load_core(target)
    root = str(target.resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    from screener_v33.dynamic_target_ladder import build_dynamic_target_ladder  # type: ignore
    from screener_v33.indicators import calc_atr, calc_ema_stack, detect_hhll  # type: ignore
    from screener_v33.smc import extract_smc_confluence  # type: ignore
    from screener_v33.support_resistance import extract_support_resistance  # type: ignore

    client = core["BinancePublicClient"](); config = core["CONFIG"]
    rows: list[dict[str, Any]] = []; frame_errors: list[dict[str, Any]] = []

    for baseline in baselines:
        symbol = str(baseline.get("symbol") or "")
        baseline_at = parse_ts(amap(baseline.get("trigger")).get("trigger_at"))
        if not symbol or baseline_at is None:
            continue
        end_at = baseline_at + timedelta(hours=replay_horizon_hours)
        full_frames, errors = _fetch_frames(client, symbol, baseline_at, end_at)
        frame_errors.extend(errors)
        gens = detect_generation_triggers(
            full_frames.get("5m"), full_frames.get("15m"),
            start_at=baseline_at,
            config=config,
            max_generations=max_generations,
        )
        lineage_id = stable_id("LINEAGE", symbol, baseline.get("macro_episode_id"))
        generation_rows: list[dict[str, Any]] = []

        for number, gen in enumerate(gens, start=1):
            gen_at = parse_ts(gen.get("trigger_at")); entry = fnum(gen.get("entry_reference"))
            if gen_at is None or entry is None:
                continue
            frames = {tf: _closed(frame, gen_at, tail=220 if tf in {"5m", "15m"} else 180) for tf, frame in full_frames.items()}
            snr = extract_support_resistance(frames, entry_reference=entry)
            smc_record = _record_for_smc(frames, calc_ema_stack, detect_hhll)
            smc = extract_smc_confluence(smc_record, frames.get("5m"), frames.get("15m"))
            candidates = build_execution_support_candidates(
                frames=frames, snr=snr, entry=entry,
                mode=str(baseline.get("mode") or "PRE_PUMP_STRUCTURE_ARMED"),
                config=config, calc_atr=calc_atr,
            )
            choice = select_execution_support(
                candidates,
                mode=str(baseline.get("mode") or "PRE_PUMP_STRUCTURE_ARMED"),
                source_lane=str(baseline.get("source_lane") or "MAIN"),
                config=config,
            )
            selected = amap(choice.get("selected"))
            plan = None
            if selected:
                plan = v5.v4.v3.build_research_plan(
                    entry=entry,
                    invalid=fnum(selected.get("invalid_below")),
                    mode=str(baseline.get("mode") or "PRE_PUMP_STRUCTURE_ARMED"),
                    source=str(baseline.get("source_lane") or "MAIN"),
                    config=config,
                    local_reference=fnum(gen.get("breakout_level")),
                    local_max_chase_pct=fnum(gen.get("local_chase_limit_pct")),
                    room_state=_room_state(snr),
                    support_mature=bool(selected.get("maturity_pass", False)),
                    smc_direction_pass=bool(amap(smc.get("ready_direction_gate")).get("passed", False)),
                    market_guard_pass=True,
                    market_freshness_pass=True,
                )
                plan = dict(plan)
            strategy_ready = bool(gen.get("trigger_valid")) and bool(plan and plan.get("state") == "COUNTERFACTUAL_READY")

            ladder = None; ordered = None; depth = None
            if strategy_ready and plan:
                ladder_record = {
                    "best_mode": baseline.get("mode"),
                    "recent_impulse_phase": {"phase": "ACTIVE_CONTINUATION"},
                    "entry_reference": plan.get("entry_reference"),
                    "invalid_below": plan.get("invalid_below"),
                    "targets": [{"price": plan.get("tp1"), "source": "V6_RESEARCH_PLAN_TP1"}],
                    "support_resistance": snr,
                }
                ladder = build_dynamic_target_ladder(
                    ladder_record,
                    max_targets=10,
                    extension_cap_pct=extension_cap_pct,
                )
                try:
                    ordered = v5.v4.v3.ordered_replay(
                        client=client, symbol=symbol, signal_at=gen_at,
                        plan=plan, horizon_hours=replay_horizon_hours,
                    )
                except Exception as exc:
                    ordered = {"state": "REPLAY_UNAVAILABLE", "reason": f"{type(exc).__name__}:{exc}"}
                depth = kline_multi_target_replay(
                    full_frames.get("5m"), signal_at=gen_at, plan=plan,
                    targets=[x for x in alist(amap(ladder).get("targets")) if isinstance(x, Mapping)],
                )

            generation_id = stable_id("GEN", lineage_id, number, gen.get("trigger_at"), gen.get("breakout_level"))
            plan_snapshot_id = stable_id("PLAN", generation_id, entry, selected.get("invalid_below") if selected else None)
            generation_rows.append({
                **gen,
                "generation_number": number,
                "rearm_lineage_id": lineage_id,
                "rearm_generation_id": generation_id,
                "plan_snapshot_id": plan_snapshot_id,
                "within_production_generation_cap": number <= int(config.get("PRE_PUMP_REARM_MAX_GENERATIONS", 3)),
                "support_resistance": {
                    "room_state": _room_state(snr),
                    "room_gate_pass": snr.get("room_gate_pass"),
                    "nearest_resistance_room_pct": snr.get("nearest_resistance_room_pct"),
                    "minimum_room_pct": snr.get("minimum_room_pct"),
                    "nearest_resistance": snr.get("nearest_resistance"),
                    "support_maturity_gate_pass": snr.get("support_maturity_gate_pass"),
                },
                "smc": {
                    "production_confluence": smc.get("production_confluence"),
                    "structure_score": smc.get("structure_score"),
                    "execution_readiness_score": smc.get("execution_readiness_score"),
                    "ready_direction_gate": smc.get("ready_direction_gate"),
                    "positives": smc.get("positives"),
                    "warnings": smc.get("warnings"),
                },
                "execution_support": choice,
                "research_plan": plan,
                "structural_ready": bool(gen.get("structure_valid")),
                "strategy_ready_executable_shadow": strategy_ready,
                "full_live_book_executability_exact": False,
                "live_book_exactness_reason": "HISTORICAL_BOOK_SPREAD_AND_EXCHANGE_STATUS_NOT_RECONSTRUCTED",
                "dynamic_target_ladder": ladder,
                "ordered_tp1_replay": ordered,
                "multi_target_depth_replay": depth,
            })
            frames.clear(); v5._clear_client_kline_cache(client); gc.collect()

        baseline_generation = {
            "generation_number": 0,
            "trigger_at": amap(baseline.get("trigger")).get("trigger_at"),
            "entry_reference": baseline.get("baseline_entry"),
            "invalid_below": baseline.get("baseline_invalid"),
            "risk_pct": amap(baseline.get("baseline_plan")).get("risk_pct"),
            "plan_state": amap(baseline.get("baseline_plan")).get("state"),
            "plan_failures": amap(baseline.get("baseline_plan")).get("failures"),
            "v5_local_stop_state": baseline.get("v5_local_stop_state"),
            "verdict": "BASELINE_V5_REJECT_OR_CONTROL",
        }
        rows.append({
            "symbol": symbol,
            "macro_episode_id": baseline.get("macro_episode_id"),
            "rearm_lineage_id": lineage_id,
            "baseline_generation": baseline_generation,
            "generation_count": len(generation_rows),
            "generations": generation_rows,
        })
        full_frames.clear(); v5._clear_client_kline_cache(client); gc.collect()

    all_gens = [g for row in rows for g in alist(row.get("generations")) if isinstance(g, Mapping)]
    ready = [g for g in all_gens if bool(g.get("strategy_ready_executable_shadow"))]
    outcome_counts = Counter(str(amap(g.get("ordered_tp1_replay")).get("state") or "NO_REPLAY") for g in ready)
    support_counts = Counter(str(amap(amap(g.get("execution_support")).get("selected")).get("source") or "NONE") for g in all_gens)
    support_state_counts = Counter(str(amap(g.get("execution_support")).get("state") or "UNKNOWN") for g in all_gens)
    tut = next((row for row in rows if row.get("symbol") == "TUTUSDT"), None)

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "target": str(target),
        "parameters": {
            "replay_horizon_hours": replay_horizon_hours,
            "max_generations": max_generations,
            "dynamic_target_extension_cap_pct": extension_cap_pct,
        },
        "input_summary": {
            "v5_persisted_report": str(persisted_v5),
            "v5_persisted_report_bytes": v5_bytes,
            "v5_recomputed": False,
            "baseline_context_count": len(baselines),
            "macro_lineage_count": len(rows),
            "frame_error_count": len(frame_errors),
        },
        "generation_audit": {
            "policy": GENERATION_POLICY,
            "generation_count": len(all_gens),
            "structural_ready_count": sum(bool(g.get("structural_ready")) for g in all_gens),
            "strategy_ready_executable_shadow_count": len(ready),
            "full_live_book_executability_exact_count": 0,
            "support_policy": SUPPORT_POLICY,
            "support_state_counts": dict(support_state_counts),
            "selected_support_source_counts": dict(support_counts),
            "ordered_tp1_outcome_counts": dict(outcome_counts),
            "rows": rows,
        },
        "tut_positive_control": tut,
        "frame_errors": frame_errors,
        "safety": {
            "core_strategy_changed": False,
            "core_thresholds_changed": False,
            "risk_caps_changed": False,
            "room_threshold_changed": False,
            "smc_threshold_changed": False,
            "chase_threshold_changed": False,
            "ready_creation_changed": False,
            "executor_changed": False,
            "production_telegram_state_touched": False,
            "lifecycle_state_touched": False,
            "main_shadow_restart_required": False,
            "acceptance_clock_reset_required": False,
            "historical_book_spread_reconstructed": False,
            "full_live_book_executability_exact": False,
            "memory_policy": "PERSISTED_V5_INPUT_GROUPED_LINEAGES_STREAMED_POINT_IN_TIME_FRAMES",
            "executability_policy": EXECUTABILITY_POLICY,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = amap(report.get("input_summary")); audit = amap(report.get("generation_audit"))
    print("SPOT_CONTINUATION_EXECUTION_REARM_REPLAY_V6")
    print("READ_ONLY=TRUE")
    print(f"GENERATION_POLICY={GENERATION_POLICY}")
    print(f"SUPPORT_POLICY={SUPPORT_POLICY}")
    print("RISK_CAP_POLICY=UNCHANGED")
    print("ROOM_THRESHOLD_POLICY=UNCHANGED")
    print("SMC_THRESHOLD_POLICY=UNCHANGED")
    print("CHASE_THRESHOLD_POLICY=UNCHANGED")
    print("FULL_LIVE_BOOK_EXECUTABILITY_EXACT=NO")
    print("MEMORY_POLICY=PERSISTED_V5_INPUT_GROUPED_LINEAGES_STREAMED_POINT_IN_TIME_FRAMES")
    print(f"V5_RECOMPUTED={str(bool(summary.get('v5_recomputed', False))).upper()}")
    print(f"V5_PERSISTED_REPORT={summary.get('v5_persisted_report')}")
    print(f"BASELINE_CONTEXT_COUNT={summary.get('baseline_context_count', 0)}")
    print(f"MACRO_LINEAGE_COUNT={summary.get('macro_lineage_count', 0)}")
    print(f"FRAME_ERROR_COUNT={summary.get('frame_error_count', 0)}")
    print(f"GENERATION_COUNT={audit.get('generation_count', 0)}")
    print(f"STRUCTURAL_READY_COUNT={audit.get('structural_ready_count', 0)}")
    print(f"STRATEGY_READY_EXECUTABLE_SHADOW_COUNT={audit.get('strategy_ready_executable_shadow_count', 0)}")
    print("SUPPORT_STATE_COUNTS=" + json.dumps(amap(audit.get("support_state_counts")), sort_keys=True))
    print("SELECTED_SUPPORT_SOURCE_COUNTS=" + json.dumps(amap(audit.get("selected_support_source_counts")), sort_keys=True))
    print("ORDERED_TP1_OUTCOME_COUNTS=" + json.dumps(amap(audit.get("ordered_tp1_outcome_counts")), sort_keys=True))

    tut = amap(report.get("tut_positive_control"))
    if not tut:
        print("TUT_V6_POSITIVE_CONTROL=NOT_FOUND"); return
    print("TUT_V6_POSITIVE_CONTROL=FOUND")
    print(f"TUT_V6_LINEAGE_ID={tut.get('rearm_lineage_id')}")
    base = amap(tut.get("baseline_generation"))
    print(f"TUT_V6_BASELINE_TRIGGER_AT={base.get('trigger_at')}")
    print(f"TUT_V6_BASELINE_ENTRY={base.get('entry_reference')}")
    print(f"TUT_V6_BASELINE_INVALID={base.get('invalid_below')}")
    print(f"TUT_V6_BASELINE_RISK_PCT={base.get('risk_pct')}")
    print(f"TUT_V6_GENERATION_COUNT={tut.get('generation_count', 0)}")
    ready = [g for g in alist(tut.get("generations")) if isinstance(g, Mapping) and bool(g.get("strategy_ready_executable_shadow"))]
    print(f"TUT_V6_READY_EXECUTABLE_GENERATION_COUNT={len(ready)}")
    if ready:
        first = ready[0]; selected = amap(amap(first.get("execution_support")).get("selected")); plan = amap(first.get("research_plan")); depth = amap(first.get("multi_target_depth_replay")); ordered = amap(first.get("ordered_tp1_replay"))
        print(f"TUT_V6_FIRST_READY_GENERATION={first.get('generation_number')}")
        print(f"TUT_V6_FIRST_READY_AT={first.get('trigger_at')}")
        print(f"TUT_V6_FIRST_READY_ENTRY={first.get('entry_reference')}")
        print(f"TUT_V6_SELECTED_SUPPORT_SOURCE={selected.get('source')}")
        print(f"TUT_V6_SELECTED_SUPPORT_PRICE={selected.get('support_price')}")
        print(f"TUT_V6_LOCAL_INVALID={selected.get('invalid_below')}")
        print(f"TUT_V6_LOCAL_RISK_PCT={selected.get('risk_pct')}")
        print(f"TUT_V6_ROOM_STATE={amap(first.get('support_resistance')).get('room_state')}")
        print(f"TUT_V6_LOCAL_CHASE_PCT={first.get('local_chase_pct')}")
        print(f"TUT_V6_PLAN_STATE={plan.get('state')}")
        print(f"TUT_V6_TP1={plan.get('tp1')}")
        print(f"TUT_V6_RR_TP1={plan.get('rr_tp1')}")
        print(f"TUT_V6_ORDERED_TP1_OUTCOME={ordered.get('state')}")
        print(f"TUT_V6_HIGHEST_TP_HIT={depth.get('highest_tp_hit')}")
        print(f"TUT_V6_MFE_PCT={depth.get('mfe_pct')}")
        print(f"TUT_V6_MAE_PCT={depth.get('mae_pct')}")


def parse_symbols(raw: str) -> set[str]:
    return {x.strip().upper() for x in raw.split(",") if x.strip()}


def main() -> int:
    parser = argparse.ArgumentParser(description="Research-only multi-generation continuation execution re-arm replay V6")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--symbols", default="")
    parser.add_argument("--replay-horizon-hours", type=float, default=96.0)
    parser.add_argument("--max-generations", type=int, default=12)
    parser.add_argument("--extension-cap-pct", type=float, default=600.0)
    parser.add_argument("--v5-report", default="")
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()
    report = build_report(
        Path(args.target), parse_symbols(args.symbols),
        max(1.0, args.replay_horizon_hours), max(1, min(24, args.max_generations)),
        max(20.0, args.extension_cap_pct), args.v5_report,
    )
    if args.json_out:
        out = Path(args.json_out); out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
