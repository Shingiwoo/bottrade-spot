"""S8R-4N Plan3: root Python interpreter and dependencies *read-only* audit.

DO NOT import application modules or run the target interpreter/observer.
This is a bounded inventory under the current nonroot auditor UID, not root
attestation or an authorization to run/deploy S8. Never inspect env secrets.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import stat
import subprocess
from typing import Any

RUNTIME = Path("/home/coin_screener_v4_0_0_rc1_1")
VENV = RUNTIME / ".venv"
PYTHON = VENV / "bin/python"
UNITS = (
    Path("/etc/systemd/system/spot-v4-unified-bs-v1.service"),
    Path("/etc/systemd/system/spot-v4-canonical-signal-dev-paper-v1.service"),
)
SAFE_UNIT_KEYS = frozenset({
    "User", "Group", "ExecStart", "WorkingDirectory", "EnvironmentFile",
    "ProtectSystem", "ProtectHome", "NoNewPrivileges", "ReadOnlyPaths",
    "ReadWritePaths",
})
STARTUP_HOOK_NAMES = {"sitecustomize.py", "usercustomize.py"}
HOOK_SUFFIXES = (".pth", ".egg-link")


def _acl(path: Path) -> dict[str, Any]:
    """Selected paths only; named/default nonroot write or absent ACL utility."""
    try:
        p = subprocess.run(["getfacl", "-cp", str(path)], capture_output=True,
                           text=True, timeout=4, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"verified": False, "nonroot_write_grant": None}
    if p.returncode:
        return {"verified": False, "nonroot_write_grant": None}
    entries = [line.strip() for line in p.stdout.splitlines() if line and not line.startswith("#")]
    # A named user or group with w in its grant is conservatively dangerous.
    grants = [line for line in entries if re.match(
        r"^(default:)?(?:user|group):[^:]+:[r-][w-][x-](?:\\s|$)", line
    ) and ":w" not in line]  # availability of group names does not imply danger alone
    unsafe = any(
        bool(re.match(r"^(default:)?(?:user|group):[^:]+:[rw-]{2}[x-]", line))
        and line.split(":")[-1][:2].endswith("w")
        for line in entries
        if line.startswith(("user:", "group:", "default:user:", "default:group:"))
    )
    return {"verified": True, "nonroot_write_grant": unsafe,
            "named_entry_count": sum(bool(re.match(r"^(default:)?(?:user|group):[^:]+:", e)) for e in entries)}


def _path(path: Path, *, include_acl: bool = True) -> dict[str, Any]:
    try:
        item = path.lstat()
    except OSError:
        return {"path": str(path), "available": False}
    mode = stat.S_IMODE(item.st_mode)
    out: dict[str, Any] = {
        "path": str(path), "available": True, "owner_uid": item.st_uid,
        "mode": oct(mode), "symlink": stat.S_ISLNK(item.st_mode),
        "auditor_writable": os.access(path, os.W_OK),
        "group_other_write_mode": bool(mode & 0o022),
    }
    if out["symlink"]:
        out["resolved_path"] = str(path.resolve(strict=False))
    if include_acl:
        out["acl"] = _acl(path)
    return out


def _ancestor_checks(paths: list[Path]) -> tuple[list[dict[str, Any]], list[str]]:
    seen: set[Path] = set()
    records: list[dict[str, Any]] = []
    blockers: set[str] = set()
    for path in paths:
        # Even root-controlled leaves are replaceable through a writable parent.
        for candidate in [*reversed(path.parents), path]:
            if candidate in seen:
                continue
            seen.add(candidate)
            meta = _path(candidate)
            records.append(meta)
            if not meta.get("available"):
                blockers.add("TRUSTED_PATH_UNAVAILABLE")
            elif (meta["auditor_writable"] or meta["group_other_write_mode"]):
                blockers.add("TRUSTED_PATH_NONROOT_WRITE_POSSIBLE")
            if not meta.get("acl", {}).get("verified"):
                blockers.add("TRUSTED_PATH_ACL_INCONCLUSIVE")
            elif meta["acl"]["nonroot_write_grant"]:
                blockers.add("TRUSTED_PATH_NAMED_ACL_WRITE")
            if meta.get("symlink") and candidate != PYTHON:
                blockers.add("TRUSTED_PATH_UNEXPECTED_SYMLINK")
    return records, sorted(blockers)


def _unit(unit: Path, expected_python: Path) -> dict[str, Any]:
    record: dict[str, Any] = {"unit": str(unit), "available": False,
                              "environment_file_paths_only": []}
    try:
        lines = unit.read_text(encoding="utf-8").splitlines()
    except OSError:
        return record
    directives: dict[str, list[str]] = {}
    for raw in lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith(("#", ";")) or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        if key in SAFE_UNIT_KEYS:
            directives.setdefault(key, []).append(value.strip())
    starts = directives.get("ExecStart", [])
    record.update({
        "available": True, "user": directives.get("User", ["UNKNOWN"])[-1],
        "start_interpreter_match": len(starts) == 1 and starts[0].startswith(str(expected_python) + " "),
        "exec_start_count": len(starts),
        "environment_file_paths_only": directives.get("EnvironmentFile", []),
        "uses_environment_files": bool(directives.get("EnvironmentFile")),
        "no_new_privileges": directives.get("NoNewPrivileges", []),
    })
    return record


def _site_tree(site: Path, *, max_entries: int = 12000) -> dict[str, Any]:
    report: dict[str, Any] = {"root": str(site), "entries": 0,
        "symlinks": 0, "auditor_writable": 0, "mode_writable": 0,
        "startup_hooks": [], "scan_complete": False, "error": None}
    if not site.is_dir() or site.is_symlink():
        report["error"] = "SITE_ROOT_UNAVAILABLE_OR_LINKED"
        return report
    try:
        for folder, dirs, files in os.walk(site, topdown=True, followlinks=False):
            for name in dirs + files:
                report["entries"] += 1
                if report["entries"] > max_entries:
                    report["error"] = "SITE_TREE_BOUNDED_LIMIT_EXCEEDED"
                    return report
                p = Path(folder) / name
                try:
                    st = p.lstat()
                except OSError:
                    report["error"] = "SITE_ENTRY_UNREADABLE"
                    return report
                if stat.S_ISLNK(st.st_mode):
                    report["symlinks"] += 1
                if os.access(p, os.W_OK):
                    report["auditor_writable"] += 1
                if stat.S_IMODE(st.st_mode) & 0o022:
                    report["mode_writable"] += 1
                if name in STARTUP_HOOK_NAMES or name.endswith(HOOK_SUFFIXES) or name.startswith("__editable__"):
                    report["startup_hooks"].append(str(p.relative_to(site)))
            dirs[:] = [d for d in dirs if not (Path(folder)/d).is_symlink()]
    except OSError:
        report["error"] = "SITE_TREE_OS_ERROR"
        return report
    report["scan_complete"] = True
    return report


def inspect(runtime: Path = RUNTIME, *, max_entries: int = 12000,
            units: tuple[Path, ...] | None = None) -> dict[str, Any]:
    venv = runtime / ".venv"
    python = venv / "bin/python"
    blockers: set[str] = set()
    cfg = venv / "pyvenv.cfg"
    cfg_values: dict[str, str] = {}
    try:
        for line in cfg.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                if k.strip() in {"version", "home", "include-system-site-packages", "executable"}:
                    cfg_values[k.strip()] = v.strip()
    except OSError:
        blockers.add("PYVENV_CFG_UNREADABLE")
    if cfg_values.get("include-system-site-packages") != "false":
        blockers.add("VENV_SYSTEM_SITE_PACKAGES_NOT_DISABLED")
    version = cfg_values.get("version", "")
    m = re.fullmatch(r"(\\d+)\\.(\\d+)(?:\\.\\d+)?", version)
    if not m:
        blockers.add("VENV_PYTHON_VERSION_UNVERIFIED")
        pyver = "UNKNOWN"
    else:
        pyver = f"python{m.group(1)}.{m.group(2)}"
    site = venv / "lib" / pyver / "site-packages"
    exe = Path(cfg_values.get("executable") or "/UNRESOLVED")
    selected = [venv, venv / "bin", python, python.resolve(strict=False),
                cfg, site, *list(units if units is not None else UNITS)]
    paths, path_blockers = _ancestor_checks(selected)
    blockers.update(path_blockers)
    # A venv symlink into a root-controlled system interpreter is permitted
    # only as a shape; exact executable bytes/system shared libs are NOT attested.
    if not python.is_symlink() or python.resolve(strict=False) != exe.resolve(strict=False):
        blockers.add("INTERPRETER_LINK_TARGET_MISMATCH")
    if not exe.is_file():
        blockers.add("SYSTEM_INTERPRETER_NOT_VERIFIED")
    scanned = _site_tree(site, max_entries=max_entries)
    if not scanned["scan_complete"]:
        blockers.add("SITE_PACKAGE_INVENTORY_INCOMPLETE")
    if scanned["auditor_writable"] or scanned["mode_writable"]:
        blockers.add("SITE_PACKAGE_TREE_WRITABLE")
    if scanned["symlinks"]:
        blockers.add("SITE_PACKAGE_TREE_SYMLINKS")
    if scanned["startup_hooks"]:
        blockers.add("SITE_STARTUP_HOOKS_REVIEW_REQUIRED")
    unit_results = [_unit(u, python) for u in (units if units is not None else UNITS)]
    if not all(u["available"] and u["user"] == "root" and u["start_interpreter_match"]
               for u in unit_results):
        blockers.add("ROOT_SERVICE_INTERPRETER_DECLARATIONS_INCOMPLETE")
    # The environment *values* are purposely not read, including unit secrets.
    blockers.update({
        "ROOT_SERVICE_ENVIRONMENT_VALUES_NOT_ATTESTED",
        "INTERPRETER_AND_SYSTEM_LIBRARIES_NOT_HASH_PINNED",
        "THIRD_PARTY_DISTRIBUTION_BLOBS_NOT_PINNED",
        "OTHER_UID_ACL_NOT_FULLY_ATTESTED",
        "MICRO_SONAR_EXTERNAL_SOURCE_STILL_WRITABLE",
    })
    return {
        "model": "SPOT_V4_S8_PYTHON_DEPENDENCY_PROVENANCE_READONLY_V1",
        "auditor_uid": os.geteuid(),
        "venv": str(venv), "interpreter": str(python),
        "interpreter_resolved": str(python.resolve(strict=False)),
        "pyvenv": cfg_values, "unit_declarations": unit_results,
        "selected_path_metadata": paths, "site_package_inventory": scanned,
        "blockers": sorted(blockers),
        "root_acl_attested": False, "complete_dependency_attestation": False,
        "rootless_micro_sonar_deployed": False, "mutates_runtime": False,
        "runs_interpreter_or_observer": False, "deployment_authorized": False,
        "verdict": "BLOCKED_NO_DEPLOY",
    }


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2, sort_keys=True))
    raise SystemExit(4)
