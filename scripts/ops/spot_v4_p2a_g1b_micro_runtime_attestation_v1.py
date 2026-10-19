#!/usr/bin/env python3
"""Read-only P2-A G1B external Micro Sonar + existing shared Python venv attestation.

NO original project imports, external runner execution, market requests,
dependency installation, service modification, canary, or trading authorization.
Protected JSON receipt records only digest, normalized package/version deltas,
sanitized filesystem risk flags, and explicit HOLD gates.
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
from typing import Any, Mapping

MODEL = "SPOT_V4_P2A_G1B_MICRO_RUNTIME_ATTESTATION_V1"
APP = Path("/home/coin_screener_v4_0_0_rc1_1/app")
OWNER_REL = "scripts/spot_v4_canonical_signal_dev_paper_v1.py"
PINNED_ORIGINAL_CLIENT = "bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163"
MICRO = Path("/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1")
RUNNER_REL = "scripts/spot_v4_micro_sonar_observer_v1.py"
LOCK_REL = "requirements.lock.txt"
SOURCE_REQUIREMENTS_REL = "requirements.txt"
PYTHON = Path("/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python")
RECEIPT_ROOT = Path("/mnt/spot/research/ops_audit_receipts/root")
_EXPECTED_SHA = re.compile(r"[0-9a-f]{40}")
_PACKAGE_SPEC = re.compile(r"([a-zA-Z0-9][a-zA-Z0-9_.-]*)==([a-zA-Z0-9.!+_-]+)")


def digest(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def static_expected_sha(owner_source: bytes) -> str:
    """Parse original owner literal, NEVER import/execute owner module."""
    tree = ast.parse(owner_source, filename=OWNER_REL)
    values = []
    for statement in tree.body:
        if isinstance(statement, (ast.Assign, ast.AnnAssign)):
            names = [x.id for x in statement.targets if isinstance(x, ast.Name)] if isinstance(statement, ast.Assign) else (
                [statement.target.id] if isinstance(statement.target, ast.Name) else []
            )
            if "MICRO_SONAR_EXPECTED_SHA" in names:
                value = statement.value
                if isinstance(value, ast.Constant) and type(value.value) is str:
                    values.append(value.value)
                else:
                    raise ValueError("OWNER_EXPECTED_COMMIT_IS_NOT_LITERAL")
    if len(values) != 1 or not _EXPECTED_SHA.fullmatch(values[0]):
        raise ValueError("OWNER_EXPECTED_COMMIT_UNVERIFIED")
    return values[0]


def safe_read(path: Path, root: Path) -> bytes:
    if root.is_symlink() or not root.is_dir() or path.is_symlink() or not path.is_file():
        raise ValueError("PATH_ABSENT_OR_SYMLINK")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("PATH_OUTSIDE_PINNED_ROOT")
    if path.stat().st_size > 2_000_000:
        raise ValueError("PATH_TOO_LARGE")
    return path.read_bytes()


def _local(command: list[str], *, timeout: int = 10, env: Mapping[str, str] | None = None) -> bytes:
    proc = subprocess.run(
        command, capture_output=True, timeout=timeout, check=False,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "PYTHONDONTWRITEBYTECODE": "1"}
        if env is None else dict(env),
    )
    if proc.returncode:
        raise ValueError("READ_ONLY_LOCAL_TOOL_FAILED")
    if len(proc.stdout) > 5_000_000:
        raise ValueError("LOCAL_OUTPUT_TOO_LARGE")
    return proc.stdout


def _micro_git(micro: Path, args: list[str]) -> bytes:
    """Run read-only Git as the nonroot owner, never trust its configs as root."""
    if micro != MICRO:
        raise ValueError("ONLY_PINNED_MICRO_REPO_SUPPORTED")
    if not args or args[0] not in ("rev-parse", "status", "show"):
        raise ValueError("GIT_SUBCOMMAND_OUT_OF_SCOPE")
    return _local(
        ["/usr/sbin/runuser", "-u", "sentinelx", "--", "/usr/bin/git", "-C", str(micro), *args],
        env={"PATH": "/usr/bin:/bin", "HOME": "/home/sentinelx", "LC_ALL": "C",
             "PYTHONDONTWRITEBYTECODE": "1"},
    )


def tracked_snapshot(micro: Path, expected_sha: str) -> dict[str, Any]:
    """Git CLI local, no fetch/no network; verify tracked worktree version and bytes."""
    if micro.is_symlink() or not micro.is_dir() or not (micro / ".git").is_file():
        raise ValueError("DETACHED_EXTERNAL_WORKTREE_MISSING")
    head = _micro_git(micro, ["rev-parse", "--verify", "HEAD"]).decode().strip()
    # No git status paths, credential values or source contents in output.
    changes = _micro_git(micro, ["status", "--porcelain=v1", "-z", "--untracked-files=all"])
    provenance: dict[str, Any] = {
        "expected_owner_commit": expected_sha,
        "actual_commit": head if _EXPECTED_SHA.fullmatch(head) else None,
        "expected_commit_matches_worktree": head == expected_sha,
        "worktree_clean_including_untracked": not changes,
        "git_worktree_changes_count": len([x for x in changes.split(b"\0") if x]),
        "tracked_file_digests": {},
    }
    for rel in (RUNNER_REL, LOCK_REL, SOURCE_REQUIREMENTS_REL):
        candidate = safe_read(micro / rel, micro)
        git_blob = _micro_git(micro, ["show", expected_sha + ":" + rel])
        provenance["tracked_file_digests"][rel] = {
            "local_sha256": digest(candidate),
            "pinned_git_blob_sha256": digest(git_blob),
            "exact_match": candidate == git_blob,
        }
    second_head = _micro_git(micro, ["rev-parse", "--verify", "HEAD"]).decode().strip()
    provenance["commit_stable_during_audit"] = second_head == head
    # Snapshot HEAD match is NOT a durable privileged execution source guarantee.
    return provenance


def parse_lock(lock: bytes) -> dict[str, str]:
    try:
        lines = lock.decode("utf-8").splitlines()
    except UnicodeError as exc:
        raise ValueError("LOCK_ENCODING_INVALID") from exc
    items: dict[str, str] = {}
    for line in lines:
        clean = line.strip()
        if not clean or clean.startswith("#"):
            continue
        m = _PACKAGE_SPEC.fullmatch(clean)
        if not m:
            raise ValueError("UNPINNED_OR_UNSUPPORTED_DEPENDENCY")
        name = m.group(1).lower().replace("_", "-").replace(".", "-")
        if name in items:
            raise ValueError("DUPLICATE_PACKAGE_IN_LOCK")
        items[name] = m.group(2)
    if not items:
        raise ValueError("EMPTY_DEPENDENCY_LOCK")
    return items


def isolated_venv_packages(python: Path) -> tuple[str, dict[str, str]]:
    if not python.is_file():
        raise ValueError("VENV_PYTHON_NOT_FOUND")
    code = (
        "import importlib.metadata as m,json,sys;"
        "print(json.dumps({'python':sys.version.split()[0],"
        "'packages':{d.metadata.get('Name','').lower().replace('_','-').replace('.','-'):d.version "
        "for d in m.distributions()}},sort_keys=True))"
    )
    output = _local([str(python), "-I", "-B", "-c", code])
    try:
        data = json.loads(output)
    except (ValueError, UnicodeError) as exc:
        raise ValueError("VENV_METADATA_UNREADABLE") from exc
    if not isinstance(data, dict) or not isinstance(data.get("packages"), dict):
        raise ValueError("VENV_METADATA_INVALID")
    packages = data["packages"]
    if not all(type(k) is str and type(v) is str for k, v in packages.items()):
        raise ValueError("VENV_METADATA_INVALID")
    return str(data["python"]), packages


def compare_lock(lock: dict[str, str], installed: dict[str, str]) -> dict[str, Any]:
    mismatched = [
        {"package": k, "expected": v, "actual": installed[k]}
        for k, v in sorted(lock.items())
        if k in installed and v != installed[k]
    ]
    missing = sorted(set(lock) - set(installed))
    extra = sorted(set(installed) - set(lock))
    return {
        "lock_package_count": len(lock),
        "runtime_distribution_count": len(installed),
        "matching_lock_distribution_count": len(lock) - len(missing) - len(mismatched),
        "version_mismatches": mismatched,
        "missing_from_existing_runtime": missing,
        "unlisted_existing_runtime_packages": extra,
        "full_lock_match": not missing and not extra and not mismatched,
        "installed_name_version_sha256": digest(
            json.dumps(sorted(installed.items()), separators=(",", ":")).encode()
        ),
    }


def mutability_flags(micro: Path) -> dict[str, Any]:
    paths = [micro, micro / "scripts", micro / RUNNER_REL]
    entries = []
    for p in paths:
        if p.is_symlink() or not p.exists():
            raise ValueError("EXTERNAL_PATH_ABSENT_OR_SYMLINK")
        metadata = p.stat()
        entries.append({
            "role": "external_root" if p == micro else ("scripts_dir" if p.is_dir() else "runner_file"),
            "owned_by_root": metadata.st_uid == 0,
            "owner_can_write": bool(metadata.st_mode & stat.S_IWUSR),
            "group_can_write": bool(metadata.st_mode & stat.S_IWGRP),
            "other_can_write": bool(metadata.st_mode & stat.S_IWOTH),
        })
    return {
        "external_path_permissions": entries,
        "root_owns_all_examined_paths": all(x["owned_by_root"] for x in entries),
        "any_group_or_other_writable": any(
            x["group_can_write"] or x["other_can_write"] for x in entries
        ),
        "acl_policy_exhaustively_verified": False,
    }


def evaluate(
    *,
    owner_sha: str,
    git: Mapping[str, Any],
    lock: Mapping[str, Any],
    mutability: Mapping[str, Any],
    python: str,
) -> dict[str, Any]:
    blockers: list[str] = []
    if not git.get("expected_commit_matches_worktree") or not git.get("commit_stable_during_audit"):
        blockers.append("MICRO_HEAD_NOT_EXACT_OR_UNSTABLE")
    if not git.get("worktree_clean_including_untracked"):
        blockers.append("MICRO_WORKTREE_HAS_LOCAL_OR_UNTRACKED_CHANGES")
    tracked = git.get("tracked_file_digests")
    if not isinstance(tracked, Mapping) or any(
        not isinstance(tracked.get(k), Mapping) or not tracked[k].get("exact_match")
        for k in (RUNNER_REL, LOCK_REL, SOURCE_REQUIREMENTS_REL)
    ):
        blockers.append("MICRO_TRACKED_BLOBS_MISMATCH")
    if owner_sha != git.get("expected_owner_commit"):
        blockers.append("SIGNAL_DEV_OWNER_PIN_UNVERIFIED")
    if not lock.get("full_lock_match"):
        blockers.append("SHARED_VENV_NOT_EQUAL_MICRO_LOCKFILE")
    if not mutability.get("root_owns_all_examined_paths"):
        blockers.append("ROOT_SERVICE_CONSUMES_NONROOT_OWNED_EXTERNAL_SOURCE")
    if mutability.get("any_group_or_other_writable"):
        blockers.append("EXTERNAL_SOURCE_GROUP_OR_OTHER_WRITABLE")
    if not mutability.get("acl_policy_exhaustively_verified"):
        blockers.append("EXTERNAL_FILESYSTEM_ACL_AND_RACE_NOT_ATTESTED")
    blockers.extend([
        "ORIGINAL_BS_AND_SIGNAL_DEV_ROOT_ISOLATION_NOT_PROVEN",
        "DYNAMIC_CHILD_RUNTIME_AND_ROLLBACK_NOT_PROVEN",
        "SHARED_IP_WEIGHT_PER_OWNER_NOT_PROVEN",
    ])
    return {
        "model": MODEL,
        "audited_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "signal_dev_pinned_micro_sonar_sha": owner_sha,
        "micro_git_provenance": dict(git),
        "micro_lock_to_existing_shared_venv": dict(lock),
        "existing_interpreter_python": python,
        "external_source_file_permissions": dict(mutability),
        "source_commit_and_tracked_blob_snapshot_verified": not any(
            x in blockers for x in (
                "MICRO_HEAD_NOT_EXACT_OR_UNSTABLE", "MICRO_WORKTREE_HAS_LOCAL_OR_UNTRACKED_CHANGES",
                "MICRO_TRACKED_BLOBS_MISMATCH", "SIGNAL_DEV_OWNER_PIN_UNVERIFIED"
            )
        ),
        "status": "HOLD_G1B_EXTERNAL_RUNTIME_DEPENDENCY_AND_PRIVILEGED_OWNER_ISOLATION",
        "blockers": sorted(set(blockers)),
        "micro_runtime_executed": False,
        "production_venv_modified": False,
        "live_app_or_systemd_modified": False,
        "can_enable_observer": False,
        "live_canary_authorized": False,
        "shared_ip_new_budget_weight": 0,
        "new_ip_added": False, "binance_requests_added": 0,
        "four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }


def audit() -> dict[str, Any]:
    owner_source = safe_read(APP / OWNER_REL, APP)
    client = safe_read(APP / "screener_v33/client.py", APP)
    if digest(client) != PINNED_ORIGINAL_CLIENT:
        raise ValueError("ACTIVE_ORIGINAL_CLIENT_DRIFT")
    expected = static_expected_sha(owner_source)
    provenance = tracked_snapshot(MICRO, expected)
    locked = parse_lock(safe_read(MICRO / LOCK_REL, MICRO))
    pyver, installed = isolated_venv_packages(PYTHON)
    compared = compare_lock(locked, installed)
    mutability = mutability_flags(MICRO)
    return evaluate(owner_sha=expected, git=provenance, lock=compared,
                    mutability=mutability, python=pyver)


def persist(report: dict[str, Any], name: str) -> Path:
    if not re.fullmatch(r"p2a_g1b_micro_attestation_20[0-9]{6}T[0-9]{6}Z\.json", name):
        raise ValueError("RECEIPT_NAME_INVALID")
    if RECEIPT_ROOT.is_symlink() or not RECEIPT_ROOT.is_dir():
        raise ValueError("RECEIPT_ROOT_INVALID")
    if RECEIPT_ROOT.stat().st_mode & 0o027:
        raise ValueError("RECEIPT_ROOT_WRITABLE_BY_GROUP_OR_OTHERS")
    target = RECEIPT_ROOT / name
    fd = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())
    return target


def main() -> int:
    p = argparse.ArgumentParser(description="offline G1B Micro Sonar and existing venv provenance")
    p.add_argument("--receipt-name", required=True)
    args = p.parse_args()
    try:
        result = audit()
        dest = persist(result, args.receipt_name)
    except (OSError, ValueError, subprocess.TimeoutExpired, SyntaxError) as exc:
        print(json.dumps({
            "model": MODEL, "status": "HOLD_G1B_ATTESTATION_INVALID",
            "reason_class": type(exc).__name__,
            "can_enable_observer": False, "binance_requests_added": 0,
        }))
        return 2
    print(json.dumps({
        "model": MODEL, "status": result["status"],
        "source_snapshot_verified": result["source_commit_and_tracked_blob_snapshot_verified"],
        "dependency_lock_matched": result["micro_lock_to_existing_shared_venv"]["full_lock_match"],
        "version_mismatches": result["micro_lock_to_existing_shared_venv"]["version_mismatches"],
        "missing_from_runtime": result["micro_lock_to_existing_shared_venv"]["missing_from_existing_runtime"],
        "extra_from_runtime": result["micro_lock_to_existing_shared_venv"]["unlisted_existing_runtime_packages"],
        "blocked_by": result["blockers"], "receipt_sha256": digest(dest.read_bytes()),
        "can_enable_observer": result["can_enable_observer"], "binance_requests_added": 0,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
