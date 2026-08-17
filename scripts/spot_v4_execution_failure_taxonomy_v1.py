#!/usr/bin/env python3
from __future__ import annotations

"""Read-only THETA holdout + V4 execution-failure taxonomy research.

This audit performs two deliberately separate jobs:

1. Evaluate THETA, a newly matured direction-failure control, against the exact
   candidate rules already frozen by SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1.
   The rules are never refit with THETA.
2. Build a descriptive taxonomy for the six original
   REPAIR_LATE_OR_TIGHT_EXECUTION rows plus three mature partial-recovery rows
   (SYN, MITO, SNDKB). The taxonomy records timing/geometry facts but does not
   claim causality or promote a new READY policy.

No active runtime state, strategy thresholds, canonical READY decisions, or live
order settings are changed.
"""

import argparse
from collections import Counter
from collections.abc import Mapping
from datetime import UTC, datetime, timedelta
import importlib.util
import json
import math
from pathlib import Path
import sys
from typing import Any, Optional

import pandas as pd

MODEL = "SPOT_V4_EXECUTION_FAILURE_TAXONOMY_V1"
SCHEMA_VERSION = "1.0.0"
STATUS = "ACTIVE SHADOW / RESEARCH"
EXECUTION_EFFECT = "NONE"
STRATEGY_CHANGE = "NO"
COHORT_RESET = "NO"
LIVE_ORDER_CHANGE = "NO"
PRODUCTION_GATE_CHANGE = "NO"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_DIRECTION_REPORT = Path("/mnt/spot/ext/replay/spot_v4_ready_direction_quality_forensic_v1.json")
DEFAULT_ENTRY_REPORT = Path("/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json")
DEFAULT_REFRESH_REPORT = Path("/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1_unresolved_refresh.json")
DEFAULT_OUTPUT = Path("/mnt/spot/ext/replay/spot_v4_execution_failure_taxonomy_v1.json")

DIRECTION_MODEL = "SPOT_V4_READY_DIRECTION_QUALITY_FORENSIC_V1"
ENTRY_MODEL = "SPOT_V4_ENTRY_TIMING_FORENSIC_V1"
REPAIR_CLASS = "REPAIR_LATE_OR_TIGHT_EXECUTION"
DIRECTION_FAILURE_CLASS = "DIRECTION_FAILURE_CANDIDATE"
UNRESOLVED_CLASS = "UNRESOLVED_DIRECTION_OR_EXECUTION"

THETA_SIGNAL_ID = "V4R1-2490a093e075dd2713"
MATURE_PARTIAL_SIGNAL_IDS = frozenset({
    "V4R1-6fc2c78b11eb54ba50",  # SYN
    "V4R1-b5eb8620b78ffb2a47",  # MITO
    "V4R1-91ba87367a18c6f43e",  # SNDKB
})

EXPECTED_DIRECTION_SUMMARY = {
    "winner_count": 10,
    "direction_failure_count": 4,
    "feature_flag_count": 23,
    "candidate_rule_count": 15,
    "zero_winner_false_reject_rule_count": 5,
    "best_clean_direction_failure_reject_count": 1,
    "research_verdict": "NO_CLEAN_PRE_READY_DIRECTION_DISCRIMINATOR_IN_V1",
}

EXPECTED_CLEAN_RULES = frozenset({
    frozenset({"15M_OPPOSING_VOLUME_NOT_CONTRACTING", "1H_BULL_VOLUME_NOT_REACCELERATING"}),
    frozenset({"15M_OPPOSING_VOLUME_NOT_CONTRACTING", "1H_THREE_BAR_MOMENTUM_NON_POSITIVE"}),
    frozenset({"1H_BULL_VOLUME_NOT_REACCELERATING", "1H_THREE_BAR_MOMENTUM_NON_POSITIVE"}),
    frozenset({"1H_BULL_VOLUME_NOT_REACCELERATING", "4H_BULL_VOLUME_NOT_REACCELERATING"}),
    frozenset({"1H_THREE_BAR_MOMENTUM_NON_POSITIVE", "4H_BULL_VOLUME_NOT_REACCELERATING"}),
})


def _map(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    if isinstance(value, (tuple, set, frozenset)):
        return list(value)
    return []


def _fnum(value: Any) -> Optional[float]:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _ts(value: Any) -> Optional[datetime]:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.astimezone(UTC) if value.tzinfo else value.replace(tzinfo=UTC)
    try:
        stamp = pd.Timestamp(value)
    except Exception:
        return None
    if pd.isna(stamp):
        return None
    stamp = stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")
    return stamp.to_pydatetime()


def _read_json(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"JSON_REPORT_INVALID:{path}:{exc}") from exc
    if not isinstance(payload, Mapping):
        raise RuntimeError(f"JSON_REPORT_NOT_MAPPING:{path}")
    return dict(payload)


def _classification_name(row: Mapping[str, Any]) -> str:
    c = row.get("classification")
    if isinstance(c, Mapping):
        return str(c.get("classification") or "")
    return str(c or "")


def _reason_codes(row: Mapping[str, Any]) -> list[str]:
    c = row.get("classification")
    if isinstance(c, Mapping):
        return [str(item) for item in _list(c.get("reason_codes"))]
    return []


def _load_script(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"SCRIPT_IMPORT_SPEC_INVALID:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _normalized_rule(rule: Any) -> frozenset[str]:
    return frozenset(str(item) for item in _list(rule) if str(item))


def validate_frozen_direction_report(report: Mapping[str, Any]) -> dict[str, Any]:
    if str(report.get("model") or "") != DIRECTION_MODEL:
        raise RuntimeError("DIRECTION_REPORT_MODEL_MISMATCH")
    summary = _map(report.get("summary"))
    mismatches: dict[str, Any] = {}
    for key, expected in EXPECTED_DIRECTION_SUMMARY.items():
        actual = summary.get(key)
        if actual != expected:
            mismatches[key] = {"expected": expected, "actual": actual}
    freeze = _map(report.get("primary_cohort_freeze"))
    if freeze.get("exact_match") is not True:
        mismatches["primary_cohort_exact_match"] = {
            "expected": True,
            "actual": freeze.get("exact_match"),
        }
    rules = [dict(row) for row in _list(report.get("candidate_rules")) if isinstance(row, Mapping)]
    clean_rules = [row for row in rules if bool(row.get("zero_winner_false_reject"))]
    actual_clean = frozenset(_normalized_rule(row.get("rule")) for row in clean_rules)
    if actual_clean != EXPECTED_CLEAN_RULES:
        mismatches["clean_rules"] = {
            "expected": sorted([sorted(x) for x in EXPECTED_CLEAN_RULES]),
            "actual": sorted([sorted(x) for x in actual_clean]),
        }
    if len(rules) != 15:
        mismatches["candidate_rule_rows"] = {"expected": 15, "actual": len(rules)}
    if mismatches:
        raise RuntimeError("FROZEN_DIRECTION_RULESET_MISMATCH:" + json.dumps(mismatches, sort_keys=True))
    return {
        "validated": True,
        "candidate_rule_count": len(rules),
        "clean_rule_count": len(clean_rules),
        "clean_rules": [sorted(rule) for rule in sorted(EXPECTED_CLEAN_RULES, key=lambda x: "+".join(sorted(x)))],
    }


def rule_hit(flags: Any, rule: Any) -> bool:
    flag_set = {str(item) for item in _list(flags)}
    rule_set = _normalized_rule(rule)
    return bool(rule_set) and rule_set.issubset(flag_set)


def evaluate_theta_holdout(
    theta_feature_row: Mapping[str, Any],
    direction_report: Mapping[str, Any],
) -> dict[str, Any]:
    validate_frozen_direction_report(direction_report)
    if str(theta_feature_row.get("signal_id") or "") != THETA_SIGNAL_ID:
        raise RuntimeError("THETA_HOLDOUT_SIGNAL_ID_MISMATCH")
    rules = [dict(row) for row in _list(direction_report.get("candidate_rules")) if isinstance(row, Mapping)]
    results: list[dict[str, Any]] = []
    for row in rules:
        hit = rule_hit(theta_feature_row.get("flags"), row.get("rule"))
        results.append({
            "rule": list(_list(row.get("rule"))),
            "rule_type": row.get("rule_type"),
            "training_direction_failure_rejected": row.get("direction_failure_rejected"),
            "training_winner_false_rejected": row.get("winner_false_rejected"),
            "training_zero_winner_false_reject": bool(row.get("zero_winner_false_reject")),
            "theta_hit": hit,
        })
    clean = [row for row in results if row["training_zero_winner_false_reject"]]
    clean_hits = [row for row in clean if row["theta_hit"]]
    all_hits = [row for row in results if row["theta_hit"]]
    return {
        "signal_id": THETA_SIGNAL_ID,
        "symbol": theta_feature_row.get("symbol"),
        "flags": sorted(str(item) for item in _list(theta_feature_row.get("flags"))),
        "frozen_candidate_rule_count": len(results),
        "frozen_clean_rule_count": len(clean),
        "frozen_rule_hit_count": len(all_hits),
        "frozen_clean_rule_hit_count": len(clean_hits),
        "caught_by_any_frozen_clean_rule": bool(clean_hits),
        "clean_rule_hits": clean_hits,
        "all_rule_results": results,
        "rules_refit_with_theta": False,
        "holdout_verdict": (
            "THETA_HOLDOUT_CAUGHT_BY_FROZEN_CLEAN_RULE"
            if clean_hits
            else "THETA_HOLDOUT_NOT_CAUGHT_BY_FROZEN_CLEAN_RULES"
        ),
    }


def validate_theta_refresh_row(row: Mapping[str, Any]) -> None:
    if str(row.get("signal_id") or "") != THETA_SIGNAL_ID:
        raise RuntimeError("THETA_REFRESH_SIGNAL_ID_MISMATCH")
    if _classification_name(row) != DIRECTION_FAILURE_CLASS:
        raise RuntimeError("THETA_NOT_MATURE_DIRECTION_FAILURE")
    post = _map(row.get("post_stop_direction_probe"))
    if post.get("window_complete") is not True:
        raise RuntimeError("THETA_POST_STOP_WINDOW_NOT_COMPLETE")
    if bool(post.get("original_tp1_hit_after_stop")):
        raise RuntimeError("THETA_UNEXPECTED_POST_STOP_TP1_HIT")


def build_theta_feature_row(
    *,
    dq_mod: Any,
    theta_row: Mapping[str, Any],
    git_root: Path,
    runtime_root: Path,
    frame_lookback_hours: float = 96.0,
) -> dict[str, Any]:
    validate_theta_refresh_row(theta_row)
    baseline = _map(theta_row.get("baseline"))
    symbol = str(theta_row.get("symbol") or "").upper()
    snapshot_id = str(theta_row.get("snapshot_id") or "")
    generation_id = str(theta_row.get("generation_id") or "")
    ready_at = _ts(baseline.get("ready_at"))
    if not symbol or not snapshot_id or ready_at is None:
        raise RuntimeError("THETA_IDENTITY_OR_READY_INVALID")

    frozen_map = dq_mod.load_frozen_map(runtime_root)
    frozen = frozen_map.get(snapshot_id, {})
    if not frozen:
        raise RuntimeError("THETA_FROZEN_SNAPSHOT_MISSING")
    events = dq_mod.load_stage_events(runtime_root)
    client = dq_mod._load_client(git_root)
    start = ready_at - timedelta(hours=max(24.0, float(frame_lookback_hours)))
    frames_raw = {
        tf: dq_mod._fetch_frame(client, symbol, tf, start, ready_at)
        for tf in dq_mod.TIMEFRAMES
    }
    frames = {
        tf: dq_mod.frame_quality_features(frames_raw.get(tf), ready_at=ready_at)
        for tf in dq_mod.TIMEFRAMES
    }
    transition = dq_mod.blocker_transition_features(
        events,
        symbol=symbol,
        generation_id=generation_id,
        ready_at=ready_at,
        current_blockers=dq_mod._list(frozen.get("blockers")),
    )
    event_context = dq_mod._extract_event_context(theta_row, frozen)
    feature_row = {
        "symbol": symbol,
        "signal_id": THETA_SIGNAL_ID,
        "snapshot_id": snapshot_id,
        "generation_id": generation_id,
        "ready_at": ready_at.isoformat(),
        "entry_reference": baseline.get("entry_reference"),
        "invalid_below": baseline.get("invalid_below"),
        "canonical_tp1": baseline.get("canonical_tp1"),
        "event_context": event_context,
        "blocker_transition": transition,
        "frames": frames,
        "feature_provenance": {
            "same_feature_extractor_as_direction_v1": True,
            "frozen_snapshot_only": True,
            "stage_events_cutoff_at_ready": True,
            "closed_candles_cutoff_at_ready": True,
            "outcome_used_to_compute_features": False,
            "theta_used_to_refit_rules": False,
            "historical_orderbook_tradeflow_reconstructed": False,
        },
    }
    feature_row["flags"] = dq_mod._collect_flags(feature_row)
    feature_row["label_attached_after_feature_extraction"] = DIRECTION_FAILURE_CLASS
    return feature_row


def _best_earlier_timing(row: Mapping[str, Any]) -> dict[str, Any]:
    probes = _map(row.get("ema13_hold4_timing_probe"))
    candidates: list[dict[str, Any]] = []
    for tf in ("1m", "3m", "5m", "15m"):
        probe = probes.get(tf)
        if not isinstance(probe, Mapping):
            continue
        lead = _fnum(probe.get("lead_vs_rc1_ready_minutes"))
        improvement = _fnum(probe.get("entry_improvement_vs_rc1_pct"))
        if lead is None or lead <= 0:
            continue
        candidates.append({
            "timeframe": tf,
            "accepted_at": probe.get("accepted_at"),
            "lead_vs_rc1_ready_minutes": lead,
            "entry_improvement_vs_rc1_pct": improvement,
            "close": _fnum(probe.get("close")),
        })
    if not candidates:
        return {
            "available": False,
            "positive_entry_improvement": False,
            "candidate_count": 0,
        }
    candidates.sort(
        key=lambda item: (
            -float(item["lead_vs_rc1_ready_minutes"]),
            str(item["timeframe"]),
        )
    )
    selected = dict(candidates[0])
    selected.update({
        "available": True,
        "positive_entry_improvement": bool(
            selected.get("entry_improvement_vs_rc1_pct") is not None
            and float(selected["entry_improvement_vs_rc1_pct"]) > 0
        ),
        "candidate_count": len(candidates),
        "all_candidates": candidates,
        "selection": "MAX_PRE_READY_LEAD_DIAGNOSTIC_ONLY",
    })
    return selected


def _geometry_metrics(row: Mapping[str, Any]) -> dict[str, Any]:
    b = _map(row.get("baseline"))
    entry = _fnum(b.get("entry_reference"))
    stop = _fnum(b.get("invalid_below"))
    tp1 = _fnum(b.get("canonical_tp1"))
    risk_pct = tp1_pct = rr = None
    if entry is not None and entry > 0:
        if stop is not None and stop < entry:
            risk_pct = (entry - stop) / entry * 100.0
        if tp1 is not None and tp1 > entry:
            tp1_pct = (tp1 / entry - 1.0) * 100.0
        if stop is not None and tp1 is not None and stop < entry < tp1:
            risk = entry - stop
            if risk > 0:
                rr = (tp1 - entry) / risk
    return {
        "entry_reference": entry,
        "invalid_below": stop,
        "canonical_tp1": tp1,
        "risk_pct": round(risk_pct, 6) if risk_pct is not None else None,
        "tp1_distance_pct": round(tp1_pct, 6) if tp1_pct is not None else None,
        "rr_tp1": round(rr, 6) if rr is not None else None,
        "geometry_cause_proven": False,
    }


def _post_stop_metrics(row: Mapping[str, Any]) -> dict[str, Any]:
    b = _map(row.get("baseline"))
    post = _map(row.get("post_stop_direction_probe"))
    stop_at = _ts(b.get("event_at"))
    target_at = _ts(post.get("original_tp1_hit_after_stop_at"))
    delay = None
    if stop_at is not None and target_at is not None and target_at >= stop_at:
        delay = (target_at - stop_at).total_seconds() / 60.0
    return {
        "window_complete": bool(post.get("window_complete")),
        "observed_until": post.get("observed_until"),
        "original_tp1_hit_after_stop": bool(post.get("original_tp1_hit_after_stop")),
        "original_tp1_hit_after_stop_at": post.get("original_tp1_hit_after_stop_at"),
        "minutes_stop_to_original_tp1": round(delay, 6) if delay is not None else None,
        "max_high_pct_from_rc1_entry_after_stop": _fnum(post.get("max_high_pct_from_rc1_entry_after_stop")),
    }


def taxonomy_row(row: Mapping[str, Any], *, source_class: str) -> dict[str, Any]:
    if source_class not in {REPAIR_CLASS, "MATURE_PARTIAL_RECOVERY"}:
        raise ValueError("UNSUPPORTED_TAXONOMY_SOURCE_CLASS")
    timing = _best_earlier_timing(row)
    geometry = _geometry_metrics(row)
    post = _post_stop_metrics(row)
    flags: list[str] = []
    if timing.get("available"):
        flags.append("EARLIER_EMA13_HOLD4_AVAILABLE")
    if timing.get("positive_entry_improvement"):
        flags.append("EARLIER_ENTRY_IMPROVEMENT_POSITIVE")
    if post.get("original_tp1_hit_after_stop"):
        flags.append("ORIGINAL_TP1_REACHED_AFTER_STOP")
    mfe = _fnum(post.get("max_high_pct_from_rc1_entry_after_stop"))
    if source_class == "MATURE_PARTIAL_RECOVERY" and mfe is not None and mfe >= 2.0:
        flags.append("MATURE_PARTIAL_RECOVERY_2PCT_PLUS")

    if source_class == REPAIR_CLASS:
        if timing.get("available") and timing.get("positive_entry_improvement"):
            failure_mode = "TARGET_RECOVERY_AFTER_STOP_WITH_EARLIER_TIMING_EVIDENCE"
        elif timing.get("available"):
            failure_mode = "TARGET_RECOVERY_AFTER_STOP_WITH_EARLIER_HOLD_NO_PRICE_IMPROVEMENT"
        else:
            failure_mode = "TARGET_RECOVERY_AFTER_STOP_WITHOUT_EARLIER_TIMING_EVIDENCE"
    else:
        if timing.get("available") and timing.get("positive_entry_improvement"):
            failure_mode = "PARTIAL_RECOVERY_WITH_EARLIER_TIMING_EVIDENCE"
        else:
            failure_mode = "PARTIAL_RECOVERY_NO_CONFIRMED_TIMING_REPAIR"

    b = _map(row.get("baseline"))
    anchor = _map(row.get("structure_anchor"))
    ready = _ts(b.get("ready_at"))
    anchor_at = _ts(anchor.get("trigger_at"))
    anchor_age = None
    if ready is not None and anchor_at is not None and ready >= anchor_at:
        anchor_age = (ready - anchor_at).total_seconds() / 60.0

    return {
        "symbol": row.get("symbol"),
        "signal_id": row.get("signal_id"),
        "snapshot_id": row.get("snapshot_id"),
        "generation_id": row.get("generation_id"),
        "source_class": source_class,
        "failure_mode": failure_mode,
        "reason_codes": _reason_codes(row),
        "ready_at": b.get("ready_at"),
        "stop_event_at": b.get("event_at"),
        "structure_anchor_state": anchor.get("state"),
        "structure_anchor_at": anchor.get("trigger_at"),
        "structure_anchor_age_minutes": round(anchor_age, 6) if anchor_age is not None else None,
        "timing": timing,
        "geometry": geometry,
        "post_stop": post,
        "evidence_flags": sorted(flags),
        "causal_claim": "NONE",
        "fast_entry_policy_resurrected": False,
        "geometry_repair_policy_promoted": False,
    }


def select_execution_taxonomy_rows(
    entry_report: Mapping[str, Any],
    refresh_report: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if str(entry_report.get("model") or "") != ENTRY_MODEL:
        raise RuntimeError("ENTRY_REPORT_MODEL_MISMATCH")
    if str(refresh_report.get("model") or "") != ENTRY_MODEL:
        raise RuntimeError("REFRESH_REPORT_MODEL_MISMATCH")

    original_rows = [dict(row) for row in _list(entry_report.get("rows")) if isinstance(row, Mapping)]
    repair_rows = [row for row in original_rows if _classification_name(row) == REPAIR_CLASS]
    if len(repair_rows) != 6:
        raise RuntimeError(f"ORIGINAL_REPAIR_COHORT_COUNT_MISMATCH:{len(repair_rows)}!=6")

    refresh_rows = [dict(row) for row in _list(refresh_report.get("rows")) if isinstance(row, Mapping)]
    refresh_map = {str(row.get("signal_id") or ""): row for row in refresh_rows}
    partial_rows: list[dict[str, Any]] = []
    partial_errors: list[str] = []
    for signal_id in sorted(MATURE_PARTIAL_SIGNAL_IDS):
        row = refresh_map.get(signal_id)
        if row is None:
            partial_errors.append(f"MISSING:{signal_id}")
            continue
        post = _map(row.get("post_stop_direction_probe"))
        reasons = set(_reason_codes(row))
        if _classification_name(row) != UNRESOLVED_CLASS:
            partial_errors.append(f"CLASS:{signal_id}:{_classification_name(row)}")
            continue
        if post.get("window_complete") is not True:
            partial_errors.append(f"WINDOW:{signal_id}")
            continue
        if "PARTIAL_POST_STOP_RECOVERY" not in reasons:
            partial_errors.append(f"REASON:{signal_id}:{sorted(reasons)}")
            continue
        partial_rows.append(row)
    if partial_errors or len(partial_rows) != 3:
        raise RuntimeError("MATURE_PARTIAL_COHORT_MISMATCH:" + json.dumps(partial_errors, sort_keys=True))

    material: list[dict[str, Any]] = []
    for row in repair_rows:
        material.append(taxonomy_row(row, source_class=REPAIR_CLASS))
    for row in partial_rows:
        material.append(taxonomy_row(row, source_class="MATURE_PARTIAL_RECOVERY"))
    material.sort(key=lambda row: (str(row.get("ready_at") or ""), str(row.get("signal_id") or "")))
    return material, {
        "original_repair_count": len(repair_rows),
        "mature_partial_recovery_count": len(partial_rows),
        "taxonomy_count": len(material),
        "repair_signal_ids": sorted(str(row.get("signal_id") or "") for row in repair_rows),
        "mature_partial_signal_ids": sorted(MATURE_PARTIAL_SIGNAL_IDS),
        "exact_count_match": len(repair_rows) == 6 and len(partial_rows) == 3,
    }


def build_report(
    *,
    git_root: Path,
    runtime_root: Path,
    direction_report_path: Path,
    entry_report_path: Path,
    refresh_report_path: Path,
    frame_lookback_hours: float,
) -> dict[str, Any]:
    direction_report = _read_json(direction_report_path)
    entry_report = _read_json(entry_report_path)
    refresh_report = _read_json(refresh_report_path)
    frozen_rules = validate_frozen_direction_report(direction_report)

    refresh_rows = [dict(row) for row in _list(refresh_report.get("rows")) if isinstance(row, Mapping)]
    theta_candidates = [row for row in refresh_rows if str(row.get("signal_id") or "") == THETA_SIGNAL_ID]
    if len(theta_candidates) != 1:
        raise RuntimeError(f"THETA_REFRESH_ROW_COUNT_MISMATCH:{len(theta_candidates)}")

    dq_mod = _load_script(
        git_root / "scripts" / "ready_direction_quality_forensic_v1.py",
        "spot_v4_ready_direction_quality_forensic_v1_for_holdout",
    )
    theta_feature = build_theta_feature_row(
        dq_mod=dq_mod,
        theta_row=theta_candidates[0],
        git_root=git_root,
        runtime_root=runtime_root,
        frame_lookback_hours=frame_lookback_hours,
    )
    theta_holdout = evaluate_theta_holdout(theta_feature, direction_report)

    taxonomy_rows, taxonomy_freeze = select_execution_taxonomy_rows(entry_report, refresh_report)
    taxonomy_counts = Counter(str(row.get("failure_mode") or "") for row in taxonomy_rows)
    earlier_timing = sum(bool(_map(row.get("timing")).get("available")) for row in taxonomy_rows)
    positive_improvement = sum(bool(_map(row.get("timing")).get("positive_entry_improvement")) for row in taxonomy_rows)
    repair_target_recovery = sum(
        row.get("source_class") == REPAIR_CLASS
        and bool(_map(row.get("post_stop")).get("original_tp1_hit_after_stop"))
        for row in taxonomy_rows
    )

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat(),
        "status": STATUS,
        "read_only": True,
        "execution_effect": EXECUTION_EFFECT,
        "strategy_change": STRATEGY_CHANGE,
        "cohort_reset": COHORT_RESET,
        "live_order_change": LIVE_ORDER_CHANGE,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
        "source_reports": {
            "direction_quality_v1": str(direction_report_path),
            "entry_timing_v1": str(entry_report_path),
            "unresolved_refresh": str(refresh_report_path),
        },
        "frozen_direction_rules": frozen_rules,
        "theta_holdout": theta_holdout,
        "theta_feature_row": theta_feature,
        "execution_taxonomy_freeze": taxonomy_freeze,
        "execution_taxonomy_rows": taxonomy_rows,
        "summary": {
            "theta_frozen_clean_rule_hit_count": theta_holdout["frozen_clean_rule_hit_count"],
            "theta_caught_by_any_frozen_clean_rule": theta_holdout["caught_by_any_frozen_clean_rule"],
            "theta_holdout_verdict": theta_holdout["holdout_verdict"],
            "repair_cohort_count": taxonomy_freeze["original_repair_count"],
            "mature_partial_recovery_count": taxonomy_freeze["mature_partial_recovery_count"],
            "taxonomy_total": taxonomy_freeze["taxonomy_count"],
            "earlier_timing_evidence_count": earlier_timing,
            "positive_entry_improvement_count": positive_improvement,
            "repair_original_tp1_reached_after_stop_count": repair_target_recovery,
            "taxonomy_counts": dict(sorted(taxonomy_counts.items())),
            "research_verdict": "HOLD_DIRECTION_FILTER_ADVANCE_EXECUTION_ATTRIBUTION",
        },
        "safety": {
            "theta_used_to_refit_direction_rules": False,
            "candidate_rule_promoted": False,
            "fast_entry_policy_resurrected": False,
            "geometry_policy_promoted": False,
            "active_rc1_mutated": False,
            "canonical_ready_mutated": False,
            "microstructure_history_invented": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    summary = _map(report.get("summary"))
    holdout = _map(report.get("theta_holdout"))
    freeze = _map(report.get("execution_taxonomy_freeze"))
    print(MODEL)
    print("READ_ONLY=TRUE")
    print(f"THETA_SIGNAL_ID={THETA_SIGNAL_ID}")
    print(f"THETA_FROZEN_RULE_HIT_COUNT={holdout.get('frozen_rule_hit_count', 0)}")
    print(f"THETA_FROZEN_CLEAN_RULE_HIT_COUNT={holdout.get('frozen_clean_rule_hit_count', 0)}")
    print(
        "THETA_CAUGHT_BY_ANY_FROZEN_CLEAN_RULE="
        + str(bool(holdout.get("caught_by_any_frozen_clean_rule"))).upper()
    )
    print(f"THETA_HOLDOUT_VERDICT={holdout.get('holdout_verdict')}")
    print(f"REPAIR_COHORT_COUNT={freeze.get('original_repair_count', 0)}")
    print(f"MATURE_PARTIAL_RECOVERY_COUNT={freeze.get('mature_partial_recovery_count', 0)}")
    print(f"TAXONOMY_TOTAL={freeze.get('taxonomy_count', 0)}")
    print(f"EARLIER_TIMING_EVIDENCE_COUNT={summary.get('earlier_timing_evidence_count', 0)}")
    print(f"POSITIVE_ENTRY_IMPROVEMENT_COUNT={summary.get('positive_entry_improvement_count', 0)}")
    print(
        "REPAIR_ORIGINAL_TP1_REACHED_AFTER_STOP_COUNT="
        f"{summary.get('repair_original_tp1_reached_after_stop_count', 0)}"
    )
    print("TAXONOMY_COUNTS=" + json.dumps(summary.get("taxonomy_counts") or {}, sort_keys=True))
    print(f"RESEARCH_VERDICT={summary.get('research_verdict')}")
    print("STRATEGY_CHANGE=NO")
    print("COHORT_RESET=NO")
    print("LIVE_ORDER_CHANGE=NO")
    print("PRODUCTION_GATE_CHANGE=NO")
    print()
    print("THETA_FROZEN_CLEAN_RULE_HITS")
    clean_hits = _list(holdout.get("clean_rule_hits"))
    if not clean_hits:
        print("NONE")
    else:
        for row in clean_hits:
            if not isinstance(row, Mapping):
                continue
            print(
                "RULE=" + "+".join(str(item) for item in _list(row.get("rule")))
                + f" TRAIN_DIR_FAIL_REJECTED={row.get('training_direction_failure_rejected')}"
                + f" TRAIN_WINNER_FALSE_REJECTED={row.get('training_winner_false_rejected')}"
            )
    print()
    print("EXECUTION_TAXONOMY_ROWS")
    for row in _list(report.get("execution_taxonomy_rows")):
        if not isinstance(row, Mapping):
            continue
        timing = _map(row.get("timing"))
        post = _map(row.get("post_stop"))
        print(
            f"SYMBOL={row.get('symbol')} SIGNAL_ID={row.get('signal_id')}"
            f" SOURCE={row.get('source_class')} MODE={row.get('failure_mode')}"
            f" EARLY_TF={timing.get('timeframe')}"
            f" LEAD_MIN={timing.get('lead_vs_rc1_ready_minutes')}"
            f" ENTRY_IMPROVE_PCT={timing.get('entry_improvement_vs_rc1_pct')}"
            f" POST_STOP_MFE_PCT={post.get('max_high_pct_from_rc1_entry_after_stop')}"
            f" STOP_TO_TP1_MIN={post.get('minutes_stop_to_original_tp1')}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Frozen THETA holdout plus descriptive V4 execution-failure taxonomy"
    )
    parser.add_argument("--git-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--direction-report", type=Path, default=DEFAULT_DIRECTION_REPORT)
    parser.add_argument("--entry-report", type=Path, default=DEFAULT_ENTRY_REPORT)
    parser.add_argument("--refresh-report", type=Path, default=DEFAULT_REFRESH_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--frame-lookback-hours", type=float, default=96.0)
    args = parser.parse_args()

    report = build_report(
        git_root=args.git_root.resolve(),
        runtime_root=args.runtime_root.resolve(),
        direction_report_path=args.direction_report.resolve(),
        entry_report_path=args.entry_report.resolve(),
        refresh_report_path=args.refresh_report.resolve(),
        frame_lookback_hours=max(24.0, float(args.frame_lookback_hours)),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    print_compact(report)
    print(f"FULL_REPORT={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
