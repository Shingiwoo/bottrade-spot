#!/usr/bin/env python3
"""S8 read-only FAST/Sonar admission probe.

This CLI deliberately does not run Signal Dev's stateful run_cycle, launch
sidecars, send Telegram, write events, or perform exchange actions. It evaluates
canonical pure admission functions against existing state snapshots only.
An output PASS_COVERAGE is *not* permission to deploy or enable live orders.
"""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping


def _read_json(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"NOT_JSON_OBJECT:{path}")
    return data


def _json_objects(directory: Path) -> list[dict[str, Any]]:
    if not directory.exists():
        return []
    return [_read_json(path) for path in sorted(directory.glob("*.json"))]


def _parse_timestamp(raw: Any) -> datetime | None:
    if not raw:
        return None
    try:
        value = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC)



def _uncovered_cause(row: Mapping[str, Any]) -> str:
    """Attribute an uncovered FAST decision without silently promoting WAIT."""
    reasons = {str(x).upper() for x in (
        (row.get("gate_reason_codes") or [])
        + (row.get("pending_reason_codes") or [])
    )}
    if "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN" in reasons:
        return "OLD_READY_NEW_EPISODE_FRESH_PLAN_REQUIRED"
    if any("STALE" in x or "FROM_FUTURE" in x for x in reasons):
        return "STALE_DECISION_OR_SNAPSHOT"
    if any("MISMATCH" in x or "IDENTITY" in x for x in reasons):
        return "EXACT_LINEAGE_MISMATCH"
    if "SONAR_DECISION_MISSING" in reasons:
        return "TRUE_MISSING_DECISION"
    if reasons.intersection({"PENDING", "ALLOCATION_DEFERRED", "SONAR_DECISION_ALLOCATION_DEFERRED"}) or any(
        "PENDING" in x or "DEFERRED" in x or "ALLOCATION" in x for x in reasons
    ):
        return "PENDING_OR_ALLOCATION_GAP"
    return "UNCLASSIFIED_UNCOVERED"



def inspect(runtime_root: Path, now: datetime | None = None) -> dict[str, Any]:
    # Import only the pure evaluators, never the Signal Dev CLI runner.
    from screener_v33.spot_v4.canonical_signal_dev_paper_v1 import (
        post_activation_rows, validate_ready_feed, validate_ready_row,
    )
    from screener_v33.spot_v4.fast_strength_first_admission_v1 import (
        FastStrengthFirstConfig, MODE_PAPER_ENFORCE, evaluate_fast_admission,
    )
    from screener_v33.spot_v4.fast_admission_lifecycle_v1 import (
        build_fast_admission_lifecycle,
    )

    stamp = (now or datetime.now(UTC)).astimezone(UTC)
    research = runtime_root / "research"
    dev = research / "spot_v4_signal_dev_paper_v1"
    feed = _read_json(research / "spot_v4_canonical_bs_plan_ready_v1/ready_feed.json")
    activation = _read_json(dev / "activation.json")
    strength = _read_json(research / "spot_v4_fast_strength_ingress_v1/latest.json")
    fresh_path = research / "spot_v4_sonar_entry_decision_v1/fresh_registry.json"
    latest_path = research / "spot_v4_sonar_entry_decision_v1/latest.json"
    decision = _read_json(fresh_path) if fresh_path.is_file() else {}
    decision_source = "FRESH_REGISTRY"
    if not decision.get("rows"):
        decision = _read_json(latest_path)
        decision_source = "LATEST_FALLBACK"

    valid_feed, feed_errors = validate_ready_feed(feed)
    if feed.get("model") != "SPOT_V4_CANONICAL_READY_FEED_V1":
        feed_errors.append("READY_FEED_MODEL_MISMATCH")
    if str(feed.get("schema_version")) != "1.1.0":
        feed_errors.append("READY_FEED_SCHEMA_MISMATCH")

    already = {str(x.get("signal_id") or "") for x in _json_objects(dev / "signals")}
    already.update(
        str(x.get("trigger_signal_id") or "")
        for x in _json_objects(dev / "triggers")
    )
    try:
        candidates = post_activation_rows(
            feed, activation, already_admitted=already
        )
    except ValueError as exc:
        candidates = []
        feed_errors.append(str(exc))
    invalid_rows = []
    events = []
    # Explicit enforce config: never rely on inherited shell or systemd env.
    cfg = FastStrengthFirstConfig(
        mode=MODE_PAPER_ENFORCE,
        require_sonar_actionable=True,
        decision_max_age_seconds=120,
        fail_closed_on_decision_missing=True,
    )
    for row in candidates:
        ok, reasons = validate_ready_row(row)
        if not ok:
            invalid_rows.append({
                "symbol": row.get("symbol"),
                "signal_id": row.get("signal_id"),
                "reasons": reasons,
            })
            continue
        gate = evaluate_fast_admission(
            row, decision, fast_strength_payload=strength, now=stamp,
            config=cfg,
        )
        if gate.get("is_fast"):
            events.append({
                "event": "FAST_STRENGTH_FIRST_GATE",
                "at": stamp.isoformat(),
                "signal_id": row.get("signal_id"),
                **gate,
            })
    lifecycle = build_fast_admission_lifecycle(
        candidates, events, strength,
        evaluated_at=stamp, max_strength_age_seconds=120,
    )
    counts = lifecycle.get("counts") or {}
    denominator = int(counts.get("active_coverage_denominator") or 0)
    covered = int(counts.get("active_decision_covered") or 0)
    missing = int(counts.get("active_decision_missing") or 0)
    strength_at = _parse_timestamp(strength.get("evaluated_at"))
    decision_at = _parse_timestamp(decision.get("evaluated_at"))
    strength_age = ((stamp - strength_at).total_seconds() if strength_at else None)
    decision_age = ((stamp - decision_at).total_seconds() if decision_at else None)
    strength_fresh = strength_age is not None and -5 <= strength_age <= 120
    decision_fresh = decision_age is not None and -5 <= decision_age <= 120

    # A stale/future upstream snapshot cannot support a *current* coverage FAIL
    # or PASS; evaluate source provenance before using dynamic denominators.
    if not valid_feed or feed_errors or invalid_rows:
        verdict = "FAIL_CONTRACT"
    elif not strength_fresh or not decision_fresh:
        verdict = "INCONCLUSIVE_STALE_INPUT"
    elif denominator == 0:
        verdict = "INCONCLUSIVE_NO_ACTIVE_FAST_READY"
    elif (denominator < 0 or covered < 0 or covered > denominator
          or missing < 0 or missing > denominator):
        verdict = "FAIL_COVERAGE_COUNTS_INCONSISTENT"
    elif missing or covered != denominator:
        verdict = "FAIL_ACTIVE_DECISION_COVERAGE"
    else:
        verdict = "PASS_COVERAGE_ONLY"

    uncovered = [
        row for row in lifecycle.get("rows") or []
        if row.get("active_coverage_denominator")
        and not row.get("decision_covered")
    ]
    uncovered_cause_counts: dict[str, int] = {}
    for row in uncovered:
        cause = _uncovered_cause(row)
        uncovered_cause_counts[cause] = uncovered_cause_counts.get(cause, 0) + 1

    return {
        "model": "SPOT_V4_S8_READONLY_FAST_ADMISSION_PROBE_V1",
        "schema_version": "1.0.0",
        "evaluated_at": stamp.isoformat(),
        "execution_effect": "NONE",
        "state_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
        "gate_mode": cfg.mode,
        "sonar_decision_source": decision_source,
        "decision_age_seconds": decision_age,
        "strength_age_seconds": strength_age,
        "candidate_count": len(candidates),
        "fast_gate_rows": len(events),
        "fast_gate_admitted": sum(e.get("gate_admitted") is True for e in events),
        "fast_gate_suppressed": sum(e.get("gate_admitted") is not True for e in events),
        "coverage": {
            "denominator": denominator, "covered": covered, "missing": missing
        },
        "uncovered_symbols": sorted({
            str(row.get("symbol") or "")
            for row in lifecycle.get("rows") or []
            if row.get("active_coverage_denominator")
            and not row.get("decision_covered")
        }),
        "uncovered_cause_counts": dict(sorted(uncovered_cause_counts.items())),
        "uncovered_details": [
            {
                "symbol": row.get("symbol"),
                "lifecycle_state": row.get("lifecycle_state"),
                "decision_id": row.get("decision_id"),
                "reason_codes": row.get("gate_reason_codes") or [],
                "pending_reasons": row.get("pending_reason_codes") or [],
                "primary_cause": _uncovered_cause(row),
            }
            for row in uncovered
        ][:25],
        "natural_request_consumption": "NOT_EVALUATED",
        "production_acceptance": "BLOCKED_NOT_EVALUATED",
        "contract_errors": feed_errors,
        "invalid_ready_rows": invalid_rows[:25],
        "verdict": verdict,
        "deployment_acceptance": "NOT_EVALUATED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runtime-root", type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1"),
    )
    args = parser.parse_args()
    try:
        report = inspect(args.runtime_root)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        report = {
            "model": "SPOT_V4_S8_READONLY_FAST_ADMISSION_PROBE_V1",
            "verdict": "FAIL_SOURCE",
            "reason": f"{type(exc).__name__}:{exc}",
            "execution_effect": "NONE",
            "state_mutation": False,
            "telegram_mutation": False,
            "live_order_change": False,
            "deployment_acceptance": "NOT_EVALUATED",
        }
    print(json.dumps(report, indent=2, sort_keys=True, default=str))
    # Exit 0 means read-only coverage check completed, NOT deploy approval.
    # Inconclusive must never signal success to callers using shell exit status.
    if report["verdict"] == "PASS_COVERAGE_ONLY":
        return 0
    if report["verdict"].startswith("INCONCLUSIVE_"):
        return 3
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
