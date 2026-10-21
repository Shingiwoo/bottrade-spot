"""Read-only AST import dependency drift audit for original native WATCH Stage.

No runtime import, market call, release staging, restart, order, or deployment.
Matching the five bridge pins is necessary but not an exhaustive dependency
parity proof. Dynamic module loading is explicitly noted as unverified.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess

from spot_v4_l2_watch_v11_runtime_preflight_v1 import (
    ACTIVE_STAGE_REL, HEX, _active_bridge_attestation
)

ENTRY = "scripts/spot_v4_unified_opportunity_v1.py"
NATIVE = ACTIVE_STAGE_REL
EXPECTED_CHANGED = frozenset({NATIVE})
MAX_MODULES = 256
MAX_BYTES = 1_000_000


def _sha(code: bytes) -> str:
    return hashlib.sha256(code).hexdigest()


def _regular_file(root: Path, relative: str) -> bytes:
    path = root / relative
    # No archive or import may depend on a symlink or writable package root.
    if not relative.endswith(".py") or ".." in Path(relative).parts:
        raise ValueError("UNTRUSTED_DEPENDENCY_RELATIVE_PATH")
    here = root
    for component in Path(relative).parts[:-1]:
        here = here / component
        s = here.lstat()
        if not stat.S_ISDIR(s.st_mode) or s.st_mode & 0o022:
            raise ValueError("UNTRUSTED_DEPENDENCY_DIRECTORY")
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_mode & 0o022 or not 0 < s.st_size <= MAX_BYTES:
        raise ValueError("UNTRUSTED_DEPENDENCY_FILE")
    data = path.read_bytes()
    if len(data) != s.st_size:
        raise ValueError("DEPENDENCY_SOURCE_RACE")
    return data


def _path_for_module(root: Path, dotted: str) -> str | None:
    if not dotted or dotted.startswith(".") or not all(
        p.isidentifier() for p in dotted.split(".")
    ):
        return None
    for relative in (dotted.replace(".", "/") + ".py",
                     dotted.replace(".", "/") + "/__init__.py"):
        path = root / relative
        if path.is_file() or path.is_symlink():
            return relative
    return None


def _import_targets(tree: ast.AST, current: str) -> tuple[set[str], bool]:
    module = current[:-3].replace("/", ".")
    if module.endswith(".__init__"):
        module = module[:-9]
    package = module if current.endswith("/__init__.py") else module.rpartition(".")[0]
    names: set[str] = set()
    dynamic = False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parents = package.split(".") if package else []
                rise = node.level - 1
                if rise > len(parents):
                    dynamic = True
                    continue
                prefix = ".".join(parents[:len(parents) - rise])
                base = ".".join(x for x in (prefix, node.module) if x)
            else:
                base = node.module or ""
            if base:
                names.add(base)
            for alias in node.names:
                if alias.name != "*":
                    names.add(".".join(x for x in (base, alias.name) if x))
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in ("__import__", "eval", "exec"):
                dynamic = True
            if isinstance(f, ast.Attribute) and f.attr in ("import_module", "exec_module"):
                dynamic = True
    return names, dynamic


def closure(root: Path) -> dict:
    root_info = root.lstat()
    if not stat.S_ISDIR(root_info.st_mode) or root_info.st_mode & 0o022:
        raise ValueError("UNTRUSTED_APP_ROOT")
    queue = [ENTRY, NATIVE]
    examined = set()
    outputs = {}
    dynamic_modules = []
    while queue:
        relative = queue.pop(0)
        if relative in examined:
            continue
        if len(examined) >= MAX_MODULES:
            raise ValueError("DEPENDENCY_GRAPH_TOO_LARGE")
        examined.add(relative)
        code = _regular_file(root, relative)
        try:
            tree = ast.parse(code, filename=relative)
        except (SyntaxError, ValueError, UnicodeError) as e:
            raise ValueError("DEPENDENCY_UNPARSEABLE") from e
        targets, dynamic = _import_targets(tree, relative)
        if dynamic:
            dynamic_modules.append(relative)
        outputs[relative] = _sha(code)
        for dotted in sorted(targets):
            module_path = _path_for_module(root, dotted)
            if module_path and module_path not in examined and module_path not in queue:
                queue.append(module_path)
    return {"files": dict(sorted(outputs.items())),
            "dynamic_import_modules": sorted(dynamic_modules)}


def check(*, bridge: Path, releases: Path, source: Path,
          expected_bridge_sha: str, expected_stage_sha: str,
          expected_head: str | None = None) -> dict:
    if not HEX.fullmatch(expected_bridge_sha) or not HEX.fullmatch(expected_stage_sha):
        raise ValueError("EXPLICIT_HASH_PIN_REQUIRED")
    if expected_head is not None and not re.fullmatch(r"[a-f0-9]{40}", expected_head):
        raise ValueError("EXPECTED_COMMIT_INVALID")
    attestation = _active_bridge_attestation(bridge, releases)
    report = {
        "model": "SPOT_V4_L0_L2_WATCH_TRANSITIVE_PY_SOURCE_CLOSURE_V1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "result": "HOLD_DEPENDENCY_CLOSURE_UNVERIFIED",
        "bridge_status": attestation["status"],
        "source_only": True,
        "approved_deployment": False,
        "release_staged": False,
        "bs_web_service_changed": False,
        "trading_effect": "NONE",
        "dynamic_imports_fully_resolved": False,
        "head_pin_verified": False,
        "expected_reviewed_git_head": expected_head,
    }
    if (attestation.get("source_owner_verified") is not True
        or attestation.get("bridge_sha256") != expected_bridge_sha):
        report["result"] = "HOLD_ACTIVE_BRIDGE_UNTRUSTED"
        return report
    if expected_head is not None:
        try:
            # Local, read-only Git identity check; no fetch or remote access.
            proc = subprocess.run(
                ["git", "-C", str(source), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=False, timeout=8,
            )
            report["head_pin_verified"] = (
                proc.returncode == 0 and proc.stdout.strip() == expected_head
            )
        except (OSError, subprocess.TimeoutExpired):
            report["head_pin_verified"] = False
        if not report["head_pin_verified"]:
            report["result"] = "HOLD_REVIEWED_GIT_COMMIT_IDENTITY_MISMATCH"
            return report
    release = releases / attestation["release_id"]
    active_root = release / "app"
    try:
        original = closure(active_root)
        future = closure(source)
        if future["files"].get(NATIVE) != expected_stage_sha:
            report["result"] = "HOLD_CANDIDATE_WATCH_SOURCE_SHA_DRIFT"
            return report
        missing_in_candidate = sorted(set(original["files"]) - set(future["files"]))
        added_in_candidate = sorted(set(future["files"]) - set(original["files"]))
        shared = sorted(set(original["files"]) & set(future["files"]))
        changed = [
            {"path": path, "active_sha256": original["files"][path],
             "git_sha256": future["files"][path]}
            for path in shared if original["files"][path] != future["files"][path]
        ]
        report.update({
            "bridge_release_id": attestation["release_id"],
            "closure_active_python_files": len(original["files"]),
            "closure_git_python_files": len(future["files"]),
            "added_python_modules": added_in_candidate,
            "missing_python_modules": missing_in_candidate,
            "changed_python_modules": changed,
            "original_dynamic_import_modules": original["dynamic_import_modules"],
            "candidate_dynamic_import_modules": future["dynamic_import_modules"],
            "expected_native_watch_only_diff": sorted(EXPECTED_CHANGED),
            "unexpected_transitive_drift": [
                x["path"] for x in changed if x["path"] not in EXPECTED_CHANGED
            ],
        })
        if missing_in_candidate or added_in_candidate:
            report["result"] = "HOLD_TRANSITIVE_IMPORT_CLOSURE_SET_CHANGED"
        elif report["unexpected_transitive_drift"]:
            report["result"] = "HOLD_TRANSITIVE_DEPENDENCY_SOURCE_DRIFT"
        elif original["dynamic_import_modules"] or future["dynamic_import_modules"]:
            report["result"] = "HOLD_DYNAMIC_IMPORTS_REQUIRE_REVIEW"
        elif sorted(x["path"] for x in changed) != sorted(EXPECTED_CHANGED):
            report["result"] = "HOLD_UNEXPECTED_WATCH_DIFFERENCE_SET"
        else:
            report["result"] = "PASS_STATIC_CLOSURE_SOURCE_REVIEW_ONLY"
    except (OSError, ValueError, SyntaxError, UnicodeError) as e:
        report["result"] = "HOLD_DEPENDENCY_SOURCE_INVALID"
        report["safe_error_type"] = type(e).__name__
    return report


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bridge", "releases", "git-source", "expected-bridge-sha",
                 "expected-stage-sha", "output"):
        p.add_argument("--" + name, required=True)
    p.add_argument("--expected-head")
    a = p.parse_args()
    result = check(bridge=Path(a.bridge), releases=Path(a.releases),
                   source=Path(a.git_source),
                   expected_bridge_sha=a.expected_bridge_sha,
                   expected_stage_sha=a.expected_stage_sha,
                   expected_head=a.expected_head)
    output = Path(a.output)
    if not output.parent.is_dir() or output.is_symlink():
        p.error("PROTECTED_EXISTING_OUTPUT_DIRECTORY_REQUIRED")
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w") as f:
            json.dump(result, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    print(json.dumps({
        "result": result["result"],
        "active_files": result.get("closure_active_python_files"),
        "git_files": result.get("closure_git_python_files"),
        "drift_paths": result.get("unexpected_transitive_drift", []),
        "added_paths": result.get("added_python_modules", []),
        "approved_deployment": False,
    }))
    return 0 if result["result"] == "PASS_STATIC_CLOSURE_SOURCE_REVIEW_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
