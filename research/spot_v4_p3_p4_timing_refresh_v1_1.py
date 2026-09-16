#!/usr/bin/env python3
from __future__ import annotations

"""Compatibility wrapper for P3-bound timing refresh.

FAST/MEDIUM routes are delegated to Timing Refresh V1. P4-eligible SWING routes
are deliberately excluded from the FAST/MEDIUM timing builder and left to the
existing dedicated SWING timing adapter consumed by P4.
"""

import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
from typing import Any, Mapping

BASE_PATH = Path(__file__).resolve().with_name("spot_v4_p3_p4_timing_refresh_v1.py")
MODEL = "SPOT_V4_P3_P4_TIMING_REFRESH_V1_1"
SCHEMA_VERSION = "1.1.0"


def _load_base(path: Path = BASE_PATH):
    spec = importlib.util.spec_from_file_location("spot_v4_p3_p4_timing_refresh_v1_base", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"TIMING_REFRESH_BASE_IMPORT_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load_base()


def run_refresh(
    p3_payload: Mapping[str, Any],
    *,
    signal_root: Path,
    output_root: Path,
    build_one,
    observed_at: Any | None = None,
) -> dict[str, Any]:
    routes = list(p3_payload.get("routes") or [])
    delegated_swing: list[dict[str, Any]] = []
    filtered_routes: list[Any] = []

    for raw in routes:
        if (
            isinstance(raw, Mapping)
            and raw.get("p4_shadow_eligible") is True
            and str(raw.get("primary_lane") or "").upper() == "SWING"
        ):
            delegated_swing.append({
                "symbol": str(raw.get("symbol") or "").upper(),
                "detection_id": str(raw.get("detection_id") or ""),
                "signal_id": str(raw.get("signal_id") or ""),
                "primary_cell": str(raw.get("primary_cell") or "").upper(),
                "primary_lane": "SWING",
                "primary_strategy": str(raw.get("primary_strategy") or "").upper(),
                "provenance_sha256": str(raw.get("provenance_sha256") or ""),
                "state": "TIMING_REFRESH_DELEGATED_SWING_ADAPTER",
                "execution_effect": "NONE",
                "errors": [],
            })
            continue
        filtered_routes.append(raw)

    filtered_p3 = dict(p3_payload)
    filtered_p3["routes"] = filtered_routes
    filtered_p3["route_count"] = len(filtered_routes)
    filtered_p3["p4_shadow_eligible_count"] = sum(
        1 for raw in filtered_routes
        if isinstance(raw, Mapping) and raw.get("p4_shadow_eligible") is True
    )

    result = BASE.run_refresh(
        filtered_p3,
        signal_root=signal_root,
        output_root=output_root,
        build_one=build_one,
        observed_at=observed_at,
    )
    result["model"] = MODEL
    result["schema_version"] = SCHEMA_VERSION
    result["base_model"] = BASE.MODEL
    result["source_p3_route_count"] = p3_payload.get("route_count")
    result["source_p3_p4_shadow_eligible_count"] = p3_payload.get("p4_shadow_eligible_count")
    result["routes"] = list(result.get("routes") or []) + delegated_swing
    result["route_count"] = len(result["routes"])
    states = Counter(str(row.get("state") or "UNKNOWN") for row in result["routes"])
    result["route_state_counts"] = dict(sorted(states.items()))
    result["delegated_swing_count"] = len(delegated_swing)
    result["contract"] = dict(result.get("contract") or {})
    result["contract"]["swing_policy"] = "DELEGATE_TO_EXISTING_SPOT_V4_SWING_TIMING_ADAPTER_V1"
    result["refresh_sha256"] = BASE._sha({k: v for k, v in result.items() if k != "refresh_sha256"})
    BASE._atomic_write(output_root / "latest.json", result)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="P3-bound timing refresh with explicit SWING delegation")
    parser.add_argument("--p3-latest", required=True, type=Path)
    parser.add_argument("--signal-root", required=True, type=Path)
    parser.add_argument("--output-root", required=True, type=Path)
    parser.add_argument("--runtime-collector", type=Path, default=BASE.DEFAULT_RUNTIME_COLLECTOR)
    parser.add_argument("--runtime-collector-sha256", default=BASE.DEFAULT_RUNTIME_COLLECTOR_SHA256)
    args = parser.parse_args()

    p3 = BASE._load(args.p3_latest)
    if p3 is None:
        raise SystemExit("P3_LATEST_JSON_INVALID")
    build_one = BASE._load_runtime_build_one(args.runtime_collector, args.runtime_collector_sha256 or None)
    result = run_refresh(
        p3,
        signal_root=args.signal_root,
        output_root=args.output_root,
        build_one=build_one,
    )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result.get("integrity") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
