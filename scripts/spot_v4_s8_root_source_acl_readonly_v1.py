#!/usr/bin/env python3
"""S8R-4H: read-only ACL and immutable-release trust preflight.

Run as the nonroot operations identity, never as root. This inspects source
paths, Linux ACL metadata and systemd declarations. It does not create a new
release, change permissions, restart a unit, read .env contents, or trade.
Exit is ALWAYS 4: this output cannot authorize S8 cutover.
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

CURRENT_APP = Path("/home/coin_screener_v4_0_0_rc1_1/app")
ENTRYPOINTS = {
    "spot-v4-unified-bs-v1.service": "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "spot-v4-canonical-signal-dev-paper-v1.service": "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
}
IMPORT_ROOTS = ("scripts", "screener_v33")


def _getfacl(path: Path) -> tuple[dict[str, Any], bool]:
    try:
        p = subprocess.run(
            ["getfacl", "-cp", str(path)], capture_output=True, text=True,
            timeout=8, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"acl_status": "UNAVAILABLE"}, False
    if p.returncode:
        return {"acl_status": "UNAVAILABLE"}, False
    entries = [line.strip() for line in p.stdout.splitlines()
               if line.strip() and not line.startswith("#")]
    named_users: set[str] = set()
    default_named_users: set[str] = set()
    named_effective_writers: set[str] = set()
    for line in entries:
        # Effective mask comments in getfacl may restrict rwx; parse the
        # explicit #effective field rather than trusting the raw nominal rwx.
        line_without_effective, sep, effective = line.partition("#effective:")
        cols = line_without_effective.strip().split(":")
        if len(cols) < 3:
            continue
        is_default = cols[0] == "default"
        if is_default:
            cols = cols[1:]
        if len(cols) < 3 or cols[0] != "user" or not cols[1]:
            continue
        principal, declared = cols[1], cols[2]
        if is_default:
            default_named_users.add(principal)
        else:
            named_users.add(principal)
            permitted = effective.strip() if sep else declared
            if "w" in permitted:
                named_effective_writers.add(principal)
    return {
        "acl_status": "READ",
        "named_acl_users": sorted(named_users),
        "named_effective_writers": sorted(named_effective_writers),
        "default_acl_users": sorted(default_named_users),
        "has_nonroot_acl_write": bool(named_effective_writers),
        "has_default_named_acl": bool(default_named_users),
    }, True


def _metadata(p: Path, audit_uid: int) -> dict[str, Any]:
    try:
        st = p.lstat()
        resolved = p.resolve(strict=True)
        parent = p.parent.stat()
    except OSError:
        return {"status": "UNKNOWN", "effective_auditor_write": None}
    mode = stat.S_IMODE(st.st_mode)
    parent_can_replace = (
        bool(os.access(p.parent, os.W_OK | os.X_OK))
        and (not bool(parent.st_mode & stat.S_ISVTX)
             or parent.st_uid == audit_uid or st.st_uid == audit_uid)
    )
    acl, ok = _getfacl(p)
    return {
        "status": "READ" if ok else "ACL_UNAVAILABLE",
        "owner_uid": st.st_uid, "owner_gid": st.st_gid,
        "mode": oct(mode), "is_symlink": stat.S_ISLNK(st.st_mode),
        "resolved_path_matches": resolved == p.absolute(),
        "effective_auditor_write": bool(os.access(p, os.W_OK)),
        "parent_replaceable": parent_can_replace,
        "group_or_other_write": bool(mode & 0o022),
        "acl": acl,
    }


def _unit(unit: str) -> dict[str, str]:
    names = [
        "LoadState", "User", "WorkingDirectory", "ExecStart", "ProtectSystem",
        "ProtectHome", "ReadOnlyPaths", "ReadWritePaths", "NoNewPrivileges",
    ]
    cmd = ["systemctl", "show", unit, "--no-pager"]
    for key in names:
        cmd.extend(("-p", key))
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if proc.returncode:
        return {}
    raw = dict(line.split("=", 1) for line in proc.stdout.splitlines()
               if "=" in line)
    return {name: raw.get(name, "") for name in names if name != "ExecStart"} | {
        "execstart_present": str(bool(raw.get("ExecStart"))).lower()
    }


def inspect(app: Path = CURRENT_APP) -> dict[str, Any]:
    app = app.resolve()
    auditor_uid = os.geteuid()
    paths: dict[str, Any] = {}
    for item in (
        app, app / "scripts", app / "screener_v33",
        app / "screener_v33" / "spot_v4",
        *(app / rel for rel in ENTRYPOINTS.values()),
    ):
        paths[str(item.relative_to(app)) if item != app else "."] = _metadata(item, auditor_uid)
    units = {unit: _unit(unit) for unit in ENTRYPOINTS}
    counts: Counter[str] = Counter()
    for folder in IMPORT_ROOTS:
        directory = app / folder
        if not directory.is_dir():
            counts["missing_import_root"] += 1
            continue
        try:
            for p in directory.rglob("*.py"):
                counts["python_sources_seen"] += 1
                try:
                    st = p.lstat()
                except OSError:
                    counts["source_stat_unknown"] += 1
                    continue
                if st.st_uid != 0:
                    counts["python_sources_not_owned_by_root"] += 1
                if os.access(p, os.W_OK):
                    counts["python_sources_writable_by_auditor"] += 1
        except OSError:
            counts["source_walk_unknown"] += 1
    blockers = [
        "NOT_GIT_EXACT_SHA_RUNTIME_RELEASE",
        "CUTOVER_OPERATOR_AUTHORIZATION_REQUIRED",
    ]
    if auditor_uid == 0:
        blockers.append("NONROOT_AUDITOR_REQUIRED")
    if any(units[u].get("User") != "root" or units[u].get("LoadState") != "loaded"
           for u in units):
        blockers.append("SERVICE_IDENTITY_UNVERIFIED")
    if any(units[u].get("ProtectSystem") != "strict" for u in units):
        blockers.append("SYSTEMD_STRICT_FILESYSTEM_ISOLATION_NOT_VERIFIED")
    if any(
        x.get("status") != "READ"
        or x.get("owner_uid") != 0
        or x.get("is_symlink")
        or x.get("effective_auditor_write")
        or x.get("parent_replaceable")
        or x.get("group_or_other_write")
        or x.get("acl", {}).get("has_nonroot_acl_write")
        or x.get("acl", {}).get("has_default_named_acl")
        for x in paths.values()
    ):
        blockers.append("CODE_AND_PARENT_ACL_TRUST_NOT_SATISFIED")
    if (counts["python_sources_writable_by_auditor"]
            or counts["python_sources_not_owned_by_root"]
            or counts["missing_import_root"]
            or counts["source_stat_unknown"]
            or counts["source_walk_unknown"]):
        blockers.append("PYTHON_IMPORT_TREE_TRUST_NOT_SATISFIED")
    return {
        "model": "SPOT_V4_S8_ROOT_SOURCE_ACL_PREFLIGHT_READONLY_V1",
        "evaluated_at": datetime.now(UTC).isoformat(),
        "audit_identity_uid": auditor_uid,
        "app_root": str(app),
        "path_metadata": paths,
        "systemd_metadata": units,
        "source_tree_counts": dict(sorted(counts.items())),
        "blockers": blockers,
        "verdict": "BLOCKED_NO_DEPLOY_ACL_AND_SOURCE_TRUST",
        "release_stage": "DESIGN_ONLY_NOT_INSTALLED",
        "deploy_approved": False, "calls_exchange": False,
        "modifies_acl": False, "modifies_runtime": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=CURRENT_APP)
    args = parser.parse_args()
    try:
        report = inspect(args.app_root)
    except Exception as exc:
        report = {
            "verdict": "BLOCKED_NO_DEPLOY_ACL_AND_SOURCE_TRUST",
            "blockers": ["AUDIT_ERROR_" + type(exc).__name__],
            "deploy_approved": False, "modifies_runtime": False,
        }
    print(json.dumps(report, sort_keys=True, indent=2))
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
