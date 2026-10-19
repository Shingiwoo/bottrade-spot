#!/usr/bin/env python3
"""Stage pinned Micro Sonar Git blobs and wheel copies in root-owned offline area.

No production source, systemd, shared venv, exchange requests or runner execution.
This tool does NOT build or deploy a live release. It refuses archive symlinks
and unsafe paths; leaves even successful candidates marked production HOLD.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import subprocess
import tarfile
from datetime import datetime, timezone
from typing import Any

MODEL = "SPOT_V4_P2A_G1B_MICRO_OFFLINE_SOURCE_AND_WHEEL_STAGE_V1"
MICRO = Path("/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1")
WHEELS = Path("/mnt/spot/ext/tmp/spot-s8-postmerge-trusted-release-20261011/pip_closure/qa_wheels")
STAGE_ROOT = Path("/mnt/spot/research/ops_audit_receipts/root/staging")
EXPECTED = "994abf0419d26959135771616f858107d65877b7"
EXPECTED_TREE = "9fc73a0671e51f981db586f308d055dfae250ca5"
RUNNER = "scripts/spot_v4_micro_sonar_observer_v1.py"
RUNNER_SHA = "cc12c7845bc2dd6e639774417d0d7edada3cea57d0f9f3ac6bbfdfaa690a23c2"
LOCK = "requirements.lock.txt"
LOCK_SHA = "13de446ef6ff286600a21b1201cb64a32bc9a856c1f44f79437babd52596917e"
GIT_ALLOW = ("scripts/", "screener_v33/", "requirements.lock.txt", "requirements.txt")
MAX_ARCHIVE = 30_000_000
MAX_MEMBERS = 1500
MAX_FILE = 4_000_000
MAX_WHEEL = 45_000_000


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def subprocess_read(argv: list[str]) -> bytes:
    proc = subprocess.run(
        argv, capture_output=True, check=False, timeout=20,
        env={"PATH": "/usr/bin:/bin", "HOME": "/home/sentinelx", "LC_ALL": "C"},
    )
    if proc.returncode or len(proc.stdout) > MAX_ARCHIVE:
        raise ValueError("PINNED_LOCAL_GIT_COMMAND_FAILED")
    return proc.stdout


def git_read(args: list[str]) -> bytes:
    if not args or args[0] not in ("rev-parse", "status", "archive"):
        raise ValueError("GIT_COMMAND_NOT_READ_ONLY")
    # Git is run as the repository owner; never disable global safe.directory
    # or execute Git hooks as root. Archive addresses a fixed literal SHA.
    return subprocess_read([
        "/usr/sbin/runuser", "-u", "sentinelx", "--",
        "/usr/bin/git", "-C", str(MICRO), *args,
    ])


def safe_name(name: str) -> bool:
    try:
        path = PurePosixPath(name)
        return (
            bool(name) and not name.startswith("/")
            and ".." not in path.parts
            and "\\" not in name
            and str(path) == name.rstrip("/")
            and (
                name in ("scripts", "screener_v33")
                or any(name == x or name.startswith(x) for x in GIT_ALLOW)
            )
        )
    except (ValueError, TypeError):
        return False


def inspect_archive(raw: bytes) -> dict[str, bytes]:
    """Extract only regular tracked files in memory, rejecting links and devices."""
    if len(raw) > MAX_ARCHIVE:
        raise ValueError("ARCHIVE_TOO_LARGE")
    extracted: dict[str, bytes] = {}
    with tarfile.open(fileobj=io.BytesIO(raw), mode="r:") as tar:
        members = tar.getmembers()
        if not members or len(members) > MAX_MEMBERS:
            raise ValueError("ARCHIVE_MEMBER_COUNT_INVALID")
        for member in members:
            name = member.name.removesuffix("/")
            if not safe_name(name):
                raise ValueError("UNSAFE_ARCHIVE_PATH")
            if member.isdir():
                continue
            if not member.isfile() or member.issym() or member.islnk():
                raise ValueError("ARCHIVE_NONREGULAR_ENTRY")
            if member.size > MAX_FILE or name in extracted:
                raise ValueError("ARCHIVE_FILE_TOO_LARGE_OR_DUPLICATE")
            source = tar.extractfile(member)
            if source is None:
                raise ValueError("ARCHIVE_FILE_ABSENT")
            content = source.read(MAX_FILE + 1)
            if len(content) != member.size:
                raise ValueError("ARCHIVE_TRUNCATED")
            extracted[name] = content
    if digest(extracted.get(RUNNER, b"")) != RUNNER_SHA:
        raise ValueError("RUNNER_SOURCE_SHA_MISMATCH")
    if digest(extracted.get(LOCK, b"")) != LOCK_SHA:
        raise ValueError("DEPENDENCY_LOCK_SOURCE_SHA_MISMATCH")
    if not any(k.startswith("screener_v33/") for k in extracted):
        raise ValueError("PACKAGE_SOURCE_MISSING")
    return extracted


def trusted_destination(destination: Path, *, root: Path = STAGE_ROOT) -> None:
    if root.is_symlink() or not root.is_dir():
        raise ValueError("ROOT_STAGE_MISSING")
    if root.stat().st_uid != 0 or root.stat().st_mode & 0o077:
        raise ValueError("ROOT_STAGE_PRIVILEGE_UNTRUSTED")
    if destination.parent.resolve() != root.resolve():
        raise ValueError("STAGE_OUTSIDE_ALLOWED_ROOT")
    if not re.fullmatch(r"p2a_g1b_micro_candidate_20[0-9]{6}T[0-9]{6}Z", destination.name):
        raise ValueError("STAGE_NAME_INVALID")
    if destination.exists() or destination.is_symlink():
        raise ValueError("STAGE_ALREADY_EXISTS")


def _write_file(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)
        fh.flush()
        os.fsync(fh.fileno())
    path.chmod(0o400)


def stage(*, destination: Path, archive: bytes, wheel_root: Path,
          git_tree: str, git_clean: bool) -> dict[str, Any]:
    if git_tree != EXPECTED_TREE or not git_clean:
        raise ValueError("SOURCE_GIT_TREE_OR_CLEANLINESS_UNVERIFIED")
    files = inspect_archive(archive)
    trusted_destination(destination)
    if wheel_root.is_symlink() or not wheel_root.is_dir():
        raise ValueError("WHEELHOUSE_UNAVAILABLE")
    wheel_paths = sorted(wheel_root.glob("*.whl"))
    if not wheel_paths or len(wheel_paths) > 100:
        raise ValueError("WHEELHOUSE_COUNT_INVALID")
    for wheel in wheel_paths:
        if (wheel.is_symlink() or not wheel.is_file() or
                wheel.stat().st_size > MAX_WHEEL):
            raise ValueError("WHEELHOUSE_FILE_UNSAFE")
    destination.mkdir(mode=0o700)
    source_dir = destination / "source"
    wheels_dir = destination / "wheels"
    source_dir.mkdir(mode=0o700)
    wheels_dir.mkdir(mode=0o700)
    source_checksums: dict[str, str] = {}
    for name, content in sorted(files.items()):
        target = source_dir / name
        _write_file(target, content)
        source_checksums[name] = digest(content)
    wheel_checksums: dict[str, str] = {}
    for path in wheel_paths:
        data = path.read_bytes()
        if len(data) > MAX_WHEEL:
            raise ValueError("WHEEL_TOO_LARGE")
        _write_file(wheels_dir / path.name, data)
        wheel_checksums[path.name] = digest(data)
    # Staged bytes must remain root controlled after source is extracted.
    for d in sorted((p for p in source_dir.rglob("*") if p.is_dir()),
                    key=lambda p: len(p.parts), reverse=True):
        d.chmod(0o500)
    source_dir.chmod(0o500)
    wheels_dir.chmod(0o500)
    result = {
        "model": MODEL,
        "created_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "pinned_micro_commit": EXPECTED,
        "pinned_micro_tree": git_tree,
        "micro_source_git_clean": git_clean,
        "source_file_count": len(files),
        "source_sha256": source_checksums,
        "wheel_file_count": len(wheel_checksums),
        "wheel_sha256": wheel_checksums,
        "root_only_source_permissions": True,
        "source_mutable_by_unprivileged_git_worktree_owner": False,
        "filesystem_immutable_bit_enabled": False,
        "offline_wheel_origin_signed_or_verified": False,
        "runtime_python_lock_equal": False,
        "isolated_venv_created_by_this_tool": False,
        "production_cutover_authorized": False,
        "signal_dev_execution_root_switched": False,
        "production_app_or_venv_modified": False,
        "new_binance_requests": 0, "new_ip": False,
        "one_owner_observer_authorized": False,
        "four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "stage_status": "PASS_SOURCE_COPY_HOLD_RUNTIME_TRUST",
    }
    manifest = destination / "source_manifest.json"
    _write_file(manifest, (json.dumps(result, sort_keys=True, indent=2) + "\n").encode())
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", required=True, type=Path)
    args = parser.parse_args()
    try:
        head = git_read(["rev-parse", "--verify", "HEAD"]).decode().strip()
        tree = git_read(["rev-parse", "HEAD^{tree}"]).decode().strip()
        clean = not git_read(["status", "--porcelain=v1", "-z", "--untracked-files=all"])
        if head != EXPECTED:
            raise ValueError("MICRO_HEAD_UNEXPECTED")
        archive = git_read(["archive", "--format=tar", EXPECTED,
                            "scripts", "screener_v33", LOCK, "requirements.txt"])
        if git_read(["rev-parse", "--verify", "HEAD"]).decode().strip() != head:
            raise ValueError("SOURCE_CHANGED_DURING_ARCHIVE")
        report = stage(destination=args.stage, archive=archive,
                       wheel_root=WHEELS, git_tree=tree, git_clean=clean)
    except (OSError, ValueError, tarfile.TarError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"model": MODEL, "status": "HOLD_STAGE_INVALID",
                          "reason_class": type(exc).__name__,
                          "production_cutover_authorized": False,
                          "new_binance_requests": 0}))
        return 2
    print(json.dumps({
        "status": report["stage_status"],
        "source_file_count": report["source_file_count"],
        "wheel_file_count": report["wheel_file_count"],
        "source_manifest_sha256": digest((args.stage / "source_manifest.json").read_bytes()),
        "new_binance_requests": 0,
        "production_cutover_authorized": False,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
