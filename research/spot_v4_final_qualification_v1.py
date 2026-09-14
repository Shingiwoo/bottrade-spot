#!/usr/bin/env python3
from __future__ import annotations

"""Wave1 canonical PAPER qualification over natural P4 routes.

This layer is deliberately BS-only. It decides whether an already-reviewable
natural P4 route is TRADEABLE_PAPER, WAIT, or soft-blocked for its current
signal generation. It never places orders, mutates Telegram, or blacklists a
symbol across generations.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FINAL_QUALIFICATION_V1"
SCHEMA_VERSION = "1.0.0"
P4_MODEL = "SPOT_V4_P3_P4_SHADOW_INTAKE_V1"
ACCEPTANCE_MODEL = "SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1"
ARBITRATOR_MODEL = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2"
RISE_MODEL = "SPOT_V4_RISE_PROFILE_SHADOW_V3"
PROMOTION_CANDIDATE = "PROMOTION_CANDIDATE"
WAVE1_CELLS = frozenset({"FAST_MOMENTUM", "MEDIUM_MOMENTUM"})
ACCEPTANCE_READY_STATES = frozenset({"REVIEW", "PROMOTION_CANDIDATE"})
POSITIVE_PROFILE_CONFIDENCE = frozenset({"MEDIUM", "HIGH"})
PROFILE_WAIT = frozenset({"DATA_INCOMPLETE"})
PROFILE_SOFT_BLOCK = frozenset({"NO_EDGE_UNCLASSIFIED"})

SAFETY_FALSE = (
    "production_mutation",
    "strategy_mutation",
    "ready_mutation",
    "paper_execution_mutation",
    "telegram_mutation",
    "live_order_change",
)


def _load(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(payload)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _safe_false(payload: Mapping[str, Any], *, prefix: str) -> list[str]:
    errors: list[str] = []
    if payload.get("selection_uses_outcome") is not False:
        errors.append(f"{prefix}_OUTCOME_SELECTION_UNSAFE")
    for key in SAFETY_FALSE:
        if payload.get(key) is not False:
            errors.append(f"{prefix}_{key.upper()}_UNSAFE_OR_MISSING")
    return errors


def validate_sources(
    p4: Mapping[str, Any],
    acceptance: Mapping[str, Any],
    arbitrator: Mapping[str, Any],
) -> list[str]:
    errors: list[str] = []
    if p4.get("model") != P4_MODEL:
        errors.append("P4_MODEL_MISMATCH")
    if p4.get("integrity") != "PASS":
        errors.append("P4_INTEGRITY_NOT_PASS")
    if p4.get("execution_effect") != "NONE":
        errors.append("P4_EXECUTION_EFFECT_UNSAFE")
    if p4.get("ready_allowed") is not False or p4.get("canonical_ready_eligible") is not False:
        errors.append("P4_UPSTREAM_READY_AUTHORITY_UNSAFE")
    if p4.get("historical_structure_reconstruction") is not False:
        errors.append("P4_HISTORICAL_RECONSTRUCTION_UNSAFE")
    if not isinstance(p4.get("routes"), list):
        errors.append("P4_ROUTES_INVALID")
    errors.extend(_safe_false(p4, prefix="P4"))

    if acceptance.get("model") != ACCEPTANCE_MODEL:
        errors.append("ACCEPTANCE_MODEL_MISMATCH")
    if acceptance.get("integrity") != "PASS":
        errors.append("ACCEPTANCE_INTEGRITY_NOT_PASS")
    if acceptance.get("decision_effect") != "NONE":
        errors.append("ACCEPTANCE_DECISION_EFFECT_UNSAFE")
    if acceptance.get("ready_allowed") is not False or acceptance.get("automatic_promotion") is not False:
        errors.append("ACCEPTANCE_UPSTREAM_READY_AUTHORITY_UNSAFE")
    if acceptance.get("historical_backfill") is not False:
        errors.append("ACCEPTANCE_HISTORICAL_BACKFILL_UNSAFE")
    if acceptance.get("cohort_reset") is not False or acceptance.get("watermark_reset") is not False:
        errors.append("ACCEPTANCE_COHORT_OR_WATERMARK_RESET_UNSAFE")
    if acceptance.get("status") not in {"WAIT_SAMPLE", "REVIEW", "PROMOTION_CANDIDATE"}:
        errors.append("ACCEPTANCE_STATUS_UNSUPPORTED")
    errors.extend(_safe_false(acceptance, prefix="ACCEPTANCE"))

    if arbitrator.get("model") != ARBITRATOR_MODEL:
        errors.append("ARBITRATOR_MODEL_MISMATCH")
    if arbitrator.get("integrity") != "PASS":
        errors.append("ARBITRATOR_INTEGRITY_NOT_PASS")
    if arbitrator.get("execution_effect") != "NONE":
        errors.append("ARBITRATOR_EXECUTION_EFFECT_UNSAFE")
    if arbitrator.get("ready_allowed") is not False:
        errors.append("ARBITRATOR_READY_ALLOWED_UNSAFE")
    if arbitrator.get("outcome_used_for_arbitration") is not False:
        errors.append("ARBITRATOR_OUTCOME_SELECTION_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "telegram_mutation", "live_order_change"):
        if arbitrator.get(key) is not False:
            errors.append(f"ARBITRATOR_{key.upper()}_UNSAFE_OR_MISSING")
    registry = arbitrator.get("registry")
    if not isinstance(registry, Mapping):
        errors.append("ARBITRATOR_REGISTRY_INVALID")
    else:
        for cell in sorted(WAVE1_CELLS):
            if str(registry.get(cell) or "") != PROMOTION_CANDIDATE:
                errors.append(f"ARBITRATOR_WAVE1_REGISTRY_NOT_PROMOTABLE:{cell}")
    return sorted(set(errors))


def _rise_decision(registration: Mapping[str, Any] | None, *, detection_id: str, symbol: str) -> tuple[str, dict[str, Any], list[str]]:
    if registration is None:
        return "WAIT", {}, ["P8_RISE_PROFILE_REGISTRATION_MISSING"]
    errors: list[str] = []
    if registration.get("model") != RISE_MODEL:
        errors.append("P8_RISE_PROFILE_MODEL_MISMATCH")
    if str(registration.get("detection_id") or "") != detection_id:
        errors.append("P8_DETECTION_IDENTITY_MISMATCH")
    if str(registration.get("symbol") or "").upper() != symbol:
        errors.append("P8_SYMBOL_IDENTITY_MISMATCH")
    if registration.get("execution_effect") != "NONE":
        errors.append("P8_EXECUTION_EFFECT_UNSAFE")
    if registration.get("profile_assignment_uses_outcome") is not False:
        errors.append("P8_PROFILE_OUTCOME_SELECTION_UNSAFE")
    decision_profile = registration.get("decision_profile") if isinstance(registration.get("decision_profile"), Mapping) else {}
    if decision_profile.get("selection_uses_outcome") is not False:
        errors.append("P8_DECISION_PROFILE_OUTCOME_SELECTION_UNSAFE")
    profile = str(decision_profile.get("primary_profile") or "").upper()
    confidence = str(decision_profile.get("profile_confidence") or "").upper()
    if not profile:
        errors.append("P8_PRIMARY_PROFILE_MISSING")
    if not confidence:
        errors.append("P8_PROFILE_CONFIDENCE_MISSING")
    summary = {
        "model": registration.get("model"),
        "schema_version": registration.get("schema_version"),
        "detection_id": detection_id,
        "symbol": symbol,
        "frozen_at": registration.get("frozen_at"),
        "primary_profile": profile or None,
        "profile_confidence": confidence or None,
        "profile_subtype": decision_profile.get("profile_subtype"),
        "entry_model": decision_profile.get("entry_model"),
        "profile_support": list(decision_profile.get("profile_support") or []),
        "selection_uses_outcome": False,
    }
    if errors:
        return "WAIT", summary, sorted(set(errors))
    if profile in PROFILE_WAIT:
        return "WAIT", summary, [f"P8_PROFILE_WAIT:{profile}"]
    if profile in PROFILE_SOFT_BLOCK:
        return "SOFT_BLOCK_CURRENT_GENERATION", summary, [f"P8_PROFILE_SOFT_BLOCK:{profile}"]
    if confidence not in POSITIVE_PROFILE_CONFIDENCE:
        return "SOFT_BLOCK_CURRENT_GENERATION", summary, [f"P8_PROFILE_CONFIDENCE_SOFT_BLOCK:{confidence or 'MISSING'}"]
    return "PASS", summary, []


def _planner_decision(route: Mapping[str, Any], identity: Mapping[str, str]) -> tuple[str, dict[str, Any], list[str]]:
    raw_path = str(route.get("planner_path") or "")
    if not raw_path:
        return "WAIT", {}, ["P10_PLANNER_PATH_MISSING"]
    path = Path(raw_path)
    if not path.is_file():
        return "WAIT", {"path": raw_path}, ["P10_PLANNER_ARTIFACT_MISSING"]
    try:
        planner = _load(path)
    except (OSError, json.JSONDecodeError, ValueError):
        return "WAIT", {"path": raw_path}, ["P10_PLANNER_ARTIFACT_INVALID"]

    errors: list[str] = []
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "telegram_mutation", "live_order_change"):
        if planner.get(key) is not False:
            errors.append(f"P10_PLANNER_{key.upper()}_UNSAFE_OR_MISSING")
    if planner.get("execution_effect") != "NONE":
        errors.append("P10_PLANNER_EXECUTION_EFFECT_UNSAFE")
    if planner.get("selection_uses_outcome") is not False:
        errors.append("P10_PLANNER_OUTCOME_SELECTION_UNSAFE")
    checks = {
        "current_generation_id": identity["detection_id"],
        "symbol": identity["symbol"],
        "matrix_cell": identity["primary_cell"],
        "lane": identity["primary_lane"],
    }
    for key, expected in checks.items():
        actual = str(planner.get(key) or "").upper() if key in {"symbol", "matrix_cell", "lane"} else str(planner.get(key) or "")
        exp = str(expected).upper() if key in {"symbol", "matrix_cell", "lane"} else str(expected)
        if actual != exp:
            errors.append(f"P10_PLANNER_{key.upper()}_IDENTITY_MISMATCH")
    route_planner = route.get("planner") if isinstance(route.get("planner"), Mapping) else {}
    route_plan_sha = str(route_planner.get("plan_sha256") or "")
    if not route_plan_sha or str(planner.get("plan_sha256") or "") != route_plan_sha:
        errors.append("P10_PLANNER_PLAN_SHA256_MISMATCH")
    if errors:
        return "REJECT_POLICY", {"path": raw_path}, sorted(set(errors))

    missing = [str(x) for x in planner.get("evidence_missing") or []]
    entry_price = planner.get("fill_price") if planner.get("fill_price") is not None else planner.get("entry_reference_price")
    invalidation = planner.get("invalidation_price")
    targets = list(planner.get("targets") or [])
    incomplete: list[str] = []
    if missing:
        incomplete.append("P10_PLANNER_EVIDENCE_MISSING:" + ",".join(sorted(set(missing))))
    if str(planner.get("entry_plan_state") or planner.get("status") or "") == "EVIDENCE_MISSING":
        incomplete.append("P10_PLANNER_STATE_EVIDENCE_MISSING")
    if entry_price is None:
        incomplete.append("P10_ENTRY_PRICE_MISSING")
    if invalidation is None:
        incomplete.append("P10_INVALIDATION_MISSING")
    if not targets:
        incomplete.append("P10_TARGETS_MISSING")
    if planner.get("risk_pct") is None:
        incomplete.append("P10_RISK_PCT_MISSING")
    if planner.get("rr_to_tp1") is None:
        incomplete.append("P10_RR_TO_TP1_MISSING")

    summary = {
        "path": raw_path,
        "model": planner.get("model"),
        "schema_version": planner.get("schema_version"),
        "entry_plan_id": planner.get("entry_plan_id"),
        "entry_plan_state": planner.get("entry_plan_state") or planner.get("status"),
        "plan_sha256": planner.get("plan_sha256"),
        "side": planner.get("side"),
        "entry_type": planner.get("entry_type"),
        "entry_price": entry_price,
        "entry_zone_low": planner.get("entry_zone_low"),
        "entry_zone_high": planner.get("entry_zone_high"),
        "entry_condition": planner.get("entry_condition"),
        "invalidation_price": invalidation,
        "invalidation_source": planner.get("invalidation_source"),
        "risk_pct": planner.get("risk_pct"),
        "rr_to_tp1": planner.get("rr_to_tp1"),
        "remaining_room_pct": planner.get("remaining_room_pct"),
        "targets": targets,
        "target_sources": list(planner.get("target_sources") or []),
    }
    if incomplete:
        return "WAIT", summary, sorted(set(incomplete))
    return "PASS", summary, []

def _route_identity(route: Mapping[str, Any]) -> tuple[dict[str, str], list[str]]:
    identity = {
        "detection_id": str(route.get("detection_id") or ""),
        "signal_id": str(route.get("signal_id") or ""),
        "symbol": str(route.get("symbol") or "").upper(),
        "primary_cell": str(route.get("primary_cell") or "").upper(),
        "primary_lane": str(route.get("primary_lane") or "").upper(),
        "primary_strategy": str(route.get("primary_strategy") or "").upper(),
        "provenance_sha256": str(route.get("p3_provenance_sha256") or ""),
    }
    errors = [f"ROUTE_{key.upper()}_MISSING" for key, value in identity.items() if not value]
    if identity["primary_cell"] and identity["primary_lane"] and not identity["primary_cell"].startswith(identity["primary_lane"] + "_"):
        errors.append("ROUTE_CELL_LANE_MISMATCH")
    return identity, sorted(set(errors))


def qualify_route(
    route: Mapping[str, Any],
    *,
    acceptance: Mapping[str, Any],
    arbitrator: Mapping[str, Any],
    rise_root: Path,
) -> dict[str, Any]:
    identity, identity_errors = _route_identity(route)
    detection_id = identity["detection_id"]
    signal_id = identity["signal_id"]
    symbol = identity["symbol"]
    cell = identity["primary_cell"]
    generation_id = signal_id

    record: dict[str, Any] = {
        "identity": {
            "opportunity_id": detection_id,
            "generation_id": generation_id,
            "detection_id": detection_id,
            "signal_id": signal_id,
            "symbol": symbol,
            "primary_cell": cell,
            "primary_lane": identity["primary_lane"],
            "primary_strategy": identity["primary_strategy"],
            "provenance_sha256": identity["provenance_sha256"],
        },
        "state": "WAIT",
        "canonical_ready_paper": False,
        "current_generation_only": True,
        "symbol_blacklist_mutation": False,
        "fresh_generation_requalifiable": True,
        "execution_effect": "NONE",
        "live_execution": "HARD_BLOCKED",
        "reasons": [],
    }

    if cell not in WAVE1_CELLS:
        record["state"] = "REJECT_POLICY"
        record["reasons"] = [f"CELL_OUTSIDE_WAVE1:{cell}"]
        return record
    registry = arbitrator.get("registry") if isinstance(arbitrator.get("registry"), Mapping) else {}
    if registry.get(cell) != PROMOTION_CANDIDATE:
        record["state"] = "REJECT_POLICY"
        record["reasons"] = [f"CELL_NOT_FROZEN_PROMOTION_CANDIDATE:{cell}"]
        return record
    if route.get("canonical_ready_eligible") is not False or route.get("execution_effect") != "NONE":
        record["state"] = "REJECT_POLICY"
        record["reasons"] = ["P4_ROUTE_SHADOW_CONTRACT_UNSAFE"]
        return record
    # Upstream-blocked routes legitimately do not yet have signal_id/provenance.
    # Preserve the upstream WAIT taxonomy until P4 actually declares the route
    # reviewable; full causal identity is mandatory only after that boundary.
    if route.get("state") != "P4_SHADOW_INTAKE_REVIEWABLE" or route.get("p4_intake_accepted") is not True or route.get("p4_reviewable") is not True:
        record["state"] = "WAIT"
        record["reasons"] = ["P4_ROUTE_NOT_REVIEWABLE"]
        return record
    if identity_errors:
        record["state"] = "REJECT_POLICY"
        record["reasons"] = identity_errors
        return record

    planner_state, planner_summary, planner_reasons = _planner_decision(route, identity)
    record["trade_plan"] = planner_summary
    if planner_state == "REJECT_POLICY":
        record["state"] = "REJECT_POLICY"
        record["reasons"] = planner_reasons
        return record
    if planner_state == "WAIT":
        record["state"] = "WAIT"
        record["reasons"] = planner_reasons
        return record

    acceptance_ready = acceptance.get("descriptive_ready") is True and acceptance.get("status") in ACCEPTANCE_READY_STATES
    record["p4_acceptance"] = {
        "status": acceptance.get("status"),
        "descriptive_ready": acceptance.get("descriptive_ready"),
        "metrics": acceptance.get("metrics"),
    }
    if not acceptance_ready:
        record["state"] = "WAIT"
        record["reasons"] = ["P4_ACCEPTANCE_NOT_DESCRIPTIVE_READY"]
        return record

    rise_path = rise_root / "registrations" / f"{detection_id}.json"
    registration: dict[str, Any] | None = None
    if rise_path.is_file():
        try:
            registration = _load(rise_path)
        except (OSError, json.JSONDecodeError, ValueError):
            registration = None
    rise_state, rise_summary, rise_reasons = _rise_decision(registration, detection_id=detection_id, symbol=symbol)
    record["rise_profile"] = rise_summary
    record["rise_profile_registration_path"] = str(rise_path)
    if rise_state == "WAIT":
        record["state"] = "WAIT"
        record["reasons"] = rise_reasons
        return record
    if rise_state == "SOFT_BLOCK_CURRENT_GENERATION":
        record["state"] = "SOFT_BLOCK_CURRENT_GENERATION"
        record["reasons"] = rise_reasons
        return record

    record["state"] = "TRADEABLE_PAPER"
    record["canonical_ready_paper"] = True
    record["reasons"] = ["WAVE1_ALL_CAUSAL_QUALIFICATION_GATES_PASS"]
    return record


def build(
    p4: Mapping[str, Any],
    acceptance: Mapping[str, Any],
    arbitrator: Mapping[str, Any],
    *,
    rise_root: Path,
    observed_at: str | None = None,
) -> dict[str, Any]:
    source_errors = validate_sources(p4, acceptance, arbitrator)
    rows: list[dict[str, Any]] = []
    route_contract_errors: list[str] = []
    if not source_errors:
        for raw in p4.get("routes") or []:
            if not isinstance(raw, Mapping):
                route_contract_errors.append("P4_ROUTE_INVALID")
                continue
            row = qualify_route(raw, acceptance=acceptance, arbitrator=arbitrator, rise_root=rise_root)
            # Only Wave1 routes are P12 decisions. Other strategy families remain
            # outside this cutover rather than becoming global rejects.
            if str(raw.get("primary_cell") or "").upper() in WAVE1_CELLS:
                rows.append(row)

    integrity_errors = sorted(set(source_errors + route_contract_errors))
    counts = Counter(str(row.get("state") or "UNKNOWN") for row in rows)
    canonical_ready_count = sum(1 for row in rows if row.get("canonical_ready_paper") is True)
    if integrity_errors:
        status = "INTEGRITY_FAIL"
    elif canonical_ready_count:
        status = "TRADEABLE_PAPER_AVAILABLE"
    elif rows:
        status = "WAIT_OR_SOFT_BLOCK"
    else:
        status = "WAIT_SAMPLE"

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": status,
        "integrity": "PASS" if not integrity_errors else "FAIL",
        "integrity_errors": integrity_errors,
        "wave1_cells": sorted(WAVE1_CELLS),
        "route_count": len(rows),
        "state_counts": dict(sorted(counts.items())),
        "canonical_ready_paper_count": canonical_ready_count,
        "decisions": rows,
        "source_p4_observed_at": p4.get("observed_at"),
        "source_p4_sha256": _sha(p4),
        "source_acceptance_observed_at": acceptance.get("observed_at"),
        "source_acceptance_sha256": _sha(acceptance),
        "source_arbitrator_observed_at": arbitrator.get("observed_at"),
        "source_arbitrator_sha256": _sha(arbitrator),
        "policy": {
            "entry_ownership": "15M_STRUCTURE_CHoCH_TO_BOS__5M_EXECUTION_REFINEMENT__1H_CONTEXT",
            "promotion_coverage": "FROZEN_ARBITRATOR_REGISTRY_OUTCOME_BLIND_AT_RUNTIME",
            "p4_acceptance_required": "DESCRIPTIVE_READY_AND_REVIEW_OR_PROMOTION_CANDIDATE",
            "rise_profile_join": "EXACT_DETECTION_ID_PLUS_SYMBOL",
            "rise_profile_no_edge": "SOFT_BLOCK_CURRENT_GENERATION",
            "weak_profile_confidence": "SOFT_BLOCK_CURRENT_GENERATION",
            "fresh_generation_policy": "INDEPENDENT_REQUALIFICATION_BY_SIGNAL_ID",
            "symbol_blacklist": False,
        },
        "decision_effect": "PAPER_QUALIFICATION_CONTRACT_ONLY",
        "execution_effect": "NONE",
        "canonical_ready_paper_authority": True,
        "ready_mutation": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "actual_telegram_send_allowed": False,
        "live_execution": "HARD_BLOCKED",
        "historical_backfill": False,
        "selection_uses_outcome": False,
    }
    result["snapshot_sha256"] = _sha({k: v for k, v in result.items() if k not in {"observed_at", "snapshot_sha256"}})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Wave1 canonical PAPER final qualification")
    parser.add_argument("--p4", required=True, type=Path)
    parser.add_argument("--acceptance", required=True, type=Path)
    parser.add_argument("--arbitrator", required=True, type=Path)
    parser.add_argument("--rise-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build(
        _load(args.p4),
        _load(args.acceptance),
        _load(args.arbitrator),
        rise_root=args.rise_root,
    )
    _atomic_write(args.output, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
