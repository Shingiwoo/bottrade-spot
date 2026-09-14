#!/usr/bin/env python3
from __future__ import annotations

"""Read-only point-in-time replay of historical Spot V4 routes through P3/P4.

The replay intentionally reuses the current P3 provenance validator and P4
intake evaluator.  It never reconstructs missing market structure and never
feeds replay output into production/forward cohorts.  Historical signal files
are reduced to selection-safe fields before evaluation so outcome fields cannot
participate in route selection.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"
ARBITRATOR_MODEL = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2"
WAVE1_CELLS = frozenset({"FAST_MOMENTUM", "MEDIUM_MOMENTUM"})


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    try:
        stamp = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(UTC)


def _iso(value: Any) -> str | None:
    stamp = _ts(value)
    return stamp.isoformat().replace("+00:00", "Z") if stamp else None


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _load(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return dict(payload) if isinstance(payload, Mapping) else None


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"MODULE_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _arbitrator_safe(payload: Mapping[str, Any]) -> bool:
    return (
        payload.get("model") == ARBITRATOR_MODEL
        and payload.get("integrity") == "PASS"
        and payload.get("outcome_used_for_arbitration") is False
        and payload.get("execution_effect") == "NONE"
        and payload.get("production_mutation") is False
        and payload.get("strategy_mutation") is False
        and payload.get("ready_mutation") is False
        and payload.get("live_order_change") is False
        and payload.get("ready_allowed") is False
    )


def load_first_observed_routes(path: Path) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    first: dict[str, dict[str, Any]] = {}
    unsafe_snapshots = 0
    malformed_lines = 0
    valid_snapshots = 0
    route_observations = 0
    with path.open("r", encoding="utf-8", errors="ignore") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line.startswith("{"):
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                malformed_lines += 1
                continue
            if not isinstance(payload, Mapping) or payload.get("model") != ARBITRATOR_MODEL:
                continue
            if not _arbitrator_safe(payload):
                unsafe_snapshots += 1
                continue
            observed = _ts(payload.get("observed_at"))
            if observed is None:
                malformed_lines += 1
                continue
            valid_snapshots += 1
            for raw_route in payload.get("routes") or []:
                if not isinstance(raw_route, Mapping):
                    continue
                detection_id = str(raw_route.get("detection_id") or "")
                if not detection_id:
                    continue
                route_observations += 1
                candidate = dict(raw_route)
                candidate["first_owner_observed_at"] = _iso(observed)
                candidate["arbitrator_snapshot_sha256"] = _sha(payload)
                previous = first.get(detection_id)
                if previous is None or observed < (_ts(previous.get("first_owner_observed_at")) or observed):
                    first[detection_id] = candidate
    return first, {
        "valid_arbitrator_snapshots": valid_snapshots,
        "unsafe_arbitrator_snapshots_skipped": unsafe_snapshots,
        "malformed_log_lines_skipped": malformed_lines,
        "route_observations": route_observations,
        "unique_detection_routes": len(first),
    }


def _safe_signal_projection(payload: Mapping[str, Any], *, source_path: Path) -> dict[str, Any]:
    provenance = payload.get("structure_provenance")
    provenance_map = dict(provenance) if isinstance(provenance, Mapping) else None
    provenance_identity = provenance_map.get("identity") if isinstance(provenance_map, Mapping) and isinstance(provenance_map.get("identity"), Mapping) else {}
    detection_id = str(payload.get("detection_id") or provenance_identity.get("detection_id") or "")
    decision_at = payload.get("decision_at") or (provenance_map or {}).get("decision_at")
    return {
        "source_path": str(source_path),
        "detection_id": detection_id,
        "signal_id": str(payload.get("signal_id") or ""),
        "symbol": str(payload.get("symbol") or provenance_identity.get("symbol") or "").upper(),
        "decision_at": _iso(decision_at),
        "lane": str(payload.get("lane") or "").upper(),
        "strategy_id": str(payload.get("strategy_id") or ""),
        "structure_provenance": provenance_map,
    }


def load_signal_index(signal_dir: Path) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]], dict[str, int]]:
    index: dict[str, list[dict[str, Any]]] = {}
    all_rows: list[dict[str, Any]] = []
    counters = Counter()
    if not signal_dir.is_dir():
        return {}, [], {"signal_files": 0, "malformed_signal_files": 0, "signals_with_detection_id": 0, "signals_with_structure_provenance": 0}
    for path in sorted(signal_dir.glob("*.json")):
        counters["signal_files"] += 1
        payload = _load(path)
        if payload is None:
            counters["malformed_signal_files"] += 1
            continue
        row = _safe_signal_projection(payload, source_path=path)
        if row["detection_id"]:
            counters["signals_with_detection_id"] += 1
            index.setdefault(row["detection_id"], []).append(row)
        if isinstance(row.get("structure_provenance"), Mapping):
            counters["signals_with_structure_provenance"] += 1
        all_rows.append(row)
    for rows in index.values():
        rows.sort(key=lambda row: (_ts(row.get("decision_at")) or datetime.max.replace(tzinfo=UTC), row.get("signal_id") or ""))
    return index, all_rows, dict(counters)


def _blocker(counter: Counter[str], label: str) -> None:
    if label:
        counter[label] += 1


def _strict_wait(route: Mapping[str, Any], state: str, reasons: list[str]) -> dict[str, Any]:
    return {
        "detection_id": str(route.get("detection_id") or ""),
        "signal_id": None,
        "symbol": str(route.get("symbol") or "").upper(),
        "primary_cell": str(route.get("primary_cell") or "").upper() or None,
        "primary_lane": str(route.get("primary_lane") or "").upper() or None,
        "first_owner_observed_at": route.get("first_owner_observed_at"),
        "state": state,
        "reasons": reasons,
        "p3_state": None,
        "p3_pass": False,
        "p4_intake_accepted": False,
        "p4_reviewable": False,
        "canonical_ready_eligible": False,
        "execution_effect": "NONE",
    }


def evaluate_generation(
    route: Mapping[str, Any],
    signal: Mapping[str, Any],
    *,
    planner_root: Path,
    timing_root: Path,
    p3mod: Any,
    p4mod: Any,
    swing_timing_payload: Mapping[str, Any] | None,
) -> dict[str, Any]:
    detection_id = str(route.get("detection_id") or "")
    symbol = str(route.get("symbol") or "").upper()
    cell = str(route.get("primary_cell") or "").upper()
    lane = str(route.get("primary_lane") or "").upper()
    strategy = str(route.get("primary_strategy") or "").upper()
    signal_id = str(signal.get("signal_id") or "")
    owner_at = _ts(route.get("first_owner_observed_at"))
    decision_at = _ts(signal.get("decision_at"))
    detection_at = _ts(route.get("detection_at"))

    record: dict[str, Any] = {
        "detection_id": detection_id,
        "signal_id": signal_id or None,
        "symbol": symbol,
        "primary_cell": cell or None,
        "primary_lane": lane or None,
        "primary_strategy": strategy or None,
        "detection_at": _iso(detection_at),
        "first_owner_observed_at": _iso(owner_at),
        "generation_decision_at": _iso(decision_at),
        "signal_source_path": signal.get("source_path"),
        "state": "WAIT",
        "reasons": [],
        "p3_state": None,
        "p3_pass": False,
        "p4_intake_accepted": False,
        "p4_reviewable": False,
        "canonical_ready_eligible": False,
        "execution_effect": "NONE",
    }
    if not signal_id:
        record["state"] = "WAIT_SIGNAL_ID_MISSING"
        record["reasons"] = ["SIGNAL_ID_MISSING"]
        return record
    if decision_at is None:
        record["state"] = "WAIT_SIGNAL_DECISION_TIMESTAMP_MISSING"
        record["reasons"] = ["SIGNAL_DECISION_TIMESTAMP_MISSING"]
        return record
    if detection_at and decision_at < detection_at:
        record["state"] = "REJECT_CAUSAL_ORDER"
        record["reasons"] = ["SIGNAL_DECISION_BEFORE_DETECTION"]
        return record
    if owner_at and decision_at < owner_at:
        record["state"] = "WAIT_OWNER_NOT_YET_OBSERVED_AT_SIGNAL"
        record["reasons"] = ["OWNER_SNAPSHOT_AFTER_SIGNAL_DECISION"]
        return record
    if str(signal.get("symbol") or "").upper() != symbol:
        record["state"] = "REJECT_IDENTITY"
        record["reasons"] = ["SIGNAL_SYMBOL_IDENTITY_MISMATCH"]
        return record
    provenance = signal.get("structure_provenance")
    if not isinstance(provenance, Mapping):
        record["state"] = "WAIT_NATIVE_PROVENANCE_ARTIFACT"
        record["reasons"] = ["STRUCTURE_PROVENANCE_MISSING"]
        return record

    verdict = p3mod.validate_provenance(
        provenance,
        expected_symbol=symbol,
        expected_detection_id=detection_id,
        gate_at=decision_at,
    )
    record["p3_state"] = verdict.get("state")
    record["p3_pass"] = verdict.get("p4_shadow_eligible") is True
    record["p3_missing_fields"] = list(verdict.get("missing_fields") or [])
    record["p3_errors"] = list(verdict.get("errors") or [])
    record["provenance_sha256"] = verdict.get("provenance_sha256")

    p3_route = {
        "symbol": symbol,
        "detection_id": detection_id,
        "signal_id": signal_id,
        "primary_cell": cell,
        "primary_lane": lane,
        "primary_strategy": strategy,
        "state": verdict.get("state"),
        "p4_shadow_eligible": verdict.get("p4_shadow_eligible") is True,
        "p2_promotable": route.get("promotable") is True,
        "ready_allowed": False,
        "execution_effect": "NONE",
        "provenance_sha256": verdict.get("provenance_sha256"),
    }
    p4_result = p4mod.evaluate_route(
        p3_route,
        planner_root=planner_root,
        timing_root=timing_root,
        swing_timing_payload=swing_timing_payload,
    )
    record["state"] = str(p4_result.get("state") or "UNKNOWN")
    record["p4_intake_accepted"] = p4_result.get("p4_intake_accepted") is True
    record["p4_reviewable"] = p4_result.get("p4_reviewable") is True
    record["planner_path"] = p4_result.get("planner_path")
    record["timing_pair_path"] = p4_result.get("timing_pair_path")
    record["p4_errors"] = list(p4_result.get("errors") or [])
    record["planner_evidence_missing"] = list(p4_result.get("planner_evidence_missing") or [])
    reasons: list[str] = []
    if record["p3_errors"]:
        reasons.extend(record["p3_errors"])
    if record["p3_missing_fields"]:
        reasons.extend("P3_MISSING:" + str(item) for item in record["p3_missing_fields"])
    if record["p4_errors"]:
        reasons.extend(record["p4_errors"])
    if record["planner_evidence_missing"]:
        reasons.extend("PLANNER_MISSING:" + str(item) for item in record["planner_evidence_missing"])
    if not reasons and not record["p4_reviewable"]:
        reasons.append(record["state"])
    record["reasons"] = sorted(set(reasons))
    return record


def build_replay(
    *,
    arbitrator_log: Path,
    signal_dir: Path,
    planner_root: Path,
    timing_root: Path,
    p3mod: Any,
    p4mod: Any,
    swing_timing_payload: Mapping[str, Any] | None = None,
    observed_at: Any | None = None,
) -> dict[str, Any]:
    now = _ts(observed_at) or datetime.now(UTC)
    routes, arb_audit = load_first_observed_routes(arbitrator_log)
    signal_index, all_signals, signal_audit = load_signal_index(signal_dir)
    strict_rows: list[dict[str, Any]] = []
    blocker_counts: Counter[str] = Counter()

    planner_route_coverage = 0
    signal_route_coverage = 0
    provenance_route_coverage = 0
    for detection_id, route in sorted(routes.items(), key=lambda item: (_ts(item[1].get("first_owner_observed_at")) or now, item[0])):
        cell = str(route.get("primary_cell") or "").upper()
        planner_path = planner_root / "plan_attempts" / f"{detection_id}__{cell}.json" if cell else None
        if planner_path and planner_path.is_file():
            planner_route_coverage += 1
        signals = signal_index.get(detection_id, [])
        if signals:
            signal_route_coverage += 1
        if any(isinstance(signal.get("structure_provenance"), Mapping) for signal in signals):
            provenance_route_coverage += 1
        if not signals:
            row = _strict_wait(route, "WAIT_NATIVE_SIGNAL_ARTIFACT", ["EXACT_DETECTION_SIGNAL_NOT_FOUND"])
            strict_rows.append(row)
            _blocker(blocker_counts, row["state"])
            continue
        for signal in signals:
            row = evaluate_generation(
                route,
                signal,
                planner_root=planner_root,
                timing_root=timing_root,
                p3mod=p3mod,
                p4mod=p4mod,
                swing_timing_payload=swing_timing_payload,
            )
            strict_rows.append(row)
            _blocker(blocker_counts, row["state"])
            for reason in row.get("reasons") or []:
                _blocker(blocker_counts, str(reason))

    structural_rows: list[dict[str, Any]] = []
    structural_blockers: Counter[str] = Counter()
    for signal in all_signals:
        provenance = signal.get("structure_provenance")
        if not isinstance(provenance, Mapping):
            continue
        detection_id = str(signal.get("detection_id") or "")
        symbol = str(signal.get("symbol") or "").upper()
        decision_at = _ts(signal.get("decision_at"))
        if not detection_id or not symbol or decision_at is None:
            structural_rows.append({
                "detection_id": detection_id or None,
                "signal_id": signal.get("signal_id") or None,
                "symbol": symbol or None,
                "state": "STRUCTURAL_INPUT_INCOMPLETE",
                "p3_pass": False,
                "errors": ["IDENTITY_OR_DECISION_TIMESTAMP_MISSING"],
            })
            structural_blockers["IDENTITY_OR_DECISION_TIMESTAMP_MISSING"] += 1
            continue
        verdict = p3mod.validate_provenance(
            provenance,
            expected_symbol=symbol,
            expected_detection_id=detection_id,
            gate_at=decision_at,
        )
        errors = list(verdict.get("errors") or []) + ["MISSING:" + str(x) for x in verdict.get("missing_fields") or []]
        structural_rows.append({
            "detection_id": detection_id,
            "signal_id": signal.get("signal_id") or None,
            "symbol": symbol,
            "decision_at": _iso(decision_at),
            "state": verdict.get("state"),
            "p3_pass": verdict.get("p4_shadow_eligible") is True,
            "errors": sorted(set(errors)),
            "authority": "STRUCTURAL_REACHABILITY_ONLY_NOT_P4_OWNER_REPLAY",
        })
        for error in errors:
            structural_blockers[str(error)] += 1

    strict_state_counts = Counter(str(row.get("state") or "UNKNOWN") for row in strict_rows)
    wave1_routes = [route for route in routes.values() if str(route.get("primary_cell") or "").upper() in WAVE1_CELLS]
    output = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(now),
        "integrity": "PASS",
        "research_only": True,
        "authority": "DIAGNOSTIC_REPLAY_ONLY",
        "execution_effect": "NONE",
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "historical_backfill": False,
        "historical_structure_reconstruction": False,
        "market_fetch": False,
        "existing_p3_p4_cohort_mutation": False,
        "canonical_ready_eligible": False,
        "live_execution": "HARD_BLOCKED",
        "causal_contract": {
            "arbitrator_route": "FIRST_OBSERVED_SAFE_V2_ROUTE_PER_DETECTION_ID",
            "owner_must_precede_generation_decision": True,
            "signal_join": "EXACT_DETECTION_ID",
            "generation_identity": "EXACT_SIGNAL_ID",
            "structure_policy": "NATIVE_STORED_PROVENANCE_ONLY_NO_RECONSTRUCTION",
            "p3_validator": getattr(p3mod, "MODEL", "UNKNOWN"),
            "p4_evaluator": getattr(p4mod, "MODEL", "UNKNOWN"),
            "outcome_usage": "FORBIDDEN_DURING_SELECTION",
        },
        "source_audit": {
            "arbitrator": arb_audit,
            "signals": signal_audit,
            "planner_route_coverage": planner_route_coverage,
            "signal_route_coverage": signal_route_coverage,
            "structure_provenance_route_coverage": provenance_route_coverage,
        },
        "summary": {
            "arbitrator_unique_routes": len(routes),
            "arbitrator_promotable_routes": sum(1 for route in routes.values() if route.get("promotable") is True),
            "wave1_routes": len(wave1_routes),
            "strict_generation_rows": len(strict_rows),
            "strict_p3_pass": sum(1 for row in strict_rows if row.get("p3_pass") is True),
            "strict_p3_reject_or_wait": sum(1 for row in strict_rows if row.get("p3_pass") is not True),
            "strict_p4_intake_accepted": sum(1 for row in strict_rows if row.get("p4_intake_accepted") is True),
            "strict_p4_reviewable": sum(1 for row in strict_rows if row.get("p4_reviewable") is True),
            "strict_state_counts": dict(sorted(strict_state_counts.items())),
            "structural_signal_count": len(structural_rows),
            "structural_p3_pass": sum(1 for row in structural_rows if row.get("p3_pass") is True),
            "structural_p3_reject": sum(1 for row in structural_rows if row.get("p3_pass") is not True),
        },
        "top_strict_blockers": blocker_counts.most_common(30),
        "top_structural_blockers": structural_blockers.most_common(30),
        "strict_rows": strict_rows,
        "structural_reachability_rows": structural_rows,
    }
    output["snapshot_sha256"] = _sha({key: value for key, value in output.items() if key != "snapshot_sha256"})
    return output


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run read-only historical causal replay through current P3/P4 contracts")
    parser.add_argument("--arbitrator-log", required=True, type=Path)
    parser.add_argument("--signal-dir", required=True, type=Path)
    parser.add_argument("--planner-root", required=True, type=Path)
    parser.add_argument("--timing-root", required=True, type=Path)
    parser.add_argument("--p3-module", required=True, type=Path)
    parser.add_argument("--p4-module", required=True, type=Path)
    parser.add_argument("--swing-timing-latest", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    p3mod = _load_module("spot_v4_replay_p3_contract", args.p3_module)
    p4mod = _load_module("spot_v4_replay_p4_contract", args.p4_module)
    swing_payload = _load(args.swing_timing_latest) if args.swing_timing_latest else None
    result = build_replay(
        arbitrator_log=args.arbitrator_log,
        signal_dir=args.signal_dir,
        planner_root=args.planner_root,
        timing_root=args.timing_root,
        p3mod=p3mod,
        p4mod=p4mod,
        swing_timing_payload=swing_payload,
    )
    _atomic_write(args.output, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
