#!/usr/bin/env python3
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import statistics
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

SCHEMA_VERSION = "2.0.0"
MODEL = "SPOT_CONTINUATION_REARM_RESEARCH_V2"
V1_FILENAME = "spot_continuation_rearm_research_v1.py"


def _load_v1():
    path = Path(__file__).resolve().with_name(V1_FILENAME)
    if not path.exists():
        raise RuntimeError(f"RESEARCH_V1_DEPENDENCY_MISSING:{path}")
    spec = importlib.util.spec_from_file_location("spot_cont_rearm_v1_dep", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("RESEARCH_V1_IMPORT_SPEC_FAILED")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v1 = _load_v1()

DEFAULT_POSITIVE_CONTROLS = tuple(v1.DEFAULT_POSITIVE_CONTROLS)
CONTINUATION_MODES = {"CONTINUATION_RECLAIM", "PUMP_SQUEEZE", "INITIAL_IMPULSE_15M"}


def amap(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def alist(value: Any) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def fnum(value: Any) -> Optional[float]:
    return v1.fnum(value)


def parse_ts(value: Any):
    return v1.parse_ts(value)


def pct(current: Optional[float], reference: Optional[float]) -> Optional[float]:
    return v1.pct(current, reference)


def _risk_pct(price: Optional[float], invalid: Optional[float]) -> Optional[float]:
    if price is None or invalid is None or price <= 0 or invalid <= 0 or invalid >= price:
        return None
    return round((price - invalid) / price * 100.0, 6)


def _same_snapshot_key(s: Mapping[str, Any]) -> tuple[str, str, str, str]:
    price = fnum(s.get("price"))
    return (
        str(s.get("symbol") or "").upper(),
        str(s.get("snapshot_as_of") or ""),
        str(s.get("source") or ""),
        f"{price:.12g}" if price is not None else "",
    )


def enriched_snapshot_from_record(run_dir: Path, row: Mapping[str, Any], record: Mapping[str, Any], source: str) -> dict[str, Any]:
    snap = dict(v1.snapshot_from_record(run_dir, row, record, source))
    sr = amap(record.get("support_resistance"))
    pre = amap(record.get("pre_pump_structure"))
    reval = amap(record.get("revalidation")) or amap(row.get("revalidation"))
    strategy = amap(reval.get("strategy_trigger_contract"))
    risk = amap(record.get("pre_pump_risk_geometry")) or amap(sr.get("pre_pump_risk_geometry")) or amap(reval.get("pre_pump_risk_geometry"))
    retest = amap(record.get("retest_block")) or amap(reval.get("pre_pump_retest_acceptance"))
    phase = amap(amap(record.get("feature_snapshot")).get("recent_impulse_phase"))
    if not phase:
        phase = amap(amap(amap(record.get("feature_snapshot")).get("continuation_reclaim")).get("phase"))
    trade_plan = amap(record.get("trade_plan") or record.get("plan"))
    checks = amap(reval.get("checks"))
    snap.update({
        "revalidation_validated_at": reval.get("validated_at"),
        "strategy_trigger_contract": dict(strategy),
        "strategy_trigger_reason": strategy.get("reason"),
        "room_gate_applicable": sr.get("room_gate_applicable"),
        "canonical_room_available": sr.get("canonical_room_available"),
        "active_resistance_count": sr.get("active_resistance_count"),
        "active_support_count": sr.get("active_support_count"),
        "support_maturity_required": sr.get("support_maturity_required"),
        "revalidation_merged_timeframes": list(alist(sr.get("revalidation_merged_timeframes"))),
        "revalidation_refreshed_timeframes": list(alist(sr.get("revalidation_refreshed_timeframes"))),
        "pre_pump_retest_required": bool(pre.get("retest_required", False)),
        "pre_pump_retest_reasons": list(alist(pre.get("retest_reasons"))),
        "premium_zone": bool(pre.get("premium_zone", False)),
        "dealing_range_zone": pre.get("dealing_range_zone"),
        "pre_pump_risk_geometry": dict(risk),
        "retest_block": dict(retest),
        "phase": dict(phase),
        "trade_plan": dict(trade_plan),
        "core_price_not_chasing": checks.get("price_not_chasing"),
        "core_snr_room_gate": checks.get("snr_room_gate"),
        "core_pre_pump_retest_acceptance": checks.get("pre_pump_retest_acceptance"),
        "core_pre_pump_risk_geometry": checks.get("pre_pump_risk_geometry"),
        "core_strategy_trigger_contract": checks.get("strategy_trigger_contract"),
        "core_closed_trigger_confirmed": checks.get("closed_trigger_confirmed"),
        "core_closed_trigger_hold": checks.get("closed_trigger_hold"),
        "core_smc_direction_consistency": checks.get("smc_direction_consistency"),
        "core_support_maturity_gate": checks.get("support_maturity_gate"),
        "local_structural_risk_pct": _risk_pct(fnum(record.get("price")), fnum(sr.get("structural_invalid"))),
    })
    return snap


def read_enriched_snapshots(shadow_root: Path, symbols: set[str], earliest) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str, str]] = set()
    for run_dir in v1.list_run_dirs(shadow_root, earliest):
        for row in v1.iter_scan_rows(run_dir):
            symbol = str(row.get("symbol") or "").upper()
            if symbols and symbol not in symbols:
                continue
            for source in ("main", "pump"):
                record = amap(row.get(source))
                if not record:
                    continue
                snap = enriched_snapshot_from_record(run_dir, row, record, source.upper())
                key = _same_snapshot_key(snap)
                if key not in seen:
                    seen.add(key)
                    out.append(snap)
    out.sort(key=lambda s: parse_ts(s.get("snapshot_as_of")) or datetime.min.replace(tzinfo=UTC))
    return out


def blocker_expired_before(snapshot: Mapping[str, Any], events: Iterable[Mapping[str, Any]]) -> tuple[bool, list[dict[str, Any]]]:
    ts = parse_ts(snapshot.get("snapshot_as_of"))
    if ts is None:
        return False, []
    matches = []
    for raw in events:
        e = dict(raw)
        if not e.get("blocker_expired"):
            continue
        expired = parse_ts(e.get("expired_at"))
        if expired and expired <= ts:
            matches.append(e)
    return bool(matches), matches


def chase_reconstruction(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    local = fnum(snapshot.get("local_chase_pct"))
    limit = fnum(snapshot.get("local_max_chase_pct")) or 2.5
    core = snapshot.get("core_price_not_chasing")
    local_available = local is not None
    local_pass = local_available and local <= limit + 1e-9
    if core is True and local_pass:
        state = "AGREE_PASS"
    elif core is False and local_pass:
        state = "MISMATCH_CORE_FAIL_LOCAL_SAFE"
    elif core is False and local_available and not local_pass:
        state = "AGREE_FAIL"
    elif core is True and local_available and not local_pass:
        state = "MISMATCH_CORE_PASS_LOCAL_CHASED"
    elif core is None:
        state = "CORE_NOT_AVAILABLE"
    else:
        state = "LOCAL_REFERENCE_NOT_AVAILABLE"
    return {
        "state": state,
        "core_price_not_chasing": core,
        "local_chase_pct": local,
        "local_limit_pct": limit,
        "local_pass": local_pass if local_available else None,
        "local_reference": snapshot.get("local_reference"),
        "local_reference_source": snapshot.get("local_reference_source"),
    }


def room_reconstruction(snapshot: Mapping[str, Any], blocker_expired: bool) -> dict[str, Any]:
    room = fnum(snapshot.get("room_pct"))
    minimum = fnum(snapshot.get("room_min_pct")) or 4.0
    core = snapshot.get("core_snr_room_gate")
    gate_pass = bool(snapshot.get("room_pass"))
    nearest = amap(snapshot.get("nearest_resistance"))
    active_res = snapshot.get("active_resistance_count")
    canonical_available = snapshot.get("canonical_room_available")
    applicable = snapshot.get("room_gate_applicable")

    if room is not None:
        reconstructed = "PASS" if gate_pass and room + 1e-9 >= minimum else "FAIL"
        reason = "NUMERIC_CANONICAL_ROOM"
    elif gate_pass and not nearest and active_res == 0:
        reconstructed = "OPEN_ROOM_NO_ACTIVE_RESISTANCE"
        reason = "ROOM_GATE_PASS_WITH_ZERO_ACTIVE_RESISTANCE"
    elif blocker_expired:
        reconstructed = "NOT_AVAILABLE_AFTER_BLOCKER_EXPIRY"
        reason = "BLOCKER_EXPIRED_BUT_CANONICAL_ROOM_NOT_MATERIALIZED"
    else:
        reconstructed = "NOT_AVAILABLE"
        reason = "CANONICAL_ROOM_MISSING"

    mismatch = False
    if core is False and reconstructed in {"PASS", "OPEN_ROOM_NO_ACTIVE_RESISTANCE"}:
        mismatch = True
    if core is True and reconstructed == "FAIL":
        mismatch = True
    return {
        "state": reconstructed,
        "reason": reason,
        "core_snr_room_gate": core,
        "room_pct": room,
        "minimum_room_pct": minimum,
        "room_gate_pass": gate_pass,
        "nearest_resistance_id": nearest.get("zone_id"),
        "active_resistance_count": active_res,
        "canonical_room_available": canonical_available,
        "room_gate_applicable": applicable,
        "blocker_expired": blocker_expired,
        "core_context_mismatch": mismatch,
    }


def retest_reconstruction(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    mode = str(snapshot.get("mode") or "UNKNOWN").upper()
    trigger = amap(snapshot.get("trigger_state"))
    initial_status = str(trigger.get("initial_impulse_status") or "").upper()
    explicit_required = bool(snapshot.get("pre_pump_retest_required"))
    core = snapshot.get("core_pre_pump_retest_acceptance")

    if mode == "PRE_PUMP_STRUCTURE_ARMED":
        applicable = True
        reason = "PRE_PUMP_MODE"
    elif mode == "INITIAL_IMPULSE_15M" and initial_status == "WAIT_RETEST":
        applicable = True
        reason = "INITIAL_IMPULSE_WAIT_RETEST"
    elif explicit_required:
        applicable = True
        reason = "EXPLICIT_RETEST_REQUIRED"
    elif mode in CONTINUATION_MODES:
        applicable = False
        reason = "FRESH_CONTINUATION_WITHOUT_EXPLICIT_RETEST_REQUIREMENT"
    else:
        applicable = None
        reason = "APPLICABILITY_UNPROVEN"

    mismatch = bool(core is False and applicable is False)
    if applicable is True:
        state = "PASS" if core is True else "FAIL" if core is False else "NOT_AVAILABLE"
    elif applicable is False:
        state = "NOT_APPLICABLE_CANDIDATE"
    else:
        state = "NOT_AVAILABLE"
    return {
        "state": state,
        "reason": reason,
        "applicable": applicable,
        "core_pre_pump_retest_acceptance": core,
        "core_context_mismatch": mismatch,
        "explicit_retest_required": explicit_required,
        "initial_impulse_status": initial_status or None,
    }


def risk_reconstruction(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    mode = str(snapshot.get("mode") or "UNKNOWN").upper()
    core = snapshot.get("core_pre_pump_risk_geometry")
    risk = amap(snapshot.get("pre_pump_risk_geometry"))
    declared_applicable = risk.get("applicable")
    declared_passed = risk.get("passed")
    declared_reason = risk.get("reason")
    structural_risk = fnum(snapshot.get("local_structural_risk_pct"))

    if declared_applicable is False:
        state = "NOT_APPLICABLE"
        applicable = False
    elif declared_applicable is True:
        applicable = True
        state = "PASS" if declared_passed is True else "FAIL" if declared_passed is False else "NOT_AVAILABLE"
    elif mode != "PRE_PUMP_STRUCTURE_ARMED":
        applicable = False
        state = "NOT_APPLICABLE_CANDIDATE"
    else:
        applicable = None
        state = "NOT_AVAILABLE"

    mismatch = bool(core is False and applicable is False)
    return {
        "state": state,
        "applicable": applicable,
        "core_pre_pump_risk_geometry": core,
        "declared_applicable": declared_applicable,
        "declared_passed": declared_passed,
        "declared_reason": declared_reason,
        "recommended_invalid": risk.get("recommended_invalid"),
        "structural_invalid": snapshot.get("structural_invalid"),
        "local_structural_risk_pct": structural_risk,
        "core_context_mismatch": mismatch,
    }


def trigger_reconstruction(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    checks = amap(snapshot.get("revalidation_checks"))
    strategy = snapshot.get("core_strategy_trigger_contract")
    closed = snapshot.get("core_closed_trigger_confirmed")
    hold = snapshot.get("core_closed_trigger_hold")
    reason = snapshot.get("strategy_trigger_reason")
    fresh = bool(snapshot.get("fresh_structure_candidate"))
    failures = []
    if strategy is False:
        failures.append("strategy_trigger_contract")
    if closed is False:
        failures.append("closed_trigger_confirmed")
    if hold is False:
        failures.append("closed_trigger_hold")
    if failures:
        state = "FINAL_TRIGGER_PENDING"
    elif strategy is True and (closed is True or closed is None) and (hold is True or hold is None):
        state = "PASS"
    elif not checks:
        state = "NOT_AVAILABLE"
    else:
        state = "UNPROVEN"
    return {
        "state": state,
        "failures": failures,
        "strategy_reason": reason,
        "fresh_structure_candidate": fresh,
        "fresh_structure_but_core_trigger_failed": bool(fresh and strategy is False),
    }


def pit_revalidation_context(snapshot: Mapping[str, Any]) -> dict[str, Any]:
    snap_ts = parse_ts(snapshot.get("snapshot_as_of"))
    val_ts = parse_ts(snapshot.get("revalidation_validated_at"))
    delta = None
    if snap_ts and val_ts:
        delta = abs((val_ts - snap_ts).total_seconds())
    if delta is None:
        state = "TIMESTAMP_UNPROVEN"
    elif delta <= 300:
        state = "POINT_IN_TIME_ALIGNED"
    else:
        state = "POINT_IN_TIME_TIMESTAMP_MISMATCH"
    return {
        "state": state,
        "snapshot_as_of": snapshot.get("snapshot_as_of"),
        "validated_at": snapshot.get("revalidation_validated_at"),
        "absolute_delta_seconds": delta,
    }


def audit_snapshot(snapshot: Mapping[str, Any], blocker_expired: bool) -> dict[str, Any]:
    chase = chase_reconstruction(snapshot)
    room = room_reconstruction(snapshot, blocker_expired)
    retest = retest_reconstruction(snapshot)
    risk = risk_reconstruction(snapshot)
    trigger = trigger_reconstruction(snapshot)
    pit = pit_revalidation_context(snapshot)

    mismatches = []
    if str(chase.get("state", "")).startswith("MISMATCH_"):
        mismatches.append("LOCAL_CHASE_CORE_CONTEXT")
    if room.get("core_context_mismatch"):
        mismatches.append("ROOM_CORE_CONTEXT")
    if retest.get("core_context_mismatch"):
        mismatches.append("RETEST_APPLICABILITY")
    if risk.get("core_context_mismatch"):
        mismatches.append("RISK_APPLICABILITY")
    if pit.get("state") == "POINT_IN_TIME_TIMESTAMP_MISMATCH":
        mismatches.append("REVALIDATION_TIMESTAMP")

    genuine = []
    if room.get("state") == "FAIL":
        genuine.append("ROOM_BELOW_MIN")
    if risk.get("state") == "FAIL":
        genuine.append("RISK_GEOMETRY")
    if retest.get("state") == "FAIL":
        genuine.append("RETEST_PENDING")
    if snapshot.get("core_smc_direction_consistency") is False:
        genuine.append("SMC_DIRECTION")
    if snapshot.get("core_support_maturity_gate") is False:
        genuine.append("SUPPORT_MATURITY")

    trigger_pending = trigger.get("state") == "FINAL_TRIGGER_PENDING"
    strict_ready = v1.explicit_ready_evidence(snapshot)
    if strict_ready:
        primary = "STRICT_READY_EVIDENCE"
    elif genuine:
        primary = "GENUINE_HARD_BLOCK"
    elif trigger_pending:
        primary = "FINAL_TRIGGER_PENDING"
    elif mismatches:
        primary = "CORE_CONTEXT_MISMATCH_CANDIDATE"
    elif blocker_expired:
        primary = "REARM_PRE_READY"
    else:
        primary = "TRACK_ONLY"

    return {
        "primary_classification": primary,
        "core_context_mismatches": sorted(set(mismatches)),
        "genuine_hard_blocks": sorted(set(genuine)),
        "chase": chase,
        "room": room,
        "retest": retest,
        "risk": risk,
        "trigger": trigger,
        "point_in_time": pit,
    }


def _median(values: Iterable[Optional[float]]) -> Optional[float]:
    clean = [float(x) for x in values if x is not None and math.isfinite(float(x))]
    return round(statistics.median(clean), 6) if clean else None


def build_report(target: Path, symbols: set[str], macro_gap_hours: float) -> dict[str, Any]:
    v1_report = v1.build_report(target, symbols, macro_gap_hours)
    macros = alist(amap(v1_report.get("macro_episode")).get("episodes"))
    earliest = min((parse_ts(m.get("checkpoint_start")) for m in macros if isinstance(m, Mapping) and parse_ts(m.get("checkpoint_start"))), default=None)
    snapshots = read_enriched_snapshots(target / "shadow_acceptance_v3335", symbols, earliest)
    by_key = {_same_snapshot_key(s): s for s in snapshots}
    by_symbol = defaultdict(list)
    for s in snapshots:
        by_symbol[str(s.get("symbol") or "").upper()].append(s)

    expiry_events = alist(amap(v1_report.get("blocker_expiry")).get("events"))
    expiry_by_symbol = defaultdict(list)
    for e in expiry_events:
        if isinstance(e, Mapping):
            expiry_by_symbol[str(e.get("symbol") or "").upper()].append(dict(e))

    v1_candidates = alist(amap(v1_report.get("counterfactual")).get("candidates"))
    audited = []
    for raw in v1_candidates:
        if not isinstance(raw, Mapping):
            continue
        if raw.get("counterfactual_state") not in {"COUNTERFACTUAL_PRE_READY", "COUNTERFACTUAL_READY_ELIGIBLE"}:
            continue
        symbol = str(raw.get("symbol") or "").upper()
        # Match primarily by symbol/timestamp/price; source is not persisted in V1 candidate.
        candidates = [s for s in by_symbol.get(symbol, []) if str(s.get("snapshot_as_of") or "") == str(raw.get("snapshot_at") or "")]
        if raw.get("price") is not None:
            p = fnum(raw.get("price"))
            if p is not None:
                exact = [s for s in candidates if fnum(s.get("price")) is not None and abs(float(fnum(s.get("price"))) - p) <= max(1e-12, p * 1e-9)]
                if exact:
                    candidates = exact
        snap = candidates[0] if candidates else None
        if snap is None:
            continue
        expired, matching_expiry = blocker_expired_before(snap, expiry_by_symbol.get(symbol, []))
        audit = audit_snapshot(snap, expired)
        outcome = v1.snapshot_outcome(snap, by_symbol.get(symbol, []))
        audited.append({
            "symbol": symbol,
            "macro_episode_id": raw.get("macro_episode_id"),
            "snapshot_at": snap.get("snapshot_as_of"),
            "price": snap.get("price"),
            "mode": snap.get("mode"),
            "status": snap.get("status"),
            "v1_counterfactual_state": raw.get("counterfactual_state"),
            "blocker_expired": expired,
            "expired_blocker_count_before_snapshot": len(matching_expiry),
            "macro_move_pct": raw.get("macro_move_pct"),
            "local_chase_pct": snap.get("local_chase_pct"),
            "room_pct": snap.get("room_pct"),
            "structural_invalid": snap.get("structural_invalid"),
            **audit,
            **outcome,
        })

    class_counts = Counter(str(a.get("primary_classification")) for a in audited)
    mismatch_counts = Counter(m for a in audited for m in alist(a.get("core_context_mismatches")))
    hard_block_counts = Counter(m for a in audited for m in alist(a.get("genuine_hard_blocks")))
    chase_states = Counter(str(amap(a.get("chase")).get("state")) for a in audited)
    room_states = Counter(str(amap(a.get("room")).get("state")) for a in audited)
    retest_states = Counter(str(amap(a.get("retest")).get("state")) for a in audited)
    risk_states = Counter(str(amap(a.get("risk")).get("state")) for a in audited)
    trigger_states = Counter(str(amap(a.get("trigger")).get("state")) for a in audited)
    pit_states = Counter(str(amap(a.get("point_in_time")).get("state")) for a in audited)

    # Episode-dedup: prefer strict-ready, then context mismatch, then trigger pending, then hard block;
    # within the same rank keep the earliest snapshot to avoid hindsight-biased denominator inflation.
    rank = {
        "STRICT_READY_EVIDENCE": 5,
        "CORE_CONTEXT_MISMATCH_CANDIDATE": 4,
        "REARM_PRE_READY": 3,
        "FINAL_TRIGGER_PENDING": 2,
        "GENUINE_HARD_BLOCK": 1,
        "TRACK_ONLY": 0,
    }
    episode_best: dict[str, dict[str, Any]] = {}
    for a in audited:
        key = str(a.get("macro_episode_id") or f"{a.get('symbol')}:{a.get('snapshot_at')}")
        prev = episode_best.get(key)
        if prev is None:
            episode_best[key] = a
            continue
        ar = rank.get(str(a.get("primary_classification")), 0)
        pr = rank.get(str(prev.get("primary_classification")), 0)
        ats = parse_ts(a.get("snapshot_at")) or datetime.max.replace(tzinfo=UTC)
        pts = parse_ts(prev.get("snapshot_at")) or datetime.max.replace(tzinfo=UTC)
        if ar > pr or (ar == pr and ats < pts):
            episode_best[key] = a
    episode_rows = list(episode_best.values())
    episode_class_counts = Counter(str(a.get("primary_classification")) for a in episode_rows)
    outcome_counts = Counter(str(a.get("snapshot_order") or "NO_OUTCOME") for a in episode_rows)

    tut_rows = [a for a in audited if a.get("symbol") == "TUTUSDT"]
    tut_best = None
    for a in tut_rows:
        if tut_best is None:
            tut_best = a
            continue
        ar = rank.get(str(a.get("primary_classification")), 0)
        br = rank.get(str(tut_best.get("primary_classification")), 0)
        amfe = fnum(a.get("snapshot_mfe_pct")) or -999.0
        bmfe = fnum(tut_best.get("snapshot_mfe_pct")) or -999.0
        if (ar, amfe) > (br, bmfe):
            tut_best = a

    return {
        "schema_version": SCHEMA_VERSION,
        "model": MODEL,
        "read_only": True,
        "generated_at": datetime.now(UTC).isoformat(),
        "target": str(target),
        "symbols": sorted(symbols),
        "input_summary": {
            "v1_origin_snapshot_count": amap(v1_report.get("inputs")).get("origin_snapshot_count"),
            "v1_macro_episode_count": amap(v1_report.get("macro_episode")).get("count"),
            "enriched_snapshot_count": len(snapshots),
            "v1_counterfactual_candidate_count": len(v1_candidates),
            "v2_audited_pre_ready_snapshot_count": len(audited),
            "v2_episode_dedup_count": len(episode_rows),
        },
        "point_in_time_revalidation": {
            "classification_counts": dict(class_counts),
            "episode_classification_counts": dict(episode_class_counts),
            "core_context_mismatch_counts": dict(mismatch_counts),
            "genuine_hard_block_counts": dict(hard_block_counts),
            "chase_state_counts": dict(chase_states),
            "room_state_counts": dict(room_states),
            "retest_state_counts": dict(retest_states),
            "risk_state_counts": dict(risk_states),
            "trigger_state_counts": dict(trigger_states),
            "pit_state_counts": dict(pit_states),
            "episode_snapshot_outcome_counts": dict(outcome_counts),
            "episode_median_snapshot_mfe_pct": _median(a.get("snapshot_mfe_pct") for a in episode_rows),
            "episode_median_snapshot_mae_pct": _median(a.get("snapshot_mae_pct") for a in episode_rows),
            "audited_snapshots": audited,
            "episode_dedup": episode_rows,
        },
        "tut_positive_control": tut_best,
        "interpretation": {
            "mismatch_is_not_ready": "CORE_CONTEXT_MISMATCH_CANDIDATE is audit evidence only; it never creates READY.",
            "room_missing_after_expiry": "NOT_AVAILABLE_AFTER_BLOCKER_EXPIRY means old room blocker expired but fresh canonical room was not materialized in the same snapshot; it is not a PASS.",
            "retest_not_applicable_candidate": "Only emitted for continuation modes without explicit retest requirement; production contract is unchanged.",
            "risk_not_applicable": "A false pre-pump risk check outside pre-pump mode is flagged only as applicability mismatch candidate.",
            "snapshot_outcome": "Periodic scan snapshots are not ordered exchange replay.",
        },
        "safety": {
            "core_strategy_changed": False,
            "core_thresholds_changed": False,
            "ready_creation_changed": False,
            "executor_changed": False,
            "telegram_state_touched": False,
            "lifecycle_state_touched": False,
        },
    }


def print_compact(report: Mapping[str, Any]) -> None:
    ins = amap(report.get("input_summary"))
    pit = amap(report.get("point_in_time_revalidation"))
    print("SPOT_CONTINUATION_REARM_RESEARCH_V2")
    print("READ_ONLY=TRUE")
    print(f"ENRICHED_SNAPSHOT_COUNT={ins.get('enriched_snapshot_count', 0)}")
    print(f"AUDITED_PRE_READY_SNAPSHOT_COUNT={ins.get('v2_audited_pre_ready_snapshot_count', 0)}")
    print(f"EPISODE_DEDUP_COUNT={ins.get('v2_episode_dedup_count', 0)}")
    for key, value in sorted(amap(pit.get("classification_counts")).items()):
        print(f"CLASS_{key}={value}")
    mismatches = amap(pit.get("core_context_mismatch_counts"))
    print(f"LOCAL_CHASE_CORE_MISMATCH_COUNT={mismatches.get('LOCAL_CHASE_CORE_CONTEXT', 0)}")
    print(f"ROOM_CORE_MISMATCH_COUNT={mismatches.get('ROOM_CORE_CONTEXT', 0)}")
    print(f"RETEST_APPLICABILITY_MISMATCH_COUNT={mismatches.get('RETEST_APPLICABILITY', 0)}")
    print(f"RISK_APPLICABILITY_MISMATCH_COUNT={mismatches.get('RISK_APPLICABILITY', 0)}")
    print(f"REVALIDATION_TIMESTAMP_MISMATCH_COUNT={mismatches.get('REVALIDATION_TIMESTAMP', 0)}")
    print("ROOM_STATE_COUNTS=" + json.dumps(amap(pit.get("room_state_counts")), sort_keys=True))
    print("TRIGGER_STATE_COUNTS=" + json.dumps(amap(pit.get("trigger_state_counts")), sort_keys=True))
    print("EPISODE_OUTCOME_COUNTS=" + json.dumps(amap(pit.get("episode_snapshot_outcome_counts")), sort_keys=True))
    tut = amap(report.get("tut_positive_control"))
    if tut:
        print("TUT_V2_POSITIVE_CONTROL=FOUND")
        print(f"TUT_V2_CLASS={tut.get('primary_classification')}")
        print(f"TUT_V2_AT={tut.get('snapshot_at')}")
        print(f"TUT_V2_PRICE={tut.get('price')}")
        print(f"TUT_V2_MACRO_MOVE_PCT={tut.get('macro_move_pct')}")
        print(f"TUT_V2_LOCAL_CHASE_PCT={tut.get('local_chase_pct')}")
        print(f"TUT_V2_CHASE_STATE={amap(tut.get('chase')).get('state')}")
        print(f"TUT_V2_ROOM_STATE={amap(tut.get('room')).get('state')}")
        print(f"TUT_V2_RETEST_STATE={amap(tut.get('retest')).get('state')}")
        print(f"TUT_V2_RISK_STATE={amap(tut.get('risk')).get('state')}")
        print(f"TUT_V2_TRIGGER_STATE={amap(tut.get('trigger')).get('state')}")
        print("TUT_V2_CONTEXT_MISMATCHES=" + ",".join(alist(tut.get("core_context_mismatches"))))
        print("TUT_V2_GENUINE_BLOCKS=" + ",".join(alist(tut.get("genuine_hard_blocks"))))
        print(f"TUT_V2_SNAPSHOT_MFE_PCT={tut.get('snapshot_mfe_pct')}")
        print(f"TUT_V2_SNAPSHOT_ORDER={tut.get('snapshot_order')}")
    print("READY_CREATION_CHANGED=NO")
    print("CORE_THRESHOLDS_CHANGED=NO")
    print("EXECUTOR_CHANGED=NO")


def parse_symbols(raw: str) -> set[str]:
    return v1.parse_symbols(raw)


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only point-in-time continuation re-arm final-revalidation audit V2")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--symbols", default=",".join(DEFAULT_POSITIVE_CONTROLS))
    parser.add_argument("--macro-gap-hours", type=float, default=12.0)
    parser.add_argument("--json-out")
    parser.add_argument("--full-json", action="store_true")
    args = parser.parse_args()
    target = Path(args.target).resolve()
    if not target.is_dir():
        print(json.dumps({"error": "TARGET_NOT_FOUND", "target": str(target)}, indent=2))
        return 2
    report = build_report(target, parse_symbols(args.symbols), max(1.0, args.macro_gap_hours))
    if args.json_out:
        out = Path(args.json_out).resolve()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"FULL_REPORT={out}")
    if args.full_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
