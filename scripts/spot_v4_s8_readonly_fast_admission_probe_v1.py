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
import os
import stat
from math import isfinite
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



# S8-3: read-only observation of the EXISTING minute producer/consumers.
# Snapshot recency and producer assertions are NOT code, UID, or handoff trust.
_MINUTE_SNAPSHOT_CONTRACT = (
    ("micro", "spot_v4_micro_sonar_observer_v1/latest.json",
     "SPOT_V4_MICRO_SONAR_OBSERVER_V1", "1.0.0"),
    ("fast_ingress", "spot_v4_fast_strength_ingress_v1/latest.json",
     "SPOT_V4_FAST_STRENGTH_INGRESS_V1", "1.0.0"),
    ("fast_qualification", "spot_v4_sonar_fast_qualification_v1/latest.json",
     "SPOT_V4_SONAR_FAST_QUALIFICATION_V1", "1.5.0"),
    ("entry_decision", "spot_v4_sonar_entry_decision_v1/latest.json",
     "SPOT_V4_SONAR_ENTRY_DECISION_V1", "1.2.0"),
)
_MAX_MINUTE_PACKET_BYTES = 2 * 1024 * 1024
_MAX_MINUTE_ROWS = 2000


def _minute_json_no_follow(root: Path, relative: str) -> dict[str, Any]:
    """Bounded read-only observation; NOT an authenticated producer interface."""
    # Pin each component by descriptor; a pathname check followed by an
    # absolute open is racy when an upstream directory can be replaced.
    # This secures only the diagnostic read, not a producer UID/ACL trust gate.
    parts = Path(relative).parts
    if (not parts or Path(relative).is_absolute()
            or any(x in ("", ".", "..") for x in parts)):
        raise ValueError("INVALID_RELATIVE_PATH")
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise ValueError("DIRFD_NOFOLLOW_UNAVAILABLE")
    dflags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_DIRECTORY
    leaf_flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK
    directory_fd = os.open(root, dflags)
    try:
        for component in parts[:-1]:
            next_fd = os.open(component, dflags, dir_fd=directory_fd)
            os.close(directory_fd)
            directory_fd = next_fd
            if not stat.S_ISDIR(os.fstat(directory_fd).st_mode):
                raise ValueError("NOT_DIRECTORY_COMPONENT")
        leaf_fd = os.open(parts[-1], leaf_flags, dir_fd=directory_fd)
    finally:
        os.close(directory_fd)

    try:
        info = os.fstat(leaf_fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("NOT_REGULAR_SNAPSHOT")
        if info.st_nlink != 1:
            raise ValueError("HARDLINK_SNAPSHOT_REFUSED")
        if info.st_size > _MAX_MINUTE_PACKET_BYTES:
            raise ValueError("OVERSIZE_SNAPSHOT")
        chunks = []
        total = 0
        while True:
            # Bounded even if the producer grows the file after fstat.
            chunk = os.read(leaf_fd, min(65536, _MAX_MINUTE_PACKET_BYTES + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > _MAX_MINUTE_PACKET_BYTES:
                raise ValueError("OVERSIZE_SNAPSHOT")
            chunks.append(chunk)
    finally:
        os.close(leaf_fd)

    def unique_pairs(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("DUPLICATE_JSON_KEY")
            out[key] = value
        return out

    def reject_constant(_):
        raise ValueError("NONFINITE_JSON_NUMBER")

    def finite_float(raw):
        result = float(raw)
        if not isfinite(result):
            raise ValueError("NONFINITE_JSON_NUMBER")
        return result

    result = json.loads(b"".join(chunks).decode("utf-8"),
                        object_pairs_hook=unique_pairs,
                        parse_float=finite_float,
                        parse_constant=reject_constant)
    if not isinstance(result, dict):
        raise ValueError("SNAPSHOT_NOT_OBJECT")
    rows = result.get("rows")
    if not isinstance(rows, list) or len(rows) > _MAX_MINUTE_ROWS:
        raise ValueError("INVALID_ROW_COUNT")
    return result


def inspect_minute_ingress_continuity(
    runtime_root: Path, *, now: datetime | None = None,
) -> dict[str, Any]:
    """Observational-only; NEVER attests code, rootless producer, or cutover."""
    now_utc = (now or datetime.now(UTC)).astimezone(UTC)
    report: dict[str, Any] = {
        "model": "SPOT_V4_S8_MICRO_FAST_MINUTE_OBSERVATION_V1",
        "observed_at": now_utc.isoformat(),
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "state_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "production_acceptance": "BLOCKED_NOT_EVALUATED",
        "deployment_acceptance": "NOT_EVALUATED",
        "micro_rootless_producer_attested": False,
        "immutable_code_imports_attested": False,
        "packet_consumer_identity_attested": False,
        "candidate_optin_fast_continuity_proven": False,
        "natural_ready_paper_acceptance": "NOT_EVALUATED",
        "snapshots": {},
        "verdict": "INCONCLUSIVE_OBSERVATION",
    }
    errors = []
    snapshots = {}
    for label, relative, expected, expected_schema in _MINUTE_SNAPSHOT_CONTRACT:
        try:
            obj = _minute_json_no_follow(runtime_root / "research", relative)
        except (OSError, UnicodeError, ValueError, json.JSONDecodeError) as exc:
            errors.append(label + ":" + type(exc).__name__)
            report["snapshots"][label] = {"valid": False}
            continue
        stamp = _parse_timestamp(obj.get("evaluated_at"))
        age = (now_utc - stamp).total_seconds() if stamp else None
        valid = (obj.get("model") == expected
                 and obj.get("decision_authority") == "NONE"
                 and obj.get("execution_effect") == "NONE"
                 and obj.get("schema_version") == expected_schema
                 and age is not None and -10 <= age <= 120
                 and all(obj.get(flag) is not True for flag in (
                     "ready_mutation", "paper_mutation", "telegram_mutation",
                     "be_mutation", "live_order_change")))
        report["snapshots"][label] = {
            "valid": bool(valid),
            "age_seconds": round(age, 3) if age is not None else None,
            "row_count": len(obj["rows"]),
            "model_match": obj.get("model") == expected,
            "schema_match": obj.get("schema_version") == expected_schema,
            "has_no_decision_or_execution_authority": (
                obj.get("decision_authority") == "NONE"
                and obj.get("execution_effect") == "NONE"),
        }
        snapshots[label] = obj
        if not valid:
            errors.append(label + ":SCHEMA_AUTHORITY_OR_FRESHNESS")
    if "fast_ingress" in snapshots:
        freshness = snapshots["fast_ingress"].get("source_freshness")
        micro = freshness.get("micro") if isinstance(freshness, dict) else None
        micro_claims_fresh = (
            isinstance(micro, dict)
            and micro.get("status") == "FRESH"
            and micro.get("fresh") is True
        )
        report["fast_ingress_claims_micro_fresh"] = micro_claims_fresh
        if not micro_claims_fresh:
            errors.append("fast_ingress:MICRO_SOURCE_NOT_FRESH")
        # A self-reported FRESH flag is not causally sufficient. Because the
        # source is concurrently updated, a newer micro snapshot may yield an
        # INCONCLUSIVE reading rather than a false claimed matched lineage.
        observed_micro = _parse_timestamp(
            micro.get("observed_at") if isinstance(micro, dict) else None)
        latest_micro = _parse_timestamp(
            snapshots["micro"].get("evaluated_at")
            if "micro" in snapshots else None)
        matched_micro = (observed_micro is not None
                         and latest_micro is not None
                         and observed_micro == latest_micro)
        report["fast_ingress_micro_timestamp_match"] = matched_micro
        if not matched_micro:
            errors.append("fast_ingress:MICRO_SOURCE_TIMESTAMP_MISMATCH")
    if "entry_decision" in snapshots:
        upstream = snapshots["entry_decision"]
        qual = snapshots.get("fast_qualification", {})
        latest_qual_stamp = _parse_timestamp(qual.get("evaluated_at"))
        origin_stamp = _parse_timestamp(upstream.get("upstream_evaluated_at"))
        matched_qualification = (
            upstream.get("upstream_model") == _MINUTE_SNAPSHOT_CONTRACT[2][2]
            and origin_stamp is not None
            and latest_qual_stamp is not None
            and origin_stamp == latest_qual_stamp
        )
        report["entry_decision_qualification_timestamp_match"] = matched_qualification
        if not matched_qualification:
            errors.append("entry_decision:QUALIFICATION_LINEAGE_MISMATCH")
    report["inconclusive_reasons"] = sorted(set(errors))
    # Healthy legacy observations cannot prove S8 candidate source isolation.
    if not errors and len(snapshots) == len(_MINUTE_SNAPSHOT_CONTRACT):
        report["verdict"] = "OBSERVED_LEGACY_MINUTE_CHAIN_UNAUTHENTICATED"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runtime-root", type=Path,
        default=Path("/home/coin_screener_v4_0_0_rc1_1"),
    )
    parser.add_argument(
        "--micro-fast-minute-readonly", action="store_true",
        help="Observe only existing Micro/FAST snapshots; never deploy-authorized",
    )
    args = parser.parse_args()
    if args.micro_fast_minute_readonly:
        report = inspect_minute_ingress_continuity(args.runtime_root)
        print(json.dumps(report, indent=2, sort_keys=True, default=str))
        # An observation is never a verified rootless S8 cutover gate.
        return 3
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
