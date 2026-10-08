#!/usr/bin/env python3
"""Read-only S8R-4G audit of privileged service source-path trust boundaries.

Must be executed as a non-root account with the same effective access as
SentinelX operator tooling. Reports metadata only, never edits owners, ACLs,
modes, services, env, or source. Never authorizes deployment.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import stat
import subprocess
from typing import Any

DEFAULT_APP = Path("/home/coin_screener_v4_0_0_rc1_1/app")
UNITS = {
    "spot-v4-unified-bs-v1.service": "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "spot-v4-canonical-signal-dev-paper-v1.service": "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
}
DIRECTORY_SCOPE = ("scripts", "screener_v33")


def _service_user(unit: str) -> str | None:
    try:
        proc = subprocess.run(
            ["systemctl", "show", unit, "--no-pager", "-p", "User", "-p", "LoadState"],
            capture_output=True, text=True, timeout=12, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode:
        return None
    vals = dict(line.split("=", 1) for line in proc.stdout.splitlines() if "=" in line)
    if vals.get("LoadState") != "loaded":
        return None
    return vals.get("User") or None


def _info(p: Path, uid: int) -> dict[str, Any]:
    try:
        st = p.stat()
    except OSError:
        return {"accessible": False, "status": "UNKNOWN"}
    mode = stat.S_IMODE(st.st_mode)
    # Linux directory W+X permits unlink/rename/replacement of a child even
    # when the child file itself is readonly. A sticky directory restricts
    # deletion for nonowners; fail closed when ownership is unclear.
    try:
        parent_stat = p.parent.stat()
        parent_replace = (
            os.access(p.parent, os.W_OK | os.X_OK)
            and (
                not bool(parent_stat.st_mode & stat.S_ISVTX)
                or st.st_uid == uid
                or parent_stat.st_uid == uid
            )
        )
    except OSError:
        parent_replace = None
    return {
        "accessible": True,
        "status": "OBSERVED",
        "parent_replaceable_by_auditor": parent_replace,
        "owner_uid": st.st_uid,
        "owner_gid": st.st_gid,
        "mode": oct(mode),
        "auditor_uid": uid,
        "auditor_can_write": bool(os.access(p, os.W_OK)),
        "group_or_other_writable": bool(mode & 0o022),
        "symlink": p.is_symlink(),
        "regular_file": stat.S_ISREG(st.st_mode),
    }


def inspect(app: Path = DEFAULT_APP) -> dict[str, Any]:
    uid = os.geteuid()
    app = app.resolve()
    units: dict[str, dict[str, Any]] = {}
    writable_privileged_entrypoint = False
    replaceable_privileged_entrypoint = False
    unknown_services = False
    for unit, rel in UNITS.items():
        service_user = _service_user(unit)
        metadata = _info(app / rel, uid)
        if service_user != "root":
            unknown_services = True
        if uid != 0 and service_user == "root":
            if metadata.get("auditor_can_write"):
                writable_privileged_entrypoint = True
            if metadata.get("parent_replaceable_by_auditor"):
                replaceable_privileged_entrypoint = True
        units[unit] = {
            "service_user": service_user or "UNVERIFIED",
            "entrypoint": rel,
            "entrypoint_metadata": metadata,
            "trust_boundary": (
                "ROOT_EXECUTES_NONROOT_WRITABLE_SOURCE"
                if uid != 0 and service_user == "root"
                and (
                    metadata.get("auditor_can_write")
                    or metadata.get("parent_replaceable_by_auditor")
                )
                else "NOT_CLEARED_BY_THIS_CHECK"
            ),
        }

    counts: Counter[str] = Counter()
    evidence: list[dict[str, Any]] = []
    for sub in DIRECTORY_SCOPE:
        base = app / sub
        if not base.is_dir():
            counts["missing_scanned_directory"] += 1
            continue
        for path in base.rglob("*.py"):
            rel = str(path.relative_to(app))
            info = _info(path, uid)
            counts["python_files_observed"] += 1
            if not info.get("accessible"):
                counts["unreadable_or_unstatable"] += 1
                continue
            if info.get("owner_uid") == uid:
                counts["owned_by_auditor_uid"] += 1
            if info.get("auditor_can_write"):
                counts["writable_by_auditor"] += 1
                if len(evidence) < 12:
                    evidence.append({
                        "file": rel,
                        "owner_uid": info["owner_uid"],
                        "mode": info["mode"],
                    })
            if info.get("group_or_other_writable"):
                counts["group_or_other_writable_mode"] += 1

    root_meta = _info(app, uid)
    script_meta = _info(app / "scripts", uid)
    # Must not produce a green badge: a nonroot writable code path executed
    # by root is a deployment blocker. Running as root would invalidate
    # auditor_can_write as an independent access test, so fail closed.
    blockers = ["CUTOVER_AND_LIVE_ORDERS_NOT_AUTHORIZED"]
    if uid == 0:
        blockers.append("NONROOT_AUDITOR_REQUIRED_FOR_WRITE_ACCESS_PROVENANCE")
    if unknown_services:
        blockers.append("UNIT_SERVICE_IDENTITY_NOT_VERIFIED")
    if writable_privileged_entrypoint:
        blockers.append("ROOT_ENTRYPOINT_WRITABLE_BY_NONROOT_AUDITOR")
    if replaceable_privileged_entrypoint:
        blockers.append("ROOT_ENTRYPOINT_REPLACEABLE_THROUGH_NONROOT_WRITABLE_PARENT")
    if counts["writable_by_auditor"]:
        blockers.append("TRANSITIVE_SOURCE_TREE_WRITABLE_BY_NONROOT_AUDITOR")
    if script_meta.get("auditor_can_write"):
        blockers.append("SCRIPTS_DIRECTORY_WRITABLE_BY_NONROOT_AUDITOR")
    if counts["missing_scanned_directory"] or counts["unreadable_or_unstatable"]:
        blockers.append("SOURCE_SCOPE_INCOMPLETE")
    return {
        "model": "SPOT_V4_S8_RUNTIME_CODE_TRUST_BOUNDARY_READONLY_V1",
        "evaluated_at": datetime.now(UTC).isoformat(),
        "app_root": str(app),
        "auditor_uid": uid,
        "root_services": units,
        "runtime_root_metadata": root_meta,
        "scripts_directory_metadata": script_meta,
        "source_code_counts": dict(sorted(counts.items())),
        "writable_file_examples": evidence,
        "blockers": blockers,
        "verdict": "BLOCKED_RUNTIME_CODE_TRUST_BOUNDARY_NO_DEPLOY",
        "order_capability": "NOT_ATTESTED",
        "deployment_acceptance": "NOT_AUTHORIZED",
        "mutates_runtime": False,
        "calls_exchange": False,
        "modifies_permissions": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=DEFAULT_APP)
    args = parser.parse_args()
    try:
        report = inspect(args.app_root)
    except Exception as exc:
        report = {
            "verdict": "BLOCKED_RUNTIME_CODE_TRUST_BOUNDARY_NO_DEPLOY",
            "deployment_acceptance": "NOT_AUTHORIZED",
            "blockers": ["AUDIT_ERROR_" + type(exc).__name__],
            "mutates_runtime": False,
        }
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
