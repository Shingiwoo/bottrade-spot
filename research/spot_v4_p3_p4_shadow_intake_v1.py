#!/usr/bin/env python3
from __future__ import annotations

"""Fail-closed bridge from P3 causal provenance into existing P4 shadow engines.

This module is deliberately thin. It does not build market structure, fetch
market data, create READY signals, alter Entry Planner/Entry Timing cohorts, or
write into their state. It only validates a current P3 route and exact-joins it
to already-produced P4 shadow artifacts.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_P3_P4_SHADOW_INTAKE_V1"
SCHEMA_VERSION = "1.0.0"
P3_MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
P3_PASS_STATE = "PROVENANCE_GATE_PASS_SHADOW"
TIMING_MODEL = "SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1"
SWING_TIMING_MODEL = "SPOT_V4_SWING_TIMING_ADAPTER_V1"
PLANNER_MODELS = frozenset({
    "SPOT_V4_ENTRY_PLANNER_SHADOW_V1",
    "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_1",
})
TIMING_LANES = frozenset({"FAST", "MEDIUM"})
EXECUTION_EFFECT = "NONE"

SAFETY_FLAGS = (
    "production_mutation",
    "strategy_mutation",
    "ready_mutation",
    "paper_execution_mutation",
    "telegram_mutation",
    "live_order_change",
)


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        result = value
    else:
        try:
            result = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except (TypeError, ValueError):
            return None
    if result.tzinfo is None:
        result = result.replace(tzinfo=UTC)
    return result.astimezone(UTC)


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


def _safe_contract(payload: Mapping[str, Any], *, prefix: str) -> list[str]:
    errors: list[str] = []
    if payload.get("execution_effect") != "NONE":
        errors.append(f"{prefix}_EXECUTION_EFFECT_UNSAFE")
    if payload.get("selection_uses_outcome") is not False:
        errors.append(f"{prefix}_OUTCOME_SELECTION_UNSAFE")
    for key in SAFETY_FLAGS:
        if payload.get(key) is not False:
            errors.append(f"{prefix}_{key.upper()}_UNSAFE_OR_MISSING")
    return errors


def validate_p3(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != P3_MODEL:
        errors.append("P3_MODEL_MISMATCH")
    if payload.get("source_integrity") != "PASS":
        errors.append("P3_SOURCE_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE":
        errors.append("P3_EXECUTION_EFFECT_UNSAFE")
    if payload.get("ready_allowed") is not False:
        errors.append("P3_READY_ALLOWED_UNSAFE")
    if payload.get("p4_shadow_only") is not True:
        errors.append("P3_P4_SHADOW_ONLY_REQUIRED")
    if payload.get("selection_uses_outcome") is not False:
        errors.append("P3_OUTCOME_SELECTION_UNSAFE")
    if payload.get("historical_structure_reconstruction") is not False:
        errors.append("P3_HISTORICAL_RECONSTRUCTION_UNSAFE")
    for key in SAFETY_FLAGS:
        if payload.get(key) is not False:
            errors.append(f"P3_{key.upper()}_UNSAFE")
    if not isinstance(payload.get("routes"), list):
        errors.append("P3_ROUTES_INVALID")
    return sorted(set(errors))


def _route_base(route: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "symbol": str(route.get("symbol") or "").upper(),
        "detection_id": str(route.get("detection_id") or ""),
        "signal_id": str(route.get("signal_id") or ""),
        "primary_cell": str(route.get("primary_cell") or "").upper(),
        "primary_lane": str(route.get("primary_lane") or "").upper(),
        "primary_strategy": str(route.get("primary_strategy") or "").upper(),
        "p3_state": route.get("state"),
        "p3_p4_shadow_eligible": route.get("p4_shadow_eligible") is True,
        "p3_provenance_sha256": route.get("provenance_sha256"),
        "p4_intake_accepted": False,
        "p4_reviewable": False,
        "canonical_ready_eligible": False,
        "execution_effect": "NONE",
        "errors": [],
    }


def _planner_errors(planner: Mapping[str, Any], *, detection_id: str, symbol: str, cell: str, lane: str) -> list[str]:
    errors: list[str] = []
    if planner.get("model") not in PLANNER_MODELS:
        errors.append("PLANNER_MODEL_MISMATCH")
    if planner.get("execution_effect") != "NONE":
        errors.append("PLANNER_EXECUTION_EFFECT_UNSAFE")
    if planner.get("selection_uses_outcome") is not False:
        errors.append("PLANNER_OUTCOME_SELECTION_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "telegram_mutation", "live_order_change"):
        if planner.get(key) is not False:
            errors.append(f"PLANNER_{key.upper()}_UNSAFE_OR_MISSING")
    for optional_key in ("paper_execution_mutation", "paper_mutation"):
        if optional_key in planner and planner.get(optional_key) is not False:
            errors.append(f"PLANNER_{optional_key.upper()}_UNSAFE")
    if str(planner.get("current_generation_id") or "") != detection_id:
        errors.append("PLANNER_DETECTION_IDENTITY_MISMATCH")
    if str(planner.get("symbol") or "").upper() != symbol:
        errors.append("PLANNER_SYMBOL_IDENTITY_MISMATCH")
    if str(planner.get("matrix_cell") or "").upper() != cell:
        errors.append("PLANNER_CELL_IDENTITY_MISMATCH")
    if str(planner.get("lane") or planner.get("mode") or "").upper() != lane:
        errors.append("PLANNER_LANE_IDENTITY_MISMATCH")
    return sorted(set(errors))


def _timing_errors(pair: Mapping[str, Any], *, detection_id: str, signal_id: str, symbol: str, lane: str, provenance_sha256: str) -> list[str]:
    errors: list[str] = []
    if pair.get("model") != TIMING_MODEL:
        errors.append("TIMING_MODEL_MISMATCH")
    errors.extend(_safe_contract(pair, prefix="TIMING"))
    identity = pair.get("identity") if isinstance(pair.get("identity"), Mapping) else {}
    if str(identity.get("detection_id") or "") != detection_id:
        errors.append("TIMING_DETECTION_IDENTITY_MISMATCH")
    if str(identity.get("signal_id") or "") != signal_id:
        errors.append("TIMING_SIGNAL_IDENTITY_MISMATCH")
    if str(identity.get("symbol") or "").upper() != symbol:
        errors.append("TIMING_SYMBOL_IDENTITY_MISMATCH")
    if str(pair.get("lane") or "").upper() != lane:
        errors.append("TIMING_LANE_IDENTITY_MISMATCH")
    if not provenance_sha256:
        errors.append("P3_PROVENANCE_SHA256_MISSING")
    elif str(pair.get("provenance_sha256") or "") != provenance_sha256:
        errors.append("TIMING_PROVENANCE_SHA256_MISMATCH")
    return sorted(set(errors))


def _swing_source_errors(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != SWING_TIMING_MODEL:
        errors.append("SWING_TIMING_MODEL_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("SWING_TIMING_INTEGRITY_NOT_PASS")
    errors.extend(_safe_contract(payload, prefix="SWING_TIMING"))
    if payload.get("historical_structure_reconstruction") is not False:
        errors.append("SWING_TIMING_HISTORICAL_RECONSTRUCTION_UNSAFE")
    if payload.get("market_fetch") is not False:
        errors.append("SWING_TIMING_MARKET_FETCH_UNSAFE")
    if payload.get("ready_allowed") is not False:
        errors.append("SWING_TIMING_READY_ALLOWED_UNSAFE")
    return sorted(set(errors))


def _find_swing_route(payload: Mapping[str, Any], *, detection_id: str, signal_id: str, symbol: str, cell: str) -> dict[str, Any] | None:
    matches = []
    for raw in payload.get("routes") or []:
        if not isinstance(raw, Mapping):
            continue
        if (str(raw.get("detection_id") or "") == detection_id
            and str(raw.get("signal_id") or "") == signal_id
            and str(raw.get("symbol") or "").upper() == symbol
            and str(raw.get("primary_cell") or "").upper() == cell):
            matches.append(dict(raw))
    return matches[0] if len(matches) == 1 else None


def evaluate_route(route: Mapping[str, Any], *, planner_root: Path, timing_root: Path, swing_timing_payload: Mapping[str, Any] | None = None) -> dict[str, Any]:
    result = _route_base(route)
    if route.get("p4_shadow_eligible") is not True:
        result["state"] = "UPSTREAM_BLOCKED"
        result["upstream_reason"] = route.get("state")
        return result

    route_errors: list[str] = []
    if route.get("state") != P3_PASS_STATE:
        route_errors.append("P3_ROUTE_STATE_NOT_PASS")
    if route.get("p2_promotable") is not True:
        route_errors.append("P3_ROUTE_P2_PROMOTABLE_REQUIRED")
    if route.get("ready_allowed") is not False:
        route_errors.append("P3_ROUTE_READY_ALLOWED_UNSAFE")
    if route.get("execution_effect") != "NONE":
        route_errors.append("P3_ROUTE_EXECUTION_EFFECT_UNSAFE")

    symbol = result["symbol"]
    detection_id = result["detection_id"]
    signal_id = result["signal_id"]
    cell = result["primary_cell"]
    lane = result["primary_lane"]
    strategy = result["primary_strategy"]
    provenance_sha256 = str(result.get("p3_provenance_sha256") or "")
    for name, value in (("SYMBOL", symbol), ("DETECTION_ID", detection_id), ("SIGNAL_ID", signal_id), ("PRIMARY_CELL", cell), ("PRIMARY_LANE", lane), ("PRIMARY_STRATEGY", strategy)):
        if not value:
            route_errors.append(f"P3_ROUTE_{name}_MISSING")
    if cell and lane and not cell.startswith(lane + "_"):
        route_errors.append("P3_ROUTE_CELL_LANE_MISMATCH")
    if lane not in {"FAST", "MEDIUM", "SWING"}:
        route_errors.append("P3_ROUTE_LANE_UNSUPPORTED")
    if route_errors:
        result["state"] = "P4_SHADOW_INTAKE_REJECTED_UPSTREAM_CONTRACT"
        result["errors"] = sorted(set(route_errors))
        return result

    result["p4_intake_accepted"] = True
    planner_path = planner_root / "plan_attempts" / f"{detection_id}__{cell}.json"
    result["planner_path"] = str(planner_path)
    planner = _load(planner_path)
    if planner is None:
        result["state"] = "P4_SHADOW_INTAKE_WAIT_PLANNER_ARTIFACT"
        return result
    planner_errors = _planner_errors(planner, detection_id=detection_id, symbol=symbol, cell=cell, lane=lane)
    result["planner"] = {
        "model": planner.get("model"), "schema_version": planner.get("schema_version"),
        "entry_plan_id": planner.get("entry_plan_id"), "entry_plan_state": planner.get("entry_plan_state"),
        "status": planner.get("status"), "entry_type": planner.get("entry_type"), "plan_sha256": planner.get("plan_sha256"),
    }
    if planner_errors:
        result["state"] = "P4_SHADOW_INTAKE_REJECTED_PLANNER_CONTRACT"
        result["errors"] = planner_errors
        return result

    if lane in TIMING_LANES:
        pair_path = timing_root / "pairs" / f"{signal_id}.json"
        result["timing_pair_path"] = str(pair_path)
        timing_pair = _load(pair_path)
        if timing_pair is None:
            result["state"] = "P4_SHADOW_INTAKE_WAIT_TIMING_PAIR"
            return result
        timing_errors = _timing_errors(timing_pair, detection_id=detection_id, signal_id=signal_id, symbol=symbol, lane=lane, provenance_sha256=provenance_sha256)
        alternative = timing_pair.get("alternative") if isinstance(timing_pair.get("alternative"), Mapping) else {}
        result["timing"] = {
            "model": timing_pair.get("model"), "schema_version": timing_pair.get("schema_version"),
            "alternative_state": alternative.get("state"), "candidate_entry_at": alternative.get("candidate_entry_at"),
            "candidate_entry_price": alternative.get("candidate_entry_price"), "candidate_entry_source": alternative.get("candidate_entry_source"),
            "provenance_sha256": timing_pair.get("provenance_sha256"), "shadow_sha256": timing_pair.get("shadow_sha256"),
        }
        if timing_errors:
            result["state"] = "P4_SHADOW_INTAKE_REJECTED_TIMING_CONTRACT"
            result["errors"] = timing_errors
            return result
        if alternative.get("state") != "ENTRY_WINDOW_OPEN":
            result["state"] = "P4_SHADOW_INTAKE_WAIT_TIMING_EVIDENCE"
            return result
    else:
        if not isinstance(swing_timing_payload, Mapping):
            result["state"] = "P4_SHADOW_INTAKE_WAIT_SWING_TIMING_ADAPTER"
            return result
        source_errors = _swing_source_errors(swing_timing_payload)
        if source_errors:
            result["state"] = "P4_SHADOW_INTAKE_REJECTED_SWING_TIMING_SOURCE"
            result["errors"] = source_errors
            return result
        swing_route = _find_swing_route(
            swing_timing_payload, detection_id=detection_id, signal_id=signal_id, symbol=symbol, cell=cell
        )
        if swing_route is None:
            result["state"] = "P4_SHADOW_INTAKE_WAIT_SWING_TIMING_ADAPTER"
            return result
        swing_errors: list[str] = []
        if str(swing_route.get("p3_provenance_sha256") or "") != provenance_sha256:
            swing_errors.append("SWING_TIMING_PROVENANCE_SHA256_MISMATCH")
        if swing_route.get("execution_effect") != "NONE":
            swing_errors.append("SWING_TIMING_ROUTE_EXECUTION_EFFECT_UNSAFE")
        if swing_route.get("ready_allowed") is not False:
            swing_errors.append("SWING_TIMING_ROUTE_READY_ALLOWED_UNSAFE")
        result["swing_timing"] = {
            "model": swing_timing_payload.get("model"),
            "schema_version": swing_timing_payload.get("schema_version"),
            "state": swing_route.get("state"),
            "candidate_entry": swing_route.get("candidate_entry"),
            "htf_context": swing_route.get("htf_context"),
            "structure_15m": swing_route.get("structure_15m"),
            "adapter_sha256": swing_timing_payload.get("adapter_sha256"),
        }
        if swing_errors:
            result["state"] = "P4_SHADOW_INTAKE_REJECTED_SWING_TIMING_CONTRACT"
            result["errors"] = sorted(set(swing_errors))
            return result
        if swing_route.get("state") != "SWING_TIMING_ENTRY_WINDOW_OPEN" or swing_route.get("swing_timing_reviewable") is not True:
            result["state"] = "P4_SHADOW_INTAKE_WAIT_SWING_TIMING_EVIDENCE"
            return result

    planner_missing = list(planner.get("evidence_missing") or [])
    planner_state = str(planner.get("entry_plan_state") or planner.get("status") or "")
    if planner_missing or planner_state == "EVIDENCE_MISSING":
        result["state"] = "P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE"
        result["planner_evidence_missing"] = sorted(set(str(item) for item in planner_missing))
        return result
    result["state"] = "P4_SHADOW_INTAKE_REVIEWABLE"
    result["p4_reviewable"] = True
    return result


def run_intake(p3_payload: Mapping[str, Any], *, planner_root: Path, timing_root: Path, swing_timing_payload: Mapping[str, Any] | None = None, observed_at: Any | None = None) -> dict[str, Any]:
    now = _ts(observed_at) or datetime.now(UTC)
    p3_errors = validate_p3(p3_payload)
    routes: list[dict[str, Any]] = []
    if not p3_errors:
        for raw in p3_payload.get("routes", []):
            if not isinstance(raw, Mapping):
                routes.append({"state": "P4_SHADOW_INTAKE_REJECTED_UPSTREAM_CONTRACT", "p4_intake_accepted": False, "p4_reviewable": False, "canonical_ready_eligible": False, "execution_effect": "NONE", "errors": ["P3_ROUTE_INVALID"]})
                continue
            routes.append(evaluate_route(raw, planner_root=planner_root, timing_root=timing_root, swing_timing_payload=swing_timing_payload))

    state_counts = Counter(str(row.get("state") or "UNKNOWN") for row in routes)
    contract_rejects = sum(1 for row in routes if "REJECTED" in str(row.get("state") or ""))
    integrity = "PASS" if not p3_errors and contract_rejects == 0 else "FAIL"
    output = {
        "model": MODEL, "schema_version": SCHEMA_VERSION, "observed_at": _iso(now),
        "integrity": integrity, "integrity_errors": p3_errors, "execution_effect": EXECUTION_EFFECT,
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
        "routes": routes,
        "contract": {
            "identity_join": "P3 detection_id + primary_cell; timing additionally signal_id + provenance_sha256",
            "p3_required_state": P3_PASS_STATE, "timing_lanes": sorted(TIMING_LANES),
            "timing_contract": "15M_STRUCTURE_OWNER__5M_EXECUTION_REFINEMENT__1H_CONTEXT_NON_BLOCKING",
            "swing_policy": "SPOT_V4_SWING_TIMING_ADAPTER_V1__HTF_CONTEXT_1H4H_PLUS_15M_CAUSAL_STRUCTURE",
            "planner_roots_are_read_only": True, "timing_roots_are_read_only": True,
            "cohort_reset": False, "watermark_reset": False,
        },
    }
    output["intake_sha256"] = _sha(output)
    return output


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Bridge P3 PASS routes into existing P4 shadow evidence")
    parser.add_argument("--p3-latest", required=True, type=Path)
    parser.add_argument("--planner-root", required=True, type=Path)
    parser.add_argument("--timing-root", required=True, type=Path)
    parser.add_argument("--swing-timing-latest", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    p3 = _load(args.p3_latest)
    if p3 is None:
        raise SystemExit("P3_LATEST_JSON_INVALID")
    swing_timing = _load(args.swing_timing_latest) if args.swing_timing_latest else None
    result = run_intake(p3, planner_root=args.planner_root, timing_root=args.timing_root, swing_timing_payload=swing_timing)
    _atomic_write(args.output, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())