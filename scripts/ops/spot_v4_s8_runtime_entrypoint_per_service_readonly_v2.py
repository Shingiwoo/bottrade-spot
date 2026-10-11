#!/usr/bin/env python3
"""S8 root read-only short-lived per-service runtime snapshot. ALWAYS NO CUTOVER.

Only inspect four nonsecret Signal Dev gating flags, process identity and
ownership. No service restart or environment-file copying. No secrets printed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
from datetime import datetime, timezone

SHA = "db63782bb5658ef19440df016475489493fd12c3"
RELEASE = Path("/opt/bottrade-spot/releases") / SHA
LEGACY = Path("/home/coin_screener_v4_0_0_rc1_1")
SERVICE_SPECS = {
    "spot-v4-canonical-signal-dev-paper-v1.service": {
        "script": LEGACY / "app/scripts/spot_v4_canonical_signal_dev_paper_v1.py",
        "interpreter": LEGACY / ".venv/bin/python",
        "expected": {
            "SPOT_V4_FAST_STRENGTH_FIRST_MODE": "PAPER_ENFORCE",
            "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE": "true",
            "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING": "true",
            "SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS": "120",
        },
    },
    "spot-v4-unified-bs-v1.service": {
        "script": LEGACY / "app/scripts/spot_v4_strategy_matrix_shadow_v1.py",
        "interpreter": LEGACY / ".venv/bin/python",
        "expected": {},
    },
}


def show(unit: str, *keys: str) -> dict[str, str] | None:
    args = ["systemctl", "show", unit, "--no-pager"]
    for k in keys:
        args += ["-p", k]
    try:
        cp = subprocess.run(args, capture_output=True, text=True, timeout=4)
        if cp.returncode:
            return None
        lines = (line.split("=", 1) for line in cp.stdout.splitlines() if "=" in line)
        # Only request unique properties. Do not expose EnvironmentFile content.
        return dict(lines)
    except (OSError, subprocess.TimeoutExpired):
        return None


def status_for_pid(pid: int, spec: dict) -> dict:
    out = {"sample": "INCONCLUSIVE_PROCESS_UNREADABLE", "policy_flags": {}}
    if pid <= 1:
        return {"sample": "INCONCLUSIVE_NO_RUNNING_PROCESS", "policy_flags": {}}
    path = Path("/proc") / str(pid)
    try:
        start = (path / "stat").read_text()
        argv = [a.decode(errors="replace") for a in (path / "cmdline").read_bytes().split(b"\0") if a]
        allowed = spec["expected"]
        # Read only a whitelist of nonsecret settings and never log their values.
        expected = {}
        for item in (path / "environ").read_bytes().split(b"\0"):
            if b"=" not in item:
                continue
            name, value = item.split(b"=", 1)
            name = name.decode(errors="ignore")
            if name in allowed:
                expected[name] = value.decode(errors="replace")
        status = {name: "MATCH" if expected.get(name, "").lower() == wanted.lower()
                  else "ABSENT_OR_MISMATCH" for name, wanted in allowed.items()}
        uid_line = next((l for l in (path / "status").read_text().splitlines()
                         if l.startswith("Uid:")), "")
        real_eff_uid = uid_line.split()[2] if len(uid_line.split()) >= 3 else None
        has_script = str(spec["script"]) in argv
        has_interpreter = argv and argv[0] == str(spec["interpreter"])
        exe_stat = (path / "exe").stat()
        expected_exe_stat = spec["interpreter"].stat()
        same_executable_inode = (exe_stat.st_dev, exe_stat.st_ino) == (
            expected_exe_stat.st_dev, expected_exe_stat.st_ino)
        # Reject PID reuse during inspection: Linux /proc stat field 22 (starttime).
        end = (path / "stat").read_text()
        start_id = start.rsplit(")", 1)[1].split()[19]
        end_id = end.rsplit(")", 1)[1].split()[19]
        if start_id != end_id:
            return {"sample": "INCONCLUSIVE_PID_REUSED", "policy_flags": {}}
        if not has_script or not has_interpreter or not same_executable_inode or real_eff_uid != "0":
            return {"sample": "BLOCKED_EXECUTABLE_OR_CREDENTIAL_MISMATCH", "policy_flags": status,
                    "script_match": bool(has_script), "interpreter_argv_match": bool(has_interpreter),
                    "interpreter_inode_match": bool(same_executable_inode), "root_euid": real_eff_uid == "0"}
        return {"sample": "VALID_RUNNING_LEGACY_PROCESS", "policy_flags": status,
                "script_match": True, "interpreter_argv_match": True,
                "interpreter_inode_match": True, "root_euid": True}
    except (OSError, IndexError, ValueError):
        return out


def collect(seconds: int, interval: float = 1.0) -> dict:
    report: dict = {unit: {"best": {"sample": "INCONCLUSIVE_NO_RUNNING_PROCESS",
                                   "policy_flags": {}}, "observations": 0}
                    for unit in SERVICE_SPECS}
    until = time.monotonic() + seconds
    while True:
        for unit, spec in SERVICE_SPECS.items():
            meta = show(unit, "MainPID", "User", "ExecStart", "ActiveState")
            if meta is None:
                row = {"sample": "BLOCKED_SYSTEMD_METADATA", "policy_flags": {}}
            elif meta.get("User") != "root":
                row = {"sample": "BLOCKED_SYSTEMD_NOT_ROOT", "policy_flags": {}}
            elif str(spec["script"]) not in meta.get("ExecStart", "") or str(spec["interpreter"]) not in meta.get("ExecStart", ""):
                row = {"sample": "BLOCKED_SYSTEMD_UNIT_DRIFT", "policy_flags": {}}
            else:
                pidtext = meta.get("MainPID", "0")
                row = status_for_pid(int(pidtext), spec) if pidtext.isdecimal() else {
                    "sample": "INCONCLUSIVE_INVALID_PID", "policy_flags": {}}
            report[unit]["observations"] += 1
            # Never let a later "not running" overwrite a successful sample.
            priority = {"INCONCLUSIVE_NO_RUNNING_PROCESS": 0,
                        "INCONCLUSIVE_PROCESS_UNREADABLE": 1,
                        "VALID_RUNNING_LEGACY_PROCESS": 2}
            before = report[unit]["best"]
            if priority.get(row["sample"], 3) >= priority.get(before["sample"], 0):
                report[unit]["best"] = row
        if time.monotonic() >= until:
            break
        time.sleep(min(interval, max(0, until - time.monotonic())))
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=55)
    args = parser.parse_args()
    if os.geteuid() != 0:
        print(json.dumps({"verdict": "BLOCKED_ROOT_REQUIRED",
                          "cutover_authorized": False}))
        return 40
    if not 1 <= args.seconds <= 90:
        print(json.dumps({"verdict": "BLOCKED_INVALID_SAMPLING_WINDOW",
                          "cutover_authorized": False}))
        return 41
    try:
        prov = dict(row.split("=", 1) for row in
                    (RELEASE / "source_provenance.txt").read_text().splitlines() if "=" in row)
        trust = (prov.get("SHA") == SHA and prov.get("ACTIVATED") == "NO"
                 and RELEASE.stat().st_uid == 0)
    except OSError:
        trust = False
    evidence = collect(args.seconds) if trust else {}
    # Classify applicable flags for their actual service, never demand
    # Signal Dev FAST admission flags from Unified BS.
    runtime = {}
    for unit, spec in SERVICE_SPECS.items():
        item = evidence.get(unit, {"best": {"sample": "BLOCKED_SOURCE_PROVENANCE",
                                          "policy_flags": {}}, "observations": 0})
        record = item["best"]
        runtime[unit] = {
            "sample": record["sample"],
            "samples_taken": item["observations"],
            "required_policy": ("SIGNAL_DEV_FAST_PAPER" if spec["expected"]
                                else "UNIFIED_BS_NO_DIRECT_FAST_PAPER_FLAGS"),
            "key_checks": record.get("policy_flags", {}),
            "process_identity": {k: record[k] for k in
                                 ("script_match", "interpreter_argv_match",
                                  "interpreter_inode_match", "root_euid") if k in record},
        }
    report = {
        "model": "SPOT_S8_RUNTIME_ENTRYPOINT_PER_SERVICE_READONLY_V2",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_sha": SHA, "trusted_source_provenance": trust,
        "sample_window_seconds": args.seconds, "runtime": runtime,
        "declared_env_only": "ATTESTED_SEPARATELY",
        "transitive_exchange_live_order_capability": "NOT_ATTESTED",
        "protected_periodic_micro": "NOT_ATTESTED",
        "new_natural_request_to_ready_to_paper": "NOT_ATTESTED",
        "rollback_cutover": "NOT_ATTESTED",
        "cutover_authorized": False,
        "verdict": "BLOCKED_NO_S8_PAPER_CUTOVER",
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
