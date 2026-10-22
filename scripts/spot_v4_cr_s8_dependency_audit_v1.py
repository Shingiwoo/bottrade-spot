#!/usr/bin/env python3
"""Read-only S8 Micro Sonar -> Capital Rotation runtime dependency diagnosis.

This is an OBSERVER ONLY. It never alters systemd, credentials, sources,
paper/READY/order state or root permissions. Use released service logs as facts.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import re
import subprocess
from typing import Any

MODEL = "SPOT_V4_CR_S8_DEPENDENCY_AUDIT_V1"
UNIT = "spot-v4-canonical-signal-dev-paper-v1.service"
JOURNAL_KEY = "CAPITAL_ROTATION_SHADOW_SIDECAR="
MAX_JOURNAL_BYTES = 32 * (1 << 20)
SAFE_STATUSES = {
    "SKIP_UPSTREAM_NOT_PASS", "PASS", "FAIL_OPEN", "SKIP_SOURCE_MISSING",
}
KEY_VALUE_RE = re.compile(r"^([A-Za-z]+)=(.*)$")


def summarize_journal(journal: str, *, effective_user: str,
                      unit_state: str, as_of_utc: str) -> dict[str, Any]:
    """Fail closed on unknown or absent evidence; never imply write authority."""
    status_counts: Counter[str] = Counter()
    micro_counts: Counter[str] = Counter()
    major_counts: Counter[str] = Counter()
    invalid = 0
    sample_count = 0
    for line in journal.splitlines():
        pos = line.find(JOURNAL_KEY)
        if pos < 0:
            continue
        raw = line[pos + len(JOURNAL_KEY):]
        try:
            row = json.loads(raw)
        except (ValueError, TypeError):
            invalid += 1
            continue
        if not isinstance(row, dict):
            invalid += 1
            continue
        status = row.get("status")
        if not isinstance(status, str) or status not in SAFE_STATUSES:
            invalid += 1
            continue
        sample_count += 1
        status_counts[status] += 1
        if isinstance(row.get("micro_status"), str):
            micro_counts[row["micro_status"]] += 1
        if isinstance(row.get("major_mover_precursor_status"), str):
            major_counts[row["major_mover_precursor_status"]] += 1
    hold = "HOLD_INSUFFICIENT_RUNTIME_EVIDENCE"
    reason = "NO_VALID_SIDECAR_JOURNAL_STATUS"
    if sample_count and not invalid:
        if status_counts["SKIP_UPSTREAM_NOT_PASS"] == sample_count:
            if (micro_counts.get("SKIP_S8_MICRO_PARENT_NOT_ROOT") == sample_count
                    and major_counts.get("SKIP_MICRO_NOT_PASS") == sample_count
                    and effective_user != "root"):
                hold = "HOLD_S8_MICRO_PRIVILEGE_CONTRACT_MISMATCH"
                reason = "NONROOT_PAPER_PARENT_REQUIRES_ROOT_ONLY_CREDENTIAL_DROP"
            else:
                hold = "HOLD_UPSTREAM_NOT_PASS"
                reason = "MICRO_OR_MAJOR_MOVER_NOT_PASS"
        elif status_counts["PASS"] == sample_count:
            hold = "SIDECAR_PASS_OBSERVED"
            reason = "NO_HOLD_IN_THIS_JOURNAL_WINDOW"
        else:
            hold = "HOLD_MIXED_SIDECAR_STATUSES"
            reason = "MIXED_PASS_SKIP_OR_FAIL_STATUS_NEEDS_OPERATOR_REVIEW"
    elif invalid:
        reason = "CORRUPT_OR_UNSUPPORTED_SIDECAR_JOURNAL"
    return {
        "model": MODEL,
        "as_of_utc": as_of_utc,
        "mode": "READ_ONLY_S8_JOURNAL_AUDIT",
        "service": UNIT,
        "effective_service_user": effective_user,
        "service_active_state": unit_state,
        "status": hold,
        "reason": reason,
        "sample_count": sample_count,
        "invalid_sample_count": invalid,
        "sidecar_status_counts": dict(status_counts),
        "micro_status_counts": dict(micro_counts),
        "major_mover_status_counts": dict(major_counts),
        "sidecar_authority": "NONE",
        "execution_allowed": False,
        "service_restart_allowed": False,
        "configuration_change_allowed": False,
        "fix_requires_root_identity_change": False,
        "operator_action": "REVIEW_TRUSTED_S8_MICRO_BROKER_SERVICE_DESIGN",
    }


def parse_systemctl(text: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for line in text.splitlines():
        m = KEY_VALUE_RE.fullmatch(line.strip())
        if m and m.group(1) in {"User", "ActiveState", "WorkingDirectory", "Result"}:
            result[m.group(1)] = m.group(2)
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since-hours", type=int, default=2)
    options = parser.parse_args()
    if not 1 <= options.since_hours <= 24:
        raise SystemExit("SINCE_HOURS_MUST_BE_1_TO_24")
    systemctl = subprocess.run(
        ["systemctl", "show", UNIT,
         "--property=User,ActiveState,WorkingDirectory,Result"],
        text=True, capture_output=True, timeout=15, check=False,
    )
    if systemctl.returncode:
        raise SystemExit("SYSTEMD_READ_ONLY_LOOKUP_FAILED")
    state = parse_systemctl(systemctl.stdout)
    journal = subprocess.run(
        ["journalctl", "-u", UNIT, "--since",
         f"{options.since_hours} hours ago", "--no-pager", "-o", "cat",
         "-n", "4000"],
        text=True, capture_output=True, timeout=30, check=False,
    )
    if journal.returncode or len(journal.stdout.encode("utf-8")) > MAX_JOURNAL_BYTES:
        raise SystemExit("JOURNAL_READ_ONLY_UNAVAILABLE_OR_TOO_LARGE")
    result = summarize_journal(
        journal.stdout, effective_user=state.get("User") or "UNKNOWN",
        unit_state=state.get("ActiveState") or "UNKNOWN",
        as_of_utc=datetime.now(UTC).isoformat(),
    )
    # Never print the original paper payload, raw journal or credentials.
    result["working_directory_is_release"] = (
        state.get("WorkingDirectory", "").startswith("/opt/bottrade-spot/releases/")
    )
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
