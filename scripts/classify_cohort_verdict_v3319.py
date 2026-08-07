#!/usr/bin/env python3
from __future__ import annotations

import argparse


def classify_cohort_verdict(
    *,
    total: int,
    structural_pass: int,
    target_first_pass: int,
    confirmed_fail: int,
    pending: int,
) -> tuple[list[str], int]:
    values = {
        "total": total,
        "structural_pass": structural_pass,
        "target_first_pass": target_first_pass,
        "confirmed_fail": confirmed_fail,
        "pending": pending,
    }
    if any(value < 0 for value in values.values()):
        return ["FAIL_COHORT_NEGATIVE_COUNT"], 6
    if structural_pass + confirmed_fail + pending != total:
        return ["FAIL_COHORT_ACCOUNTING_INVARIANT"], 5

    lines = [
        f"PENDING_WINDOW_MATURITY_COUNT={pending}",
    ]

    if structural_pass <= 0:
        lines.append("FAIL_NO_READY_SIGNAL_PRODUCED")
        return lines, 1

    lines.append("PASS_MINIMUM_HISTORICAL_READY_ACCEPTANCE")

    if target_first_pass <= 0:
        lines.append("FAIL_NO_TARGET_FIRST_OUTCOME")
        return lines, 2

    lines.append("PASS_MINIMUM_TARGET_FIRST_ACCEPTANCE")

    # A confirmed terminal failure makes full-cohort acceptance fail.
    # Pending records remain visible but cannot hide that failure.
    if confirmed_fail > 0:
        lines.append("FAIL_FULL_COHORT_ACCEPTANCE")
        if pending > 0:
            lines.append("PENDING_WINDOW_MATURITY_REMAINS")
        return lines, 4

    if pending > 0:
        lines.append("PENDING_FULL_COHORT_WINDOW_MATURITY")
        return lines, 3

    if structural_pass == total:
        lines.append("PASS_FULL_COHORT_ACCEPTANCE")
        return lines, 0

    lines.append("FAIL_COHORT_ACCOUNTING_INVARIANT")
    return lines, 5


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--total", type=int, required=True)
    parser.add_argument(
        "--structural-pass",
        type=int,
        required=True,
    )
    parser.add_argument(
        "--target-first-pass",
        type=int,
        required=True,
    )
    parser.add_argument(
        "--confirmed-fail",
        type=int,
        required=True,
    )
    parser.add_argument("--pending", type=int, required=True)
    args = parser.parse_args()

    lines, exit_code = classify_cohort_verdict(
        total=args.total,
        structural_pass=args.structural_pass,
        target_first_pass=args.target_first_pass,
        confirmed_fail=args.confirmed_fail,
        pending=args.pending,
    )
    for line in lines:
        print(line)
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
