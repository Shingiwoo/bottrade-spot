#!/usr/bin/env python3
"""S8 read-only network/order-capability preflight. ALWAYS fail closed / NO CUTOVER.

This checks *OS* capabilities, not merely PAPER/LIVE env strings. It does not
start services, access API keys, make HTTP calls, write files or change units.
"""
from __future__ import annotations

from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Mapping

SOURCE_SHA = "3c4c972a3516df3ab2fba915e740165b1c2e3cd9"
BASE = Path("/opt/bottrade-spot/releases")
RELEASE = BASE / SOURCE_SHA
APP = RELEASE / "app"
PYTHON = RELEASE / "venv/bin/python"
SERVICES = (
    "spot-v4-canonical-signal-dev-paper-v1.service",
    "spot-v4-unified-bs-v1.service",
)
TIMERS = (
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-unified-bs-v1.timer",
)
# These values describe an OFFLINE-ISOLATED process: no direct external data.
# They are not a deployable trading solution without a separately audited
# public-market data and Telegram broker.
POLICY = {
    "NoNewPrivileges": "yes",
    "PrivateNetwork": "yes",
    "IPAddressDeny": "any",
    "RestrictAddressFamilies": "AF_UNIX",
    "ProtectSystem": "strict",
    "ProtectHome": "yes",
    "PrivateDevices": "yes",
    "RestrictNamespaces": "yes",
    "PrivateTmp": "yes",
    "ProtectProc": "invisible",
    "ProcSubset": "pid",
}
READ_PROPS = tuple(POLICY) + (
    "LoadState", "User", "WorkingDirectory", "ExecStart",
    "EnvironmentFiles", "LoadCredential", "SupplementaryGroups",
    "AmbientCapabilities", "CapabilityBoundingSet", "ActiveState",
    "FragmentPath", "DropInPaths",
)

# Selected ledger/state domains. A complete snapshot needs an explicit
# frozen state/ledger transaction; metadata read on active writers is NOT it.
RUNTIME = Path("/home/coin_screener_v4_0_0_rc1_1")
STATE_PATHS = (
    RUNTIME / "research/spot_v4_signal_dev_paper_v1",
    RUNTIME / "research/spot_v4_canonical_bs_plan_ready_v1",
    RUNTIME / "research/spot_v4_fast_strength_ingress_v1",
    RUNTIME / "research/spot_v4_sonar_entry_decision_v1",
    RUNTIME / "research/spot_v4_micro_sonar_observer_v1",
    Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1"),
)


def systemd_show(unit: str) -> dict[str, str] | None:
    cmd = ["systemctl", "show", unit, "--no-pager"]
    for key in READ_PROPS:
        cmd += ["-p", key]
    try:
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if cp.returncode:
            return None
        return dict(line.split("=", 1) for line in cp.stdout.splitlines()
                    if "=" in line)
    except (OSError, subprocess.TimeoutExpired):
        return None


def assess_os_boundary(fields: Mapping[str, str]) -> dict[str, object]:
    checks = {key: ("MATCH" if fields.get(key, "").strip() == required else "MISMATCH_OR_ABSENT")
              for key, required in POLICY.items()}
    # Capability lists must be *empty*, not negated or unknown.
    checks["CapabilityBoundingSet"] = (
        "MATCH" if fields.get("CapabilityBoundingSet") == "" else "MISMATCH_OR_ABSENT"
    )
    checks["AmbientCapabilities"] = (
        "MATCH" if fields.get("AmbientCapabilities") == "" else "MISMATCH_OR_ABSENT"
    )
    # Root and inherited credential files defeat a file-capability boundary,
    # even with a scrubbed child environment.
    checks["User"] = ("MATCH" if fields.get("User") in
                      ("spotv4paper", "spotv4bs") else "MISMATCH_OR_ABSENT")
    checks["EnvironmentFiles"] = (
        "MATCH" if fields.get("EnvironmentFiles") == "" else "MISMATCH_OR_ABSENT"
    )
    checks["LoadCredential"] = (
        "MATCH" if fields.get("LoadCredential") == "" else "MISMATCH_OR_ABSENT"
    )
    checks["SupplementaryGroups"] = (
        "MATCH" if fields.get("SupplementaryGroups") == "" else "MISMATCH_OR_ABSENT"
    )
    isolated = all(x == "MATCH" for x in checks.values())
    return {
        "checks": checks,
        "os_direct_inet_isolated": isolated,
        "network_effect": (
            "ALL_DIRECT_INET_BLOCKED_MARKET_DATA_AND_TELEGRAM_ALSO_UNAVAILABLE"
            if isolated else "DIRECT_NETWORK_ORDER_CAPABILITY_NOT_RESTRICTED"),
        "external_unix_broker_safety": "NOT_ATTESTED",
        "transitive_signed_order_capability": "NOT_ATTESTED",
    }


def manifest_paths(fields_by_unit: dict[str, dict[str, str]]) -> dict[str, object]:
    all_files = []
    errors = []
    for unit, fields in fields_by_unit.items():
        fragment = fields.get("FragmentPath", "")
        if not fragment.startswith("/etc/systemd/system/"):
            errors.append("UNEXPECTED_UNIT_FRAGMENT:" + unit)
        else:
            all_files.append(fragment)
        drops = fields.get("DropInPaths", "").split()
        all_files.extend(drops)
    # Snapshot metadata only; no secrets in output, no symlink traversal.
    records: list[dict] = []
    for raw in sorted(set(all_files)):
        p = Path(raw)
        try:
            s = p.lstat()
            if not p.is_file() or p.is_symlink() or s.st_uid != 0:
                errors.append("UNTRUSTED_UNIT_FILE:" + p.name)
                continue
            records.append({
                "path": str(p), "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "owner_uid": s.st_uid, "mode": oct(s.st_mode & 0o777),
            })
        except OSError:
            errors.append("UNREADABLE_UNIT_FILE:" + p.name)
    state = []
    for p in STATE_PATHS:
        try:
            s = p.lstat()
            if not p.is_dir() or p.is_symlink():
                errors.append("STATE_ROOT_INVALID:" + p.name)
                continue
            # Do not recursively hash active ledgers; this is a pre-snapshot
            # inventory only. No false claim of atomic backup.
            files = list(p.iterdir())
            state.append({
                "path": str(p), "owner_uid": s.st_uid,
                "entries": len(files),
                "regular_file_names": sorted(x.name for x in files
                                              if x.is_file() and not x.is_symlink()),
                "frozen_snapshot": False,
            })
        except OSError:
            errors.append("STATE_ROOT_INACCESSIBLE:" + p.name)
    return {
        "unit_files": records, "state_roots": state,
        "errors": errors,
        "consistent_atomic_snapshot": False,
        "rollback_restoration_tested": False,
        "required_freeze": "STOP_TIMERS_DRAIN_JOBS_BACKUP_UNIT_TIMER_SOURCE_STATE_LEDGER_AND_RESTORE_IN_REVERSE_ORDER",
    }


def run() -> dict[str, object]:
    units = {n: systemd_show(n) for n in (*SERVICES, *TIMERS)}
    errors = ["UNREADABLE_SYSTEMD_UNIT:" + n for n, fields in units.items() if fields is None]
    for name in TIMERS:
        fields = units.get(name) or {}
        if fields.get("ActiveState") != "active":
            errors.append("LEGACY_TIMER_NOT_ACTIVE:" + name)
    safety = {}
    for name in SERVICES:
        fields = units.get(name) or {}
        assessment = assess_os_boundary(fields)
        if fields.get("LoadState") != "loaded":
            errors.append("SERVICE_NOT_LOADED:" + name)
        expected_py = str(PYTHON)
        expected_script = str(APP / "scripts" / (
            "spot_v4_canonical_signal_dev_paper_v1.py"
            if "canonical-signal" in name else
            "spot_v4_strategy_matrix_shadow_v1.py"
        ))
        # Exact source/interpreter binding; legacy never counts as installed.
        new_exec = fields.get("ExecStart", "")
        assessment["exact_candidate_exec"] = (
            expected_py in new_exec and expected_script in new_exec)
        assessment["candidate_user"] = fields.get("User") or "UNVERIFIED"
        if not assessment["exact_candidate_exec"]:
            errors.append("CANDIDATE_EXEC_NOT_INSTALLED:" + name)
        if not assessment["os_direct_inet_isolated"]:
            errors.append("OS_ORDER_NETWORK_BLOCK_MISSING:" + name)
        safety[name] = assessment
    installed = False
    try:
        prov = dict(l.split("=", 1) for l in
                    (RELEASE / "source_provenance.txt").read_text().splitlines()
                    if "=" in l)
        installed = (prov.get("SHA") == SOURCE_SHA and APP.is_dir()
                     and PYTHON.is_file()
                     and RELEASE.stat().st_uid == 0)
    except OSError:
        pass
    if not installed:
        errors.append("EXACT_NEW_RELEASE_NOT_INSTALLED")
    rollback = manifest_paths({n: v or {} for n, v in units.items()})
    if rollback["errors"]:
        errors.append("ROLLBACK_INVENTORY_INCOMPLETE")
    return {
        "model": "S8_OS_LIVE_ORDER_BOUNDARY_AND_ROLLBACK_READONLY_V1",
        "utc": datetime.now(UTC).isoformat(),
        "candidate_source_sha": SOURCE_SHA,
        "exact_candidate_root_release_installed": installed,
        "root_invoked": os.geteuid() == 0,
        "service_security": safety,
        "rollback_inventory": rollback,
        "live_order_hard_block": "NOT_ATTESTED",
        "market_data_network_broker": "NOT_PROVISIONED_OR_ATTESTED",
        "new_natural_sonar_to_paper": "NOT_ATTESTED",
        "cutover_authorized": False,
        "blockers": sorted(set(errors)),
        "verdict": "BLOCKED_NO_S8_PAPER_CUTOVER",
    }


def main() -> int:
    if os.geteuid() != 0:
        print(json.dumps({"cutover_authorized": False,
                          "verdict": "BLOCKED_ROOT_REQUIRED"}, sort_keys=True))
        return 40
    # JSON only; no environment values or API secrets are accessed or logged.
    print(json.dumps(run(), indent=2, sort_keys=True))
    return 4  # Explicit negative approval even if isolated.


if __name__ == "__main__":
    sys.exit(main())
