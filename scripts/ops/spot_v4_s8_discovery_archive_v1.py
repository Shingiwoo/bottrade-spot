#!/usr/bin/env python3
"""S8 discovery archive: independent-volume, lossless, NO source deletion.

Default is preflight; --execute creates bounded archives only on an already
mounted independent device. This tool never deletes or modifies discovery.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tarfile
import tempfile
from typing import Any

MODEL = "SPOT_V4_S8_DISCOVERY_ARCHIVE_SAFE_V1"
SOURCE = Path("/var/lib/bottrade-spot-s8/bs/discovery")
RUN_NAME = re.compile(r"^run_(\d{8}T\d{6}Z)$")
DEFAULT_KEEP = 24
DEFAULT_MIN_AGE_DAYS = 7
MAX_RUN_FILES = 64
MAX_ARCHIVE_RUNS = 2
MAX_FILE_BYTES = 128 * 1024 * 1024
MAX_RUN_BYTES = 400 * 1024 * 1024


def _timestamp(name: str) -> datetime:
    match = RUN_NAME.fullmatch(name)
    if not match:
        raise ValueError("INVALID_RUN_NAME")
    return datetime.strptime(match.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for part in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def _inputs(run: Path, source_device: int) -> list[dict[str, Any]]:
    meta = run.lstat()
    if not stat.S_ISDIR(meta.st_mode) or meta.st_dev != source_device or meta.st_nlink < 2:
        raise ValueError("RUN_INVALID")
    files = []
    for child in os.scandir(run):
        st = child.stat(follow_symlinks=False)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_dev != source_device:
            raise ValueError("UNSAFE_CHILD")
        if st.st_size > MAX_FILE_BYTES:
            raise ValueError("FILE_TOO_LARGE")
        files.append({
            "name": child.name, "size": st.st_size, "mtime_ns": st.st_mtime_ns,
            "inode": st.st_ino, "device": st.st_dev, "allocated": st.st_blocks * 512
        })
    files.sort(key=lambda row: row["name"])
    if len(files) > MAX_RUN_FILES or sum(x["size"] for x in files) > MAX_RUN_BYTES:
        raise ValueError("RUN_SIZE_LIMIT")
    return files


def _destination_is_independent(source: Path, dest: Path) -> bool:
    # Explicit mountpoint requirement disallows 'archive' on same root disk.
    if not dest.is_dir() or dest.is_symlink() or not os.path.ismount(dest):
        return False
    return source.stat().st_dev != dest.stat().st_dev


def plan(source: Path, destination: Path, keep: int, min_age_days: int, max_runs: int,
         now: datetime, fixture: bool = False) -> dict[str, Any]:
    if keep < DEFAULT_KEEP or min_age_days < DEFAULT_MIN_AGE_DAYS or not 1 <= max_runs <= MAX_ARCHIVE_RUNS:
        raise ValueError("UNSAFE_POLICY")
    if source.is_symlink() or not source.is_dir():
        raise ValueError("SOURCE_INVALID")
    # Production must be the exact canonical S8 source path, never a user-supplied subdir.
    if not fixture and str(source) != str(SOURCE):
        raise ValueError("SOURCE_NOT_CANONICAL")
    if fixture:
        if source.parent.name != "discovery_fixture" or destination.parent.name != "archive_fixture":
            raise ValueError("FIXTURE_PATH_INVALID")
    elif not _destination_is_independent(source, destination):
        return {"model": MODEL, "status": "NO_GO_DESTINATION_NOT_INDEPENDENT",
                "source": str(source), "destination": str(destination),
                "source_deleted": False, "archive_created": False, "runs": []}
    stat_root = source.lstat()
    runs = []
    for entry in os.scandir(source):
        if not RUN_NAME.fullmatch(entry.name):
            raise ValueError("UNRECOGNIZED_SOURCE_ENTRY")
        info = entry.stat(follow_symlinks=False)
        if not stat.S_ISDIR(info.st_mode) or info.st_dev != stat_root.st_dev:
            raise ValueError("UNSAFE_RUN_ENTRY")
        runs.append(entry.name)
    runs.sort()
    protected = set(runs[-keep:])
    cutoff = now - timedelta(days=min_age_days)
    selected = []
    for name in runs:
        if name in protected or _timestamp(name) >= cutoff:
            continue
        path = source / name
        # Already verified archives are immutable. Do not rearchive them or
        # overwrite evidence; fail closed on partial archive/manifest pairs.
        if not fixture:
            archive = destination / (name + ".tar.gz")
            receipt = destination / (name + ".manifest.json")
            if archive.exists() != receipt.exists():
                raise ValueError("INCOMPLETE_ARCHIVE_PAIR")
            if archive.exists():
                verify_archive(archive, receipt)
                continue
        files = _inputs(path, stat_root.st_dev)
        selected.append({"name": name, "files": files, "size": sum(x["size"] for x in files)})
        if len(selected) >= max_runs:
            break
    return {"model": MODEL, "status": "READY_TO_ARCHIVE" if selected else "NO_ELIGIBLE_RUNS",
            "source": str(source), "destination": str(destination), "keep": keep,
            "min_age_days": min_age_days, "runs": selected,
            "source_deleted": False, "archive_created": False}


def _write_archive(source: Path, destination: Path, row: dict[str, Any]) -> dict[str, Any]:
    # Opens source read-only; staged archive is the only file created.
    run = source / row["name"]
    output = destination / (row["name"] + ".tar.gz")
    manifest_path = destination / (row["name"] + ".manifest.json")
    if output.exists() or manifest_path.exists():
        raise ValueError("ARCHIVE_ALREADY_PRESENT")
    pre = _inputs(run, source.stat().st_dev)
    space = os.statvfs(destination)
    available = space.f_bavail * space.f_frsize
    if available < max(64 * 1024 * 1024, row["size"] + 8 * 1024 * 1024):
        raise ValueError("DESTINATION_HEADROOM_INSUFFICIENT")
    if pre != row["files"]:
        raise ValueError("SOURCE_CHANGED_BEFORE_ARCHIVING")
    file_manifest = []
    descriptor, tmp = tempfile.mkstemp(prefix=".s8-archive-", suffix=".tmp", dir=destination)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "wb") as fd:
            with gzip.GzipFile(fileobj=fd, mode="wb", mtime=0, compresslevel=1) as compressed:
                with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as tar:
                    for entry in pre:
                        path = run / entry["name"]
                        st = path.lstat()
                        if (st.st_ino, st.st_dev, st.st_mtime_ns, st.st_size, st.st_nlink) != (
                            entry["inode"], entry["device"], entry["mtime_ns"], entry["size"], 1
                        ):
                            raise ValueError("SOURCE_CHANGED_DURING_ARCHIVING")
                        checksum = _sha(path)
                        info = tarfile.TarInfo(name=entry["name"])
                        info.size = entry["size"]
                        info.mode = 0o400
                        info.uid = info.gid = 0
                        info.mtime = 0
                        with path.open("rb") as source_fd:
                            tar.addfile(info, source_fd)
                        file_manifest.append({"name": entry["name"], "size": entry["size"], "sha256": checksum})
        if _inputs(run, source.stat().st_dev) != pre:
            raise ValueError("SOURCE_CHANGED_AFTER_ARCHIVING")
        # Full streaming round-trip SHA comparison. No extraction to live root.
        seen = []
        with tarfile.open(tmp, mode="r|gz") as archive:
            for member in archive:
                if not member.isfile() or member.name.startswith("/") or "/" in member.name:
                    raise ValueError("ARCHIVE_UNSAFE_MEMBER")
                handle = archive.extractfile(member)
                if handle is None:
                    raise ValueError("ARCHIVE_MEMBER_UNREADABLE")
                digest = hashlib.sha256()
                size = 0
                for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                    digest.update(chunk)
                    size += len(chunk)
                seen.append({"name": member.name, "size": size, "sha256": digest.hexdigest()})
        if seen != file_manifest:
            raise ValueError("RESTORE_DIGEST_MISMATCH")
        manifest = {"model": MODEL, "run": row["name"], "source": str(source),
                    "members": file_manifest, "archive_sha256": _sha(Path(tmp)),
                    "source_deleted": False, "restored_verified": True}
        # Durable immutable data first, then exact manifest. Partial destination is
        # never permission to prune original source.
        os.replace(tmp, output)
        try:
            fd, manifest_tmp = tempfile.mkstemp(prefix=".s8-manifest-", dir=destination)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(manifest, handle, sort_keys=True)
                    handle.write("\n")
                    handle.flush()
                    os.fsync(handle.fileno())
                os.replace(manifest_tmp, manifest_path)
            finally:
                if os.path.exists(manifest_tmp):
                    os.unlink(manifest_tmp)
        except Exception:
            # Archive remains as orphan, never delete it or source automatically.
            raise
        return {"archive": str(output), "manifest": str(manifest_path),
                "archive_size": output.stat().st_size, "source_size": row["size"],
                "restored_verified": True}
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def verify_archive(archive_path: Path, manifest_path: Path) -> dict[str, Any]:
    """Re-verify a separate archived backup without needing source access."""
    if not archive_path.is_file() or archive_path.is_symlink():
        raise ValueError("ARCHIVE_MISSING_OR_UNSAFE")
    if not manifest_path.is_file() or manifest_path.is_symlink():
        raise ValueError("MANIFEST_MISSING_OR_UNSAFE")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if (manifest.get("model") != MODEL or not manifest.get("restored_verified")
            or not isinstance(manifest.get("members"), list)):
        raise ValueError("MANIFEST_INVALID")
    if _sha(archive_path) != manifest.get("archive_sha256"):
        raise ValueError("ARCHIVE_SHA_MISMATCH")
    actual = []
    with tarfile.open(archive_path, "r|gz") as opened:
        for member in opened:
            if not member.isfile() or member.name.startswith("/") or "/" in member.name:
                raise ValueError("ARCHIVE_MEMBER_UNSAFE")
            fd = opened.extractfile(member)
            if fd is None:
                raise ValueError("ARCHIVE_MEMBER_MISSING")
            checksum = hashlib.sha256()
            size = 0
            for block in iter(lambda: fd.read(1024 * 1024), b""):
                checksum.update(block)
                size += len(block)
            actual.append({"name": member.name, "size": size, "sha256": checksum.hexdigest()})
    if actual != manifest["members"]:
        raise ValueError("ARCHIVE_MEMBER_DIGEST_MISMATCH")
    return {"model": MODEL, "status": "ARCHIVE_RESTORE_VERIFIED", "run": manifest["run"],
            "members": len(actual), "source_deleted": False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--keep", type=int, default=DEFAULT_KEEP)
    parser.add_argument("--min-age-days", type=int, default=DEFAULT_MIN_AGE_DAYS)
    parser.add_argument("--max-runs", type=int, default=MAX_ARCHIVE_RUNS)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--verify-run", default=None,
                        help="Verify a previously staged run archive and manifest")
    args = parser.parse_args()
    if args.execute and args.verify_run:
        parser.error("--execute and --verify-run are mutually exclusive")
    if args.execute and (os.geteuid() == 0 or
                         args.source.exists() and os.geteuid() != args.source.stat().st_uid):
        print(json.dumps({"model": MODEL, "status": "NO_GO_EXECUTION_OWNER",
                          "source_deleted": False, "archive_created": False}))
        return 4
    if args.verify_run:
        if not RUN_NAME.fullmatch(args.verify_run):
            parser.error("Invalid run name")
        try:
            result = verify_archive(
                args.destination / (args.verify_run + ".tar.gz"),
                args.destination / (args.verify_run + ".manifest.json"))
        except (OSError, ValueError, tarfile.TarError, json.JSONDecodeError) as exc:
            result = {"model": MODEL, "status": "NO_GO_ARCHIVE_VERIFY_FAILED",
                      "error_type": type(exc).__name__, "source_deleted": False}
        print(json.dumps(result, sort_keys=True))
        return 0 if result["status"] == "ARCHIVE_RESTORE_VERIFIED" else 4
    try:
        outcome = plan(args.source, args.destination, args.keep, args.min_age_days,
                       args.max_runs, datetime.now(timezone.utc))
        if args.execute and outcome["status"] == "READY_TO_ARCHIVE":
            outcome["archived"] = [_write_archive(args.source, args.destination, row)
                                   for row in outcome["runs"]]
            outcome["archive_created"] = True
            outcome["status"] = "ARCHIVE_VERIFIED_SOURCE_UNTOUCHED"
    except (OSError, ValueError, tarfile.TarError) as error:
        outcome = {"model": MODEL, "status": "NO_GO_ERROR", "error_type": type(error).__name__,
                   "source_deleted": False, "archive_created": False}
    print(json.dumps(outcome, sort_keys=True))
    return 0 if outcome["status"] in ("NO_ELIGIBLE_RUNS", "READY_TO_ARCHIVE", "ARCHIVE_VERIFIED_SOURCE_UNTOUCHED") else 4


if __name__ == "__main__":
    raise SystemExit(main())
