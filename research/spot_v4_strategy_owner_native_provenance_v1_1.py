#!/usr/bin/env python3
from __future__ import annotations

"""V1.1 runner binding Strategy Owner Native Provenance V1 to Arbitrator V2."""

import argparse
import importlib.util
import json
from pathlib import Path

ARBITRATOR_MODEL = "SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2"
ARBITRATOR_SCHEMA = "2.0.0"
DEFAULT_ARBITRATOR = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v2/latest.json")
DEFAULT_OUTPUT_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_owner_native_provenance_v1")
DEFAULT_LEGACY_SIGNAL_DIR = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_strategy_paper_v1/signals")
DEFAULT_UNION_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_native_signal_union_v1")
DEFAULT_OWNER_PERSISTENCE_WATERMARK = DEFAULT_OUTPUT_ROOT / "FROZEN_OWNER_PERSISTENCE_WATERMARK"


def _load_base():
    source = Path(__file__).with_name("spot_v4_strategy_owner_native_provenance_continuity_v1_2.py")
    if not source.is_file():
        source = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_owner_native_provenance_v1/continuity_v1_2.py")
    spec = importlib.util.spec_from_file_location("spot_v4_strategy_owner_native_provenance_v1_base", source)
    if spec is None or spec.loader is None:
        raise RuntimeError("OWNER_PROVENANCE_V1_BASE_IMPORT_FAILED")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load_base()


def validate_arbitrator(payload):
    errors = []
    if payload.get("model") != ARBITRATOR_MODEL:
        errors.append("ARBITRATOR_MODEL_MISMATCH")
    if str(payload.get("schema_version") or "") != ARBITRATOR_SCHEMA:
        errors.append("ARBITRATOR_SCHEMA_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("ARBITRATOR_INTEGRITY_NOT_PASS")
    if payload.get("execution_effect") != "NONE" or payload.get("ready_allowed") is not False:
        errors.append("ARBITRATOR_SAFETY_CONTRACT_INVALID")
    if payload.get("outcome_used_for_arbitration") is not False:
        errors.append("ARBITRATOR_OUTCOME_USAGE_UNSAFE")
    if payload.get("registry_mutated_by_v2") is not False:
        errors.append("ARBITRATOR_V2_REGISTRY_MUTATION_UNSAFE")
    if not isinstance(payload.get("owner_policy"), dict):
        errors.append("ARBITRATOR_V2_OWNER_POLICY_MISSING")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--arbitrator", type=Path, default=DEFAULT_ARBITRATOR)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument("--union-root", type=Path, default=DEFAULT_UNION_ROOT)
    parser.add_argument("--legacy-signal-dir", type=Path, default=DEFAULT_LEGACY_SIGNAL_DIR)
    parser.add_argument("--forward-not-before", required=True)
    parser.add_argument("--owner-persistence-not-before")
    parser.add_argument("--owner-persistence-watermark", type=Path, default=DEFAULT_OWNER_PERSISTENCE_WATERMARK)
    args = parser.parse_args()
    cutoff = BASE._ts(args.forward_not_before)
    if cutoff is None:
        raise SystemExit("FORWARD_NOT_BEFORE_INVALID")
    persistence_raw = args.owner_persistence_not_before
    if not persistence_raw:
        if not args.owner_persistence_watermark.is_file():
            raise SystemExit("OWNER_PERSISTENCE_WATERMARK_REQUIRED")
        persistence_raw = args.owner_persistence_watermark.read_text(encoding="utf-8").strip()
    persistence_cutoff = BASE._ts(persistence_raw)
    if persistence_cutoff is None:
        raise SystemExit("OWNER_PERSISTENCE_WATERMARK_INVALID")
    BASE.validate_arbitrator = validate_arbitrator
    summary = BASE.run_cycle(
        arbitrator_path=args.arbitrator,
        output_root=args.output_root,
        union_root=args.union_root,
        legacy_signal_dir=args.legacy_signal_dir,
        forward_not_before=cutoff,
        owner_persistence_not_before=persistence_cutoff,
    )
    summary["runner_model"] = "SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_RUNNER_V1_2"
    summary["source_arbitrator_model"] = ARBITRATOR_MODEL
    summary["source_arbitrator_schema"] = ARBITRATOR_SCHEMA
    summary["compatibility_entrypoint"] = "spot_v4_strategy_owner_native_provenance_v1_1.py"
    summary["owner_persistence_watermark_source"] = str(args.owner_persistence_watermark) if not args.owner_persistence_not_before else "CLI"
    BASE._atomic_json(args.output_root / "latest.json", summary)
    print(json.dumps(summary, sort_keys=True))
    return 0 if summary.get("fetch_error_count") == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
