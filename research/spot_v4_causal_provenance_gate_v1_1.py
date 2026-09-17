#!/usr/bin/env python3
from __future__ import annotations

"""Compatibility upgrade for P3 causal provenance gate.

The externally visible P3 model/schema remain stable. Arbitrator V2 is
validated explicitly, then the unchanged V1 causal validator is used. When the
live Owner Continuity store is available, immutable post-activation frozen
owners may supplement *missing* current-P2 routes. Current P2 always has
precedence and frozen-owner provenance receives additional exact-identity and
post-registration checks.
"""

import argparse
from collections import Counter
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
SCHEMA_VERSION = "1.1.0"
ARBITRATOR_V1 = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1"
ARBITRATOR_V2 = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2"
ARBITRATOR_V2_SCHEMA = "2.0.0"


def _load_sibling(module_name: str, filename: str, runtime_fallback: Path | None = None):
    source = Path(__file__).with_name(filename)
    if not source.is_file() and runtime_fallback is not None:
        source = runtime_fallback
    spec = importlib.util.spec_from_file_location(module_name, source)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"MODULE_IMPORT_FAILED:{filename}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _load_v1():
    return _load_sibling(
        "spot_v4_causal_provenance_gate_v1_base",
        "spot_v4_causal_provenance_gate_v1.py",
        Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_provenance_gate_v1/observer.py"),
    )


def _load_owner_route_continuity():
    return _load_sibling(
        "spot_v4_p3_owner_route_continuity_v1",
        "spot_v4_p3_owner_route_continuity_v1.py",
        Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_provenance_gate_v1/owner_route_continuity_v1.py"),
    )


BASE = _load_v1()
OWNER_ROUTE = _load_owner_route_continuity()


def validate_arbitrator_version(payload: Mapping[str, Any]) -> list[str]:
    model = payload.get("model")
    if model == ARBITRATOR_V1:
        return []
    if model == ARBITRATOR_V2:
        errors: list[str] = []
        if str(payload.get("schema_version") or "") != ARBITRATOR_V2_SCHEMA:
            errors.append("ARBITRATOR_V2_SCHEMA_MISMATCH")
        owner_policy = payload.get("owner_policy")
        if not isinstance(owner_policy, Mapping):
            errors.append("ARBITRATOR_V2_OWNER_POLICY_MISSING")
        if payload.get("registry_mutated_by_v2") is not False:
            errors.append("ARBITRATOR_V2_REGISTRY_MUTATION_UNSAFE")
        return errors
    return ["ARBITRATOR_MODEL_UNSUPPORTED"]


def _filter_excluded_current_routes(payload: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    filtered = deepcopy(dict(payload))
    source_routes = list(filtered.get("routes") or [])
    kept: list[Any] = []
    excluded_symbols: set[str] = set()
    excluded_count = 0
    for route in source_routes:
        if isinstance(route, Mapping) and OWNER_ROUTE.is_excluded_spot_symbol(str(route.get("symbol") or "").upper()):
            excluded_count += 1
            excluded_symbols.add(str(route.get("symbol") or "").upper())
            continue
        kept.append(route)
    filtered["routes"] = kept
    return filtered, {
        "policy": "CANONICAL_IS_EXCLUDED_SPOT_SYMBOL",
        "source_route_count": len(source_routes),
        "excluded_route_count": excluded_count,
        "excluded_symbols": sorted(excluded_symbols),
        "effective_route_count": len(kept),
    }

def _default_owner_paths() -> tuple[Path, Path]:
    owner_root = Path(__file__).resolve().parent / "spot_v4_strategy_owner_native_provenance_v1"
    return owner_root / "registrations", owner_root / "FROZEN_OWNER_PERSISTENCE_WATERMARK"


def _disabled_owner_audit(reason: str) -> dict[str, Any]:
    return {
        "model": OWNER_ROUTE.MODEL,
        "schema_version": OWNER_ROUTE.SCHEMA_VERSION,
        "enabled": False,
        "source_errors": [reason],
        "current_p2_precedence": True,
        "fallback_route_count": 0,
    }


def _annotate_and_enforce_owner_contract(
    result: dict[str, Any],
    *,
    signal_dir: Path,
    fallback_by_detection: Mapping[str, Mapping[str, Any]],
    fatal_owner_errors: list[str],
) -> None:
    index, _, _ = BASE.build_provenance_index(signal_dir)
    mismatch_ids = {
        error.split(":", 1)[1]
        for error in fatal_owner_errors
        if error.startswith("P2_OWNER_IDENTITY_MISMATCH:") and ":" in error
    }

    for row in result.get("routes", []):
        if not isinstance(row, dict):
            continue
        detection_id = str(row.get("detection_id") or "")
        registration = fallback_by_detection.get(detection_id)
        if registration is None:
            row["p3_route_source"] = "CURRENT_P2_ROUTE"
            if detection_id in mismatch_ids:
                row["state"] = "P2_OWNER_IDENTITY_MISMATCH"
                row["p4_shadow_eligible"] = False
                row["errors"] = sorted(set(list(row.get("errors") or []) + ["P2_OWNER_IDENTITY_MISMATCH"]))
            continue

        row["p3_route_source"] = "FROZEN_OWNER_REGISTRATION"
        row["owner_binding_source"] = "FROZEN_REGISTRATION"
        row["owner_persistence_policy"] = OWNER_ROUTE.OWNER_POLICY
        row["owner_registered_at"] = registration.get("registered_at")
        records = index.get(detection_id, [])
        owner_errors: list[str] = []
        if len(records) == 1:
            provenance = records[0].get("provenance")
            if isinstance(provenance, Mapping):
                owner_errors = OWNER_ROUTE.validate_fallback_provenance(registration, provenance)
            else:
                owner_errors = ["FROZEN_OWNER_PROVENANCE_PAYLOAD_INVALID"]
        if owner_errors:
            row["state"] = "FROZEN_OWNER_PROVENANCE_REJECTED"
            row["p4_shadow_eligible"] = False
            row["errors"] = sorted(set(list(row.get("errors") or []) + owner_errors))

    routes = [row for row in result.get("routes", []) if isinstance(row, Mapping)]
    result["route_count"] = len(routes)
    result["route_state_counts"] = dict(sorted(Counter(str(row.get("state")) for row in routes).items()))
    result["p4_shadow_eligible_count"] = sum(1 for row in routes if row.get("p4_shadow_eligible") is True)


def run_gate(
    arbitrator: Mapping[str, Any],
    *,
    signal_dir: Path,
    observed_at: Any | None = None,
    owner_registration_dir: Path | None = None,
    owner_persistence_watermark_file: Path | None = None,
    owner_route_continuity: bool = True,
) -> dict[str, Any]:
    version_errors = validate_arbitrator_version(arbitrator)
    if version_errors:
        compat = deepcopy(dict(arbitrator))
        compat["model"] = "UNSUPPORTED_ARBITRATOR_MODEL"
        result = BASE.run_gate(compat, signal_dir=signal_dir, observed_at=observed_at)
        result["schema_version"] = SCHEMA_VERSION
        result["source_arbitrator_model_actual"] = arbitrator.get("model")
        result["source_arbitrator_compatibility_errors"] = version_errors
        result["owner_route_continuity"] = _disabled_owner_audit("ARBITRATOR_VERSION_INVALID")
        result["gate_sha256"] = BASE._sha({k: v for k, v in result.items() if k != "gate_sha256"})
        return result

    actual_model = str(arbitrator.get("model"))
    compat = deepcopy(dict(arbitrator))
    if actual_model == ARBITRATOR_V2:
        compat["model"] = ARBITRATOR_V1
    compat, crypto_only_route_filter = _filter_excluded_current_routes(compat)

    owner_audit = _disabled_owner_audit("OWNER_ROUTE_CONTINUITY_DISABLED")
    fallback_by_detection: dict[str, dict[str, Any]] = {}
    fatal_owner_errors: list[str] = []
    if owner_route_continuity:
        default_registration_dir, default_watermark_file = _default_owner_paths()
        registration_dir = owner_registration_dir or default_registration_dir
        watermark_file = owner_persistence_watermark_file or default_watermark_file
        explicit_owner_source = owner_registration_dir is not None or owner_persistence_watermark_file is not None
        if explicit_owner_source or registration_dir.is_dir() or watermark_file.is_file():
            compat, owner_audit, fallback_by_detection, fatal_owner_errors = OWNER_ROUTE.augment_arbitrator(
                compat,
                registration_dir=registration_dir,
                watermark_file=watermark_file,
            )
        else:
            owner_audit = _disabled_owner_audit("OWNER_SOURCE_NOT_PRESENT")

    result = BASE.run_gate(compat, signal_dir=signal_dir, observed_at=observed_at)
    _annotate_and_enforce_owner_contract(
        result,
        signal_dir=signal_dir,
        fallback_by_detection=fallback_by_detection,
        fatal_owner_errors=fatal_owner_errors,
    )

    result["model"] = MODEL
    result["schema_version"] = SCHEMA_VERSION
    result["source_arbitrator_model"] = actual_model
    result["source_arbitrator_model_actual"] = actual_model
    result["source_arbitrator_compatibility_mode"] = (
        "V2_EXPLICIT_COMPATIBILITY_VALIDATION" if actual_model == ARBITRATOR_V2 else "V1_NATIVE"
    )
    result["source_arbitrator_compatibility_errors"] = []
    result["owner_route_continuity"] = owner_audit
    result["crypto_only_route_filter"] = crypto_only_route_filter
    if fatal_owner_errors:
        result["source_integrity"] = "FAIL"
        result["source_integrity_errors"] = sorted(set(list(result.get("source_integrity_errors") or []) + fatal_owner_errors))
    result["gate_sha256"] = BASE._sha({k: v for k, v in result.items() if k != "gate_sha256"})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Spot V4 P3 causal provenance gate V1.1 + owner route continuity")
    parser.add_argument("--arbitrator", required=True, type=Path)
    parser.add_argument("--signal-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--owner-registration-dir", type=Path)
    parser.add_argument("--owner-persistence-watermark-file", type=Path)
    parser.add_argument("--disable-owner-route-continuity", action="store_true")
    args = parser.parse_args()
    arbitrator = BASE._read_json(args.arbitrator)
    result = run_gate(
        arbitrator,
        signal_dir=args.signal_dir,
        owner_registration_dir=args.owner_registration_dir,
        owner_persistence_watermark_file=args.owner_persistence_watermark_file,
        owner_route_continuity=not args.disable_owner_route_continuity,
    )
    BASE._atomic_write(args.output, result)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("source_integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())