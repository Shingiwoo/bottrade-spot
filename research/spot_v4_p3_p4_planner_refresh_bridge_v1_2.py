#!/usr/bin/env python3
from __future__ import annotations

"""Compatibility bridge adding exact Planner Refresh V1.2 support to P4 intake.

The deployed/base P4 implementation remains unchanged.  This bridge delegates
all timing/swing/P4 semantics to that implementation, substituting a refresh
planner artifact only when the exact detection_id + signal_id + cell path exists
and the V1.2 signal/provenance/cutoff contract validates.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_P3_P4_PLANNER_REFRESH_BRIDGE_V1_2"
SCHEMA_VERSION = "1.2.0"
PLANNER_REFRESH_MODEL = "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_2"
PLANNER_REFRESH_AUTHORITY = "SIGNAL_TIME_CAUSAL_EVIDENCE_REFRESH"
RUNTIME_BASE = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/observer.py")
REPO_BASE = Path(__file__).resolve().with_name("spot_v4_p3_p4_shadow_intake_v1.py")
DEFAULT_BASE = RUNTIME_BASE if RUNTIME_BASE.is_file() else REPO_BASE


def _load_base(path: Path = DEFAULT_BASE):
    spec = importlib.util.spec_from_file_location("spot_v4_p3_p4_shadow_intake_v1_base_for_refresh", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"P4_BASE_IMPORT_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load_base()
_BASE_EVALUATE_ROUTE = BASE.evaluate_route


def _planner_refresh_errors(
    planner: Mapping[str, Any], *, detection_id: str, signal_id: str, symbol: str,
    cell: str, lane: str, provenance_sha256: str,
) -> list[str]:
    errors: list[str] = []
    if planner.get("model") != PLANNER_REFRESH_MODEL:
        errors.append("PLANNER_MODEL_MISMATCH")
    if planner.get("planner_refresh_authority") != PLANNER_REFRESH_AUTHORITY:
        errors.append("PLANNER_REFRESH_AUTHORITY_MISMATCH")
    if planner.get("execution_effect") != "NONE":
        errors.append("PLANNER_EXECUTION_EFFECT_UNSAFE")
    if planner.get("selection_uses_outcome") is not False:
        errors.append("PLANNER_OUTCOME_SELECTION_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "telegram_mutation", "live_order_change"):
        if planner.get(key) is not False:
            errors.append(f"PLANNER_{key.upper()}_UNSAFE_OR_MISSING")
    if planner.get("paper_execution_mutation") is not False:
        errors.append("PLANNER_PAPER_EXECUTION_MUTATION_UNSAFE")
    if planner.get("historical_backfill") is not False:
        errors.append("PLANNER_REFRESH_HISTORICAL_BACKFILL_UNSAFE")
    if planner.get("historical_structure_reconstruction") is not False:
        errors.append("PLANNER_REFRESH_HISTORICAL_RECONSTRUCTION_UNSAFE")
    if str(planner.get("current_generation_id") or "") != detection_id:
        errors.append("PLANNER_DETECTION_IDENTITY_MISMATCH")
    if str(planner.get("source_signal_id") or "") != signal_id:
        errors.append("PLANNER_REFRESH_SIGNAL_IDENTITY_MISMATCH")
    if str(planner.get("source_provenance_sha256") or "") != provenance_sha256 or not provenance_sha256:
        errors.append("PLANNER_REFRESH_PROVENANCE_SHA256_MISMATCH")
    if str(planner.get("symbol") or "").upper() != symbol:
        errors.append("PLANNER_SYMBOL_IDENTITY_MISMATCH")
    if str(planner.get("matrix_cell") or "").upper() != cell:
        errors.append("PLANNER_CELL_IDENTITY_MISMATCH")
    if str(planner.get("lane") or planner.get("mode") or "").upper() != lane:
        errors.append("PLANNER_LANE_IDENTITY_MISMATCH")
    signal_at = BASE._ts(planner.get("signal_decision_at"))
    cutoff_at = BASE._ts(planner.get("geometry_cutoff_at"))
    if signal_at is None or cutoff_at is None or signal_at != cutoff_at:
        errors.append("PLANNER_REFRESH_CAUSAL_CUTOFF_MISMATCH")
    return sorted(set(errors))


def evaluate_route(
    route: Mapping[str, Any], *, planner_root: Path, timing_root: Path,
    planner_refresh_root: Path | None = None,
    swing_timing_payload: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    detection_id = str(route.get("detection_id") or "")
    signal_id = str(route.get("signal_id") or "")
    symbol = str(route.get("symbol") or "").upper()
    cell = str(route.get("primary_cell") or "").upper()
    lane = str(route.get("primary_lane") or "").upper()
    provenance_sha256 = str(route.get("provenance_sha256") or "")
    refresh_path = (
        planner_refresh_root / "plan_attempts" / f"{detection_id}__{cell}__{signal_id}.json"
        if planner_refresh_root is not None and detection_id and cell and signal_id else None
    )
    refresh_plan = BASE._load(refresh_path) if refresh_path is not None else None
    if refresh_plan is None:
        result = _BASE_EVALUATE_ROUTE(route, planner_root=planner_root, timing_root=timing_root, swing_timing_payload=swing_timing_payload)
        result["planner_source"] = "BASELINE_PLANNER"
        return result

    expected_baseline_path = planner_root / "plan_attempts" / f"{detection_id}__{cell}.json"
    original_load = BASE._load
    original_errors = BASE._planner_errors
    def patched_load(path: Path):
        if Path(path) == expected_baseline_path:
            return dict(refresh_plan)
        return original_load(path)
    def patched_errors(planner: Mapping[str, Any], *, detection_id: str, symbol: str, cell: str, lane: str):
        return _planner_refresh_errors(
            planner, detection_id=detection_id, signal_id=signal_id, symbol=symbol,
            cell=cell, lane=lane, provenance_sha256=provenance_sha256,
        )
    BASE._load = patched_load
    BASE._planner_errors = patched_errors
    try:
        result = _BASE_EVALUATE_ROUTE(route, planner_root=planner_root, timing_root=timing_root, swing_timing_payload=swing_timing_payload)
    finally:
        BASE._load = original_load
        BASE._planner_errors = original_errors
    result["planner_path"] = str(refresh_path)
    result["planner_source"] = "SIGNAL_TIME_REFRESH_V1_2"
    return result


def run_intake(
    p3_payload: Mapping[str, Any], *, planner_root: Path, timing_root: Path,
    planner_refresh_root: Path | None = None,
    swing_timing_payload: Mapping[str, Any] | None = None, observed_at: Any | None = None,
) -> dict[str, Any]:
    now = BASE._ts(observed_at) or datetime.now(UTC)
    p3_errors = BASE.validate_p3(p3_payload)
    routes: list[dict[str, Any]] = []
    if not p3_errors:
        for raw in p3_payload.get("routes", []):
            if not isinstance(raw, Mapping):
                routes.append({"state": "P4_SHADOW_INTAKE_REJECTED_UPSTREAM_CONTRACT", "p4_intake_accepted": False, "p4_reviewable": False, "canonical_ready_eligible": False, "execution_effect": "NONE", "errors": ["P3_ROUTE_INVALID"]})
                continue
            routes.append(evaluate_route(raw, planner_root=planner_root, timing_root=timing_root, planner_refresh_root=planner_refresh_root, swing_timing_payload=swing_timing_payload))
    state_counts = Counter(str(row.get("state") or "UNKNOWN") for row in routes)
    contract_rejects = sum(1 for row in routes if "REJECTED" in str(row.get("state") or ""))
    integrity = "PASS" if not p3_errors and contract_rejects == 0 else "FAIL"
    output = {
        "model": BASE.MODEL, "schema_version": "1.1.0", "observed_at": BASE._iso(now),
        "integrity": integrity, "integrity_errors": p3_errors, "execution_effect": "NONE",
        "production_mutation": False, "strategy_mutation": False, "ready_mutation": False,
        "paper_execution_mutation": False, "telegram_mutation": False, "live_order_change": False,
        "selection_uses_outcome": False, "historical_structure_reconstruction": False, "market_fetch": False,
        "ready_allowed": False, "canonical_ready_eligible": False,
        "existing_p4_cohort_mutation": False, "existing_p4_watermark_mutation": False,
        "source_p3_model": p3_payload.get("model"), "source_p3_observed_at": p3_payload.get("observed_at"),
        "source_p3_gate_sha256": p3_payload.get("gate_sha256"), "source_p3_route_count": p3_payload.get("route_count"),
        "source_p3_p4_shadow_eligible_count": p3_payload.get("p4_shadow_eligible_count"),
        "route_count": len(routes), "route_state_counts": dict(sorted(state_counts.items())),
        "p4_intake_accepted_count": sum(1 for row in routes if row.get("p4_intake_accepted") is True),
        "p4_reviewable_count": sum(1 for row in routes if row.get("p4_reviewable") is True),
        "planner_refresh_bridge_model": MODEL,
        "planner_refresh_root": str(planner_refresh_root) if planner_refresh_root is not None else None,
        "routes": routes,
        "contract": {
            "identity_join": "P3 detection_id + primary_cell; refresh additionally exact signal_id + provenance_sha256 + signal decision cutoff",
            "p3_required_state": BASE.P3_PASS_STATE, "timing_lanes": sorted(BASE.TIMING_LANES),
            "timing_contract": "15M_STRUCTURE_OWNER__5M_EXECUTION_REFINEMENT__1H_CONTEXT_NON_BLOCKING",
            "planner_refresh_contract": "SIGNAL_TIME_CAUSAL_EVIDENCE_REFRESH_V1_2_EXACT_IDENTITY",
            "planner_roots_are_read_only_to_p4": True, "timing_roots_are_read_only": True,
            "cohort_reset": False, "watermark_reset": False,
        },
    }
    output["intake_sha256"] = BASE._sha(output)
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description="P4 intake with exact Planner Evidence Refresh V1.2 support")
    parser.add_argument("--p3-latest", required=True, type=Path)
    parser.add_argument("--planner-root", required=True, type=Path)
    parser.add_argument("--planner-refresh-root", required=True, type=Path)
    parser.add_argument("--timing-root", required=True, type=Path)
    parser.add_argument("--swing-timing-latest", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    p3 = BASE._load(args.p3_latest)
    if p3 is None:
        raise SystemExit("P3_LATEST_JSON_INVALID")
    swing = BASE._load(args.swing_timing_latest) if args.swing_timing_latest else None
    result = run_intake(p3, planner_root=args.planner_root, timing_root=args.timing_root, planner_refresh_root=args.planner_refresh_root, swing_timing_payload=swing)
    BASE._atomic_write(args.output, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
