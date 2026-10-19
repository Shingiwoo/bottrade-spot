"""Offline P2-A G1B Spot shared-IP weight *proposal*, never a runtime limiter.

Consumes a previously captured local audit receipt, not Binance endpoints.
This module cannot grant a budget to an existing producer or a research pilot.
All thresholds are unactivated planning assumptions, not a measurement of
per-process quota or proof of safe headroom.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_P2A_G1B_IP_WEIGHT_DRY_RUN_V1"
OWNER_CATEGORIES = (
    "ORIGINAL_UNIFIED_BS",
    "SIGNAL_DEV_PAPER",
    "OTHER_SPOT_AND_SHARED_EGRESS",
    "P2A_OPTIONAL_RESEARCH",
)
MIN_AUDIT_SECONDS = 300
MIN_SAMPLES = 25
# These are DRAFT operational thresholds, NEVER installed in BinancePublicClient.
SOFT_STOP_PCT = 70
HARD_STOP_PCT = 80
RETRY_RESERVE_PCT = 10
UNOBSERVED_BURST_RESERVE_PCT = 10
MAX_HEADER_AGE_SECONDS = 15


def _integer(value: object, name: str) -> int:
    if type(value) is int and value >= 0:
        return value
    raise ValueError(f"{name}:NONNEGATIVE_INTEGER_REQUIRED")


def _utc(value: object, name: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{name}:UTC_TIMESTAMP_REQUIRED")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{name}:UTC_TIMESTAMP_REQUIRED") from exc
    if dt.tzinfo is None or dt.utcoffset().total_seconds() != 0:
        raise ValueError(f"{name}:UTC_TIMESTAMP_REQUIRED")
    return dt


def _used_weight(probe: Mapping[str, Any]) -> int:
    raw = probe.get("weight")
    if not isinstance(raw, Mapping):
        raise ValueError("MISSING_USED_WEIGHT_HEADER")
    val = raw.get("x-mbx-used-weight-1m")
    if type(val) not in (int, str) or not str(val).isdigit():
        raise ValueError("INVALID_USED_WEIGHT_HEADER")
    return _integer(int(val), "IP_WEIGHT")


def parse_bounded_receipt(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Validate sparse *IP-level* observations; never infer per-process usage."""
    if not isinstance(receipt, Mapping):
        raise ValueError("RECEIPT_OBJECT_REQUIRED")
    x = receipt.get("exchange_info")
    if not isinstance(x, Mapping) or x.get("http_status") != 200:
        raise ValueError("BINANCE_EXCHANGE_LIMIT_NOT_VERIFIED")
    limits = x.get("rate_limits")
    if not isinstance(limits, list):
        raise ValueError("RATE_LIMITS_REQUIRED")
    candidates = [
        row for row in limits if isinstance(row, Mapping)
        and row.get("rateLimitType") == "REQUEST_WEIGHT"
        and row.get("interval") == "MINUTE"
        and row.get("intervalNum") == 1
    ]
    if len(candidates) != 1:
        raise ValueError("UNIQUE_IP_MINUTE_LIMIT_REQUIRED")
    limit = _integer(candidates[0].get("limit"), "IP_MINUTE_LIMIT")
    if limit <= 0:
        raise ValueError("IP_MINUTE_LIMIT_POSITIVE_REQUIRED")
    duration = receipt.get("actual_duration_seconds")
    if type(duration) not in (int, float) or isinstance(duration, bool) or duration < MIN_AUDIT_SECONDS:
        raise ValueError("INSUFFICIENT_NATURAL_CYCLE_DURATION")
    started = _utc(receipt.get("started_at"), "AUDIT_START")
    ended = _utc(receipt.get("ended_at"), "AUDIT_END")
    if ended <= started or abs((ended - started).total_seconds() - duration) > 3:
        raise ValueError("INCONSISTENT_AUDIT_WINDOW")
    probes = receipt.get("time_probes")
    if not isinstance(probes, list) or len(probes) < MIN_SAMPLES:
        raise ValueError("INSUFFICIENT_IP_WEIGHT_SAMPLES")
    grouped: dict[str, list[int]] = {}
    prev_at: datetime | None = None
    for i, row in enumerate(probes):
        if not isinstance(row, Mapping) or row.get("status") != 200:
            raise ValueError(f"FAILED_RATE_LIMIT_SAMPLE_{i}")
        at = _utc(row.get("at"), f"PROBE_{i}")
        if not started <= at <= ended or (prev_at is not None and at <= prev_at):
            raise ValueError("OUT_OF_WINDOW_OR_UNSORTED_PROBES")
        prev_at = at
        used = _used_weight(row)
        if used > limit:
            raise ValueError("SAMPLE_EXCEEDS_EXCHANGE_LIMIT")
        grouped.setdefault(at.isoformat(timespec="minutes"), []).append(used)
    observed = receipt.get("observed_minute_weight_ranges")
    if not isinstance(observed, Mapping) or len(observed) != len(grouped):
        raise ValueError("AGGREGATE_MINUTE_WINDOWS_INVALID")
    for k, values in grouped.items():
        # Raw audit stores minute keys e.g. "2026-10-19T04:10".
        label = k[:16]
        summary = observed.get(label)
        if not isinstance(summary, Mapping):
            raise ValueError("MINUTE_WINDOW_NOT_FOUND")
        expect = (min(values), max(values), len(values), max(values) - min(values))
        fields = ("observed_min", "observed_max", "sample_count", "observed_delta_including_audit")
        if any(summary.get(field) != val for field, val in zip(fields, expect)):
            raise ValueError("MINUTE_WINDOW_COUNTERS_INCONSISTENT")
    peak = max(map(max, grouped.values()))
    if receipt.get("observed_peak_used_weight_1m") != peak:
        raise ValueError("PEAK_MISMATCH")
    counts = receipt.get("observed_publish_counts")
    if not isinstance(counts, Mapping) or not all(
        type(counts.get(name)) is int and counts[name] >= 2
        for name in ("market_context", "p6_final_qualification")
    ):
        raise ValueError("NATURAL_MC_P6_CYCLE_UNPROVEN")
    if receipt.get("abort_reason") is not None or receipt.get("errors"):
        raise ValueError("AUDIT_ERRORS_OR_ABORT")
    return {
        "exchange_limit_per_minute": limit,
        "highest_sampled_ip_weight": peak,
        "arithmetic_spare_at_sample": limit - peak,
        "sample_count": len(probes),
        "minutes_sampled": len(grouped),
        "natural_packet_count_note": "INITIAL_BASELINE_PLUS_AT_LEAST_ONE_NEW_MC_AND_P6",
        "warning": "SPARSE_SAMPLES_NOT_TRUE_PEAK_AND_NOT_PER_PROCESS_ATTRIBUTION",
    }


def proposed_budget(receipt: Mapping[str, Any]) -> dict[str, Any]:
    """Research-only proposed envelope. No code path returns authorization."""
    result: dict[str, Any] = {
        "model": MODEL,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "canonical_ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "production_enforcement_installed": False,
        "g1b_shared_ip_budget_approved": False,
        "p2a_four_coin_pilot_authorized": False,
        "status": "HOLD_G1B_UNATTRIBUTED_IP_USAGE",
        "owner_budget_draft": [
            {
                "owner": owner,
                "additional_weight_per_minute": 0 if owner == "P2A_OPTIONAL_RESEARCH" else None,
                "reason": (
                    "ZERO_UNTIL_SOURCE_OWNER_AND_SHARED_IP_GATES_PASS"
                    if owner == "P2A_OPTIONAL_RESEARCH" else
                    "UNATTRIBUTED_EXISTING_USAGE_DO_NOT_CAP_OR_MODIFY_RUNNING_OWNER"
                ),
            }
            for owner in OWNER_CATEGORIES
        ],
        "g1b_blockers": [
            "PER_PROCESS_IP_WEIGHT_ATTRIBUTION_UNAVAILABLE",
            "OTHER_SHARED_EGRESS_CONSUMERS_NOT_EXCLUDED",
            "NATURAL_HIGH_STRESS_MAXIMUM_NOT_PROVEN",
            "SHARED_IP_RESERVATION_NOT_ENFORCED",
            "CROSS_PROCESS_RETRY_AFTER_NOT_ENFORCED",
        ],
    }
    try:
        source = parse_bounded_receipt(receipt)
    except (ValueError, TypeError, OverflowError) as exc:
        result["status"] = "HOLD_G1B_INVALID_MEASUREMENT"
        result["evidence_error"] = str(exc)
        return result
    limit = source["exchange_limit_per_minute"]
    source["proposed_soft_stop_weight"] = limit * SOFT_STOP_PCT // 100
    source["proposed_hard_stop_weight"] = limit * HARD_STOP_PCT // 100
    source["proposed_reserved_weight_for_retry"] = limit * RETRY_RESERVE_PCT // 100
    source["proposed_reserved_weight_for_unseen_burst"] = limit * UNOBSERVED_BURST_RESERVE_PCT // 100
    source["proposed_reserved_weight_total"] = (
        source["proposed_reserved_weight_for_retry"]
        + source["proposed_reserved_weight_for_unseen_burst"]
    )
    source["policy_threshold_status"] = "OFFLINE_HYPOTHESIS_NOT_INSTALLED"
    result["evidence"] = source
    return result


def optional_research_abort_reason(
    *,
    owner: str,
    used_weight: object,
    projected_additional_weight: object,
    header_age_seconds: object,
    exchange_limit: object,
    status_code: object,
    retry_after_seconds: object = None,
) -> str:
    """Advisory *block* reasons only. NEVER returns permission to transmit.

    This is NOT a governor for the original BS or Signal Dev owner. It must
    never be integrated into existing producers without separate change control.
    """
    if status_code == 418:
        return "ABORT_IP_BANNED_HONOR_RETRY_AFTER"
    if status_code == 429:
        return "ABORT_RATE_LIMIT_HONOR_RETRY_AFTER"
    if status_code == 403:
        return "ABORT_POSSIBLE_WAF"
    if status_code != 200:
        return "ABORT_HTTP_STATUS_UNKNOWN"
    if type(retry_after_seconds) not in (int, float, type(None)) or (
        type(retry_after_seconds) in (int, float) and retry_after_seconds < 0
    ):
        return "ABORT_RETRY_AFTER_INVALID"
    if type(exchange_limit) is not int or exchange_limit <= 0:
        return "ABORT_RATE_LIMIT_UNVERIFIED"
    if type(used_weight) is not int or used_weight < 0:
        return "ABORT_WEIGHT_HEADER_MISSING_OR_INVALID"
    if type(projected_additional_weight) is not int or projected_additional_weight < 0:
        return "ABORT_REQUEST_WEIGHT_PROJECTION_MISSING"
    if type(header_age_seconds) not in (int, float) or (
        header_age_seconds < 0 or header_age_seconds > MAX_HEADER_AGE_SECONDS
    ):
        return "ABORT_WEIGHT_HEADER_STALE"
    if used_weight >= exchange_limit * HARD_STOP_PCT // 100:
        return "ABORT_GLOBAL_HARD_THRESHOLD_PROPOSED"
    if used_weight + projected_additional_weight >= exchange_limit * SOFT_STOP_PCT // 100:
        return "ABORT_SOFT_THRESHOLD_PROPOSED"
    if owner not in OWNER_CATEGORIES:
        return "ABORT_UNKNOWN_OWNER"
    if owner != "P2A_OPTIONAL_RESEARCH":
        return "HOLD_ORIGINAL_OWNER_UNMETERED_NOT_ADVISORY_CONTROL"
    return "HOLD_P2A_OWNER_ADDITIONAL_BUDGET_ZERO_NO_PILOT_AUTHORITY"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Offline G1B source receipt evaluator: NEVER an order, REST, or stream producer"
    )
    parser.add_argument("--receipt", required=True, type=Path)
    args = parser.parse_args()
    try:
        raw = json.loads(args.receipt.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raw = {"error": f"RECEIPT_NOT_READABLE:{type(exc).__name__}"}
    print(json.dumps(proposed_budget(raw), sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
