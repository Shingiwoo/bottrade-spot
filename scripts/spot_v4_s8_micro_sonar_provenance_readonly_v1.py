"""S8R-4N: non-mutating Micro Sonar subprocess provenance gate.

A matching Git HEAD and clean status do NOT prove a root-executed worktree is
immutable. Evaluate file contents as git blobs, nonroot write/replace access,
and symlinks. Always return NO_DEPLOY; never call the observer or exchange.
"""
from pathlib import Path
import os
import stat
import subprocess
from typing import Any

EXPECTED_SHA = "994abf0419d26959135771616f858107d65877b7"
WORKTREE = Path("/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1")
RUNNER = Path("scripts/spot_v4_micro_sonar_observer_v1.py")


def _git(root: Path, *args: str) -> tuple[bool, str]:
    try:
        p = subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True,
            text=True, timeout=12, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False, ""
    return p.returncode == 0, p.stdout.strip()


def _meta(path: Path) -> dict[str, Any]:
    try:
        st = path.lstat()
        parent = path.parent.stat()
    except OSError:
        return {"status": "UNAVAILABLE"}
    # Effective access as the nonroot agent doing the audit.
    return {
        "status": "READ",
        "owner_uid": st.st_uid,
        "mode": oct(stat.S_IMODE(st.st_mode)),
        "is_symlink": stat.S_ISLNK(st.st_mode),
        "auditor_writable": os.access(path, os.W_OK),
        "replaceable_by_auditor": bool(
            os.access(path.parent, os.W_OK | os.X_OK)
            and (not (parent.st_mode & stat.S_ISVTX)
                 or parent.st_uid == os.geteuid()
                 or st.st_uid == os.geteuid())
        ),
        "group_or_other_writable": bool(st.st_mode & 0o022),
    }


def inspect(worktree: Path = WORKTREE, expected_sha: str = EXPECTED_SHA) -> dict[str, Any]:
    runner = worktree / RUNNER
    if worktree != worktree.resolve(strict=False):
        return {"verdict": "BLOCKED_NO_DEPLOY", "blockers": ["WORKTREE_PATH_NOT_CANONICAL"],
                "deployment_authorized": False}
    head_ok, head = _git(worktree, "rev-parse", "HEAD")
    status_ok, status = _git(worktree, "status", "--porcelain")
    blob_ok, expected_blob = _git(worktree, "rev-parse", expected_sha + ":" + str(RUNNER))
    actual_ok, actual_blob = _git(worktree, "hash-object", str(runner))
    paths = {
        "worktree": _meta(worktree), "script_directory": _meta(runner.parent),
        "runner": _meta(runner),
    }
    blockers = []
    if not head_ok or head != expected_sha:
        blockers.append("EXPECTED_GIT_HEAD_MISMATCH")
    if not status_ok or status:
        blockers.append("WORKTREE_DIRTY_OR_UNVERIFIED")
    if not blob_ok or not actual_ok or expected_blob != actual_blob:
        blockers.append("OBSERVER_SCRIPT_BLOB_MISMATCH")
    if os.geteuid() == 0:
        blockers.append("INDEPENDENT_NONROOT_ACCESS_AUDIT_REQUIRED")
    for name, metadata in paths.items():
        if metadata.get("status") != "READ":
            blockers.append(name.upper() + "_METADATA_UNAVAILABLE")
        if metadata.get("is_symlink"):
            blockers.append(name.upper() + "_SYMLINK")
        if metadata.get("auditor_writable") or metadata.get("replaceable_by_auditor"):
            blockers.append(name.upper() + "_MODIFIABLE_BY_NONROOT")
        if metadata.get("group_or_other_writable"):
            blockers.append(name.upper() + "_GROUP_OR_OTHER_WRITABLE")
    return {
        "model": "SPOT_V4_S8_MICRO_SONAR_PROVENANCE_READONLY_V1",
        "expected_git_sha": expected_sha,
        "head_matches": bool(head_ok and head == expected_sha),
        "worktree_clean": bool(status_ok and not status),
        "runner_blob_matches": bool(blob_ok and actual_ok and expected_blob == actual_blob),
        "path_metadata": paths,
        "blockers": sorted(set(blockers)),
        "verdict": "BLOCKED_NO_DEPLOY",
        "deployment_authorized": False,
        "root_acl_attested": False,
        "exchange_order_capability_attested": False,
        "runs_micro_sonar": False,
        "mutates_runtime": False,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(inspect(), sort_keys=True, indent=2))
    raise SystemExit(4)
