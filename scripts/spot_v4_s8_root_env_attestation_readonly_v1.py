#!/usr/bin/env python3
"""Root-only S8R-4B read-only systemd PAPER/LIVE environment attestation.

A root operator may run this separately from deployment. No secrets are printed,
no state is changed, no service action is executed. This DOES NOT approve cutover.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

APP = "/home/coin_screener_v4_0_0_rc1_1/app"
SAFE = {
    "PAPER_TRADING": "true",
    "LIVE_TRADING": "false",
    "BLOCK_LIVE_ORDER": "true",
    "PYTHONPATH": APP,
}
SIGNAL = {
    **SAFE,
    "SPOT_V4_FAST_STRENGTH_FIRST_MODE": "PAPER_ENFORCE",
    "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE": "true",
    "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING": "true",
    "SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS": "120",
}
# Selected service entrypoints do not consume the legacy PAPER_TRADING,
# LIVE_TRADING or BLOCK_LIVE_ORDER keys directly. Discovery subprocess
# wrappers set LIVE_TRADING=false/BLOCK_LIVE_ORDER=true separately; full
# transitive order-capability proof remains a separate deployment blocker.
# SAFE/SIGNAL legacy fixture dictionaries are intentionally retained.
EXPECT = {
    "spot-v4-unified-bs-v1.service": {
        "PYTHONPATH": APP,
    },
    "spot-v4-canonical-signal-dev-paper-v1.service": {
        "PYTHONPATH": APP,
        "SPOT_V4_FAST_STRENGTH_FIRST_MODE": "PAPER_ENFORCE",
        "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE": "true",
        "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING": "true",
        "SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS": "120",
    },
}
LEGACY_WRAPPER_ONLY_FLAGS = ("PAPER_TRADING", "LIVE_TRADING", "BLOCK_LIVE_ORDER")
UNIQUE_KEYS = set(SIGNAL)
FILES_RE = re.compile(r"(/\S+?)(?:\s+\(ignore_errors=(?:yes|no)\))?(?=\s|$)")


def _exec_show(unit: str) -> tuple[dict[str, str], bool]:
    args = ["systemctl", "show", unit, "--no-pager",
            "-p", "LoadState", "-p", "User", "-p", "WorkingDirectory",
            "-p", "Environment", "-p", "EnvironmentFiles",
            "-p", "UnsetEnvironment", "-p", "PassEnvironment",
            "-p", "ExecStart"]
    try:
        cp = subprocess.run(args, capture_output=True, text=True,
                            timeout=12, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {}, False
    if cp.returncode:
        return {}, False
    # systemctl show may print one EnvironmentFiles= LINE PER FILE. A dict
    # comprehension silently retains only the last line, dropping app/.env.
    # Preserve all entries in systemd's declared order, including repeated
    # Environment=/UnsetEnvironment=/PassEnvironment= properties.
    fields: dict[str, str] = {}
    multiple = {"EnvironmentFiles", "Environment", "UnsetEnvironment", "PassEnvironment"}
    for line in cp.stdout.splitlines():
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        if key in multiple and key in fields and value:
            fields[key] = (fields[key] + " " + value).strip()
        else:
            fields[key] = value
    return fields, True


def _whitelisted_pairs(tokens: list[str], allowed: set[str]) -> dict[str, str]:
    result: dict[str, str] = {}
    for raw in tokens:
        if "=" not in raw:
            continue
        key, value = raw.split("=", 1)
        if key in allowed:
            result[key] = value
    return result


def _file_pairs(path: Path, allowed: set[str]) -> dict[str, str]:
    # Read into memory, never print raw content, and avoid logging exceptions
    # that might embed secret values or environment-file data.
    result: dict[str, str] = {}
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#") or not line:
            continue
        if line.startswith("export "):
            line = line[7:]
        if "=" not in line:
            continue
        key, raw = line.split("=", 1)
        key = key.strip()
        if key not in allowed:
            continue
        value = raw.strip()
        if value.startswith(("'", '"')):
            if len(value) < 2 or value[-1] != value[0]:
                result[key] = "__UNSUPPORTED_QUOTING__"
                continue
            value = value[1:-1]
        result[key] = value
    return result


def _parse_files(line: str) -> tuple[list[Path], bool]:
    tokens = FILES_RE.findall(line or "")
    # Standard paths without whitespace, plus systemd ignore_errors metadata.
    leftover = FILES_RE.sub("", line or "")
    leftover = re.sub(r"\(ignore_errors=(?:yes|no)\)", "", leftover).strip()
    valid = not leftover and bool(tokens)
    return [Path(p) for p in tokens], valid


def attest_unit(unit: str, expected: dict[str, str]) -> dict[str, Any]:
    fields, success = _exec_show(unit)
    status = {k: "UNVERIFIED" for k in expected}
    report: dict[str, Any] = {
        "unit": unit, "unit_metadata_verified": False,
        "environment_files_complete": False,
        "key_checks": status, "unit_result": "BLOCKED_UNVERIFIED",
        "check_scope": "DECLARED_SELECTED_SERVICE_ENTRYPOINT_FLAGS_ONLY",
        "exchange_live_order_capability": "NOT_ATTESTED",
    }
    if not success or fields.get("LoadState") != "loaded":
        return report
    report["unit_metadata_verified"] = bool(
        fields.get("WorkingDirectory") == APP
        and fields.get("User") == "root"
        and fields.get("ExecStart")
    )
    # For root-run service, the declared inline Environment is read in-memory
    # but only expected key names/results leave this process.
    values: dict[str, str] = {}
    try:
        values.update(_whitelisted_pairs(shlex.split(fields.get("Environment", "")),
                                         set(expected)))
    except ValueError:
        return report
    locations, syntax_ok = _parse_files(fields.get("EnvironmentFiles", ""))
    if not syntax_ok:
        return report
    for path in locations:
        if any(x in str(path) for x in ("*", "?", "[")):
            return report
        try:
            values.update(_file_pairs(path, set(expected)))
        except (OSError, UnicodeError):
            return report
    unset = set(fields.get("UnsetEnvironment", "").split())
    passenv = set(fields.get("PassEnvironment", "").split())
    # PassEnvironment may override inherited unset/missing keys; cannot
    # independently attest an inherited environment without a running process.
    if set(expected).intersection(passenv):
        return report
    # Diagnostic fields carry ONLY presence and source counts, never values.
    # Absence and mismatch must not be confused with a verified safe setting.
    report["declared_environment_file_count"] = len(locations)
    report["key_presence"] = {
        key: ("DECLARED" if key in values else "NOT_DECLARED")
        for key in expected
    }
    for key, wanted in expected.items():
        actual = values.get(key)
        status[key] = ("MATCH" if key not in unset
                       and actual is not None
                       and actual.lower() == wanted.lower()
                       else "UNVERIFIED_OR_MISMATCH")
    report["environment_files_complete"] = True
    if report["unit_metadata_verified"] and all(x == "MATCH" for x in status.values()):
        report["unit_result"] = "DECLARED_ENV_MATCH_REQUIRES_LIVE_RUNTIME_ATTESTATION"
    else:
        report["unit_result"] = "BLOCKED_UNVERIFIED"
    return report


def inspect() -> dict[str, Any]:
    root = os.geteuid() == 0
    if not root:
        return {
            "model": "SPOT_V4_S8_ROOT_ENV_ATTESTATION_READONLY_V1",
            "evaluated_at": datetime.now(UTC).isoformat(),
            "root_authorized": False,
            "units": [],
            "verdict": "BLOCKED_ROOT_READ_ONLY_ATTESTATION_REQUIRED",
            "deployment_acceptance": "NOT_AUTHORIZED",
            "mutates_state": False,
        }
    units = [attest_unit(unit, expected) for unit, expected in EXPECT.items()]
    complete = all(row["unit_result"].startswith("DECLARED_ENV_MATCH") for row in units)
    return {
        "model": "SPOT_V4_S8_ROOT_ENV_ATTESTATION_READONLY_V1",
        "evaluated_at": datetime.now(UTC).isoformat(),
        "root_authorized": True,
        "units": units,
        "verdict": ("DECLARED_ENTRYPOINT_ENV_MATCH_NOT_RUNTIME_OR_ORDER_ACCEPTANCE" if complete
                    else "BLOCKED_UNVERIFIED_SERVICE_ENVIRONMENT"),
        "deployment_acceptance": "NOT_AUTHORIZED",
        "natural_actionable_consumption": "NOT_ATTESTED",
        "legacy_wrapper_flags_not_entrypoint_requirements": list(LEGACY_WRAPPER_ONLY_FLAGS),
        "environment_attestation_scope": "SELECTED_SERVICE_ENTRYPOINT_DECLARATIONS_ONLY",
        "downstream_subprocess_order_capability": "NOT_ATTESTED",
        "exchange_live_order_capability": "NOT_ATTESTED",
        "mutates_state": False,
        "calls_exchange": False,
        "starts_or_stops_services": False,
    }


def main() -> int:
    report = inspect()
    print(json.dumps(report, indent=2, sort_keys=True))
    return 4  # Never a deployment approval or exit-zero cutover gate.


if __name__ == "__main__":
    raise SystemExit(main())
