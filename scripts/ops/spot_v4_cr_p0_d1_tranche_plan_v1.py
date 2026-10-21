#!/usr/bin/env python3
"""Preview-only chronological D1 recovery plan. NEVER download, execute or write.

A tranche is at most 4 closed UTC days and 10 symbols. This planning tool
does not relax the existing DQ1B executor's <=4-day TOTAL GAP, disk or load
safety gates. Actual execution requires a distinct reviewed owner gate.
"""
from __future__ import annotations

import argparse
from datetime import UTC, date, datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
from typing import Any

from scripts.spot_v4_capital_rotation_dq1b_bounded_resume_v1 import (
    DEFAULT_DATA_ROOT,
    MAX_MISSING_DAYS,
    MAX_SYMBOLS,
    SYMBOL_RE,
    _read_current_daily_cutoffs,
    check_host_resources,
)

DAY_MS = 86_400_000
MODEL = "SPOT_V4_CR_D1_CHRONOLOGICAL_TRANCHE_PLAN_V1"


def plan_tranches(
    *,
    data_root: Path,
    symbols: list[str],
    observed_at: datetime,
    expected_last_date: date,
    resources: dict[str, Any],
) -> dict[str, Any]:
    if observed_at.tzinfo is None:
        raise ValueError("TIMEZONE_AWARE_EVALUATION_REQUIRED")
    now = observed_at.astimezone(UTC)
    if not 1 <= len(symbols) <= MAX_SYMBOLS:
        raise ValueError("SYMBOL_COUNT_MUST_BE_1_TO_10")
    if len(set(symbols)) != len(symbols) or any(
        not isinstance(sym, str) or SYMBOL_RE.fullmatch(sym) is None
        for sym in symbols
    ):
        raise ValueError("DUPLICATE_OR_INVALID_SYMBOL")
    last_expected = now.date() - timedelta(days=1)
    if expected_last_date > last_expected:
        raise ValueError("LAST_DATE_AFTER_MOST_RECENT_CLOSED_D1")
    if (last_expected - expected_last_date).days > 90:
        # Never generate an unbounded historical write proposal.
        raise ValueError("RECOVERY_BACKLOG_OVER_90_DAYS")

    preflight = []
    for symbol in symbols:
        try:
            stamps = _read_current_daily_cutoffs(data_root, symbol, now)
            newest = max(stamps) if stamps else None
            if newest is None:
                row = {"symbol": symbol, "status": "MISSING_ARCHIVE"}
            else:
                closed_day = datetime.fromtimestamp(newest / 1000, UTC).date()
                contiguous = all(newest - i * DAY_MS in stamps for i in range(8))
                row = {
                    "symbol": symbol,
                    "last_closed_day": closed_day.isoformat(),
                    "eight_contiguous_closed_bars": contiguous,
                    "status": (
                        "MATCHED_CONTIGUOUS"
                        if closed_day == expected_last_date and contiguous
                        else "CUTOFF_MISMATCH"
                        if closed_day != expected_last_date
                        else "INSUFFICIENT_CONTIGUOUS_HISTORY"
                    ),
                }
        except (OSError, ValueError, KeyError, OverflowError) as e:
            row = {"symbol": symbol, "status": "ARCHIVE_READ_ERROR", "error_type": type(e).__name__}
        preflight.append(row)

    source_pass = all(x["status"] == "MATCHED_CONTIGUOUS" for x in preflight)
    resource_pass = resources.get("passed") is True
    total_gap_days = (last_expected - expected_last_date).days
    windows: list[dict[str, Any]] = []
    cursor = expected_last_date + timedelta(days=1)
    index = 0
    while cursor <= last_expected:
        index += 1
        end = min(cursor + timedelta(days=MAX_MISSING_DAYS - 1), last_expected)
        days = (end - cursor).days + 1
        assert 1 <= days <= MAX_MISSING_DAYS
        windows.append({
            "tranche": index,
            "start_day_utc": cursor.isoformat(),
            "end_day_utc": end.isoformat(),
            "closed_days": days,
            "checkpoint_required": True,
            "next_tranche_requires_previous_verified": True,
            "source": "EXISTING_CANONICAL_D1_BACKFILL_ONLY",
            "status": "PLAN_ONLY_DO_NOT_EXECUTE",
        })
        cursor = end + timedelta(days=1)

    reasons = []
    if not source_pass:
        reasons.append("SOURCE_CONTIGUITY_OR_CUTOFF_NOT_PROVEN")
    if not resource_pass:
        reasons.extend("RESOURCE_" + str(x) for x in resources.get("reasons", ["GATE_NOT_PASSED"]))
    if total_gap_days > MAX_MISSING_DAYS:
        reasons.append("EXISTING_DQ1B_TOTAL_GAP_LIMIT_BLOCKS_EXECUTION")
    # There is intentionally no executable path. 'PASS' means plan-only.
    return {
        "model": MODEL,
        "evaluated_at_utc": now.isoformat().replace("+00:00", "Z"),
        "data_root": str(data_root),
        "source_data_scope": "DEDICATED_CAPITAL_ROTATION_EXISTING_D1",
        "symbols": symbols,
        "last_closed_expected_utc": last_expected.isoformat(),
        "last_closed_source_utc": expected_last_date.isoformat(),
        "preflight": preflight,
        "total_missing_days": total_gap_days,
        "max_symbols_per_batch": MAX_SYMBOLS,
        "max_closed_days_per_tranche": MAX_MISSING_DAYS,
        "tranches": windows,
        "source_preflight_pass": source_pass,
        "resource_guard": {
            "passed": resource_pass,
            "reasons": list(resources.get("reasons", [])),
            "load1": resources.get("load1"),
            "max_load1": resources.get("max_load1"),
            "min_data_free_gib": resources.get("min_data_free_gib"),
            "data_free_bytes": resources.get("data_free_bytes"),
        },
        "execution_allowed": False,
        "blocked_reasons": sorted(set(reasons + ["PREVIEW_ONLY_SEPARATE_EXECUTION_GATE_REQUIRED"])),
        "entry_authority": "NONE",
        "execution_effect": "NONE",
        "market_requests": 0,
        "storage_writes": 0,
        "collector_created": False,
        "timer_created": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", nargs="+", required=True)
    parser.add_argument("--expected-last-date", type=date.fromisoformat, required=True)
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--evaluated-at", help="Timezone-aware ISO timestamp (fixture only)")
    args = parser.parse_args()
    now = (
        datetime.fromisoformat(args.evaluated_at.replace("Z", "+00:00"))
        if args.evaluated_at
        else datetime.now(UTC)
    )
    report = plan_tranches(
        data_root=args.data_root,
        symbols=args.symbols,
        observed_at=now,
        expected_last_date=args.expected_last_date,
        resources=check_host_resources(args.data_root),
    )
    print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
    return 0 if report["source_preflight_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
