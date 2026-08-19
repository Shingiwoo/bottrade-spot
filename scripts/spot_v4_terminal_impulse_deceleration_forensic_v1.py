#!/usr/bin/env python3
from __future__ import annotations

"""Read-only Spot V4 terminal-impulse deceleration forensic.

The preceding OOS parity study showed that the existing late-chase / stale /
exhaustion flags are not selective enough: they capture failures but block even
more winners.  It also exposed a narrower point-in-time pattern worth measuring:
large 12-bar displacement, weaker recent 3/6-bar displacement relative to that
long impulse, and elevated current volume.

This module freezes those feature definitions.  It does NOT train a classifier,
sweep market thresholds, create a READY state, or change any production policy.
The 26-row OOS parity cohort is treated as the discovery subset.  Earlier rows
from the same ladder cohort are reported only as historical context, never as an
independent temporal holdout.
"""

import argparse
from collections import defaultdict
from datetime import datetime
import json
import math
from pathlib import Path
from statistics import mean, median
from typing import Any, Mapping, Optional

import pandas as pd

from screener_v33.client import BinancePublicClient
from screener_v33.config import CONFIG
from screener_v33 import support_resistance as snr
from scripts import spot_v4_resistance_ladder_clearance_forensic_v1 as ladder

MODEL = "SPOT_V4_TERMINAL_IMPULSE_DECELERATION_FORENSIC_V1"
SCHEMA_VERSION = "1.0.0"
PARITY_SOURCE_MODEL = "SPOT_V4_LATE_IMPULSE_EXHAUSTION_PARITY_FORENSIC_V1"
LADDER_SOURCE_MODEL = "SPOT_V4_RESISTANCE_LADDER_CLEARANCE_FORENSIC_V1"
READ_ONLY = True
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
ACTIVE_ROOM_MIN_PCT = float(CONFIG.get("SNR_MIN_ROOM_TO_RESISTANCE_PCT", 4.0))
ATR_PERIOD = int(CONFIG.get("SNR_ATR_PERIOD", 50))
EMA_PERIOD = int(CONFIG.get("EMA_FAST", 13))
DISCOVERY_EXPECTED = 26
DISCOVERY_TARGET4_EXPECTED = 14
DISCOVERY_INVALID_EXPECTED = 12
ALL_RESOLVED_EXPECTED = 92
VOLUME_CLIMAX_DIAGNOSTIC_MULT = 2.5
RATIO_EPSILON = 1e-12
RESOLVED_STATES = ("TARGET4_FIRST", "INVALIDATION_FIRST")

# Direction was frozen before this module evaluates the values.  It is not
# selected by AUC after the fact.
FEATURE_SPECS: dict[str, str] = {
    "displacement_12bar_atr": "HIGHER_FAILURE_RISK",
    "ratio_3_to_12": "LOWER_FAILURE_RISK",
    "ratio_6_to_12": "LOWER_FAILURE_RISK",
    "gap_12_minus_3": "HIGHER_FAILURE_RISK",
    "gap_12_minus_6": "HIGHER_FAILURE_RISK",
    "volume_vs_prior20_median": "HIGHER_FAILURE_RISK",
    "volume_vs_prior20_mean": "HIGHER_FAILURE_RISK",
    "interaction_long_impulse_x_volume_median": "HIGHER_FAILURE_RISK",
    "interaction_decel6_x_volume_median": "HIGHER_FAILURE_RISK",
    "interaction_long_impulse_x_decel6_x_volume_median": "HIGHER_FAILURE_RISK",
}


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


def load_parity_report(path: Path) -> Mapping[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise RuntimeError("PARITY_REPORT_INVALID_ROOT")
    if payload.get("model") != PARITY_SOURCE_MODEL:
        raise RuntimeError(f"PARITY_MODEL_MISMATCH:{payload.get('model')}")
    summary = amap(payload.get("summary"))
    if int(summary.get("row_error_count") or 0) != 0:
        raise RuntimeError("PARITY_ROW_ERRORS_PRESENT")
    if int(summary.get("fetch_error_count") or 0) != 0:
        raise RuntimeError("PARITY_FETCH_ERRORS_PRESENT")
    if str(summary.get("research_decision") or "") != "EXISTING_GATES_INSUFFICIENT_FOR_EXHAUSTION_PARITY":
        raise RuntimeError("PARITY_SOURCE_DECISION_MISMATCH")
    if int(summary.get("input_oos_generation_count") or 0) != DISCOVERY_EXPECTED:
        raise RuntimeError("PARITY_DISCOVERY_COUNT_MISMATCH")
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


def numeric_frame(frame: pd.DataFrame) -> pd.DataFrame:
    if frame is None or frame.empty:
        return pd.DataFrame()
    work = frame.copy()
    for column in ("open", "high", "low", "close", "volume"):
        if column in work.columns:
            work[column] = pd.to_numeric(work[column], errors="coerce")
    if not {"high", "low", "close", "volume"}.issubset(work.columns):
        return pd.DataFrame()
    work = work.dropna(subset=["high", "low", "close", "volume"])
    if "close_time" in work.columns:
        work = work.sort_values("close_time")
    return work.reset_index(drop=True)


def derive_deceleration_features(
    *,
    displacement_3bar_atr: Optional[float],
    displacement_6bar_atr: Optional[float],
    displacement_12bar_atr: Optional[float],
    volume_vs_prior20_median: Optional[float],
    volume_vs_prior20_mean: Optional[float],
) -> dict[str, Any]:
    d3 = fnum(displacement_3bar_atr)
    d6 = fnum(displacement_6bar_atr)
    d12 = fnum(displacement_12bar_atr)
    vmed = fnum(volume_vs_prior20_median)
    vmean = fnum(volume_vs_prior20_mean)

    positive_long_impulse = bool(d12 is not None and d12 > RATIO_EPSILON)
    ratio3 = d3 / d12 if positive_long_impulse and d3 is not None else None
    ratio6 = d6 / d12 if positive_long_impulse and d6 is not None else None
    gap3 = d12 - d3 if d12 is not None and d3 is not None else None
    gap6 = d12 - d6 if d12 is not None and d6 is not None else None

    long_impulse = max(d12 or 0.0, 0.0)
    decel6_fraction = max(0.0, 1.0 - ratio6) if ratio6 is not None else None

    interaction_long_volume = (
        long_impulse * max(vmed, 0.0)
        if vmed is not None else None
    )
    interaction_decel_volume = (
        decel6_fraction * max(vmed, 0.0)
        if decel6_fraction is not None and vmed is not None else None
    )
    interaction_terminal = (
        long_impulse * decel6_fraction * max(vmed, 0.0)
        if decel6_fraction is not None and vmed is not None else None
    )

    def rnd(value: Optional[float]) -> Optional[float]:
        return round(float(value), 6) if value is not None and math.isfinite(float(value)) else None

    return {
        "displacement_3bar_atr": rnd(d3),
        "displacement_6bar_atr": rnd(d6),
        "displacement_12bar_atr": rnd(d12),
        "positive_long_impulse_for_ratio": positive_long_impulse,
        "ratio_3_to_12": rnd(ratio3),
        "ratio_6_to_12": rnd(ratio6),
        "gap_12_minus_3": rnd(gap3),
        "gap_12_minus_6": rnd(gap6),
        "deceleration_fraction_6_vs_12": rnd(decel6_fraction),
        "volume_vs_prior20_median": rnd(vmed),
        "volume_vs_prior20_mean": rnd(vmean),
        "volume_climax_ge_2_5x": bool(vmed is not None and vmed >= VOLUME_CLIMAX_DIAGNOSTIC_MULT),
        "interaction_long_impulse_x_volume_median": rnd(interaction_long_volume),
        "interaction_decel6_x_volume_median": rnd(interaction_decel_volume),
        "interaction_long_impulse_x_decel6_x_volume_median": rnd(interaction_terminal),
    }


def point_in_time_features(frame5: pd.DataFrame) -> dict[str, Any]:
    work = numeric_frame(frame5)
    minimum = max(ATR_PERIOD + 13, EMA_PERIOD + 13, 22)
    if len(work) < minimum:
        return {"available": False, "reason": f"INSUFFICIENT_5M_BARS:{len(work)}"}

    close = work["close"].astype(float)
    atr_series = snr._atr(work, ATR_PERIOD)
    atr = fnum(atr_series.iloc[-1]) if len(atr_series) else None
    latest = fnum(close.iloc[-1])
    if atr is None or atr <= 0 or latest is None:
        return {"available": False, "reason": "ATR_OR_CLOSE_UNAVAILABLE"}

    def displacement(intervals: int) -> Optional[float]:
        if len(close) <= intervals:
            return None
        prior = fnum(close.iloc[-(intervals + 1)])
        return None if prior is None else (latest - prior) / atr

    volume = pd.to_numeric(work["volume"], errors="coerce")
    current_volume = fnum(volume.iloc[-1])
    prior20 = [fnum(item) for item in volume.iloc[-21:-1].tolist()]
    prior20 = [item for item in prior20 if item is not None and item >= 0]
    if current_volume is None or len(prior20) < 10:
        return {"available": False, "reason": "VOLUME_REFERENCE_UNAVAILABLE"}

    med20 = float(median(prior20))
    mean20 = float(mean(prior20))
    ratio_med = current_volume / med20 if med20 > 0 else None
    ratio_mean = current_volume / mean20 if mean20 > 0 else None

    derived = derive_deceleration_features(
        displacement_3bar_atr=displacement(3),
        displacement_6bar_atr=displacement(6),
        displacement_12bar_atr=displacement(12),
        volume_vs_prior20_median=ratio_med,
        volume_vs_prior20_mean=ratio_mean,
    )
    return {
        "available": True,
        "latest_close": latest,
        "atr": atr,
        "current_volume": current_volume,
        "prior20_volume_median": med20,
        "prior20_volume_mean": mean20,
        **derived,
        "closed_candle_only": True,
    }


def outcome_state(row: Mapping[str, Any]) -> str:
    return str(amap(row.get("outcome_proxy")).get("state") or "UNKNOWN")


def build_rows(
    client: BinancePublicClient,
    *,
    ladder_report: Mapping[str, Any],
    parity_report: Mapping[str, Any],
) -> list[dict[str, Any]]:
    discovery_index = {
        identity(row): row
        for row in alist(parity_report.get("rows"))
        if isinstance(row, Mapping) and not row.get("error")
    }
    rows: list[dict[str, Any]] = []
    for source in alist(ladder_report.get("rows")):
        if not isinstance(source, Mapping) or source.get("error"):
            continue
        state = outcome_state(source)
        if state not in RESOLVED_STATES:
            continue
        accepted = ts(source.get("accepted_at"))
        symbol = str(source.get("symbol") or "").upper()
        generation = int(source.get("generation_number") or 0)
        base = {
            "symbol": symbol,
            "generation_number": generation,
            "accepted_at": accepted.isoformat() if accepted else source.get("accepted_at"),
            "outcome_state": state,
            "target4_label": 1 if state == "TARGET4_FIRST" else 0,
        }
        if accepted is None:
            rows.append({**base, "error": "ACCEPTED_AT_MISSING", "fetch_errors": []})
            continue
        key = identity(base)
        discovery_source = discovery_index.get(key)
        is_discovery = discovery_source is not None
        try:
            _, frames, fetch_errors = ladder.fetch_snapshot(
                client,
                symbol=symbol,
                at=accepted,
                timeframes=("5m",),
            )
        except Exception as exc:
            rows.append({
                **base,
                "discovery_oos": is_discovery,
                "error": f"FETCH_EXCEPTION:{type(exc).__name__}:{exc}",
                "fetch_errors": [],
            })
            continue
        if fetch_errors:
            rows.append({
                **base,
                "discovery_oos": is_discovery,
                "error": "FETCH_ERROR",
                "fetch_errors": fetch_errors,
            })
            continue
        features = point_in_time_features(frames.get("5m", pd.DataFrame()))
        if not features.get("available"):
            rows.append({
                **base,
                "discovery_oos": is_discovery,
                "error": str(features.get("reason") or "FEATURES_UNAVAILABLE"),
                "fetch_errors": [],
            })
            continue

        source_volume_median = None
        source_d3 = None
        source_d6 = None
        source_d12 = None
        high_score_diagnostic = False
        old_score = None
        if discovery_source is not None:
            diag5 = amap(discovery_source.get("diagnostics_5m"))
            source_volume_median = fnum(diag5.get("volume_vs_prior20_median"))
            source_d3 = fnum(diag5.get("displacement_3bar_atr"))
            source_d6 = fnum(diag5.get("displacement_6bar_atr"))
            source_d12 = fnum(diag5.get("displacement_12bar_atr"))
            high_score_diagnostic = bool(discovery_source.get("high_score_diagnostic"))
            old_score = fnum(discovery_source.get("ladder_momentum_score"))

        def delta(left: Optional[float], right: Optional[float]) -> Optional[float]:
            if left is None or right is None:
                return None
            return round(float(left) - float(right), 6)

        rows.append({
            **base,
            "discovery_oos": is_discovery,
            "historical_context_only": not is_discovery,
            "high_score_diagnostic": high_score_diagnostic,
            "old_ladder_momentum_score": old_score,
            "features": features,
            "source_parity_crosscheck": {
                "applicable": is_discovery,
                "volume_median_delta": delta(
                    fnum(features.get("volume_vs_prior20_median")),
                    source_volume_median,
                ),
                "disp3_delta": delta(fnum(features.get("displacement_3bar_atr")), source_d3),
                "disp6_delta": delta(fnum(features.get("displacement_6bar_atr")), source_d6),
                "disp12_delta": delta(fnum(features.get("displacement_12bar_atr")), source_d12),
            },
            "features_use_future_outcome": False,
            "future_outcome_used_only_as_label": True,
            "closed_candle_only": True,
            "error": None,
            "fetch_errors": [],
        })
    return rows


def feature_value(row: Mapping[str, Any], key: str) -> Optional[float]:
    return fnum(amap(row.get("features")).get(key))


def med(values: list[float]) -> Optional[float]:
    return round(float(median(values)), 6) if values else None


def group_summary(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    output: dict[str, Any] = {
        "generation_count": len(rows),
        "symbol_count": len({str(row.get("symbol") or "") for row in rows}),
        "target4_count": sum(str(row.get("outcome_state")) == "TARGET4_FIRST" for row in rows),
        "invalidation_count": sum(str(row.get("outcome_state")) == "INVALIDATION_FIRST" for row in rows),
    }
    for key in FEATURE_SPECS:
        values = [feature_value(row, key) for row in rows]
        values = [value for value in values if value is not None]
        output[f"median_{key}"] = med(values)
        output[f"available_{key}_count"] = len(values)
    output["volume_climax_count"] = sum(bool(amap(row.get("features")).get("volume_climax_ge_2_5x")) for row in rows)
    output["volume_climax_rate_pct"] = round(output["volume_climax_count"] / len(rows) * 100.0, 3) if rows else None
    return output


def risk_oriented_auc(rows: list[Mapping[str, Any]], key: str, direction: str) -> dict[str, Any]:
    winners = [feature_value(row, key) for row in rows if str(row.get("outcome_state")) == "TARGET4_FIRST"]
    failures = [feature_value(row, key) for row in rows if str(row.get("outcome_state")) == "INVALIDATION_FIRST"]
    winners = [value for value in winners if value is not None]
    failures = [value for value in failures if value is not None]
    if not winners or not failures:
        return {
            "available": False,
            "winner_count": len(winners),
            "failure_count": len(failures),
            "risk_oriented_auc": None,
            "cliffs_delta_risk_oriented": None,
        }
    wins = 0.0
    total = 0
    for failure in failures:
        for winner in winners:
            total += 1
            if direction == "HIGHER_FAILURE_RISK":
                if failure > winner:
                    wins += 1.0
                elif failure == winner:
                    wins += 0.5
            else:
                if failure < winner:
                    wins += 1.0
                elif failure == winner:
                    wins += 0.5
    auc = wins / total if total else None
    return {
        "available": auc is not None,
        "winner_count": len(winners),
        "failure_count": len(failures),
        "risk_oriented_auc": round(float(auc), 6) if auc is not None else None,
        "cliffs_delta_risk_oriented": round(2.0 * float(auc) - 1.0, 6) if auc is not None else None,
    }


def leave_one_symbol_out(rows: list[Mapping[str, Any]], key: str, direction: str) -> dict[str, Any]:
    symbols = sorted({str(row.get("symbol") or "") for row in rows})
    values: list[dict[str, Any]] = []
    for omitted in symbols:
        subset = [row for row in rows if str(row.get("symbol") or "") != omitted]
        metric = risk_oriented_auc(subset, key, direction)
        if metric.get("available"):
            values.append({"omitted_symbol": omitted, **metric})
    aucs = [fnum(item.get("risk_oriented_auc")) for item in values]
    aucs = [value for value in aucs if value is not None]
    return {
        "available": bool(aucs),
        "evaluation_count": len(aucs),
        "auc_min": round(min(aucs), 6) if aucs else None,
        "auc_median": round(float(median(aucs)), 6) if aucs else None,
        "auc_max": round(max(aucs), 6) if aucs else None,
        "evaluations": values,
    }


def feature_analysis(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    return {
        key: {
            "frozen_direction": direction,
            "pairwise": risk_oriented_auc(rows, key, direction),
            "leave_one_symbol_out": leave_one_symbol_out(rows, key, direction),
        }
        for key, direction in FEATURE_SPECS.items()
    }


def volume_climax_contingency(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    flagged = [row for row in rows if bool(amap(row.get("features")).get("volume_climax_ge_2_5x"))]
    failures = [row for row in rows if str(row.get("outcome_state")) == "INVALIDATION_FIRST"]
    winners = [row for row in rows if str(row.get("outcome_state")) == "TARGET4_FIRST"]
    flagged_failures = [row for row in flagged if str(row.get("outcome_state")) == "INVALIDATION_FIRST"]
    flagged_winners = [row for row in flagged if str(row.get("outcome_state")) == "TARGET4_FIRST"]
    return {
        "diagnostic_threshold": VOLUME_CLIMAX_DIAGNOSTIC_MULT,
        "threshold_source": "FROZEN_FROM_PRECEDING_PARITY_FORENSIC",
        "row_count": len(rows),
        "flagged_count": len(flagged),
        "flagged_failure_count": len(flagged_failures),
        "flagged_winner_count": len(flagged_winners),
        "precision_for_invalidation_pct": round(len(flagged_failures) / len(flagged) * 100.0, 3) if flagged else None,
        "failure_capture_pct": round(len(flagged_failures) / len(failures) * 100.0, 3) if failures else None,
        "winner_block_rate_pct": round(len(flagged_winners) / len(winners) * 100.0, 3) if winners else None,
    }


def directional_discovery_check(discovery: list[Mapping[str, Any]]) -> dict[str, Any]:
    winner = group_summary([row for row in discovery if str(row.get("outcome_state")) == "TARGET4_FIRST"])
    failure = group_summary([row for row in discovery if str(row.get("outcome_state")) == "INVALIDATION_FIRST"])

    def lower_failure(key: str) -> Optional[bool]:
        w = fnum(winner.get(f"median_{key}"))
        f = fnum(failure.get(f"median_{key}"))
        return None if w is None or f is None else f < w

    def higher_failure(key: str) -> Optional[bool]:
        w = fnum(winner.get(f"median_{key}"))
        f = fnum(failure.get(f"median_{key}"))
        return None if w is None or f is None else f > w

    checks = {
        "ratio_6_to_12_lower_in_failure": lower_failure("ratio_6_to_12"),
        "gap_12_minus_6_higher_in_failure": higher_failure("gap_12_minus_6"),
        "volume_median_higher_in_failure": higher_failure("volume_vs_prior20_median"),
        "terminal_interaction_higher_in_failure": higher_failure("interaction_long_impulse_x_decel6_x_volume_median"),
    }
    evaluable = [value for value in checks.values() if value is not None]
    return {
        "checks": checks,
        "passed_count": sum(value is True for value in evaluable),
        "evaluable_count": len(evaluable),
        "all_predeclared_directions_hold": bool(evaluable and all(evaluable)),
    }


def build_report(parity_report: Mapping[str, Any], ladder_report: Mapping[str, Any]) -> dict[str, Any]:
    client = BinancePublicClient()
    rows = build_rows(client, ladder_report=ladder_report, parity_report=parity_report)
    clean = [row for row in rows if not row.get("error")]
    discovery = [row for row in clean if row.get("discovery_oos")]
    context = [row for row in clean if not row.get("discovery_oos")]
    all_resolved = list(clean)

    target_discovery = [row for row in discovery if str(row.get("outcome_state")) == "TARGET4_FIRST"]
    invalid_discovery = [row for row in discovery if str(row.get("outcome_state")) == "INVALIDATION_FIRST"]
    high_discovery = [row for row in discovery if row.get("high_score_diagnostic")]
    high_target = [row for row in high_discovery if str(row.get("outcome_state")) == "TARGET4_FIRST"]
    high_invalid = [row for row in high_discovery if str(row.get("outcome_state")) == "INVALIDATION_FIRST"]

    row_error_count = sum(bool(row.get("error")) for row in rows)
    fetch_error_count = sum(len(alist(row.get("fetch_errors"))) for row in rows)
    directional = directional_discovery_check(discovery)
    decision = (
        "DISCOVERY_PATTERN_DIRECTIONALLY_CONSISTENT"
        if directional.get("all_predeclared_directions_hold")
        else "DISCOVERY_PATTERN_MIXED"
    )

    report = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "parity_source_model": PARITY_SOURCE_MODEL,
        "ladder_source_model": LADDER_SOURCE_MODEL,
        "read_only": READ_ONLY,
        "execution_effect": EXECUTION_EFFECT,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "threshold_change": THRESHOLD_CHANGE,
        "active_room_min_pct": ACTIVE_ROOM_MIN_PCT,
        "methodology": {
            "discovery_subset": "PINNED_26_ROW_OOS_PARITY_COHORT",
            "discovery_subset_used_for_market_threshold_tuning": False,
            "earlier_same_cohort_rows_role": "HISTORICAL_CONTEXT_ONLY_NOT_HOLDOUT",
            "independent_temporal_validation_claimed": False,
            "closed_5m_candles_at_or_before_acceptance_only": True,
            "outcome_used_only_as_posthoc_label": True,
            "frozen_feature_directions": dict(FEATURE_SPECS),
            "ratio_denominator_rule": "DISP12_MUST_BE_POSITIVE;NO_MARKET_THRESHOLD",
            "volume_climax_threshold": VOLUME_CLIMAX_DIAGNOSTIC_MULT,
            "volume_climax_threshold_source": "FROZEN_FROM_PRECEDING_PARITY_FORENSIC",
            "threshold_sweep_performed": False,
            "classifier_trained": False,
            "aggregate_score_created": False,
            "new_gate_created": False,
            "production_policy_created": False,
            "active_room_threshold_changed": False,
            "risk_policy_changed": False,
            "smc_policy_changed": False,
            "anti_chase_policy_changed": False,
            "canonical_ready_created": False,
            "full_ready_claimed": False,
            "next_required_validation": "STRICTLY_LATER_TEMPORAL_FORWARD_OR_SHADOW_COHORT_WITH_FROZEN_FEATURE_DEFINITIONS",
        },
        "summary": {
            "input_resolved_generation_count": len(rows),
            "resolved_feature_generation_count": len(clean),
            "discovery_generation_count": len(discovery),
            "discovery_target4_count": len(target_discovery),
            "discovery_invalidation_count": len(invalid_discovery),
            "historical_context_generation_count": len(context),
            "all_resolved_generation_count": len(all_resolved),
            "high_score_discovery_target4_count": len(high_target),
            "high_score_discovery_invalidation_count": len(high_invalid),
            "row_error_count": row_error_count,
            "fetch_error_count": fetch_error_count,
            "discovery_target4": group_summary(target_discovery),
            "discovery_invalidation": group_summary(invalid_discovery),
            "historical_context_target4": group_summary([row for row in context if str(row.get("outcome_state")) == "TARGET4_FIRST"]),
            "historical_context_invalidation": group_summary([row for row in context if str(row.get("outcome_state")) == "INVALIDATION_FIRST"]),
            "high_score_discovery_target4": group_summary(high_target),
            "high_score_discovery_invalidation": group_summary(high_invalid),
            "discovery_feature_analysis": feature_analysis(discovery),
            "historical_context_feature_analysis": feature_analysis(context),
            "all_resolved_feature_analysis": feature_analysis(all_resolved),
            "discovery_volume_climax": volume_climax_contingency(discovery),
            "historical_context_volume_climax": volume_climax_contingency(context),
            "all_resolved_volume_climax": volume_climax_contingency(all_resolved),
            "directional_discovery_check": directional,
            "research_decision": decision,
            "production_change_recommendation": "NO",
            "next_step_if_directionally_consistent": "FREEZE_FEATURE_DEFINITIONS_AND_COLLECT_STRICTLY_LATER_FORWARD_OR_SHADOW_OUTCOMES",
        },
        "rows": rows,
    }
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--parity-report", required=True, type=Path)
    parser.add_argument("--ladder-report", required=True, type=Path)
    parser.add_argument("--json-out", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    parity_report = load_parity_report(args.parity_report)
    ladder_report = load_ladder_report(args.ladder_report)
    report = build_report(parity_report, ladder_report)
    args.json_out.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")

    s = amap(report.get("summary"))
    print(f"FULL_REPORT={args.json_out}")
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("PRODUCTION_GATE_CHANGE=NO")
    print("THRESHOLD_CHANGE=NO")
    print(f"ACTIVE_ROOM_MIN_PCT={ACTIVE_ROOM_MIN_PCT}")
    for key in (
        "input_resolved_generation_count",
        "resolved_feature_generation_count",
        "discovery_generation_count",
        "discovery_target4_count",
        "discovery_invalidation_count",
        "historical_context_generation_count",
        "all_resolved_generation_count",
        "row_error_count",
        "fetch_error_count",
    ):
        print(f"{key.upper()}={s.get(key)}")
    print("DIRECTIONAL_DISCOVERY_CHECK=" + json.dumps(s.get("directional_discovery_check"), sort_keys=True))
    print("DISCOVERY_VOLUME_CLIMAX=" + json.dumps(s.get("discovery_volume_climax"), sort_keys=True))
    print(f"RESEARCH_DECISION={s.get('research_decision')}")
    return 0 if int(s.get("row_error_count") or 0) == 0 and int(s.get("fetch_error_count") or 0) == 0 else 3


if __name__ == "__main__":
    raise SystemExit(main())
