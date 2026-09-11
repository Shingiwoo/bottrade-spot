#!/usr/bin/env python3
from __future__ import annotations

"""Outcome-blind observability for the P2 -> P3 -> P4 shadow funnel.

Reads existing observer artifacts only. It never changes their cohorts,
watermarks, strategy decisions, READY state, Telegram, paper execution, or Live.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1"
SCHEMA_VERSION = "1.0.0"
P3_MODEL = "SPOT_V4_CAUSAL_PROVENANCE_GATE_V1"
P4_MODEL = "SPOT_V4_P3_P4_SHADOW_INTAKE_V1"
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


def _safe(payload: Mapping[str, Any], prefix: str) -> list[str]:
    errors: list[str] = []
    if payload.get("execution_effect") != "NONE":
        errors.append(f"{prefix}_EXECUTION_EFFECT_UNSAFE")
    if payload.get("selection_uses_outcome") is not False:
        errors.append(f"{prefix}_OUTCOME_SELECTION_UNSAFE")
    for key in SAFETY_FALSE:
        if payload.get(key) is not False:
            errors.append(f"{prefix}_{key.upper()}_UNSAFE_OR_MISSING")
    return errors


def build(p3: Mapping[str, Any], p4: Mapping[str, Any], *, observed_at: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    if p3.get("model") != P3_MODEL:
        errors.append("P3_MODEL_MISMATCH")
    if p4.get("model") != P4_MODEL:
        errors.append("P4_MODEL_MISMATCH")
    if p3.get("source_integrity") != "PASS":
        errors.append("P3_SOURCE_INTEGRITY_NOT_PASS")
    if p4.get("integrity") != "PASS":
        errors.append("P4_INTEGRITY_NOT_PASS")
    if p3.get("ready_allowed") is not False or p3.get("p4_shadow_only") is not True:
        errors.append("P3_SHADOW_CONTRACT_UNSAFE")
    if p4.get("ready_allowed") is not False or p4.get("canonical_ready_eligible") is not False:
        errors.append("P4_SHADOW_CONTRACT_UNSAFE")
    if p3.get("historical_structure_reconstruction") is not False:
        errors.append("P3_HISTORICAL_RECONSTRUCTION_UNSAFE")
    if p4.get("historical_structure_reconstruction") is not False:
        errors.append("P4_HISTORICAL_RECONSTRUCTION_UNSAFE")
    errors.extend(_safe(p3, "P3"))
    errors.extend(_safe(p4, "P4"))

    p3_routes = [dict(x) for x in (p3.get("routes") or []) if isinstance(x, Mapping)]
    p4_routes = [dict(x) for x in (p4.get("routes") or []) if isinstance(x, Mapping)]
    p4_by_detection = {str(x.get("detection_id") or ""): x for x in p4_routes if x.get("detection_id")}

    stage = Counter()
    blockers = Counter()
    routes: list[dict[str, Any]] = []
    for route in p3_routes:
        stage["P2_ROUTE"] += 1
        detection_id = str(route.get("detection_id") or "")
        symbol = str(route.get("symbol") or "").upper()
        p2_promotable = route.get("p2_promotable") is True
        p3_pass = route.get("state") == "PROVENANCE_GATE_PASS_SHADOW"
        p4_eligible = route.get("p4_shadow_eligible") is True
        if p2_promotable:
            stage["P2_PROMOTABLE"] += 1
        else:
            stage["P2_BLOCKED"] += 1
            blockers[str(route.get("p2_reason") or route.get("state") or "P2_BLOCKED")] += 1
        if p3_pass:
            stage["P3_PASS"] += 1
        else:
            stage["P3_BLOCKED"] += 1
        if p4_eligible:
            stage["P4_ELIGIBLE"] += 1

        p4_route = p4_by_detection.get(detection_id) or {}
        accepted = p4_route.get("p4_intake_accepted") is True
        reviewable = p4_route.get("p4_reviewable") is True
        if accepted:
            stage["P4_INTAKE_ACCEPTED"] += 1
        if reviewable:
            stage["P4_REVIEWABLE"] += 1
        state = str(p4_route.get("state") or "NO_P4_ROUTE")
        if not reviewable:
            blockers[state] += 1
        route_key_source = {
            "detection_id": detection_id,
            "signal_id": str(route.get("signal_id") or p4_route.get("signal_id") or ""),
            "primary_cell": str(route.get("primary_cell") or p4_route.get("primary_cell") or ""),
            "provenance_sha256": str(route.get("provenance_sha256") or p4_route.get("p3_provenance_sha256") or ""),
        }
        routes.append({
            "route_key": _sha(route_key_source),
            "symbol": symbol,
            "detection_id": detection_id,
            "signal_id": route_key_source["signal_id"],
            "primary_cell": route_key_source["primary_cell"],
            "p2_promotable": p2_promotable,
            "p3_state": route.get("state"),
            "p4_shadow_eligible": p4_eligible,
            "p4_intake_accepted": accepted,
            "p4_reviewable": reviewable,
            "p4_state": state,
        })

    timestamp = observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z")
    core = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": timestamp,
        "source_p3_observed_at": p3.get("observed_at"),
        "source_p4_observed_at": p4.get("observed_at"),
        "integrity": "PASS" if not errors else "FAIL",
        "integrity_errors": sorted(set(errors)),
        "stage_counts": dict(stage),
        "blocker_counts": dict(blockers),
        "routes": routes,
        "decision_effect": "NONE",
        "selection_uses_outcome": False,
        "cohort_reset": False,
        "watermark_reset": False,
        "historical_backfill": False,
        "production_mutation": False,
        "strategy_mutation": False,
        "ready_mutation": False,
        "paper_execution_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }
    core["snapshot_sha256"] = _sha({k: v for k, v in core.items() if k not in {"observed_at", "snapshot_sha256"}})
    return core


def persist(payload: Mapping[str, Any], root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    latest = root / "latest.json"
    latest.write_text(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    history = root / "observations.jsonl"
    existing_sha = None
    if history.is_file():
        try:
            last = history.read_text(encoding="utf-8").splitlines()[-1]
            existing_sha = json.loads(last).get("snapshot_sha256")
        except (IndexError, OSError, json.JSONDecodeError):
            existing_sha = None
    if existing_sha != payload.get("snapshot_sha256"):
        with history.open("a", encoding="utf-8") as handle:
            handle.write(_canonical(payload) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--p3", required=True, type=Path)
    parser.add_argument("--p4", required=True, type=Path)
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args()
    payload = build(_load(args.p3), _load(args.p4))
    if args.output_root:
        persist(payload, args.output_root)
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return 0 if payload["integrity"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
