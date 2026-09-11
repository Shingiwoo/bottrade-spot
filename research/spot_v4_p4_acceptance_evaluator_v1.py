#!/usr/bin/env python3
from __future__ import annotations

"""Readiness evaluator for natural P4 evidence.

The evaluator is deliberately conservative: it can automatically declare
WAIT_SAMPLE, REVIEW, or INTEGRITY_FAIL. PROMOTION_CANDIDATE is only emitted
when an explicit externally-approved promotion policy is supplied and passes.
It never mutates canonical READY or any execution path.
"""

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1"
SCHEMA_VERSION = "1.0.0"
FUNNEL_MODEL = "SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1"
TIMING_OUTCOME_MODEL = "SPOT_V4_ENTRY_TIMING_PAIRED_OUTCOME_V1"
MIN_REVIEWABLE = 10
MIN_UNIQUE_SYMBOLS = 5
MIN_COMPLETE_TIMING_PAIRS = 10


def _load(path: Path | None) -> dict[str, Any] | None:
    if path is None or not path.is_file():
        return None
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(payload)


def _history(path: Path | None) -> list[dict[str, Any]]:
    if path is None or not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, Mapping):
            rows.append(dict(payload))
    return rows


def _safe_funnel(payload: Mapping[str, Any]) -> list[str]:
    errors: list[str] = []
    if payload.get("model") != FUNNEL_MODEL:
        errors.append("FUNNEL_MODEL_MISMATCH")
    if payload.get("integrity") != "PASS":
        errors.append("FUNNEL_INTEGRITY_NOT_PASS")
    if payload.get("decision_effect") != "NONE":
        errors.append("FUNNEL_DECISION_EFFECT_UNSAFE")
    if payload.get("selection_uses_outcome") is not False:
        errors.append("FUNNEL_OUTCOME_SELECTION_UNSAFE")
    for key in (
        "cohort_reset", "watermark_reset", "historical_backfill",
        "production_mutation", "strategy_mutation", "ready_mutation",
        "paper_execution_mutation", "telegram_mutation", "live_order_change",
    ):
        if payload.get(key) is not False:
            errors.append(f"FUNNEL_{key.upper()}_UNSAFE_OR_MISSING")
    return errors


def _safe_timing(payload: Mapping[str, Any] | None) -> list[str]:
    if payload is None:
        return []
    errors: list[str] = []
    if payload.get("model") != TIMING_OUTCOME_MODEL:
        errors.append("TIMING_OUTCOME_MODEL_MISMATCH")
    integrity = payload.get("integrity") if isinstance(payload.get("integrity"), Mapping) else {}
    if integrity.get("status") != "PASS" or int(integrity.get("error_count") or 0) != 0:
        errors.append("TIMING_OUTCOME_INTEGRITY_NOT_PASS")
    if payload.get("selection_uses_outcome") is not False:
        errors.append("TIMING_OUTCOME_SELECTION_UNSAFE")
    for key in ("production_mutation", "strategy_mutation", "ready_mutation", "paper_execution_mutation", "telegram_mutation", "live_order_change"):
        if payload.get(key) is not False:
            errors.append(f"TIMING_OUTCOME_{key.upper()}_UNSAFE_OR_MISSING")
    return errors


def _approved_policy_pass(policy: Mapping[str, Any] | None, metrics: Mapping[str, Any]) -> tuple[bool, list[str]]:
    if not policy:
        return False, ["NO_APPROVED_PROMOTION_POLICY"]
    if policy.get("approved") is not True or policy.get("policy_version") in (None, ""):
        return False, ["PROMOTION_POLICY_NOT_APPROVED"]
    required = policy.get("requirements") if isinstance(policy.get("requirements"), Mapping) else {}
    errors: list[str] = []
    for key, threshold in required.items():
        value = metrics.get(key)
        if value is None:
            errors.append(f"MISSING_METRIC:{key}")
            continue
        if isinstance(threshold, Mapping):
            if "min" in threshold and float(value) < float(threshold["min"]):
                errors.append(f"BELOW_MIN:{key}")
            if "max" in threshold and float(value) > float(threshold["max"]):
                errors.append(f"ABOVE_MAX:{key}")
        else:
            errors.append(f"INVALID_POLICY_REQUIREMENT:{key}")
    return not errors, errors


def evaluate(funnel: Mapping[str, Any], history: list[Mapping[str, Any]], timing: Mapping[str, Any] | None = None, policy: Mapping[str, Any] | None = None) -> dict[str, Any]:
    errors = _safe_funnel(funnel) + _safe_timing(timing)
    unique_reviewable: dict[str, Mapping[str, Any]] = {}
    independent_scans: set[str] = set()
    for snapshot in history or [funnel]:
        if snapshot.get("integrity") != "PASS":
            continue
        sha = str(snapshot.get("snapshot_sha256") or "")
        if sha:
            independent_scans.add(sha)
        for route in snapshot.get("routes") or []:
            if not isinstance(route, Mapping) or route.get("p4_reviewable") is not True:
                continue
            route_key = str(route.get("route_key") or "")
            if route_key:
                unique_reviewable.setdefault(route_key, route)

    unique_symbols = {str(x.get("symbol") or "").upper() for x in unique_reviewable.values() if x.get("symbol")}
    timing_counts = timing.get("counts") if isinstance(timing, Mapping) and isinstance(timing.get("counts"), Mapping) else {}
    pair_complete = int(timing_counts.get("pair_complete") or 0)
    quality = timing.get("quality") if isinstance(timing, Mapping) and isinstance(timing.get("quality"), Mapping) else {}
    distributions = timing.get("distributions") if isinstance(timing, Mapping) and isinstance(timing.get("distributions"), Mapping) else {}
    entry_imp = distributions.get("entry_improvement_pct_long") if isinstance(distributions.get("entry_improvement_pct_long"), Mapping) else {}
    timing_lead = distributions.get("timing_lead_seconds") if isinstance(distributions.get("timing_lead_seconds"), Mapping) else {}

    metrics = {
        "reviewable_count": len(unique_reviewable),
        "unique_symbol_count": len(unique_symbols),
        "independent_scan_count": len(independent_scans),
        "timing_pair_complete": pair_complete,
        "alternative_target4_rate_complete": quality.get("alternative_target4_rate_complete"),
        "factual_target4_rate_complete": quality.get("factual_target4_rate_complete"),
        "alternative_uplift_pp": quality.get("alternative_uplift_pp"),
        "median_entry_improvement_pct_long": entry_imp.get("median"),
        "median_timing_lead_seconds": timing_lead.get("median"),
    }

    descriptive_ready = (
        metrics["reviewable_count"] >= MIN_REVIEWABLE
        and metrics["unique_symbol_count"] >= MIN_UNIQUE_SYMBOLS
        and metrics["timing_pair_complete"] >= MIN_COMPLETE_TIMING_PAIRS
    )
    policy_pass, policy_errors = _approved_policy_pass(policy, metrics)

    if errors:
        status = "INTEGRITY_FAIL"
    elif not descriptive_ready:
        status = "WAIT_SAMPLE"
    elif policy_pass:
        status = "PROMOTION_CANDIDATE"
    else:
        status = "REVIEW"

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "status": status,
        "integrity": "PASS" if not errors else "FAIL",
        "integrity_errors": sorted(set(errors)),
        "metrics": metrics,
        "descriptive_minimum": {
            "reviewable_count": MIN_REVIEWABLE,
            "unique_symbol_count": MIN_UNIQUE_SYMBOLS,
            "timing_pair_complete": MIN_COMPLETE_TIMING_PAIRS,
        },
        "descriptive_ready": descriptive_ready,
        "promotion_policy_supplied": policy is not None,
        "promotion_policy_pass": policy_pass,
        "promotion_policy_errors": policy_errors,
        "automatic_promotion": False,
        "decision_effect": "NONE",
        "ready_allowed": False,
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--funnel", required=True, type=Path)
    parser.add_argument("--history", type=Path)
    parser.add_argument("--timing-outcome", type=Path)
    parser.add_argument("--promotion-policy", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = evaluate(
        _load(args.funnel) or {},
        _history(args.history),
        _load(args.timing_outcome),
        _load(args.promotion_policy),
    )
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 2 if result["status"] == "INTEGRITY_FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
