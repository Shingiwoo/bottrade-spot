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


# Transitive import targets: Python .py and sourceless bytecode, native
# extensions, .pth import hooks, and shell wrappers. Site-packages and the
# interpreter remain a SEPARATE mandatory proof, not covered by this walk.
_EXECUTABLE_SUFFIXES = (".py", ".pyc", ".pth", ".sh", ".so")


def _import_tree_trust(app: Path, audit_uid: int) -> dict[str, Any]:
    """Read-only, fail-closed audit of every nested source/import path.

    Directory W+X can replace a read-only imported child. Neither the owner
    of the child alone nor its own write bit establishes safe root execution.
    Symlink directories are deliberately not followed; they are unsafe.
    """
    counts: Counter[str] = Counter()
    unsafe_examples: list[str] = []

    def mark(path: Path, *, directory: bool) -> None:
        counts["inspected_directories" if directory else "inspected_import_targets"] += 1
        info = _metadata(path, audit_uid)
        acl = info.get("acl") or {}
        bad = (
            info.get("status") != "READ"
            or info.get("owner_uid") != 0
            or info.get("is_symlink") is not False
            or info.get("resolved_path_matches") is not True
            or info.get("effective_auditor_write") is not False
            or info.get("parent_replaceable") is not False
            or info.get("group_or_other_write") is not False
            or acl.get("acl_status") != "READ"
            or acl.get("has_nonroot_acl_write") is not False
            or acl.get("has_default_named_acl") is not False
        )
        if bad:
            counts["unsafe_or_unverified_import_paths"] += 1
            if len(unsafe_examples) < 8:
                unsafe_examples.append(str(path.relative_to(app)))

    def on_error(_):
        counts["unreadable_import_tree_directories"] += 1

    for folder in IMPORT_ROOTS:
        base = app / folder
        if not base.is_dir() or base.is_symlink():
            counts["missing_or_symlink_import_roots"] += 1
            continue
        for dirname, dirs, files in os.walk(base, topdown=True, followlinks=False, onerror=on_error):
            current = Path(dirname)
            mark(current, directory=True)
            # os.walk lists symlink directories without visiting their content.
            # Explicitly fail closed rather than quietly omitting an import.
            for name in dirs:
                child = current / name
                if child.is_symlink():
                    mark(child, directory=True)
            for name in files:
                child = current / name
                if child.suffix in _EXECUTABLE_SUFFIXES or child.is_symlink():
                    mark(child, directory=False)
    return {
        "counts": dict(sorted(counts.items())),
        "unsafe_examples_relative": unsafe_examples,
        "source_import_tree_trusted": (
            counts["inspected_directories"] > 0
            and counts["inspected_import_targets"] > 0
            and not counts["missing_or_symlink_import_roots"]
            and not counts["unreadable_import_tree_directories"]
            and not counts["unsafe_or_unverified_import_paths"]
        ),
        "interpreter_and_site_packages_attested": False,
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
    declared_app = Path(app).absolute()
    # Do not normalize away symlinked user input and then audit only its
    # resolved target. Any rewritable symlink ancestor can redirect root code.
    declared_app_symlink = any(
        part.is_symlink() for part in (declared_app, *declared_app.parents)
    )
    app = declared_app.resolve()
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
    transitive = _import_tree_trust(app, auditor_uid)
    blockers = [
        "NOT_GIT_EXACT_SHA_RUNTIME_RELEASE",
        "CUTOVER_OPERATOR_AUTHORIZATION_REQUIRED",
    ]
    if declared_app_symlink:
        blockers.append("DECLARED_RUNTIME_APP_PATH_CONTAINS_SYMLINK")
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
    if not transitive["source_import_tree_trusted"]:
        blockers.append("TRANSITIVE_IMPORT_TREE_ACL_OR_REPLACE_TRUST_NOT_SATISFIED")
    blockers.append("INTERPRETER_SITE_PACKAGES_AND_TRANSITIVE_IMPORTS_NOT_ATTESTED")
    return {
        "model": "SPOT_V4_S8_ROOT_SOURCE_ACL_PREFLIGHT_READONLY_V1",
        "evaluated_at": datetime.now(UTC).isoformat(),
        "audit_identity_uid": auditor_uid,
        "app_root": str(app),
        "declared_app_path_symlink_detected": declared_app_symlink,
        "path_metadata": paths,
        "systemd_metadata": units,
        "source_tree_counts": dict(sorted(counts.items())),
        "transitive_import_tree": transitive,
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
