#!/usr/bin/env python3
from __future__ import annotations

"""Read-only parity forensic for late-impulse / exhaustion protection.

The prior ladder-momentum score failed out-of-sample because high momentum often
received a high score even when the next ordered outcome was structural
invalidation.  This study does not invent another score.  It asks whether
existing source blockers and existing production impulse-phase semantics already
separate OOS TARGET4_FIRST from INVALIDATION_FIRST at the exact acceptance time.

Future outcome remains a label only.  Every reconstructed feature uses closed
candles at or before acceptance.  No READY, room, risk, SMC, anti-chase, paper,
live, or FAIR policy is changed.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import json
import math
from pathlib import Path
from statistics import median
from typing import Any, Mapping, Optional

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG
from screener_v33.indicators import recent_impulse_phase
from screener_v33 import support_resistance as snr
from scripts import spot_v4_resistance_ladder_clearance_forensic_v1 as ladder

MODEL = "SPOT_V4_LATE_IMPULSE_EXHAUSTION_PARITY_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
SCORE_SOURCE_MODEL = "SPOT_V4_RESISTANCE_LADDER_MOMENTUM_SCORE_V1"
LADDER_SOURCE_MODEL = "SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1"
READ_ONLY = True
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
ACTIVE_ROOM_MIN_PCT = float(CONFIG.get("SNR_MIN_ROOM_TO_RESISTANCE_PCT", 4.0))
OOS_EXPECTED = 26
OOS_TARGET4_EXPECTED = 14
OOS_INVALIDATION_EXPECTED = 12
HIGH_SCORE_DIAGNOSTIC_MIN = 60.0
CANONICAL_TIMEFRAMES = ("5m", "15m", "1h")
ATR_PERIOD = int(CONFIG.get("SNR_ATR_PERIOD", 50))
EMA_PERIOD = int(CONFIG.get("EMA_FAST", 13))
MAX_BARS_SINCE_PEAK = int(CONFIG.get("MAIN_CONTINUATION_MAX_BARS_SINCE_PEAK", 12))
MAX_DRAWDOWN_PCT = float(CONFIG.get("MAIN_CONTINUATION_MAX_DRAWDOWN_PCT", 4.0))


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


def ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def identity(row: Mapping[str, Any]) -> tuple[str, int, str]:
    accepted = ts(row.get("accepted_at"))
    return (
        str(row.get("symbol") or "").upper(),
        int(row.get("generation_number") or 0),
        accepted.isoformat() if accepted else "",
    )


def load_score_report(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("SCORE_REPORT_INVALID_ROOT")
    if payload.get("model") != SCORE_SOURCE_MODEL:
        raise RuntimeError(f"SCORE_MODEL_MISMATCH:{payload.get('model')}")
    summary = amap(payload.get("summary"))
    if int(summary.get("row_error_count") or 0) != 0:
        raise RuntimeError("SCORE_ROW_ERRORS_PRESENT")
    if int(summary.get("fetch_error_count") or 0) != 0:
        raise RuntimeError("SCORE_FETCH_ERRORS_PRESENT")
    if str(summary.get("research_decision") or "") != "NOT_SUPPORTED_BY_OOS":
        raise RuntimeError("SCORE_SOURCE_NOT_REJECTED_BY_OOS")
    return payload


def load_ladder_report(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("LADDER_REPORT_INVALID_ROOT")
    if payload.get("model") != LADDER_SOURCE_MODEL:
        raise RuntimeError(f"LADDER_MODEL_MISMATCH:{payload.get('model')}")
    summary = amap(payload.get("summary"))
    if int(summary.get("row_error_count") or 0) != 0:
        raise RuntimeError("LADDER_ROW_ERRORS_PRESENT")
    if int(summary.get("fetch_error_count") or 0) != 0:
        raise RuntimeError("LADDER_FETCH_ERRORS_PRESENT")
    return payload


def blocker_families(blockers: list[str]) -> dict[str, bool]:
    upper = [str(item).upper() for item in blockers]

    def has_any(*tokens: str) -> bool:
        return any(any(token in item for token in tokens) for item in upper)

    trigger = has_any("TRIGGER")
    freshness = has_any(
        "STALE",
        "FRESHNESS",
        "DISPLACEMENT_TOO_FAR",
        "CONTINUATION_EPISODE",
        "TRIGGER_TOO_OLD",
    )
    chase = has_any("CHASE", "TOO_FAR", "OVEREXTEND", "EXTENSION_TOO")
    exhaustion = has_any("EXHAUST", "POST_PUMP", "RETRACE", "CLIMAX")
    return {
        "trigger": trigger,
        "freshness": freshness,
        "chase": chase,
        "exhaustion": exhaustion,
        "late_impulse_existing": bool(freshness or chase or exhaustion),
        "room": has_any("ROOM", "RESISTANCE"),
        "smc": has_any("SMC", "DIRECTION"),
        "risk": has_any("RISK", "STOP"),
        "support": has_any("SUPPORT", "MATURITY"),
        "volume": has_any("VOLUME", "VOL_"),
    }


def numeric_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    work = frame.copy()
    for column in ("open", "high", "low", "close", "volume"):
        if column in work.columns:
            work[column] = pd.to_numeric(work[column], errors="coerce")
    if not {"high", "low", "close"}.issubset(work.columns):
        return pd.DataFrame()
    work = work.dropna(subset=["high", "low", "close"])
    if "close_time" in work.columns:
        work = work.sort_values("close_time")
    return work.reset_index(drop=True)


def bars_since_last_max(values: pd.Series, lookback: int) -> Optional[int]:
    sample = pd.to_numeric(values, errors="coerce").tail(lookback).reset_index(drop=True)
    if sample.empty or sample.isna().all():
        return None
    peak = float(sample.max())
    positions = [index for index, value in enumerate(sample.tolist()) if fnum(value) == peak]
    if not positions:
        return None
    return len(sample) - 1 - positions[-1]


def frame_diagnostics(frame: pd.DataFrame, *, local_high_lookback: int = 12) -> dict[str, Any]:
    work = numeric_frame(frame)
    if len(work) < max(20, EMA_PERIOD + 2):
        return {"available": False, "reason": f"INSUFFICIENT_BARS:{len(work)}"}

    close = work["close"].astype(float)
    ema = close.ewm(span=EMA_PERIOD, adjust=False).mean()
    atr_series = snr._atr(work, ATR_PERIOD)
    latest = fnum(close.iloc[-1])
    latest_ema = fnum(ema.iloc[-1])
    atr = fnum(atr_series.iloc[-1]) if len(atr_series) else None
    if latest is None or latest_ema is None or atr is None or atr <= 0:
        return {"available": False, "reason": "EMA_OR_ATR_UNAVAILABLE"}

    def disp(intervals: int) -> Optional[float]:
        if len(close) <= intervals:
            return None
        prior = fnum(close.iloc[-(intervals + 1)])
        return None if prior is None else (latest - prior) / atr

    sample = work.tail(local_high_lookback)
    local_high = fnum(sample["high"].max())
    local_high_distance_pct = (
        (latest / local_high - 1.0) * 100.0
        if local_high is not None and local_high > 0 else None
    )
    bars_since_high = bars_since_last_max(work["high"], local_high_lookback)

    last = work.iloc[-1]
    high = fnum(last.get("high"))
    low = fnum(last.get("low"))
    open_ = fnum(last.get("open"))
    close_ = fnum(last.get("close"))
    candle_range = (high - low) if high is not None and low is not None else None
    upper_wick_ratio = None
    body_ratio = None
    if candle_range is not None and candle_range > 0 and open_ is not None and close_ is not None and high is not None:
        upper_wick_ratio = (high - max(open_, close_)) / candle_range
        body_ratio = abs(close_ - open_) / candle_range

    volume_ratio = None
    if "volume" in work.columns and len(work) >= 22:
        volume = pd.to_numeric(work["volume"], errors="coerce")
        current = fnum(volume.iloc[-1])
        baseline_values = [fnum(value) for value in volume.iloc[-21:-1].tolist()]
        baseline_values = [value for value in baseline_values if value is not None and value >= 0]
        baseline = float(median(baseline_values)) if baseline_values else None
        if current is not None and baseline is not None and baseline > 0:
            volume_ratio = current / baseline

    return {
        "available": True,
        "latest_close": latest,
        "ema13": latest_ema,
        "atr": atr,
        "close_vs_ema13_pct": round((latest / latest_ema - 1.0) * 100.0, 6),
        "displacement_3bar_atr": round(disp(3), 6) if disp(3) is not None else None,
        "displacement_6bar_atr": round(disp(6), 6) if disp(6) is not None else None,
        "displacement_12bar_atr": round(disp(12), 6) if disp(12) is not None else None,
        "local_high_lookback": local_high_lookback,
        "local_high": local_high,
        "distance_from_local_high_pct": round(local_high_distance_pct, 6) if local_high_distance_pct is not None else None,
        "bars_since_local_high": bars_since_high,
        "upper_wick_ratio": round(upper_wick_ratio, 6) if upper_wick_ratio is not None else None,
        "body_ratio": round(body_ratio, 6) if body_ratio is not None else None,
        "volume_vs_prior20_median": round(volume_ratio, 6) if volume_ratio is not None else None,
        "diagnostic_volume_climax_ge_2_5x": bool(volume_ratio is not None and volume_ratio >= 2.5),
        "closed_candle_only": True,
    }


def phase_parity(frame15: pd.DataFrame) -> dict[str, Any]:
    work = numeric_frame(frame15)
    if work.empty:
        return {"available": False, "reason": "15M_FRAME_EMPTY"}
    phase = dict(recent_impulse_phase(work))
    phase_name = str(phase.get("phase") or "UNKNOWN")
    active = bool(phase.get("available", False) and phase.get("episode_active", False))
    bars_since_peak = int(phase.get("bars_since_peak", 10**9) or 10**9)
    drawdown = fnum(phase.get("drawdown_from_peak_pct"))
    phase_fresh = bool(
        active
        and phase_name in {"INITIAL_IMPULSE", "ACTIVE_CONTINUATION"}
        and bars_since_peak <= MAX_BARS_SINCE_PEAK
        and drawdown is not None
        and drawdown <= MAX_DRAWDOWN_PCT
    )
    return {
        "available": bool(phase.get("available", False)),
        "episode_active": active,
        "phase": phase_name,
        "impulse_pct": fnum(phase.get("impulse_pct")),
        "bars_since_peak": bars_since_peak if bars_since_peak < 10**8 else None,
        "drawdown_from_peak_pct": drawdown,
        "post_pump_retrace": bool(phase.get("post_pump_retrace", False) or phase_name == "POST_PUMP_RETRACE"),
        "production_phase_fresh": phase_fresh,
        "production_stale_continuation_episode": not phase_fresh,
        "max_bars_since_peak": MAX_BARS_SINCE_PEAK,
        "max_drawdown_pct": MAX_DRAWDOWN_PCT,
        "closed_candle_only": True,
    }


def joined_oos_rows(score_report: Mapping[str, Any], ladder_report: Mapping[str, Any]) -> list[dict[str, Any]]:
    ladder_index = {
        identity(row): row
        for row in alist(ladder_report.get("rows"))
        if isinstance(row, Mapping) and not row.get("error")
    }
    output: list[dict[str, Any]] = []
    for raw in alist(score_report.get("rows")):
        if not isinstance(raw, Mapping) or raw.get("error"):
            continue
        if str(raw.get("evaluation_split") or "") != "OOS":
            continue
        if str(raw.get("outcome_state") or "") not in {"TARGET4_FIRST", "INVALIDATION_FIRST"}:
            continue
        key = identity(raw)
        ladder_row = ladder_index.get(key)
        if ladder_row is None:
            output.append({**dict(raw), "join_error": "LADDER_IDENTITY_NOT_FOUND"})
            continue
        output.append({
            **dict(raw),
            "join_error": None,
            "source_blockers": [str(item) for item in alist(ladder_row.get("source_blockers"))],
            "canonical_room_at_acceptance": dict(amap(ladder_row.get("canonical_room_at_acceptance"))),
            "structural_invalid": fnum(ladder_row.get("structural_invalid")),
            "trigger_at": ladder_row.get("trigger_at"),
        })
    return output


def build_row(client: BinancePublicClient, joined: Mapping[str, Any]) -> dict[str, Any]:
    accepted = ts(joined.get("accepted_at"))
    base = {
        "symbol": str(joined.get("symbol") or ""),
        "generation_number": int(joined.get("generation_number") or 0),
        "accepted_at": joined.get("accepted_at"),
        "outcome_state": joined.get("outcome_state"),
        "evaluation_split": joined.get("evaluation_split"),
        "ladder_momentum_score": fnum(amap(joined.get("score_components")).get("ladder_momentum_score")),
    }
    if joined.get("join_error"):
        return {**base, "error": str(joined.get("join_error"))}
    if accepted is None:
        return {**base, "error": "ACCEPTED_AT_MISSING"}

    _, frames, fetch_errors = ladder.fetch_snapshot(
        client,
        symbol=base["symbol"],
        at=accepted,
        timeframes=CANONICAL_TIMEFRAMES,
    )
    if fetch_errors:
        return {**base, "error": "FETCH_ERROR", "fetch_errors": fetch_errors}

    source_blockers = [str(item) for item in alist(joined.get("source_blockers"))]
    families = blocker_families(source_blockers)
    phase = phase_parity(frames.get("15m", pd.DataFrame()))
    diag5 = frame_diagnostics(frames.get("5m", pd.DataFrame()))
    diag15 = frame_diagnostics(frames.get("15m", pd.DataFrame()))
    existing_parity_flag = bool(
        families["late_impulse_existing"]
        or phase.get("production_stale_continuation_episode")
        or phase.get("post_pump_retrace")
    )
    score_value = fnum(base.get("ladder_momentum_score"))
    return {
        **base,
        "error": None,
        "source_blockers": source_blockers,
        "source_blocker_families": families,
        "production_impulse_phase": phase,
        "diagnostics_5m": diag5,
        "diagnostics_15m": diag15,
        "existing_late_impulse_parity_flag": existing_parity_flag,
        "high_score_diagnostic": bool(score_value is not None and score_value >= HIGH_SCORE_DIAGNOSTIC_MIN),
        "canonical_room_at_acceptance": dict(amap(joined.get("canonical_room_at_acceptance"))),
        "trigger_at": joined.get("trigger_at"),
        "structural_invalid": joined.get("structural_invalid"),
        "fetch_errors": [],
        "features_use_future_outcome": False,
        "future_outcome_used_only_as_label": True,
        "closed_candle_only": True,
    }


def med(values: list[Any]) -> Optional[float]:
    finite = [fnum(value) for value in values]
    finite = [value for value in finite if value is not None]
    return round(float(median(finite)), 6) if finite else None


def pct(count: int, total: int) -> Optional[float]:
    return round(count / total * 100.0, 3) if total else None


def group_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    valid = [row for row in rows if not row.get("error")]
    family_names = (
        "trigger", "freshness", "chase", "exhaustion", "late_impulse_existing",
        "room", "smc", "risk", "support", "volume",
    )
    family_rates = {}
    for name in family_names:
        count = sum(bool(amap(row.get("source_blocker_families")).get(name)) for row in valid)
        family_rates[name] = {"count": count, "rate_pct": pct(count, len(valid))}

    token_counter: Counter[str] = Counter()
    for row in valid:
        token_counter.update(str(item) for item in alist(row.get("source_blockers")))

    flagged = sum(bool(row.get("existing_late_impulse_parity_flag")) for row in valid)
    stale = sum(bool(amap(row.get("production_impulse_phase")).get("production_stale_continuation_episode")) for row in valid)
    retrace = sum(bool(amap(row.get("production_impulse_phase")).get("post_pump_retrace")) for row in valid)
    climax = sum(bool(amap(row.get("diagnostics_5m")).get("diagnostic_volume_climax_ge_2_5x")) for row in valid)
    return {
        "generation_count": len(valid),
        "symbol_count": len({str(row.get("symbol") or "") for row in valid}),
        "existing_parity_flag_count": flagged,
        "existing_parity_flag_rate_pct": pct(flagged, len(valid)),
        "production_stale_phase_count": stale,
        "production_stale_phase_rate_pct": pct(stale, len(valid)),
        "post_pump_retrace_count": retrace,
        "post_pump_retrace_rate_pct": pct(retrace, len(valid)),
        "diagnostic_volume_climax_count": climax,
        "diagnostic_volume_climax_rate_pct": pct(climax, len(valid)),
        "source_blocker_family_rates": family_rates,
        "top_source_blockers": token_counter.most_common(12),
        "median_score": med([row.get("ladder_momentum_score") for row in valid]),
        "median_phase_bars_since_peak": med([amap(row.get("production_impulse_phase")).get("bars_since_peak") for row in valid]),
        "median_phase_drawdown_pct": med([amap(row.get("production_impulse_phase")).get("drawdown_from_peak_pct") for row in valid]),
        "median_phase_impulse_pct": med([amap(row.get("production_impulse_phase")).get("impulse_pct") for row in valid]),
        "median_5m_close_vs_ema13_pct": med([amap(row.get("diagnostics_5m")).get("close_vs_ema13_pct") for row in valid]),
        "median_5m_disp3_atr": med([amap(row.get("diagnostics_5m")).get("displacement_3bar_atr") for row in valid]),
        "median_5m_disp6_atr": med([amap(row.get("diagnostics_5m")).get("displacement_6bar_atr") for row in valid]),
        "median_5m_disp12_atr": med([amap(row.get("diagnostics_5m")).get("displacement_12bar_atr") for row in valid]),
        "median_5m_distance_from_local_high_pct": med([amap(row.get("diagnostics_5m")).get("distance_from_local_high_pct") for row in valid]),
        "median_5m_bars_since_local_high": med([amap(row.get("diagnostics_5m")).get("bars_since_local_high") for row in valid]),
        "median_5m_upper_wick_ratio": med([amap(row.get("diagnostics_5m")).get("upper_wick_ratio") for row in valid]),
        "median_5m_volume_vs_prior20": med([amap(row.get("diagnostics_5m")).get("volume_vs_prior20_median") for row in valid]),
        "median_15m_close_vs_ema13_pct": med([amap(row.get("diagnostics_15m")).get("close_vs_ema13_pct") for row in valid]),
    }


def gate_performance(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    valid = [row for row in rows if not row.get("error")]
    failures = [row for row in valid if row.get("outcome_state") == "INVALIDATION_FIRST"]
    winners = [row for row in valid if row.get("outcome_state") == "TARGET4_FIRST"]
    flagged = [row for row in valid if row.get("existing_late_impulse_parity_flag")]
    flagged_failures = [row for row in flagged if row.get("outcome_state") == "INVALIDATION_FIRST"]
    flagged_winners = [row for row in flagged if row.get("outcome_state") == "TARGET4_FIRST"]
    precision = pct(len(flagged_failures), len(flagged))
    failure_capture = pct(len(flagged_failures), len(failures))
    winner_block = pct(len(flagged_winners), len(winners))
    if (
        precision is not None and precision >= 65.0
        and failure_capture is not None and failure_capture >= 50.0
        and winner_block is not None and winner_block <= 25.0
    ):
        decision = "EXISTING_GATES_HAVE_USEFUL_EXHAUSTION_PARITY"
    elif (
        precision is not None and precision >= 60.0
        and failure_capture is not None and failure_capture >= 25.0
    ):
        decision = "PARTIAL_EXISTING_GATE_PARITY"
    else:
        decision = "EXISTING_GATES_INSUFFICIENT_FOR_EXHAUSTION_PARITY"
    return {
        "oos_count": len(valid),
        "failure_count": len(failures),
        "winner_count": len(winners),
        "flagged_count": len(flagged),
        "flagged_failure_count": len(flagged_failures),
        "flagged_winner_count": len(flagged_winners),
        "flag_precision_for_invalidation_pct": precision,
        "failure_capture_pct": failure_capture,
        "winner_block_rate_pct": winner_block,
        "decision": decision,
    }


def build_report(score_report: Mapping[str, Any], ladder_report: Mapping[str, Any]) -> dict[str, Any]:
    joined = joined_oos_rows(score_report, ladder_report)
    client = BinancePublicClient()
    rows = [build_row(client, row) for row in joined]
    valid = [row for row in rows if not row.get("error")]
    failures = [row for row in valid if row.get("outcome_state") == "INVALIDATION_FIRST"]
    winners = [row for row in valid if row.get("outcome_state") == "TARGET4_FIRST"]
    high_failures = [row for row in failures if row.get("high_score_diagnostic")]
    high_winners = [row for row in winners if row.get("high_score_diagnostic")]
    errors = [row for row in rows if row.get("error")]
    fetch_errors = sum(len(alist(row.get("fetch_errors"))) for row in rows)
    parity = gate_performance(valid)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "score_source_model": SCORE_SOURCE_MODEL,
        "ladder_source_model": LADDER_SOURCE_MODEL,
        "read_only": READ_ONLY,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "active_room_min_pct": ACTIVE_ROOM_MIN_PCT,
        "methodology": {
            "score_source_rejected_by_oos_required": True,
            "oos_rows_only": True,
            "future_outcome_used_only_as_label": True,
            "source_blockers_joined_by_exact_symbol_generation_acceptance": True,
            "existing_blockers_are_not_recomputed": True,
            "production_recent_impulse_phase_recomputed_point_in_time": True,
            "production_stale_episode_check_reconstructed_from_current_config": True,
            "micro_diagnostics_use_closed_candles_at_or_before_acceptance": True,
            "high_score_subset_is_diagnostic_only": True,
            "high_score_diagnostic_min": HIGH_SCORE_DIAGNOSTIC_MIN,
            "no_new_score": True,
            "no_new_gate": True,
            "active_room_threshold_changed": False,
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "canonical_ready_created": False,
            "full_ready_claimed": False,
        },
        "summary": {
            "input_oos_generation_count": len(joined),
            "resolved_generation_count": len(valid),
            "target4_generation_count": len(winners),
            "invalidation_generation_count": len(failures),
            "high_score_target4_count": len(high_winners),
            "high_score_invalidation_count": len(high_failures),
            "row_error_count": len(errors),
            "fetch_error_count": fetch_errors,
            "oos_target4": group_summary(winners),
            "oos_invalidation": group_summary(failures),
            "high_score_target4": group_summary(high_winners),
            "high_score_invalidation": group_summary(high_failures),
            "existing_gate_parity": parity,
            "research_decision": parity["decision"],
            "production_change_recommendation": "NO",
            "next_step_if_existing_gates_useful": "COUNTERFACTUAL_REARM_WITH_EXISTING_EXECUTION_GATES_ONLY",
            "next_step_if_existing_gates_insufficient": "ISOLATE_NONLINEAR_LATE_IMPULSE_FEATURES_BEFORE_NEW_POLICY",
        },
        "rows": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--score-report", required=True)
    parser.add_argument("--ladder-report", required=True)
    parser.add_argument("--json-out", required=True)
    args = parser.parse_args()

    score_report = load_score_report(Path(args.score_report))
    ladder_report = load_ladder_report(Path(args.ladder_report))
    report = build_report(score_report, ladder_report)
    out = Path(args.json_out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False), encoding="utf-8")

    s = amap(report.get("summary"))
    print(f"FULL_REPORT={out}")
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print(f"ACTIVE_ROOM_MIN_PCT={ACTIVE_ROOM_MIN_PCT}")
    print(f"INPUT_OOS_GENERATION_COUNT={s.get('input_oos_generation_count')}")
    print(f"RESOLVED_GENERATION_COUNT={s.get('resolved_generation_count')}")
    print(f"TARGET4_GENERATION_COUNT={s.get('target4_generation_count')}")
    print(f"INVALIDATION_GENERATION_COUNT={s.get('invalidation_generation_count')}")
    print(f"HIGH_SCORE_TARGET4_COUNT={s.get('high_score_target4_count')}")
    print(f"HIGH_SCORE_INVALIDATION_COUNT={s.get('high_score_invalidation_count')}")
    print(f"ROW_ERROR_COUNT={s.get('row_error_count')}")
    print(f"FETCH_ERROR_COUNT={s.get('fetch_error_count')}")
    print("EXISTING_GATE_PARITY=" + json.dumps(s.get("existing_gate_parity"), sort_keys=True))
    print(f"RESEARCH_DECISION={s.get('research_decision')}")
    for name in ("oos_target4", "oos_invalidation", "high_score_target4", "high_score_invalidation"):
        print(f"GROUP_{name.upper()}=" + json.dumps(s.get(name), sort_keys=True))
    return 0 if int(s.get("row_error_count") or 0) == 0 and int(s.get("fetch_error_count") or 0) == 0 else 3


if __name__ == "__main__":
    raise SystemExit(main())
