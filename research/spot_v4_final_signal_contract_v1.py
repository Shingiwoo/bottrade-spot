#!/usr/bin/env python3
from __future__ import annotations

"""Research-only downstream contract over natural P4 reviewable routes.

This module does not create canonical READY signals. It preserves the exact
P4 identity/provenance tuple and exposes only fields already supported by P4.
Future canonical layers (Rise Profile, Final Qualification, profile-specific
exit) are represented as unavailable rather than inferred or fabricated.
"""

import argparse
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FINAL_SIGNAL_CONTRACT_V1"
SCHEMA_VERSION = "1.0.0"
P4_MODEL = "SPOT_V4_P3_P4_SHADOW_INTAKE_V1"
ACCEPTANCE_MODEL = "SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1"
SAFETY_FALSE = (
    "production_mutation", "strategy_mutation", "ready_mutation",
    "paper_execution_mutation", "telegram_mutation", "live_order_change",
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


def _safe_source(payload: Mapping[str, Any], *, prefix: str) -> list[str]:
    errors: list[str] = []
    if payload.get("execution_effect") != "NONE" and prefix == "P4":
        errors.append("P4_EXECUTION_EFFECT_UNSAFE")
    if payload.get("decision_effect") != "NONE" and prefix == "ACCEPTANCE":
        errors.append("ACCEPTANCE_DECISION_EFFECT_UNSAFE")
    if payload.get("selection_uses_outcome") is not False:
        errors.append(f"{prefix}_OUTCOME_SELECTION_UNSAFE")
    for key in SAFETY_FALSE:
        if payload.get(key) is not False:
            errors.append(f"{prefix}_{key.upper()}_UNSAFE_OR_MISSING")
    return errors


def validate_sources(p4: Mapping[str, Any], acceptance: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if p4.get("model") != P4_MODEL:
        errors.append("P4_MODEL_MISMATCH")
    if p4.get("integrity") != "PASS":
        errors.append("P4_INTEGRITY_NOT_PASS")
    if p4.get("ready_allowed") is not False or p4.get("canonical_ready_eligible") is not False:
        errors.append("P4_READY_CONTRACT_UNSAFE")
    if p4.get("historical_structure_reconstruction") is not False:
        errors.append("P4_HISTORICAL_RECONSTRUCTION_UNSAFE")
    if not isinstance(p4.get("routes"), list):
        errors.append("P4_ROUTES_INVALID")
    errors.extend(_safe_source(p4, prefix="P4"))

    if acceptance.get("model") != ACCEPTANCE_MODEL:
        errors.append("ACCEPTANCE_MODEL_MISMATCH")
    if acceptance.get("integrity") != "PASS":
        errors.append("ACCEPTANCE_INTEGRITY_NOT_PASS")
    if acceptance.get("ready_allowed") is not False or acceptance.get("automatic_promotion") is not False:
        errors.append("ACCEPTANCE_PROMOTION_CONTRACT_UNSAFE")
    if acceptance.get("historical_backfill") is not False:
        errors.append("ACCEPTANCE_HISTORICAL_BACKFILL_UNSAFE")
    if acceptance.get("cohort_reset") is not False or acceptance.get("watermark_reset") is not False:
        errors.append("ACCEPTANCE_COHORT_OR_WATERMARK_RESET_UNSAFE")
    if acceptance.get("status") not in {"WAIT_SAMPLE", "REVIEW", "PROMOTION_CANDIDATE"}:
        errors.append("ACCEPTANCE_STATUS_UNSUPPORTED")
    errors.extend(_safe_source(acceptance, prefix="ACCEPTANCE"))
    return sorted(set(errors))


def _candidate(route: Mapping[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    required = {
        "detection_id": str(route.get("detection_id") or ""),
        "signal_id": str(route.get("signal_id") or ""),
        "symbol": str(route.get("symbol") or "").upper(),
        "primary_cell": str(route.get("primary_cell") or "").upper(),
        "primary_lane": str(route.get("primary_lane") or "").upper(),
        "primary_strategy": str(route.get("primary_strategy") or "").upper(),
        "provenance_sha256": str(route.get("p3_provenance_sha256") or ""),
    }
    for key, value in required.items():
        if not value:
            errors.append(f"ROUTE_{key.upper()}_MISSING")
    if route.get("p4_intake_accepted") is not True or route.get("p4_reviewable") is not True:
        return None, errors
    if route.get("canonical_ready_eligible") is not False or route.get("execution_effect") != "NONE":
        errors.append("ROUTE_SHADOW_CONTRACT_UNSAFE")
    if route.get("state") != "P4_SHADOW_INTAKE_REVIEWABLE":
        errors.append("ROUTE_REVIEWABLE_STATE_MISMATCH")
    if errors:
        return None, sorted(set(errors))

    planner = route.get("planner") if isinstance(route.get("planner"), Mapping) else {}
    timing = route.get("timing") if isinstance(route.get("timing"), Mapping) else {}
    swing = route.get("swing_timing") if isinstance(route.get("swing_timing"), Mapping) else {}
    candidate_entry = None
    candidate_entry_at = None
    candidate_entry_source = None
    if timing:
        candidate_entry = timing.get("candidate_entry_price")
        candidate_entry_at = timing.get("candidate_entry_at")
        candidate_entry_source = timing.get("candidate_entry_source")
    elif swing:
        ce = swing.get("candidate_entry") if isinstance(swing.get("candidate_entry"), Mapping) else {}
        candidate_entry = ce.get("price")
        candidate_entry_at = ce.get("at") or ce.get("timestamp")
        candidate_entry_source = ce.get("source") or "SWING_TIMING_ADAPTER"

    identity = {
        "detection_id": required["detection_id"],
        "signal_id": required["signal_id"],
        "symbol": required["symbol"],
        "primary_cell": required["primary_cell"],
        "provenance_sha256": required["provenance_sha256"],
    }
    record: dict[str, Any] = {
        "identity": identity,
        "lane": required["primary_lane"],
        "strategy": required["primary_strategy"],
        "p4_state": route.get("state"),
        "planner": {
            "entry_plan_id": planner.get("entry_plan_id"),
            "entry_plan_state": planner.get("entry_plan_state"),
            "entry_type": planner.get("entry_type"),
            "plan_sha256": planner.get("plan_sha256"),
        },
        "entry_preview": {
            "price": candidate_entry,
            "at": candidate_entry_at,
            "source": candidate_entry_source,
        },
        "rise_profile": None,
        "final_qualification": None,
        "stop_loss": None,
        "targets": [],
        "exit_profile": None,
        "runner_policy": None,
        "unavailable_not_canonical": [
            "P8_RISE_PROFILE", "P12_FINAL_QUALIFICATION", "P14_PROFILE_SPECIFIC_EXIT",
        ],
        "mode": "SHADOW",
        "ready_allowed": False,
        "canonical_ready": False,
        "execution_effect": "NONE",
    }
    record["contract_id"] = "FSC-" + _sha(identity)[:24]
    record["contract_sha256"] = _sha({k: v for k, v in record.items() if k != "contract_sha256"})
    return record, []


def build(p4: Mapping[str, Any], acceptance: Mapping[str, Any], *, observed_at: str | None = None) -> dict[str, Any]:
    errors = validate_sources(p4, acceptance)
    candidates: list[dict[str, Any]] = []
    route_errors: list[str] = []
    if not errors:
        for raw in p4.get("routes") or []:
            if not isinstance(raw, Mapping):
                route_errors.append("P4_ROUTE_INVALID")
                continue
            candidate, candidate_errors = _candidate(raw)
            route_errors.extend(candidate_errors)
            if candidate is not None:
                candidates.append(candidate)

    if errors or route_errors:
        status = "INTEGRITY_FAIL"
    elif not candidates:
        status = "WAIT_SAMPLE"
    else:
        status = "SHADOW_PREVIEW_AVAILABLE"

    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": status,
        "integrity": "PASS" if status != "INTEGRITY_FAIL" else "FAIL",
        "integrity_errors": sorted(set(errors + route_errors)),
        "source_p4_observed_at": p4.get("observed_at"),
        "source_p4_sha256": _sha(p4),
        "source_acceptance_observed_at": acceptance.get("observed_at"),
        "source_acceptance_sha256": _sha(acceptance),
        "source_acceptance_status": acceptance.get("status"),
        "candidate_count": len(candidates),
        "candidates": candidates,
        "canonical_layers": {
            "p8_rise_profile": "NOT_CANONICAL",
            "p12_final_qualification": "NOT_CANONICAL",
            "p13_signal_contract": "RESEARCH_SHADOW_ONLY",
            "p14_profile_specific_exit": "NOT_CANONICAL",
        },
        "decision_effect": "NONE",
        "execution_effect": "NONE",
        "ready_allowed": False,
        "canonical_ready_eligible": False,
        "actual_telegram_send_allowed": False,
        "automatic_promotion": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "cohort_reset": False,
        "watermark_reset": False,
        "historical_backfill": False,
        "selection_uses_outcome": False,
    }
    result["snapshot_sha256"] = _sha({k: v for k, v in result.items() if k not in {"observed_at", "snapshot_sha256"}})
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--p4", required=True, type=Path)
    parser.add_argument("--acceptance", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = build(_load(args.p4), _load(args.acceptance))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
