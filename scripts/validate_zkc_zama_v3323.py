#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd


def complete_signal(record: dict[str, Any]) -> bool:
    signal = record.get("signal", {})
    return bool(
        signal.get("entry_zone")
        and signal.get("invalid_below")
        and signal.get("targets")
        and signal.get("ready_at")
    )


def validate_case(case: dict[str, Any]) -> list[str]:
    symbol = str(case.get("symbol", "UNKNOWN"))
    records = case.get("records", [])
    if not records:
        return [f"FAIL_{symbol}_NO_SWEEP_RECORDS"]

    peak_at = pd.Timestamp(case["peak_at"])
    ready = [
        record
        for record in records
        if record.get("ready_signal_produced") is True
    ]
    early = [
        record
        for record in ready
        if record.get("signal", {}).get("ready_at")
        and pd.Timestamp(
            record["signal"]["ready_at"]
        ) < peak_at
    ]
    late = [
        record
        for record in ready
        if record.get("signal", {}).get("ready_at")
        and pd.Timestamp(
            record["signal"]["ready_at"]
        ) >= peak_at
    ]

    lines: list[str] = []
    if symbol == "ZKCUSDT":
        if not early:
            lines.append("FAIL_ZKC_EARLY_READY_NOT_PRODUCED")
        else:
            valid = [
                record
                for record in early
                if record.get("before_pump_complete") is True
                and record.get("severe_chase") is False
                and complete_signal(record)
            ]
            if not valid:
                lines.append("FAIL_ZKC_EARLY_READY_INCOMPLETE")
            else:
                first = min(
                    valid,
                    key=lambda item: item["signal"]["ready_at"],
                )
                lines.append(
                    "PASS_ZKC_EARLY_READY="
                    + first["signal"]["ready_at"]
                )
        if late and not early:
            lines.append("FAIL_ZKC_FIRST_READY_IS_LATE")
        post_peak_false_ready = [
            record
            for record in late
            if record.get("phase", {}).get("phase")
            == "POST_PUMP_RETRACE"
        ]
        if post_peak_false_ready:
            lines.append("FAIL_ZKC_POST_PUMP_READY")
        else:
            lines.append("PASS_ZKC_NO_POST_PUMP_READY")

    elif symbol == "ZAMAUSDT":
        valid = [
            record
            for record in early
            if record.get("signal", {}).get("lane")
            == "CONTINUATION_RECLAIM"
            and record.get("before_pump_complete") is True
            and record.get("severe_chase") is False
            and complete_signal(record)
        ]
        if not valid:
            exact_rejections = [
                record
                for record in records
                if record.get("diagnostic_only")
                and record.get("failed_stage")
                and record.get("blockers")
            ]
            if exact_rejections:
                lines.append(
                    "FAIL_ZAMA_CONTINUATION_NOT_READY_EXACT_BLOCKER="
                    + json.dumps(
                        exact_rejections[0],
                        sort_keys=True,
                    )
                )
            else:
                lines.append(
                    "FAIL_ZAMA_CONTINUATION_ACCEPTANCE"
                )
        else:
            first = min(
                valid,
                key=lambda item: item["signal"]["ready_at"],
            )
            lines.append(
                "PASS_ZAMA_CONTINUATION_READY="
                + first["signal"]["ready_at"]
            )
    else:
        lines.append(f"FAIL_UNKNOWN_CASE={symbol}")
    return lines


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "usage: validate_zkc_zama_v3322.py SWEEP.json",
            file=sys.stderr,
        )
        return 64

    path = Path(sys.argv[1])
    if not path.exists():
        print("FAIL_ARTIFACT_MISSING")
        return 10

    try:
        cases = json.loads(path.read_text())
    except Exception as exc:
        print(f"FAIL_ARTIFACT_INVALID_JSON:{exc}")
        return 11

    if not isinstance(cases, list) or not cases:
        print("FAIL_ARTIFACT_EMPTY")
        return 12

    lines = [
        line
        for case in cases
        for line in validate_case(case)
    ]
    for line in lines:
        print(line)

    failures = [line for line in lines if line.startswith("FAIL_")]
    if failures:
        return 20
    print("PASS_ZKC_ZAMA_DISCOVERY_ACCEPTANCE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
