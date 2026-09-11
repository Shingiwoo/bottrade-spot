#!/usr/bin/env python3
from __future__ import annotations

"""Research-only final signal contract for natural P4 evidence.

No canonical READY authority, no Telegram send authority, no execution effect.
Only complete, identity-matched, native pre-entry evidence may be serialized.
"""

import argparse
import copy
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_FINAL_SIGNAL_CONTRACT_V1"
SCHEMA_VERSION = "1.0.0"
ACCEPTANCE_MODEL = "SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1"
FUNNEL_MODEL = "SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1"
P4_MODEL = "SPOT_V4_P3_P4_SHADOW_INTAKE_V1"
PROVENANCE_MODEL = "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1"
PROVENANCE_SCHEMA = "1.1.0"
PLANNER_MODELS = frozenset({"SPOT_V4_ENTRY_PLANNER_SHADOW_V1", "SPOT_V4_ENTRY_PLANNER_SHADOW_V1_1"})
ACCEPTED_STATES = frozenset({"REVIEW", "PROMOTION_CANDIDATE"})
SAFETY_FALSE = (
    "production_mutation", "strategy_mutation", "ready_mutation",
    "paper_execution_mutation", "telegram_mutation", "live_order_change",
)
OUTPUT_GUARDS = {
    "signal_plane": "RESEARCH",
    "canonical_ready": False,
    "ready_allowed": False,
    "telegram_send_allowed": False,
    "execution_effect": "NONE",
    "automatic_promotion": False,
    "cohort_reset": False,
    "watermark_reset": False,
    "historical_backfill": False,
    "selection_uses_outcome": False,
    "production_mutation": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
}


def _load(path: Path) -> dict[str, Any]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(payload)


def _canonical(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _positive(value: Any) -> float | None:
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if result > 0 else None


def _safe(payload: Mapping[str, Any], prefix: str, *, ready_field: bool = True) -> list[str]:
    errors: list[str] = []
    effect = payload.get("decision_effect", payload.get("execution_effect"))
    if effect != "NONE":
        errors.append(f"{prefix}_EXECUTION_EFFECT_UNSAFE")
    if payload.get("selection_uses_outcome") is not False:
        errors.append(f"{prefix}_OUTCOME_SELECTION_UNSAFE")
    if ready_field and payload.get("ready_allowed") is not False:
        errors.append(f"{prefix}_READY_ALLOWED_UNSAFE_OR_MISSING")
    for key in SAFETY_FALSE:
        if payload.get(key) is not False:
            errors.append(f"{prefix}_{key.upper()}_UNSAFE_OR_MISSING")
    for key in ("cohort_reset", "watermark_reset", "historical_backfill"):
        if key in payload and payload.get(key) is not False:
            errors.append(f"{prefix}_{key.upper()}_UNSAFE")
    return errors


def _geometry(planner: Mapping[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    entry = _positive(planner.get("entry_reference") or planner.get("entry_reference_price"))
    low = _positive(planner.get("entry_zone_low") or entry)
    high = _positive(planner.get("entry_zone_high") or entry)
    invalid = _positive(planner.get("invalidation_price"))
    risk = _positive(planner.get("risk_pct"))
    rr = _positive(planner.get("rr_to_tp1"))
    if entry is None: errors.append("ENTRY_REFERENCE_REQUIRED")
    if low is None or high is None or low > high: errors.append("ENTRY_ZONE_INVALID")
    if invalid is None: errors.append("INVALIDATION_REQUIRED")
    if risk is None: errors.append("RISK_PCT_REQUIRED")
    if rr is None: errors.append("RR_TP1_REQUIRED")
    if str(planner.get("side") or "LONG").upper() != "LONG": errors.append("SPOT_LONG_REQUIRED")
    targets: list[dict[str, Any]] = []
    previous: float | None = None
    raw_targets = planner.get("targets")
    if not isinstance(raw_targets, list) or not raw_targets:
        errors.append("TARGETS_REQUIRED")
    else:
        for idx, raw in enumerate(raw_targets, 1):
            if not isinstance(raw, Mapping):
                errors.append(f"TARGET_{idx}_INVALID")
                continue
            price = _positive(raw.get("price"))
            if price is None:
                errors.append(f"TARGET_{idx}_PRICE_REQUIRED")
                continue
            if raw.get("level") not in (None, idx) or str(raw.get("label") or f"TP{idx}") != f"TP{idx}":
                errors.append(f"TARGET_{idx}_SEQUENCE_INVALID")
            if previous is not None and price <= previous:
                errors.append(f"TARGET_{idx}_NOT_ASCENDING")
            previous = price
            targets.append({"level": idx, "label": f"TP{idx}", "price": price, "source": raw.get("source"), "kind": raw.get("kind")})
    if entry is not None and invalid is not None and invalid >= entry: errors.append("INVALIDATION_NOT_BELOW_LONG_ENTRY")
    if entry is not None and targets and targets[0]["price"] <= entry: errors.append("TP1_NOT_ABOVE_LONG_ENTRY")
    if errors: return None, sorted(set(errors))
    return {
        "side": "LONG", "entry_type": planner.get("entry_type"), "entry_condition": planner.get("entry_condition"),
        "entry_reference": entry, "entry_zone": [low, high], "invalidation_price": invalid,
        "risk_pct": risk, "rr_tp1": rr, "targets": targets,
    }, []


def _planner_errors(planner: Mapping[str, Any], *, detection_id: str, symbol: str, cell: str, lane: str) -> list[str]:
    errors: list[str] = []
    if planner.get("model") not in PLANNER_MODELS: errors.append("PLANNER_MODEL_MISMATCH")
    if str(planner.get("current_generation_id") or "") != detection_id: errors.append("PLANNER_DETECTION_IDENTITY_MISMATCH")
    if str(planner.get("symbol") or "").upper() != symbol: errors.append("PLANNER_SYMBOL_IDENTITY_MISMATCH")
    if str(planner.get("matrix_cell") or "").upper() != cell: errors.append("PLANNER_CELL_IDENTITY_MISMATCH")
    if str(planner.get("lane") or planner.get("mode") or "").upper() != lane: errors.append("PLANNER_LANE_IDENTITY_MISMATCH")
    if planner.get("execution_effect") != "NONE": errors.append("PLANNER_EXECUTION_EFFECT_UNSAFE")
    if planner.get("selection_uses_outcome") is not False: errors.append("PLANNER_OUTCOME_SELECTION_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "telegram_mutation", "live_order_change"):
        if planner.get(key) is not False: errors.append(f"PLANNER_{key.upper()}_UNSAFE_OR_MISSING")
    if planner.get("evidence_missing") not in (None, []): errors.append("PLANNER_EVIDENCE_INCOMPLETE")
    if str(planner.get("entry_plan_state") or planner.get("status") or "") == "EVIDENCE_MISSING": errors.append("PLANNER_STATE_EVIDENCE_MISSING")
    return errors


def _provenance(signal: Mapping[str, Any], *, signal_id: str, detection_id: str, symbol: str, lane: str, expected_sha: str) -> tuple[dict[str, Any] | None, list[str]]:
    errors: list[str] = []
    if str(signal.get("signal_id") or "") != signal_id: errors.append("SIGNAL_IDENTITY_MISMATCH")
    if str(signal.get("symbol") or "").upper() != symbol: errors.append("SIGNAL_SYMBOL_MISMATCH")
    if str(signal.get("detection_id") or signal.get("source_identity") or "") != detection_id: errors.append("SIGNAL_DETECTION_IDENTITY_MISMATCH")
    if str(signal.get("lane") or "").upper() != lane: errors.append("SIGNAL_LANE_MISMATCH")
    if signal.get("historical_backfill") is not False: errors.append("SIGNAL_HISTORICAL_BACKFILL_UNSAFE")
    if signal.get("outcome_used_for_selection") is not False: errors.append("SIGNAL_OUTCOME_SELECTION_UNSAFE")
    if signal.get("live_order_eligible") is not False: errors.append("SIGNAL_LIVE_ORDER_ELIGIBLE_UNSAFE")
    prov = signal.get("structure_provenance")
    if not isinstance(prov, Mapping): return None, errors + ["STRUCTURE_PROVENANCE_REQUIRED"]
    if prov.get("model") != PROVENANCE_MODEL: errors.append("PROVENANCE_MODEL_MISMATCH")
    if prov.get("schema_version") != PROVENANCE_SCHEMA: errors.append("PROVENANCE_SCHEMA_1_1_REQUIRED")
    if prov.get("structure_provenance_complete") is not True: errors.append("PROVENANCE_INCOMPLETE")
    if prov.get("native_forward_observability") is not True: errors.append("PROVENANCE_NOT_NATIVE_FORWARD")
    if prov.get("historical_reconstruction") is not False: errors.append("PROVENANCE_HISTORICAL_RECONSTRUCTION_UNSAFE")
    if prov.get("selection_uses_outcome") is not False: errors.append("PROVENANCE_OUTCOME_SELECTION_UNSAFE")
    if prov.get("missing_provenance_fields") not in (None, []): errors.append("PROVENANCE_MISSING_FIELDS")
    if prov.get("provenance_errors") not in (None, []): errors.append("PROVENANCE_ERRORS_PRESENT")
    if not expected_sha or str(prov.get("provenance_sha256") or "") != expected_sha: errors.append("PROVENANCE_SHA256_MISMATCH")
    identity = prov.get("identity") if isinstance(prov.get("identity"), Mapping) else {}
    if str(identity.get("symbol") or "").upper() != symbol: errors.append("PROVENANCE_SYMBOL_IDENTITY_MISMATCH")
    if identity.get("detection_id") not in (None, "", detection_id): errors.append("PROVENANCE_DETECTION_IDENTITY_MISMATCH")
    if not (prov.get("decision_at") and (prov.get("entry_trigger_at") or prov.get("decision_at")) and prov.get("entry_trigger_tf") and prov.get("entry_trigger_type")):
        errors.append("PROVENANCE_TRIGGER_FIELDS_INCOMPLETE")
    return dict(prov), errors


def build(acceptance: Mapping[str, Any], funnel: Mapping[str, Any], p4: Mapping[str, Any], *, planner_root: Path, signal_dir: Path, observed_at: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if acceptance.get("model") != ACCEPTANCE_MODEL: errors.append("ACCEPTANCE_MODEL_MISMATCH")
    if acceptance.get("integrity") != "PASS": errors.append("ACCEPTANCE_INTEGRITY_NOT_PASS")
    errors.extend(_safe(acceptance, "ACCEPTANCE"))
    if acceptance.get("automatic_promotion") is not False: errors.append("ACCEPTANCE_AUTOMATIC_PROMOTION_UNSAFE")
    if funnel.get("model") != FUNNEL_MODEL: errors.append("FUNNEL_MODEL_MISMATCH")
    if funnel.get("integrity") != "PASS": errors.append("FUNNEL_INTEGRITY_NOT_PASS")
    errors.extend(_safe(funnel, "FUNNEL", ready_field=False))
    if p4.get("model") != P4_MODEL: errors.append("P4_MODEL_MISMATCH")
    if p4.get("integrity") != "PASS": errors.append("P4_INTEGRITY_NOT_PASS")
    errors.extend(_safe(p4, "P4"))
    if p4.get("canonical_ready_eligible") is not False: errors.append("P4_CANONICAL_READY_ELIGIBLE_UNSAFE")
    if p4.get("historical_structure_reconstruction") is not False: errors.append("P4_HISTORICAL_RECONSTRUCTION_UNSAFE")
    if p4.get("existing_p4_cohort_mutation") is not False or p4.get("existing_p4_watermark_mutation") is not False: errors.append("P4_COHORT_OR_WATERMARK_MUTATION_UNSAFE")

    funnel_index = {
        (str(x.get("detection_id") or ""), str(x.get("signal_id") or ""), str(x.get("primary_cell") or "").upper()): x
        for x in (funnel.get("routes") or []) if isinstance(x, Mapping)
    }
    contracts: list[dict[str, Any]] = []
    route_errors: list[dict[str, Any]] = []
    acceptance_status = str(acceptance.get("status") or "")
    if not errors and acceptance_status in ACCEPTED_STATES:
        for route in p4.get("routes") or []:
            if not isinstance(route, Mapping) or route.get("p4_reviewable") is not True: continue
            detection_id = str(route.get("detection_id") or "")
            signal_id = str(route.get("signal_id") or "")
            cell = str(route.get("primary_cell") or "").upper()
            symbol = str(route.get("symbol") or "").upper()
            lane = str(route.get("primary_lane") or "").upper()
            strategy = str(route.get("primary_strategy") or "").upper()
            identity = (detection_id, signal_id, cell)
            rerr: list[str] = []
            if route.get("state") != "P4_SHADOW_INTAKE_REVIEWABLE" or route.get("p4_intake_accepted") is not True: rerr.append("P4_ROUTE_NOT_REVIEWABLE")
            if route.get("canonical_ready_eligible") is not False or route.get("execution_effect") != "NONE": rerr.append("P4_ROUTE_AUTHORITY_UNSAFE")
            if not all((detection_id, signal_id, cell, symbol, lane, strategy)): rerr.append("P4_ROUTE_IDENTITY_INCOMPLETE")
            froute = funnel_index.get(identity)
            if not froute or froute.get("p4_reviewable") is not True: rerr.append("FUNNEL_REVIEWABLE_IDENTITY_MISMATCH")
            provenance_sha = str(route.get("p3_provenance_sha256") or "")
            if not provenance_sha: rerr.append("P4_PROVENANCE_SHA256_REQUIRED")

            planner_path = planner_root / "plan_attempts" / f"{detection_id}__{cell}.json"
            try: planner = _load(planner_path)
            except (OSError, json.JSONDecodeError, ValueError):
                planner = {}; rerr.append("PLANNER_ARTIFACT_MISSING_OR_INVALID")
            if planner:
                rerr.extend(_planner_errors(planner, detection_id=detection_id, symbol=symbol, cell=cell, lane=lane))
                geometry, gerr = _geometry(planner); rerr.extend(gerr)
            else: geometry = None
            try: signal = _load(signal_dir / f"{signal_id}.json")
            except (OSError, json.JSONDecodeError, ValueError):
                signal = {}; rerr.append("SIGNAL_ARTIFACT_MISSING_OR_INVALID")
            if signal:
                prov, perr = _provenance(signal, signal_id=signal_id, detection_id=detection_id, symbol=symbol, lane=lane, expected_sha=provenance_sha); rerr.extend(perr)
            else: prov = None
            if rerr:
                route_errors.append({"detection_id": detection_id, "signal_id": signal_id, "symbol": symbol, "primary_cell": cell, "errors": sorted(set(rerr))}); continue

            timing = route.get("timing") if isinstance(route.get("timing"), Mapping) else {}
            swing = route.get("swing_timing") if isinstance(route.get("swing_timing"), Mapping) else {}
            candidate = swing.get("candidate_entry") if isinstance(swing.get("candidate_entry"), Mapping) else {}
            trigger = {
                "trigger_at": prov.get("entry_trigger_at") or prov.get("decision_at"),
                "trigger_timeframe": prov.get("entry_trigger_tf"), "trigger_type": prov.get("entry_trigger_type"),
                "timing_state": timing.get("alternative_state") or swing.get("state"),
                "candidate_entry_at": timing.get("candidate_entry_at") or candidate.get("trigger_at"),
                "candidate_entry_price": timing.get("candidate_entry_price") or candidate.get("price"),
                "candidate_entry_source": timing.get("candidate_entry_source") or candidate.get("source"),
            }
            contract = {
                "contract_version": SCHEMA_VERSION,
                "identity": {"detection_id": detection_id, "signal_id": signal_id, "symbol": symbol, "primary_cell": cell, "lane": lane, "strategy": strategy, "strategy_family": planner.get("strategy_family"), "strategy_subtype": planner.get("strategy_subtype")},
                "qualification": {"acceptance_status": acceptance_status, "descriptive_ready": acceptance.get("descriptive_ready") is True, "p4_intake_accepted": True, "p4_reviewable": True},
                "entry_plan": copy.deepcopy(geometry), "trigger": trigger,
                "causal_provenance": {"model": prov.get("model"), "schema_version": prov.get("schema_version"), "provenance_sha256": provenance_sha, "decision_at": prov.get("decision_at"), "first_choch_at": prov.get("first_choch_at"), "first_choch_tf": prov.get("first_choch_tf"), "first_bos_at": prov.get("first_bos_at"), "first_bos_tf": prov.get("first_bos_tf"), "native_forward_observability": True, "historical_reconstruction": False},
                "source_hashes": {"funnel_snapshot_sha256": funnel.get("snapshot_sha256"), "p4_intake_sha256": p4.get("intake_sha256"), "planner_plan_sha256": planner.get("plan_sha256"), "provenance_sha256": provenance_sha},
                **OUTPUT_GUARDS,
            }
            contract["contract_sha256"] = _sha(contract)
            contracts.append(contract)

    if errors or acceptance_status == "INTEGRITY_FAIL" or route_errors:
        status = "INTEGRITY_FAIL" if (errors or acceptance_status == "INTEGRITY_FAIL" or route_errors) else "WAIT_SAMPLE"
    elif acceptance_status == "WAIT_SAMPLE": status = "WAIT_SAMPLE"
    elif acceptance_status not in ACCEPTED_STATES: status = "WAIT_ACCEPTANCE"
    elif contracts: status = "CONTRACT_READY_RESEARCH"
    else: status = "WAIT_SAMPLE"
    result = {
        "model": MODEL, "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": status, "integrity": "FAIL" if status == "INTEGRITY_FAIL" else "PASS",
        "integrity_errors": sorted(set(errors)), "source_acceptance_status": acceptance_status,
        "source_acceptance_observed_at": acceptance.get("observed_at"), "source_funnel_snapshot_sha256": funnel.get("snapshot_sha256"),
        "source_p4_intake_sha256": p4.get("intake_sha256"), "contract_count": len(contracts),
        "route_error_count": len(route_errors), "route_errors": route_errors, "contracts": contracts,
        **OUTPUT_GUARDS,
    }
    result["snapshot_sha256"] = _sha({k: v for k, v in result.items() if k not in {"observed_at", "snapshot_sha256"}})
    return result


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--acceptance", required=True, type=Path)
    parser.add_argument("--funnel", required=True, type=Path)
    parser.add_argument("--p4", required=True, type=Path)
    parser.add_argument("--planner-root", required=True, type=Path)
    parser.add_argument("--signal-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = build(_load(args.acceptance), _load(args.funnel), _load(args.p4), planner_root=args.planner_root, signal_dir=args.signal_dir)
    _atomic_write(args.output, result)
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
