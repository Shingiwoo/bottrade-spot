#!/usr/bin/env python3
from __future__ import annotations

"""Fail-closed causal provenance gate between P2 arbitration and P4 entry timing.

This observer never creates canonical READY and never reconstructs historical
market structure. It only validates native forward provenance that already
exists in an upstream artifact.
"""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
SCHEMA_VERSION = "1.0.0"
ARBITRATOR_MODEL = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1"
PROVENANCE_MODEL = "SPOT_V4_STRUCTURE_PROVENANCE_OBSERVABILITY_V1"
PROVENANCE_SCHEMA = "1.1.0"
PROVENANCE_SCHEMAS = frozenset({"1.0.0", "1.1.0"})
EXECUTION_EFFECT = "NONE"

SAFETY_FLAGS = (
    "production_mutation",
    "strategy_mutation",
    "ready_mutation",
    "paper_execution_mutation",
    "telegram_mutation",
    "live_order_change",
)
FORBIDDEN_OUTCOME_FIELDS = {
    "current_return_pct",
    "down_hits",
    "first_hit_at",
    "highest_tp_hit",
    "horizon_returns_pct",
    "mae_pct",
    "max_price",
    "mfe_pct",
    "min_price",
    "up_hits",
}
REQUIRED_CAUSAL_FIELDS = (
    "first_choch_tf",
    "first_choch_at",
    "first_choch_price",
    "first_bos_tf",
    "first_bos_at",
    "first_bos_price",
    "entry_trigger_tf",
    "entry_trigger_type",
    "entry_trigger_at",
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


def _canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical_json(value).encode("utf-8")).hexdigest()


def _read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return data


def validate_arbitrator(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != ARBITRATOR_MODEL:
        errors.append("ARBITRATOR_MODEL_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("ARBITRATOR_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE":
        errors.append("ARBITRATOR_EXECUTION_EFFECT_UNSAFE")
    if payload.get("ready_allowed") is not False:
        errors.append("ARBITRATOR_READY_ALLOWED_UNSAFE")
    if payload.get("outcome_used_for_arbitration") is not False:
        errors.append("ARBITRATOR_OUTCOME_USAGE_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "telegram_mutation", "live_order_change"):
        if payload.get(key) is not False:
            errors.append(f"ARBITRATOR_{key.upper()}_UNSAFE")
    routes = payload.get("routes")
    if not isinstance(routes, list):
        errors.append("ARBITRATOR_ROUTES_INVALID")
    return sorted(set(errors))


def _identity_from_provenance(provenance: Mapping[str, Any]) -> Mapping[str, Any]:
    identity = provenance.get("identity")
    return identity if isinstance(identity, Mapping) else {}


def validate_provenance(
    provenance: Mapping[str, Any],
    *,
    expected_symbol: str,
    expected_detection_id: str,
    gate_at: Any,
) -> dict[str, Any]:
    errors: list[str] = []
    missing: list[str] = []

    if provenance.get("model") != PROVENANCE_MODEL:
        errors.append("PROVENANCE_MODEL_MISMATCH")
    provenance_schema = str(provenance.get("schema_version") or "")
    if provenance_schema not in PROVENANCE_SCHEMAS:
        errors.append("PROVENANCE_SCHEMA_MISMATCH")
    if provenance.get("execution_effect") != "NONE":
        errors.append("PROVENANCE_EXECUTION_EFFECT_UNSAFE")
    if provenance.get("selection_uses_outcome") is not False:
        errors.append("PROVENANCE_OUTCOME_USAGE_UNSAFE")
    if provenance.get("native_forward_observability") is not True:
        errors.append("NATIVE_FORWARD_OBSERVABILITY_REQUIRED")
    if provenance.get("historical_reconstruction") is not False:
        errors.append("HISTORICAL_RECONSTRUCTION_FORBIDDEN")
    for key in SAFETY_FLAGS:
        if provenance.get(key) is not False:
            errors.append(f"PROVENANCE_{key.upper()}_UNSAFE")

    leaked = sorted(FORBIDDEN_OUTCOME_FIELDS.intersection(provenance.keys()))
    if leaked:
        errors.append("OUTCOME_FIELDS_PRESENT_IN_PROVENANCE:" + ",".join(leaked))

    for key in REQUIRED_CAUSAL_FIELDS:
        if provenance.get(key) in (None, ""):
            missing.append(key)

    identity = _identity_from_provenance(provenance)
    symbol = str(identity.get("symbol") or "").upper()
    detection_id = str(identity.get("detection_id") or "")
    if symbol != str(expected_symbol).upper():
        errors.append("SYMBOL_IDENTITY_MISMATCH")
    if detection_id != str(expected_detection_id):
        errors.append("DETECTION_IDENTITY_MISMATCH")

    choch_at = _ts(provenance.get("first_choch_at"))
    bos_at = _ts(provenance.get("first_bos_at"))
    trigger_at = _ts(provenance.get("entry_trigger_at"))
    decision_at = _ts(provenance.get("decision_at"))
    gate_stamp = _ts(gate_at)

    if provenance.get("first_choch_at") not in (None, "") and choch_at is None:
        errors.append("CHOCH_TIMESTAMP_INVALID")
    if provenance.get("first_bos_at") not in (None, "") and bos_at is None:
        errors.append("BOS_TIMESTAMP_INVALID")
    if provenance.get("entry_trigger_at") not in (None, "") and trigger_at is None:
        errors.append("TRIGGER_TIMESTAMP_INVALID")
    if decision_at is None:
        errors.append("PROVENANCE_DECISION_TIMESTAMP_INVALID")
    if gate_stamp is None:
        errors.append("GATE_TIMESTAMP_INVALID")

    if choch_at and bos_at and not choch_at < bos_at:
        errors.append("CHOCH_BOS_ORDER_INVALID")
    if bos_at and trigger_at and trigger_at < bos_at:
        errors.append("TRIGGER_BEFORE_BOS")
    for label, stamp in (("CHOCH", choch_at), ("BOS", bos_at), ("TRIGGER", trigger_at)):
        if stamp and decision_at and stamp > decision_at:
            errors.append(f"{label}_AFTER_PROVENANCE_DECISION")
        if stamp and gate_stamp and stamp > gate_stamp:
            errors.append(f"{label}_AFTER_GATE_OBSERVATION")
    if decision_at and gate_stamp and decision_at > gate_stamp:
        errors.append("PROVENANCE_DECISION_AFTER_GATE_OBSERVATION")

    source_missing = provenance.get("missing_provenance_fields")
    if isinstance(source_missing, list) and source_missing:
        errors.append("SOURCE_DECLARED_MISSING_PROVENANCE")
    source_errors = provenance.get("provenance_errors")
    if isinstance(source_errors, list) and source_errors:
        errors.append("SOURCE_DECLARED_PROVENANCE_ERRORS")

    passed = not missing and not errors
    state = "PROVENANCE_GATE_PASS_SHADOW" if passed else "PROVENANCE_REJECTED"
    return {
        "state": state,
        "p4_shadow_eligible": passed,
        "missing_fields": sorted(set(missing)),
        "errors": sorted(set(errors)),
        "causal_sequence": {
            "first_choch_at": _iso(choch_at),
            "first_bos_at": _iso(bos_at),
            "entry_trigger_at": _iso(trigger_at),
            "decision_at": _iso(decision_at),
        },
        "provenance_sha256": provenance.get("provenance_sha256") or _sha(provenance),
    }


def build_provenance_index(signal_dir: Path) -> tuple[dict[str, list[dict[str, Any]]], dict[str, int], list[str]]:
    by_detection: dict[str, list[dict[str, Any]]] = defaultdict(list)
    counters: Counter[str] = Counter()
    errors: list[str] = []
    if not signal_dir.exists():
        return {}, {"signal_file_total": 0, "native_provenance_total": 0}, ["SIGNAL_DIR_MISSING"]

    for path in sorted(signal_dir.glob("*.json")):
        counters["signal_file_total"] += 1
        try:
            signal = _read_json(path)
        except Exception as exc:  # bounded evidence inventory; fail closed per file
            counters["invalid_signal_json"] += 1
            errors.append(f"INVALID_SIGNAL_JSON:{path.name}:{type(exc).__name__}")
            continue
        provenance = signal.get("structure_provenance")
        if not isinstance(provenance, Mapping):
            counters["missing_native_provenance"] += 1
            continue
        counters["native_provenance_total"] += 1
        identity = _identity_from_provenance(provenance)
        detection_id = str(identity.get("detection_id") or signal.get("detection_id") or "")
        if not detection_id:
            counters["native_provenance_without_detection_id"] += 1
            continue
        record = {
            "source_file": path.name,
            "signal_id": signal.get("signal_id"),
            "symbol": str(signal.get("symbol") or identity.get("symbol") or "").upper(),
            "detection_id": detection_id,
            "provenance": deepcopy(dict(provenance)),
        }
        by_detection[detection_id].append(record)

    result_counts = {
        "signal_file_total": counters["signal_file_total"],
        "invalid_signal_json": counters["invalid_signal_json"],
        "missing_native_provenance": counters["missing_native_provenance"],
        "native_provenance_total": counters["native_provenance_total"],
        "native_provenance_without_detection_id": counters["native_provenance_without_detection_id"],
        "indexed_detection_total": len(by_detection),
        "ambiguous_detection_total": sum(1 for rows in by_detection.values() if len(rows) > 1),
    }
    return dict(by_detection), result_counts, errors


def evaluate_route(
    route: Mapping[str, Any],
    *,
    provenance_records: Iterable[Mapping[str, Any]],
    gate_at: Any,
) -> dict[str, Any]:
    base = {
        "symbol": str(route.get("symbol") or "").upper(),
        "detection_id": str(route.get("detection_id") or ""),
        "primary_cell": route.get("primary_cell"),
        "primary_lane": route.get("primary_lane"),
        "primary_strategy": route.get("primary_strategy"),
        "p2_promotable": bool(route.get("promotable")),
        "ready_allowed": False,
        "execution_effect": EXECUTION_EFFECT,
    }
    if route.get("ready_allowed") is not False or route.get("execution_effect") != "NONE":
        return {**base, "state": "P2_SOURCE_UNSAFE", "p4_shadow_eligible": False, "errors": ["P2_ROUTE_SAFETY_CONTRACT_VIOLATION"]}
    if not bool(route.get("promotable")):
        return {
            **base,
            "state": "BLOCKED_BY_P2_ARBITRATION",
            "p4_shadow_eligible": False,
            "errors": [],
            "p2_conflict_state": route.get("conflict_state"),
            "p2_reason": route.get("arbitration_reason"),
        }
    if not base["detection_id"]:
        return {**base, "state": "WAIT_NATIVE_PROVENANCE", "p4_shadow_eligible": False, "errors": ["P2_DETECTION_ID_MISSING"]}

    records = [dict(row) for row in provenance_records]
    if not records:
        return {**base, "state": "WAIT_NATIVE_PROVENANCE", "p4_shadow_eligible": False, "errors": ["NATIVE_PROVENANCE_NOT_FOUND"]}
    if len(records) != 1:
        return {
            **base,
            "state": "PROVENANCE_AMBIGUOUS",
            "p4_shadow_eligible": False,
            "errors": [f"MULTIPLE_NATIVE_PROVENANCE_RECORDS:{len(records)}"],
            "source_files": sorted(str(row.get("source_file")) for row in records),
        }

    record = records[0]
    provenance = record.get("provenance")
    if not isinstance(provenance, Mapping):
        return {**base, "state": "PROVENANCE_REJECTED", "p4_shadow_eligible": False, "errors": ["PROVENANCE_PAYLOAD_INVALID"]}
    verdict = validate_provenance(
        provenance,
        expected_symbol=base["symbol"],
        expected_detection_id=base["detection_id"],
        gate_at=gate_at,
    )
    return {
        **base,
        **verdict,
        "source_file": record.get("source_file"),
        "signal_id": record.get("signal_id"),
    }


def audit_native_provenance(index: Mapping[str, list[dict[str, Any]]], gate_at: Any) -> dict[str, Any]:
    counts: Counter[str] = Counter()
    samples: list[dict[str, Any]] = []
    for detection_id, rows in sorted(index.items()):
        if len(rows) != 1:
            counts["AMBIGUOUS"] += 1
            continue
        row = rows[0]
        provenance = row.get("provenance")
        if not isinstance(provenance, Mapping):
            counts["INVALID"] += 1
            continue
        verdict = validate_provenance(
            provenance,
            expected_symbol=str(row.get("symbol") or ""),
            expected_detection_id=detection_id,
            gate_at=gate_at,
        )
        counts[verdict["state"]] += 1
        if "entry_trigger_at" in verdict.get("missing_fields", []):
            counts["MISSING_ENTRY_TRIGGER_AT"] += 1
        if len(samples) < 8:
            samples.append({
                "detection_id": detection_id,
                "symbol": row.get("symbol"),
                "signal_id": row.get("signal_id"),
                "state": verdict["state"],
                "missing_fields": verdict.get("missing_fields", []),
                "errors": verdict.get("errors", []),
            })
    return {"counts": dict(sorted(counts.items())), "samples": samples}


def run_gate(arbitrator: Mapping[str, Any], *, signal_dir: Path, observed_at: Any | None = None) -> dict[str, Any]:
    gate_at = _ts(observed_at) or datetime.now(UTC)
    arb_errors = validate_arbitrator(arbitrator)
    index, source_counts, source_errors = build_provenance_index(signal_dir)

    routes: list[dict[str, Any]] = []
    if not arb_errors:
        for route in arbitrator.get("routes", []):
            if not isinstance(route, Mapping):
                routes.append({"state": "P2_SOURCE_UNSAFE", "p4_shadow_eligible": False, "ready_allowed": False, "execution_effect": "NONE", "errors": ["P2_ROUTE_INVALID"]})
                continue
            detection_id = str(route.get("detection_id") or "")
            routes.append(evaluate_route(route, provenance_records=index.get(detection_id, []), gate_at=gate_at))

    state_counts = Counter(str(row.get("state")) for row in routes)
    audit = audit_native_provenance(index, gate_at)
    output = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": _iso(gate_at),
        "execution_effect": EXECUTION_EFFECT,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "selection_uses_outcome": False,
        "historical_structure_reconstruction": False,
        "ready_allowed": False,
        "p4_shadow_only": True,
        "source_arbitrator_model": arbitrator.get("model"),
        "source_arbitrator_observed_at": arbitrator.get("observed_at"),
        "source_integrity": "PASS" if not arb_errors else "FAIL",
        "source_integrity_errors": arb_errors,
        "source_inventory": source_counts,
        "source_inventory_errors": source_errors,
        "route_count": len(routes),
        "route_state_counts": dict(sorted(state_counts.items())),
        "p4_shadow_eligible_count": sum(1 for row in routes if row.get("p4_shadow_eligible") is True),
        "routes": routes,
        "native_provenance_audit": audit,
        "contract": {
            "required_causal_fields": list(REQUIRED_CAUSAL_FIELDS),
            "accepted_provenance_schemas": sorted(PROVENANCE_SCHEMAS),
            "required_order": "CHOCH < BOS <= ENTRY_TRIGGER <= PROVENANCE_DECISION <= GATE_OBSERVATION",
            "detection_identity_required": True,
            "outcome_fields_forbidden_inside_provenance": sorted(FORBIDDEN_OUTCOME_FIELDS),
            "old_source_complete_flag_is_not_sufficient": True,
            "entry_trigger_at_required_even_if_source_schema_1_0_0_marks_complete": True,
            "secondary_1h_policy_owned_by_p4": True,
        },
    }
    output["gate_sha256"] = _sha(output)
    return output


def _atomic_write(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Spot V4 P3 causal provenance gate observer")
    parser.add_argument("--arbitrator", required=True, type=Path)
    parser.add_argument("--signal-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()

    arbitrator = _read_json(args.arbitrator)
    result = run_gate(arbitrator, signal_dir=args.signal_dir)
    _atomic_write(args.output, result)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("source_integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
