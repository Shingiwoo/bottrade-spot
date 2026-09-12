#!/usr/bin/env python3
from __future__ import annotations

"""Compatibility upgrade for P3 causal provenance gate.

The externally visible P3 model remains SPOT_V4_CAUSAL_PROVENANCE_GATE_V1 so
existing P4 intake contracts remain unchanged. V1.1 explicitly accepts the
new deterministic Arbitrator V2 after validating its schema, then delegates all
route/provenance checks to the restored fail-closed V1 implementation.
"""

import argparse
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


def _load_v1():
    source = Path(__file__).with_name("spot_v4_causal_provenance_gate_v1.py")
    if not source.is_file():
        runtime = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_provenance_gate_v1/observer.py")
        source = runtime
    spec = importlib.util.spec_from_file_location("spot_v4_causal_provenance_gate_v1_base", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("P3_V1_BASE_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load_v1()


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


def run_gate(arbitrator: Mapping[str, Any], *, signal_dir: Path, observed_at: Any | None = None) -> dict[str, Any]:
    version_errors = validate_arbitrator_version(arbitrator)
    if version_errors:
        # Delegate a deliberately invalid source to V1 so downstream safety
        # shape remains identical and source_integrity is FAIL.
        compat = deepcopy(dict(arbitrator))
        compat["model"] = "UNSUPPORTED_ARBITRATOR_MODEL"
        result = BASE.run_gate(compat, signal_dir=signal_dir, observed_at=observed_at)
        result["schema_version"] = SCHEMA_VERSION
        result["source_arbitrator_model_actual"] = arbitrator.get("model")
        result["source_arbitrator_compatibility_errors"] = version_errors
        result["gate_sha256"] = BASE._sha({k: v for k, v in result.items() if k != "gate_sha256"})
        return result

    actual_model = str(arbitrator.get("model"))
    compat = deepcopy(dict(arbitrator))
    if actual_model == ARBITRATOR_V2:
        compat["model"] = ARBITRATOR_V1
    result = BASE.run_gate(compat, signal_dir=signal_dir, observed_at=observed_at)
    result["model"] = MODEL
    result["schema_version"] = SCHEMA_VERSION
    result["source_arbitrator_model"] = actual_model
    result["source_arbitrator_model_actual"] = actual_model
    result["source_arbitrator_compatibility_mode"] = (
        "V2_EXPLICIT_COMPATIBILITY_VALIDATION" if actual_model == ARBITRATOR_V2 else "V1_NATIVE"
    )
    result["source_arbitrator_compatibility_errors"] = []
    result["gate_sha256"] = BASE._sha({k: v for k, v in result.items() if k != "gate_sha256"})
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run Spot V4 P3 causal provenance gate V1.1")
    parser.add_argument("--arbitrator", required=True, type=Path)
    parser.add_argument("--signal-dir", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    arbitrator = BASE._read_json(args.arbitrator)
    result = run_gate(arbitrator, signal_dir=args.signal_dir)
    BASE._atomic_write(args.output, result)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get("source_integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
