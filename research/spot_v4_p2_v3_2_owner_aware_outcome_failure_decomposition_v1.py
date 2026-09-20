#!/usr/bin/env python3
from __future__ import annotations

"""P2 V3.2 owner-aware outcome join + within-owner failure decomposition.

Input features are the immutable P2 V3.1 fixture. This stage never recomputes
those features. It joins post-decision outcome/execution evidence by exact
identity and produces a separate derived research dataset.

Outcome authorities:
* canonical MSP owner plans -> exact signal lifecycle
* Strategy Matrix detections -> exact detection-id 24h movement outcome
* Strategy Matrix P3/P4 planners -> no exact EPLR plan outcome exists; detection
  movement is attached only as secondary evidence, never as trade-plan outcome
* P0 replay -> optional post-stop recovery discovery evidence by exact signal_id
"""

import argparse
from collections import Counter, defaultdict
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import statistics
from typing import Any, Mapping

MODEL = "SPOT_V4_P2_V3_2_OWNER_AWARE_OUTCOME_FAILURE_DECOMPOSITION_V1"
SCHEMA_VERSION = "1.0.0"

CLASS_ORDER = (
    "GOOD",
    "TARGET_GEOMETRY_DEFECT",
    "INVALIDATION_GEOMETRY_DEFECT",
    "ENTRY_GEOMETRY_DEFECT",
    "ALT_PROFILE",
    "MANAGEMENT_PROFILE",
    "PROFILE_BLOCKER",
    "UNRESOLVED",
)

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "production_eligible": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "telegram_mutation": False,
    "paper_execution_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "runtime_mutation": False,
    "outcome_allowed_for_research_discovery": True,
    "outcome_allowed_for_forward_classification": False,
    "global_blocker_from_single_profile_allowed": False,
}


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def sha_value(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def sha_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(raw)


def fnum(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def median(values: list[float]) -> float | None:
    return round(float(statistics.median(values)), 6) if values else None


def selected_file_manifest(paths: list[Path]) -> dict[str, Any]:
    rows: list[dict[str, str]] = []
    for path in sorted(paths, key=lambda p: p.name):
        raw = path.read_bytes()
        rows.append({"name": path.name, "sha256": sha_bytes(raw)})
    return {
        "file_count": len(rows),
        "manifest_sha256": sha_value(rows),
        "first_file": rows[0]["name"] if rows else None,
        "last_file": rows[-1]["name"] if rows else None,
    }


def lifecycle_order(signal: Mapping[str, Any]) -> dict[str, Any]:
    first_hit = signal.get("first_hit_at")
    first_hit = first_hit if isinstance(first_hit, Mapping) else {}
    tp1_at = first_hit.get("TP1")
    invalid_at = signal.get("invalid_at")
    tp = parse_ts(tp1_at)
    inv = parse_ts(invalid_at)

    if tp is not None and inv is not None:
        if tp < inv:
            state = "TP1_FIRST"
        elif inv < tp:
            state = "STOP_FIRST"
        else:
            state = "AMBIGUOUS_SAME_TIMESTAMP"
    elif tp is not None:
        state = "TP1_FIRST"
    elif inv is not None:
        state = "STOP_FIRST"
    elif str(signal.get("state") or "") == "OPEN":
        state = "OPEN"
    else:
        state = "UNRESOLVED"

    return {
        "state": state,
        "tp1_at": tp1_at,
        "invalid_at": invalid_at,
        "source_state": signal.get("state"),
        "highest_tp_hit": int(signal.get("highest_tp_hit") or 0),
        "same_bar_ambiguity": signal.get("same_bar_ambiguity"),
        "decisive": state in {"TP1_FIRST", "STOP_FIRST"},
    }


def movement_outcome(row: Mapping[str, Any]) -> dict[str, Any]:
    up = row.get("up_hits")
    up = dict(up) if isinstance(up, Mapping) else {}
    down = row.get("down_hits")
    down = dict(down) if isinstance(down, Mapping) else {}
    horizons = row.get("horizon_returns_pct")
    horizons = dict(horizons) if isinstance(horizons, Mapping) else {}
    age = fnum(row.get("age_min"))
    terminal = bool(row.get("terminal"))
    return {
        "outcome_authority": "DETECTION_MOVEMENT_24H",
        "detection_id": row.get("detection_id"),
        "age_min": age,
        "complete_24h": terminal and age is not None and age >= 1440.0,
        "terminal": terminal,
        "terminal_at": row.get("terminal_at"),
        "last_settled_at": row.get("last_settled_at"),
        "entry_price": fnum(row.get("entry_price")),
        "current_return_pct": fnum(row.get("current_return_pct")),
        "mfe_pct": fnum(row.get("mfe_pct")),
        "mae_pct": fnum(row.get("mae_pct")),
        "max_price": fnum(row.get("max_price")),
        "min_price": fnum(row.get("min_price")),
        "up_hits": up,
        "down_hits": down,
        "horizon_returns_pct": horizons,
        "plus4_reached": "4" in up,
        "plus8_reached": "8" in up,
        "plus12_reached": "12" in up,
        "plus20_reached": "20" in up,
    }


def msp_outcome(signal: Mapping[str, Any]) -> dict[str, Any]:
    order = lifecycle_order(signal)
    first_hit = signal.get("first_hit_at")
    first_hit = dict(first_hit) if isinstance(first_hit, Mapping) else {}
    return {
        "outcome_authority": "FULL_PLAN_LIFECYCLE",
        "signal_id": signal.get("signal_id"),
        "decision_at": signal.get("decision_at"),
        "fill_at": signal.get("fill_at"),
        "fill_price": fnum(signal.get("fill_price")),
        "observed_at": signal.get("observed_at"),
        "state": signal.get("state"),
        "highest_tp_hit": int(signal.get("highest_tp_hit") or 0),
        "first_hit_at": first_hit,
        "invalid_at": signal.get("invalid_at"),
        "mfe_pct": fnum(signal.get("mfe_pct")),
        "mae_pct": fnum(signal.get("mae_pct")),
        "same_bar_ambiguity": signal.get("same_bar_ambiguity"),
        "lifecycle": order,
    }


def p0_compact(row: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(row, Mapping):
        return None
    return {
        "model": row.get("model"),
        "signal_id": row.get("signal_id"),
        "baseline_outcome": row.get("baseline_outcome"),
        "old_tp1_reached_after_decision": bool(row.get("old_tp1_reached_after_decision")),
        "successor_outcome": row.get("successor_outcome"),
        "successor_archetype": row.get("successor_archetype"),
        "integrity": row.get("integrity"),
    }


def classify_owner_plan(
    *,
    plan: Mapping[str, Any],
    exact_plan_outcome: Mapping[str, Any] | None,
    detection_movement: Mapping[str, Any] | None,
    p0: Mapping[str, Any] | None,
) -> dict[str, Any]:
    geometry = plan.get("plan_geometry")
    geometry = geometry if isinstance(geometry, Mapping) else {}
    core_errors = set(str(x) for x in geometry.get("core_errors") or [])
    contract_errors = set(str(x) for x in geometry.get("contract_errors") or [])
    evidence: list[str] = []
    secondary: list[str] = []
    confidence = "DESCRIPTIVE"

    if "ENTRY_INVALID" in core_errors:
        research_class = "ENTRY_GEOMETRY_DEFECT"
        confidence = "STRUCTURAL"
        evidence.append("ENTRY_INVALID_AT_FROZEN_PLAN")
    elif core_errors & {"STOP_INVALID", "STOP_NOT_BELOW_ENTRY"}:
        research_class = "INVALIDATION_GEOMETRY_DEFECT"
        confidence = "STRUCTURAL"
        evidence.extend(sorted(core_errors & {"STOP_INVALID", "STOP_NOT_BELOW_ENTRY"}))
    elif core_errors & {"TARGETS_MISSING", "TARGET_LADDER_NON_INCREASING", "TP1_NOT_ABOVE_ENTRY"}:
        research_class = "TARGET_GEOMETRY_DEFECT"
        confidence = "STRUCTURAL"
        evidence.extend(sorted(core_errors))
    elif contract_errors or geometry.get("current_research_target_contract_pass") is False:
        research_class = "TARGET_GEOMETRY_DEFECT"
        confidence = "CONTRACT"
        evidence.append("TP1_BELOW_CURRENT_RESEARCH_CONTRACT")
    elif not isinstance(exact_plan_outcome, Mapping):
        research_class = "UNRESOLVED"
        confidence = "OUTCOME_SCOPE_LIMITED"
        evidence.append("NO_EXACT_PLAN_OUTCOME_JOIN")
        if isinstance(detection_movement, Mapping):
            if detection_movement.get("plus4_reached"):
                secondary.append("DETECTION_MOVEMENT_PLUS4_SUPPORTIVE_ONLY")
            if detection_movement.get("complete_24h"):
                secondary.append("DETECTION_MOVEMENT_24H_COMPLETE")
            else:
                secondary.append("DETECTION_MOVEMENT_WAIT_HORIZON")
    else:
        lifecycle = exact_plan_outcome.get("lifecycle")
        lifecycle = lifecycle if isinstance(lifecycle, Mapping) else {}
        state = str(lifecycle.get("state") or "")
        highest = int(exact_plan_outcome.get("highest_tp_hit") or 0)
        if state == "TP1_FIRST":
            research_class = "GOOD"
            confidence = "DECISIVE_FULL_PLAN"
            evidence.append("EXACT_PLAN_TP1_FIRST")
            tp1_at = parse_ts(lifecycle.get("tp1_at"))
            inv_at = parse_ts(lifecycle.get("invalid_at"))
            if highest == 1 and tp1_at is not None and inv_at is not None and tp1_at < inv_at:
                secondary.append("MANAGEMENT_PROFILE_CANDIDATE")
                evidence.append("TP1_ONLY_THEN_INVALIDATED")
        elif state == "STOP_FIRST":
            p0_ok = (
                isinstance(p0, Mapping)
                and str(p0.get("baseline_outcome") or "") == "STOP_FIRST"
                and bool(p0.get("old_tp1_reached_after_decision"))
                and str(p0.get("integrity") or "") == "PASS"
            )
            if p0_ok:
                research_class = "ENTRY_GEOMETRY_DEFECT"
                confidence = "CANDIDATE_POST_STOP_RECOVERY"
                evidence.extend(
                    [
                        "EXACT_PLAN_STOP_FIRST",
                        "P0_OLD_TP1_REACHED_AFTER_DECISION",
                    ]
                )
            else:
                research_class = "UNRESOLVED"
                confidence = "DECISIVE_FAILURE_UNDECOMPOSED"
                evidence.append("EXACT_PLAN_STOP_FIRST")
                if isinstance(p0, Mapping):
                    evidence.append("P0_RECOVERY_NOT_CONFIRMED")
        elif state == "OPEN":
            research_class = "UNRESOLVED"
            confidence = "WAIT_HORIZON"
            evidence.append("EXACT_PLAN_STILL_OPEN")
        elif state == "AMBIGUOUS_SAME_TIMESTAMP":
            research_class = "UNRESOLVED"
            confidence = "AMBIGUOUS_ORDER"
            evidence.append("TP1_AND_STOP_SAME_TIMESTAMP")
        else:
            research_class = "UNRESOLVED"
            confidence = "OUTCOME_UNRESOLVED"
            evidence.append("EXACT_PLAN_OUTCOME_UNRESOLVED")

    if isinstance(p0, Mapping) and bool(p0.get("old_tp1_reached_after_decision")):
        secondary.append("POST_STOP_OR_POST_DECISION_OLD_TP1_RECOVERY_EVIDENCE")

    return {
        "research_class": research_class,
        "confidence": confidence,
        "evidence": sorted(set(evidence)),
        "secondary_hypotheses": sorted(set(secondary)),
        "profile_blocker_promoted": False,
        "production_eligible": False,
    }


def summarize_movement(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    complete = [r for r in rows if r.get("complete_24h")]
    mfe = [float(x) for r in complete if (x := fnum(r.get("mfe_pct"))) is not None]
    mae = [float(x) for r in complete if (x := fnum(r.get("mae_pct"))) is not None]
    def hit(key: str) -> int:
        return sum(bool(r.get(key)) for r in complete)
    n = len(complete)
    return {
        "row_count": len(rows),
        "complete_24h_count": n,
        "wait_horizon_count": len(rows) - n,
        "plus4_hit_count": hit("plus4_reached"),
        "plus4_rate": round(hit("plus4_reached") / n, 6) if n else None,
        "plus8_hit_count": hit("plus8_reached"),
        "plus8_rate": round(hit("plus8_reached") / n, 6) if n else None,
        "plus12_hit_count": hit("plus12_reached"),
        "plus12_rate": round(hit("plus12_reached") / n, 6) if n else None,
        "plus20_hit_count": hit("plus20_reached"),
        "plus20_rate": round(hit("plus20_reached") / n, 6) if n else None,
        "median_mfe_pct": median(mfe),
        "median_mae_pct": median(mae),
    }


def build(
    *,
    v31_fixture: Path,
    early_current_dir: Path,
    msp_signal_dir: Path,
    p0_replay_path: Path,
    observed_at: str | None = None,
) -> dict[str, Any]:
    v31_raw = v31_fixture.read_bytes()
    v31 = json.loads(v31_raw)
    if not isinstance(v31, Mapping):
        raise ValueError("V31_FIXTURE_OBJECT_REQUIRED")
    if v31.get("dataset_sha256") != "21258bccf31bbcf079bec7edd07302f628b67ea24b3f51e8af6e8db7c02770ee":
        raise ValueError("V31_DATASET_SHA_MISMATCH")

    frozen_rows = list(v31.get("rows") or [])
    detection_rows = {
        str(r.get("detection_id")): r
        for r in frozen_rows
        if isinstance(r, Mapping) and r.get("cluster_type") == "DETECTION"
    }
    generation_rows = {
        str(r.get("generation_id")): r
        for r in frozen_rows
        if isinstance(r, Mapping) and r.get("cluster_type") == "GENERATION"
    }

    early_outcomes: dict[str, dict[str, Any]] = {}
    early_paths: list[Path] = []
    missing_early: list[str] = []
    for detection_id in sorted(detection_rows):
        path = early_current_dir / f"{detection_id}.json"
        if not path.is_file():
            missing_early.append(detection_id)
            continue
        row = load_json(path)
        if str(row.get("detection_id") or "") != detection_id:
            raise ValueError(f"EARLY_OUTCOME_ID_MISMATCH:{detection_id}")
        early_outcomes[detection_id] = row
        early_paths.append(path)

    required_signal_ids: set[str] = set()
    for row in frozen_rows:
        if not isinstance(row, Mapping):
            continue
        for plan in row.get("owner_plans") or []:
            if not isinstance(plan, Mapping):
                continue
            if plan.get("plan_namespace") in {
                "CANONICAL_MSP_CONTINUATION",
                "CANONICAL_MSP_MACRO_SCALP",
            }:
                sid = str(plan.get("signal_id") or "")
                if sid:
                    required_signal_ids.add(sid)

    msp_outcomes: dict[str, dict[str, Any]] = {}
    msp_paths: list[Path] = []
    missing_msp: list[str] = []
    for sid in sorted(required_signal_ids):
        path = msp_signal_dir / f"{sid}.json"
        if not path.is_file():
            missing_msp.append(sid)
            continue
        signal = load_json(path)
        if str(signal.get("signal_id") or "") != sid:
            raise ValueError(f"MSP_OUTCOME_ID_MISMATCH:{sid}")
        msp_outcomes[sid] = signal
        msp_paths.append(path)

    p0_raw = p0_replay_path.read_bytes()
    p0 = json.loads(p0_raw)
    p0_by_signal = {
        str(r.get("signal_id")): r
        for r in p0.get("rows") or []
        if isinstance(r, Mapping) and r.get("signal_id")
    }

    movement_rows: list[dict[str, Any]] = []
    movement_by_detection: dict[str, dict[str, Any]] = {}
    for detection_id, frozen in sorted(detection_rows.items()):
        source = early_outcomes.get(detection_id)
        if source is None:
            continue
        out = movement_outcome(source)
        movement_by_detection[detection_id] = out
        movement_rows.append(
            {
                "cluster_id": frozen.get("cluster_id"),
                "detection_id": detection_id,
                "symbol": frozen.get("symbol"),
                "matched_cells": list(((frozen.get("matrix") or {}).get("matched_cells") or [])),
                "primary_owner_cell": ((frozen.get("owner_registration") or {}).get("primary_cell")),
                "outcome": out,
            }
        )

    owner_plan_rows: list[dict[str, Any]] = []
    class_counts = Counter()
    by_namespace: dict[str, Counter[str]] = defaultdict(Counter)
    by_owner: dict[str, Counter[str]] = defaultdict(Counter)
    by_owner_version: dict[str, Counter[str]] = defaultdict(Counter)
    by_lane: dict[str, Counter[str]] = defaultdict(Counter)
    confidence_counts: Counter[str] = Counter()
    management_candidates = 0
    exact_plan_outcome_count = 0
    no_exact_plan_outcome_count = 0
    p0_join_count = 0

    for frozen in frozen_rows:
        if not isinstance(frozen, Mapping):
            continue
        detection_id = frozen.get("detection_id")
        movement = movement_by_detection.get(str(detection_id)) if detection_id else None
        for plan in frozen.get("owner_plans") or []:
            if not isinstance(plan, Mapping):
                continue
            namespace = str(plan.get("plan_namespace") or "")
            signal_id = str(plan.get("signal_id") or "")
            exact = None
            if namespace in {"CANONICAL_MSP_CONTINUATION", "CANONICAL_MSP_MACRO_SCALP"}:
                signal = msp_outcomes.get(signal_id)
                if signal is not None:
                    exact = msp_outcome(signal)
                    exact_plan_outcome_count += 1
            else:
                no_exact_plan_outcome_count += 1

            p0_row = p0_by_signal.get(signal_id) if signal_id else None
            if p0_row is not None:
                p0_join_count += 1
            p0_view = p0_compact(p0_row)

            decomp = classify_owner_plan(
                plan=plan,
                exact_plan_outcome=exact,
                detection_movement=movement,
                p0=p0_view,
            )
            rc = decomp["research_class"]
            class_counts[rc] += 1
            by_namespace[namespace][rc] += 1
            by_namespace[namespace]["TOTAL"] += 1

            owner = (
                str(plan.get("matrix_cell") or "")
                or str(plan.get("owner_strategy_id") or "")
                or namespace
            )
            by_owner[owner][rc] += 1
            by_owner[owner]["TOTAL"] += 1
            owner_version = f"{plan.get('owner_strategy_id') or namespace}@{plan.get('owner_strategy_version') or 'MISSING'}"
            by_owner_version[owner_version][rc] += 1
            by_owner_version[owner_version]["TOTAL"] += 1
            confidence_counts[str(decomp.get("confidence") or "MISSING")] += 1
            lane = str(plan.get("lane") or "MISSING")
            by_lane[lane][rc] += 1
            by_lane[lane]["TOTAL"] += 1

            if "MANAGEMENT_PROFILE_CANDIDATE" in decomp["secondary_hypotheses"]:
                management_candidates += 1

            owner_plan_rows.append(
                {
                    "cluster_id": frozen.get("cluster_id"),
                    "cluster_type": frozen.get("cluster_type"),
                    "independence_key": frozen.get("independence_key"),
                    "symbol": frozen.get("symbol"),
                    "detection_id": detection_id,
                    "generation_id": frozen.get("generation_id"),
                    "plan_namespace": namespace,
                    "owner_strategy_id": plan.get("owner_strategy_id"),
                    "owner_strategy_version": plan.get("owner_strategy_version"),
                    "matrix_cell": plan.get("matrix_cell"),
                    "lane": plan.get("lane"),
                    "signal_id": signal_id or None,
                    "decision_at": plan.get("decision_at"),
                    "plan_geometry": plan.get("plan_geometry"),
                    "exact_plan_outcome": exact,
                    "detection_movement_outcome": movement,
                    "p0_post_stop_recovery_evidence": p0_view,
                    "decomposition": decomp,
                }
            )

    cell_groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    owner_groups: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in movement_rows:
        out = row["outcome"]
        for cell in row.get("matched_cells") or []:
            cell_groups[str(cell)].append(out)
        owner_cell = row.get("primary_owner_cell")
        if owner_cell:
            owner_groups[str(owner_cell)].append(out)

    cell_movement_summary = {
        cell: summarize_movement(rows) for cell, rows in sorted(cell_groups.items())
    }
    owner_movement_summary = {
        cell: summarize_movement(rows) for cell, rows in sorted(owner_groups.items())
    }

    def counts_dict(source: Mapping[str, Counter[str]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, counter in sorted(source.items()):
            row = {"TOTAL": int(counter.get("TOTAL", 0))}
            for name in CLASS_ORDER:
                row[name] = int(counter.get(name, 0))
            result[key] = row
        return result

    payload: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "v31_feature_freeze": {
            "path": str(v31_fixture),
            "file_sha256": sha_bytes(v31_raw),
            "dataset_sha256": v31.get("dataset_sha256"),
            "observed_at": v31.get("observed_at"),
            "feature_recomputed": False,
        },
        "outcome_contract": {
            "msp": "EXACT_SIGNAL_ID_FULL_PLAN_LIFECYCLE",
            "matrix_detection": "EXACT_DETECTION_ID_24H_MOVEMENT",
            "matrix_p3p4_plan": "NO_EXACT_EPLR_PLAN_OUTCOME_JOIN",
            "p0_recovery": "EXACT_SIGNAL_ID_DISCOVERY_EVIDENCE_ONLY",
            "matrix_cell_overlap_is_independent": False,
            "terminal_detection_rule": "age_min >= 1440",
        },
        "source_manifest": {
            "early_current_selected": {
                "path": str(early_current_dir),
                **selected_file_manifest(early_paths),
                "missing_frozen_ids": missing_early,
            },
            "msp_signal_selected": {
                "path": str(msp_signal_dir),
                **selected_file_manifest(msp_paths),
                "missing_signal_ids": missing_msp,
            },
            "p0_replay": {
                "path": str(p0_replay_path),
                "file_sha256": sha_bytes(p0_raw),
                "row_count": len(p0.get("rows") or []),
                "observed_at": p0.get("observed_at"),
            },
        },
        "summary": {
            "v31_independence_unit_count": len(frozen_rows),
            "detection_cluster_count": len(detection_rows),
            "continuation_generation_cluster_count": len(generation_rows),
            "movement_outcome_join_count": len(movement_rows),
            "movement_complete_24h_count": sum(
                bool(r["outcome"].get("complete_24h")) for r in movement_rows
            ),
            "movement_wait_horizon_count": sum(
                not bool(r["outcome"].get("complete_24h")) for r in movement_rows
            ),
            "owner_plan_count": len(owner_plan_rows),
            "exact_full_plan_outcome_count": exact_plan_outcome_count,
            "no_exact_plan_outcome_count": no_exact_plan_outcome_count,
            "p0_recovery_join_count": p0_join_count,
            "class_counts": {name: int(class_counts.get(name, 0)) for name in CLASS_ORDER},
            "management_profile_candidate_count": management_candidates,
            "profile_blocker_promoted_count": 0,
            "per_plan_namespace": counts_dict(by_namespace),
            "per_owner": counts_dict(by_owner),
            "per_owner_version": counts_dict(by_owner_version),
            "per_lane": counts_dict(by_lane),
            "confidence_counts": {
                key: int(value) for key, value in sorted(confidence_counts.items())
            },
        },
        "matrix_cell_movement_summary": cell_movement_summary,
        "matrix_primary_owner_movement_summary": owner_movement_summary,
        "owner_plan_rows": owner_plan_rows,
        "movement_rows": movement_rows,
        **SAFETY,
    }

    if missing_early:
        raise ValueError(f"MISSING_FROZEN_DETECTION_OUTCOMES:{len(missing_early)}")
    if missing_msp:
        raise ValueError(f"MISSING_FROZEN_MSP_OUTCOMES:{len(missing_msp)}")
    if len(owner_plan_rows) != 409:
        raise ValueError(f"OWNER_PLAN_COUNT_CHANGED:{len(owner_plan_rows)}")
    if exact_plan_outcome_count != 372:
        raise ValueError(f"EXACT_MSP_OUTCOME_COUNT_CHANGED:{exact_plan_outcome_count}")
    if no_exact_plan_outcome_count != 37:
        raise ValueError(f"MATRIX_PLANNER_OUTCOME_SCOPE_CHANGED:{no_exact_plan_outcome_count}")

    payload["dataset_sha256"] = sha_value(
        {k: v for k, v in payload.items() if k != "dataset_sha256"}
    )
    return payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v31-fixture", type=Path, required=True)
    ap.add_argument("--early-current-dir", type=Path, required=True)
    ap.add_argument("--msp-signal-dir", type=Path, required=True)
    ap.add_argument("--p0-replay", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--observed-at", default=None)
    args = ap.parse_args()

    result = build(
        v31_fixture=args.v31_fixture,
        early_current_dir=args.early_current_dir,
        msp_signal_dir=args.msp_signal_dir,
        p0_replay_path=args.p0_replay,
        observed_at=args.observed_at,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, sort_keys=True, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {
                "model": result["model"],
                "observed_at": result["observed_at"],
                "dataset_sha256": result["dataset_sha256"],
                "summary": result["summary"],
            },
            sort_keys=True,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
