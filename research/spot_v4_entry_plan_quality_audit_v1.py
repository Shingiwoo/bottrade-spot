#!/usr/bin/env python3
from __future__ import annotations

"""Causal, research-only entry-plan quality observer for Spot V4.

This module does not create an entry, READY, paper fill, Telegram signal, or
order.  It measures whether the already-frozen P3/P4 route contains a causal
BOS -> retest -> 5M confirmation sequence and compares that evidence with the
existing Planner V1.2 baseline.  Retests that occurred before confirmation are
never backdated into executable entries.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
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

MODEL = "SPOT_V4_ENTRY_PLAN_QUALITY_AUDIT_V1"
SCHEMA_VERSION = "1.0.0"
P4_MODEL = "SPOT_V4_P3_P4_SHADOW_INTAKE_V1"
AUTHORITY = "RESEARCH_SHADOW_ONLY"

RUNTIME = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_P4 = RUNTIME / "research/spot_v4_p3_p4_shadow_intake_v1/latest.json"
DEFAULT_SIGNAL_DIR = RUNTIME / "research/spot_v4_native_signal_union_v1/signals"
DEFAULT_OUTPUT_ROOT = RUNTIME / "research/spot_v4_entry_plan_quality_audit_v1"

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
    "historical_backfill": False,
    "historical_structure_reconstruction": False,
    "entry_backdating_allowed": False,
    "proposed_entry_price": None,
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
    if stamp.tzinfo is None:
        stamp = stamp.tz_localize("UTC")
    else:
        stamp = stamp.tz_convert("UTC")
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
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode()).hexdigest()


def _load(path: Path) -> dict[str, Any] | None:
    try:
        raw = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None
    return raw if isinstance(raw, dict) else None


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{hashlib.sha256(str(datetime.now(UTC)).encode()).hexdigest()[:8]}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n")
    tmp.replace(path)


def _same_number(left: Any, right: Any) -> bool:
    a = _float(left)
    b = _float(right)
    if a is None or b is None:
        return left in (None, "") and right in (None, "")
    scale = max(1.0, abs(a), abs(b))
    return abs(a - b) <= scale * 1e-12


def _resolve_legacy_setup_bos_tie(provenance: Mapping[str, Any]) -> dict[str, Any] | None:
    """Resolve only the frozen V1.1 equal-time 5M/15M serializer tie.

    Old signals remain immutable.  Compatibility is accepted only when the
    stored setup_structure channel contains a 15M BOS at exactly the same
    timestamp, level, and confirmation price as the top-level non-15M BOS.
    Any other mismatch remains fail-closed.
    """
    if str(provenance.get("first_bos_tf") or "").lower() == "15m":
        return None
    top_at = _ts(provenance.get("first_bos_at"))
    if top_at is None:
        return None
    for channel in provenance.get("channels") or []:
        if not isinstance(channel, Mapping):
            continue
        if str(channel.get("channel") or "") != "setup_structure":
            continue
        if str(channel.get("timeframe") or "").lower() != "15m":
            continue
        bos = channel.get("bullish_bos_after_choch")
        if not isinstance(bos, Mapping):
            continue
        if _ts(bos.get("event_at")) != top_at:
            continue
        if not _same_number(bos.get("level"), provenance.get("first_bos_level")):
            continue
        if not _same_number(bos.get("price"), provenance.get("first_bos_price")):
            continue
        return {
            "effective_first_bos_tf": "15m",
            "effective_first_bos_at": _iso(bos.get("event_at")),
            "effective_first_bos_level": _float(bos.get("level")),
            "effective_first_bos_price": _float(bos.get("price")),
            "resolution": "LEGACY_EQUAL_TIMESTAMP_SETUP_15M_TIE",
        }
    return None

def _frame_until(frame: pd.DataFrame, cutoff: datetime) -> pd.DataFrame:
    if frame is None or frame.empty or "close_time" not in frame.columns:
        return pd.DataFrame()
    result = frame.copy()
    close = pd.to_datetime(result["close_time"], utc=True, errors="coerce")
    result = result.loc[close <= pd.Timestamp(cutoff)].copy()
    result["close_time"] = pd.to_datetime(result["close_time"], utc=True, errors="coerce")
    return result.dropna(subset=["close_time"]).reset_index(drop=True)


def _pivot_dict(pivot: Any | None) -> dict[str, Any] | None:
    if pivot is None:
        return None
    return {
        "kind": pivot.kind,
        "price": float(pivot.price),
        "time": pivot.time,
        "confirmed_at": pivot.confirmed_at,
    }


def _matching_trigger_event(frame5: pd.DataFrame, trigger_at: datetime) -> dict[str, Any] | None:
    events = smc.structure_events(frame5, left=2, right=2).get("events") or []
    for event in reversed(events):
        event_at = _ts(event.get("event_at"))
        if event_at == trigger_at and str(event.get("direction") or "").upper() == "BULLISH":
            return dict(event)
    return None


def _atr_at(frame: pd.DataFrame, cutoff: datetime) -> float | None:
    if frame.empty:
        return None
    eligible = frame.index[pd.to_datetime(frame["close_time"], utc=True) <= pd.Timestamp(cutoff)]
    if len(eligible) == 0:
        return None
    atr = smc._atr(frame, 14)
    value = _float(atr.loc[eligible[-1]])
    return value if value is not None and value > 0 else None


def analyze_route(
    *,
    route: Mapping[str, Any],
    signal: Mapping[str, Any],
    planner: Mapping[str, Any],
    frame5: pd.DataFrame,
    frame15: pd.DataFrame,
) -> dict[str, Any]:
    symbol = str(route.get("symbol") or "").upper()
    detection_id = str(route.get("detection_id") or "")
    signal_id = str(route.get("signal_id") or "")
    cell = str(route.get("primary_cell") or "").upper()
    provenance = signal.get("structure_provenance") if isinstance(signal.get("structure_provenance"), Mapping) else {}

    decision = _ts(signal.get("decision_at"))
    legacy_bos_tie = _resolve_legacy_setup_bos_tie(provenance)
    effective_bos_tf = (legacy_bos_tie or {}).get("effective_first_bos_tf") or str(provenance.get("first_bos_tf") or "").lower()
    bos_at = _ts((legacy_bos_tie or {}).get("effective_first_bos_at") or provenance.get("first_bos_at"))
    trigger_at = _ts(provenance.get("entry_trigger_at"))
    bos_level = _float((legacy_bos_tie or {}).get("effective_first_bos_level") if legacy_bos_tie else provenance.get("first_bos_level"))
    errors: list[str] = []

    if str(signal.get("detection_id") or "") != detection_id:
        errors.append("SIGNAL_DETECTION_ID_MISMATCH")
    if str(signal.get("signal_id") or "") != signal_id:
        errors.append("SIGNAL_ID_MISMATCH")
    if str(signal.get("symbol") or "").upper() != symbol:
        errors.append("SIGNAL_SYMBOL_MISMATCH")
    if str(signal.get("matrix_cell") or "").upper() != cell:
        errors.append("SIGNAL_CELL_MISMATCH")
    if provenance.get("structure_provenance_complete") is not True:
        errors.append("STRUCTURE_PROVENANCE_INCOMPLETE")
    if effective_bos_tf != "15m":
        errors.append("FIRST_BOS_NOT_15M")
    if str(provenance.get("entry_trigger_tf") or "").lower() != "5m":
        errors.append("ENTRY_TRIGGER_NOT_5M")
    if decision is None or bos_at is None or trigger_at is None or bos_level is None:
        errors.append("CAUSAL_SEQUENCE_FIELDS_MISSING")
    elif not (bos_at <= trigger_at <= decision):
        errors.append("CAUSAL_TIME_ORDER_INVALID")

    pprov = str(route.get("p3_provenance_sha256") or "")
    sprov = str(provenance.get("provenance_sha256") or signal.get("provenance_sha256") or "")
    if pprov and sprov and pprov != sprov:
        errors.append("PROVENANCE_SHA_MISMATCH")
    if str(planner.get("source_signal_id") or signal_id) != signal_id:
        errors.append("PLANNER_SIGNAL_ID_MISMATCH")
    if str(planner.get("current_generation_id") or detection_id) != detection_id:
        errors.append("PLANNER_GENERATION_ID_MISMATCH")

    base = {
        "symbol": symbol,
        "detection_id": detection_id,
        "signal_id": signal_id,
        "matrix_cell": cell,
        "lane": str(route.get("primary_lane") or "").upper(),
        "strategy_family": str(route.get("primary_strategy") or "").upper(),
        "signal_decision_at": _iso(decision),
        "baseline_entry_type": planner.get("entry_type"),
        "baseline_entry_reference": planner.get("entry_reference"),
        "baseline_entry_plan_state": planner.get("entry_plan_state"),
        "baseline_invalidation_price": planner.get("invalidation_price"),
        "baseline_invalidation_source": planner.get("invalidation_source"),
        "baseline_targets": list(planner.get("targets") or []),
        "baseline_risk_pct": planner.get("risk_pct"),
        "baseline_rr_to_tp1": planner.get("rr_to_tp1"),
        "baseline_room_state": planner.get("room_state"),
        "baseline_remaining_room_pct": planner.get("remaining_room_pct"),
        "baseline_blockers": list(planner.get("evidence_missing") or []),
        "stored_first_bos_tf": provenance.get("first_bos_tf"),
        "effective_first_bos_tf": effective_bos_tf or None,
        "provenance_owner_resolution": (legacy_bos_tie or {}).get("resolution") if legacy_bos_tie else "NATIVE_TOP_LEVEL",
        "integrity": "FAIL" if errors else "PASS",
        "integrity_errors": errors,
        **SAFETY,
    }
    if errors:
        base.update({
            "sequence_state": "UNSAFE_SOURCE",
            "entry_archetype_evidence": "UNRESOLVED",
            "same_generation_action": "WAIT_SOURCE_INTEGRITY",
            "fresh_generation_policy_hint": None,
        })
        return base

    f5 = _frame_until(frame5, decision)
    f15 = _frame_until(frame15, decision)
    if f5.empty or f15.empty:
        base["integrity"] = "FAIL"
        base["integrity_errors"] = ["CAUSAL_FRAME_MISSING"]
        base["sequence_state"] = "UNSAFE_SOURCE"
        base["entry_archetype_evidence"] = "UNRESOLVED"
        base["same_generation_action"] = "WAIT_SOURCE_INTEGRITY"
        base["fresh_generation_policy_hint"] = None
        return base

    window5 = f5[(f5["close_time"] > pd.Timestamp(bos_at)) & (f5["close_time"] <= pd.Timestamp(trigger_at))].copy()
    touches = window5[(window5["low"].astype(float) <= bos_level) & (window5["high"].astype(float) >= bos_level)]
    accepted = touches[touches["close"].astype(float) >= bos_level]
    first_touch = touches.iloc[0] if not touches.empty else None
    first_accepted = accepted.iloc[0] if not accepted.empty else None

    _, lows5 = smc.confirmed_pivots(f5, left=2, right=2)
    prior_lows = [p for p in lows5 if _ts(p.confirmed_at) and _ts(p.confirmed_at) <= bos_at]
    post_lows = [p for p in lows5 if _ts(p.time) and _ts(p.time) > bos_at and _ts(p.confirmed_at) and _ts(p.confirmed_at) <= trigger_at]
    prior_low = prior_lows[-1] if prior_lows else None
    post_low = post_lows[-1] if post_lows else None
    confirmed_hl = bool(prior_low and post_low and float(post_low.price) > float(prior_low.price))

    trigger_event = _matching_trigger_event(f5, trigger_at)
    trigger_is_bos = bool(trigger_event and str(trigger_event.get("kind") or "").upper() == "BOS")
    retest_before_trigger = bool(first_accepted is not None and pd.Timestamp(first_accepted["close_time"]) < pd.Timestamp(trigger_at))
    sequence_complete = bool(retest_before_trigger and trigger_is_bos)

    atr5 = _atr_at(f5, trigger_at)
    atr15 = _atr_at(f15, bos_at)
    bos_rows = f15[pd.to_datetime(f15["close_time"], utc=True) <= pd.Timestamp(bos_at)]
    bos_body_atr = None
    if not bos_rows.empty and atr15:
        bar = bos_rows.iloc[-1]
        bos_body_atr = abs(float(bar["close"]) - float(bar["open"])) / atr15

    entry_reference = _float(planner.get("entry_reference"))
    invalidation = _float(planner.get("invalidation_price"))
    stop_distance_atr5 = None
    if entry_reference and invalidation and atr5 and entry_reference > invalidation:
        stop_distance_atr5 = (entry_reference - invalidation) / atr5
    chase_from_bos_pct = None
    if entry_reference and bos_level > 0:
        chase_from_bos_pct = (entry_reference / bos_level - 1.0) * 100.0

    blockers = [str(x) for x in planner.get("evidence_missing") or []]
    inside_resistance = any("INSIDE_ACTIVE_RESISTANCE" in item for item in blockers)
    if inside_resistance:
        same_action = "BLOCK_CURRENT_GENERATION"
        fresh_hint = "FRESH_GENERATION_BREAKOUT_RETEST_REEVALUATION" if sequence_complete else "FRESH_GENERATION_REEVALUATION"
    elif str(planner.get("entry_plan_state") or "") != "EVIDENCE_MISSING" and not blockers:
        same_action = "BASELINE_PLAN_UNCHANGED"
        fresh_hint = None
    else:
        same_action = "WAIT_PLANNER_EVIDENCE"
        fresh_hint = None

    base.update({
        "first_bos_at": _iso(bos_at),
        "first_bos_level": bos_level,
        "entry_trigger_at": _iso(trigger_at),
        "entry_trigger_type": provenance.get("entry_trigger_type"),
        "bos_level_touch_count_before_trigger": int(len(touches)),
        "bos_level_accepted_retest_count_before_trigger": int(len(accepted)),
        "first_bos_level_touch_at": _iso(first_touch["close_time"]) if first_touch is not None else None,
        "first_accepted_bos_retest_at": _iso(first_accepted["close_time"]) if first_accepted is not None else None,
        "retest_kind_observed": "BOS_LEVEL_TOUCH" if first_touch is not None else "NONE_OBSERVED",
        "retest_before_trigger": retest_before_trigger,
        "prior_confirmed_5m_low": _pivot_dict(prior_low),
        "post_bos_confirmed_5m_low": _pivot_dict(post_low),
        "confirmed_5m_hl_after_bos": confirmed_hl,
        "trigger_event": trigger_event,
        "trigger_is_confirmed_5m_bos": trigger_is_bos,
        "bos_to_trigger_minutes": round((trigger_at - bos_at).total_seconds() / 60.0, 6),
        "bos_to_first_accepted_retest_minutes": round((_ts(first_accepted["close_time"]) - bos_at).total_seconds() / 60.0, 6) if first_accepted is not None else None,
        "accepted_retest_to_trigger_minutes": round((trigger_at - _ts(first_accepted["close_time"])).total_seconds() / 60.0, 6) if first_accepted is not None else None,
        "bos_candle_body_atr15_ratio": round(bos_body_atr, 6) if bos_body_atr is not None else None,
        "trigger_atr5": round(atr5, 12) if atr5 is not None else None,
        "baseline_stop_distance_atr5": round(stop_distance_atr5, 6) if stop_distance_atr5 is not None else None,
        "baseline_entry_chase_from_bos_level_pct": round(chase_from_bos_pct, 6) if chase_from_bos_pct is not None else None,
        "sequence_state": "BOS_RETEST_5M_CONFIRMATION" if sequence_complete else ("BOS_RETEST_NO_MATCHING_5M_CONFIRMATION" if first_accepted is not None else "BOS_NO_ACCEPTED_RETEST_BEFORE_TRIGGER"),
        "entry_archetype_evidence": "BREAKOUT_RETEST_CONFIRMATION" if sequence_complete else "UNRESOLVED",
        "archetype_is_authoritative": False,
        "same_generation_action": same_action,
        "fresh_generation_policy_hint": fresh_hint,
        "backdated_retest_entry_forbidden": True,
        "quality_thresholds_applied": False,
    })
    base["evidence_sha256"] = _sha({k: v for k, v in base.items() if k != "evidence_sha256"})
    return base


def _validate_p4(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != P4_MODEL:
        errors.append("P4_MODEL_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("P4_INTEGRITY_NOT_PASS")
    if payload.get("ready_allowed") is not False:
        errors.append("P4_READY_AUTHORITY_UNSAFE")
    if payload.get("execution_effect") != "NONE":
        errors.append("P4_EXECUTION_EFFECT_UNSAFE")
    return errors


def run(
    *,
    p4_path: Path = DEFAULT_P4,
    signal_dir: Path = DEFAULT_SIGNAL_DIR,
    output_root: Path = DEFAULT_OUTPUT_ROOT,
    observed_at: Any | None = None,
    forward_not_before: Any | None = None,
    client: Any | None = None,
) -> dict[str, Any]:
    now = _ts(observed_at) or datetime.now(UTC)
    forward_cutoff = _ts(forward_not_before)
    p4 = _load(p4_path)
    if p4 is None:
        raise RuntimeError("P4_LATEST_MISSING")
    p4_errors = _validate_p4(p4)
    if p4_errors:
        raise RuntimeError("UNSAFE_P4:" + ",".join(p4_errors))
    client = client or BinancePublicClient()

    rows: list[dict[str, Any]] = []
    states: Counter[str] = Counter()
    archetypes: Counter[str] = Counter()
    baseline_types: Counter[str] = Counter()
    excluded_symbols: set[str] = set()
    fetch_errors: list[str] = []
    cohort_states: Counter[str] = Counter()
    forward_symbols: set[str] = set()
    forward_sequence_complete_count = 0

    for raw in p4.get("routes") or []:
        if not isinstance(raw, Mapping) or raw.get("p4_intake_accepted") is not True:
            continue
        route = dict(raw)
        symbol = str(route.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            excluded_symbols.add(symbol)
            continue
        signal_id = str(route.get("signal_id") or "")
        signal = _load(signal_dir / f"{signal_id}.json") if signal_id else None
        planner_path = Path(str(route.get("planner_path") or "")) if route.get("planner_path") else None
        planner = _load(planner_path) if planner_path else None
        if signal is None or planner is None:
            row = {
                "symbol": symbol,
                "detection_id": route.get("detection_id"),
                "signal_id": signal_id,
                "integrity": "FAIL",
                "integrity_errors": ["SIGNAL_OR_PLANNER_ARTIFACT_MISSING"],
                "sequence_state": "UNSAFE_SOURCE",
                "entry_archetype_evidence": "UNRESOLVED",
                "same_generation_action": "WAIT_SOURCE_INTEGRITY",
                **SAFETY,
            }
        else:
            decision = _ts(signal.get("decision_at"))
            if decision is None or decision > now:
                row = {
                    "symbol": symbol,
                    "detection_id": route.get("detection_id"),
                    "signal_id": signal_id,
                    "integrity": "FAIL",
                    "integrity_errors": ["SIGNAL_DECISION_CAUSALITY_INVALID"],
                    "sequence_state": "UNSAFE_SOURCE",
                    "entry_archetype_evidence": "UNRESOLVED",
                    "same_generation_action": "WAIT_SOURCE_INTEGRITY",
                    **SAFETY,
                }
            else:
                try:
                    f5 = client.get_klines(symbol, "5m", 240, as_of=pd.Timestamp(decision))
                    f15 = client.get_klines(symbol, "15m", 160, as_of=pd.Timestamp(decision))
                    row = analyze_route(route=route, signal=signal, planner=planner, frame5=f5, frame15=f15)
                except Exception as exc:
                    fetch_errors.append(f"{symbol}:{type(exc).__name__}:{exc}")
                    row = {
                        "symbol": symbol,
                        "detection_id": route.get("detection_id"),
                        "signal_id": signal_id,
                        "integrity": "FAIL",
                        "integrity_errors": [f"MARKET_FETCH_OR_ANALYSIS_ERROR:{type(exc).__name__}"],
                        "sequence_state": "UNSAFE_SOURCE",
                        "entry_archetype_evidence": "UNRESOLVED",
                        "same_generation_action": "WAIT_SOURCE_INTEGRITY",
                        **SAFETY,
                    }
        decision_at = _ts(row.get("signal_decision_at"))
        if forward_cutoff is None:
            cohort_state = "UNSCOPED_REFERENCE"
        elif decision_at is None:
            cohort_state = "UNSAFE_NO_DECISION_TIME"
        elif decision_at < forward_cutoff:
            cohort_state = "PRE_CUTOVER_REFERENCE"
        else:
            cohort_state = "FORWARD_SAMPLE"
            forward_symbols.add(symbol)
            if row.get("sequence_state") == "BOS_RETEST_5M_CONFIRMATION":
                forward_sequence_complete_count += 1
        row["cohort_state"] = cohort_state
        row["forward_eligible"] = cohort_state == "FORWARD_SAMPLE"
        cohort_states[cohort_state] += 1

        rows.append(row)
        states[str(row.get("sequence_state") or "UNKNOWN")] += 1
        archetypes[str(row.get("entry_archetype_evidence") or "UNRESOLVED")] += 1
        baseline_types[str(row.get("baseline_entry_type") or "UNKNOWN")] += 1
        key = f"{row.get('detection_id') or 'UNKNOWN'}__{row.get('signal_id') or 'UNKNOWN'}.json"
        _atomic_json(output_root / "evidence" / key, row)

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "authority": AUTHORITY,
        "observed_at": _iso(now),
        "integrity": "PASS" if not fetch_errors and all(r.get("integrity") == "PASS" for r in rows) else "PARTIAL",
        "source_p4_observed_at": p4.get("observed_at"),
        "source_p4_route_count": p4.get("route_count"),
        "source_p4_intake_accepted_count": p4.get("p4_intake_accepted_count"),
        "audited_route_count": len(rows),
        "excluded_route_count": len(excluded_symbols),
        "excluded_symbols": sorted(excluded_symbols),
        "sequence_state_counts": dict(sorted(states.items())),
        "entry_archetype_evidence_counts": dict(sorted(archetypes.items())),
        "baseline_entry_type_counts": dict(sorted(baseline_types.items())),
        "fetch_error_count": len(fetch_errors),
        "fetch_errors": fetch_errors[:20],
        "forward_not_before": _iso(forward_cutoff),
        "cohort_state_counts": dict(sorted(cohort_states.items())),
        "forward_route_count": sum(1 for row in rows if row.get("forward_eligible") is True),
        "forward_unique_symbol_count": len(forward_symbols),
        "forward_unique_symbols": sorted(forward_symbols),
        "forward_sequence_complete_count": forward_sequence_complete_count,
        "rows": rows,
        "contract": {
            "structure_owner": "EXISTING_P3_STRUCTURE_PROVENANCE",
            "smc_owner": "EXISTING_SCREENER_V33_SMC",
            "baseline_planner": "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_2",
            "retest_scope": "BOS_LEVEL_TOUCH_BEFORE_EXISTING_5M_TRIGGER",
            "fib_retest_classification": "NOT_IMPLEMENTED_IN_V1",
            "displacement_threshold": "NOT_FROZEN_IN_V1_CONTINUOUS_METRIC_ONLY",
            "no_entry_price_proposal": True,
            "no_backdated_retest_entry": True,
            "inside_active_resistance": "BLOCK_CURRENT_GENERATION",
            "fresh_generation_required_after_clearance": True,
            "forward_cohort_basis": "SIGNAL_DECISION_AT_GTE_IMMUTABLE_DEPLOYMENT_WATERMARK",
            "pre_cutover_rows_are_reference_only": True,
        },
        "market_fetch": True,
        "market_fetch_scope": "BINANCE_SPOT_CLOSED_5M_15M_AT_OR_BEFORE_SIGNAL_DECISION",
        **SAFETY,
    }
    summary["snapshot_sha256"] = _sha({k: v for k, v in summary.items() if k != "snapshot_sha256"})
    _atomic_json(output_root / "latest.json", summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--p4", type=Path, default=DEFAULT_P4)
    parser.add_argument("--signal-dir", type=Path, default=DEFAULT_SIGNAL_DIR)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--forward-not-before", default=None)
    args = parser.parse_args()
    result = run(
        p4_path=args.p4, signal_dir=args.signal_dir, output_root=args.output_root,
        forward_not_before=args.forward_not_before,
    )
    print(json.dumps(result, sort_keys=True, default=str))
    return 0 if result.get("integrity") in {"PASS", "PARTIAL"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
