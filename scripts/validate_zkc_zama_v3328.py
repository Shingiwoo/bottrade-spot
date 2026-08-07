#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.acceptance import select_highest_progress_record


def complete_signal(record: dict[str, Any]) -> bool:
    signal = record.get("signal", {})
    return bool(
        signal.get("entry_zone")
        and signal.get("invalid_below")
        and signal.get("targets")
        and signal.get("ready_at")
    )


def invariant_failures(records: list[dict[str, Any]]) -> list[str]:
    failures = []
    for record in records:
        invariant = record.get("blocked_trade_plan_invariant", {})
        if invariant.get("ok") is False:
            failures.append(
                f"{record.get('checkpoint')}:{invariant.get('failure')}"
            )
    return failures


def validate_case(case: dict[str, Any]) -> list[str]:
    symbol = str(case.get("symbol", "UNKNOWN"))
    records = case.get("records", [])
    if not records:
        return [f"FAIL_{symbol}_NO_SWEEP_RECORDS"]

    invariant = invariant_failures(records)
    if invariant:
        return [
            "FAIL_BLOCKED_TRADE_PLAN_WITHOUT_REASON="
            + json.dumps(invariant)
        ]

    peak_at = pd.Timestamp(case["peak_at"])
    ready = [
        record for record in records
        if record.get("ready_signal_produced") is True
    ]
    early = [
        record for record in ready
        if record.get("signal", {}).get("ready_at")
        and pd.Timestamp(record["signal"]["ready_at"]) < peak_at
    ]
    late = [
        record for record in ready
        if record.get("signal", {}).get("ready_at")
        and pd.Timestamp(record["signal"]["ready_at"]) >= peak_at
    ]

    lines: list[str] = []
    if symbol == "ZKCUSDT":
        summary = case.get("production_path_summary", {})
        if not summary.get("admission_evidence_exact", False):
            lines.append("FAIL_ZKC_ADMISSION_EVIDENCE_NOT_EXACT")
        if not summary.get("pump_detected", False):
            lines.append("FAIL_ZKC_PUMP_NOT_DETECTED")
        if not summary.get("promotion_considered", False):
            lines.append("FAIL_ZKC_PROMOTION_NOT_CONSIDERED")
        if not early:
            best = select_highest_progress_record(records)
            lines.append(
                "FAIL_ZKC_EARLY_READY_NOT_PRODUCED_HIGHEST_PROGRESS="
                + json.dumps(best, sort_keys=True)
            )
        else:
            valid = [
                record for record in early
                if record.get("before_pump_complete") is True
                and record.get("severe_chase") is False
                and complete_signal(record)
                and record.get("production_path", {}).get(
                    "admission_evidence_exact"
                ) is True
                and record.get("production_path", {}).get(
                    "promotion_passed"
                ) is True
                and record.get("production_path", {}).get(
                    "main_promoted_match"
                ) is True
                and record.get("selected_source_lane") == "MAIN"
            ]
            if not valid:
                lines.append("FAIL_ZKC_EARLY_READY_INCOMPLETE")
            else:
                first = min(valid, key=lambda item: item["signal"]["ready_at"])
                lines.append("PASS_ZKC_EARLY_READY=" + first["signal"]["ready_at"])
        if late and not early:
            lines.append("FAIL_ZKC_FIRST_READY_IS_LATE")
        post_peak_false_ready = [
            record for record in late
            if record.get("phase", {}).get("phase") == "POST_PUMP_RETRACE"
        ]
        lines.append(
            "FAIL_ZKC_POST_PUMP_READY"
            if post_peak_false_ready
            else "PASS_ZKC_NO_POST_PUMP_READY"
        )

    elif symbol == "ZAMAUSDT":
        diagnostic_records = [
            record for record in records
            if record.get("selected_source_lane") == "MAIN_DIAGNOSTIC"
            and record.get("best_mode") == "CONTINUATION_RECLAIM"
        ]
        if diagnostic_records:
            diagnostic_best = select_highest_progress_record(
                diagnostic_records,
                required_lane="CONTINUATION_RECLAIM",
            )
            lines.append(
                "PASS_ZAMA_DIAGNOSTIC_MAIN_CONTINUATION="
                + json.dumps(diagnostic_best, sort_keys=True)
            )
        else:
            lines.append("FAIL_ZAMA_DIAGNOSTIC_MAIN_CONTINUATION_MISSING")
        rearm_records = [
            record for record in diagnostic_records
            if record.get("rearmed_after_invalid_before_fill") is True
        ]
        if rearm_records:
            lines.append(
                "PASS_ZAMA_REARM_GENERATION_CREATED="
                + str(len(rearm_records))
            )
            rearm_ready = [
                record for record in rearm_records
                if record.get("ready_signal_produced") is True
            ]
            if rearm_ready:
                first_rearm = min(
                    rearm_ready,
                    key=lambda item: item.get("signal", {}).get(
                        "ready_at", item.get("checkpoint")
                    ),
                )
                lines.append(
                    "PASS_ZAMA_REARM_DIAGNOSTIC_READY="
                    + str(first_rearm.get("signal", {}).get("ready_at"))
                )
        valid = [
            record for record in early
            if record.get("signal", {}).get("lane") == "CONTINUATION_RECLAIM"
            and record.get("selected_source_lane") == "MAIN"
            and record.get("before_pump_complete") is True
            and record.get("severe_chase") is False
            and complete_signal(record)
        ]
        if valid:
            first = min(valid, key=lambda item: item["signal"]["ready_at"])
            lines.append("PASS_ZAMA_CONTINUATION_READY=" + first["signal"]["ready_at"])
        else:
            best = select_highest_progress_record(
                records,
                required_lane="CONTINUATION_RECLAIM",
            )
            lines.append(
                "FAIL_ZAMA_CONTINUATION_HIGHEST_PROGRESS="
                + json.dumps(best, sort_keys=True)
            )
    else:
        lines.append(f"FAIL_UNKNOWN_CASE={symbol}")
    return lines


def main() -> int:
    if len(sys.argv) != 2:
        print("USAGE: validate_zkc_zama_v3328.py <artifact.json>")
        return 10
    path = Path(sys.argv[1])
    if not path.exists():
        print(f"FAIL_ARTIFACT_MISSING={path}")
        return 10
    try:
        cases = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"FAIL_ARTIFACT_PARSE={type(exc).__name__}:{exc}")
        return 10

    failures = 0
    for case in cases:
        for line in validate_case(case):
            print(line)
            if line.startswith("FAIL_"):
                failures += 1
    if failures:
        print(f"FAILURE_COUNT={failures}")
        return 20
    print("PASS_ZKC_ZAMA_V3328_PRODUCTION_PATH_REARM_ACCEPTANCE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
