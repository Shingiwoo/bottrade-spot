#!/usr/bin/env python3
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import time
from typing import Any


MODEL = "SPOT_V4_RESEARCH_STORAGE_RETENTION_V1"
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_BACKUP_ROOT = Path(
    "/mnt/spot/backup/evidence/spot_v4_research_retention_v1"
)
DEFAULT_ROTATE_BYTES = 512 * 1024 * 1024
DEFAULT_STALE_LOG_BYTES = 64 * 1024 * 1024
DEFAULT_STALE_LOG_AGE_SECONDS = 7 * 24 * 60 * 60
LOCK_WAIT_SECONDS = 45
COMPRESS_LEVEL = 1

FAST_STRENGTH_REL = Path(
    "research/spot_v4_signal_dev_paper_v1/events/fast_strength_first.jsonl"
)
SIGNAL_DEV_LOCK_REL = Path(
    "research/spot_v4_signal_dev_paper_v1/.runner.lock"
)

STALE_LOG_RELS = (
    Path("research/spot_v4_p3_p4_shadow_intake_v1/scheduler.log"),
    Path("research/spot_v4_causal_provenance_gate_v1/scheduler.log"),
    Path("research/spot_v4_final_qualification_v1/scheduler.log"),
    Path("research/spot_v4_swing_timing_adapter_v1/scheduler.log"),
)


@dataclass
class ArchiveReceipt:
    source_path: str
    archive_path: str
    source_bytes: int
    archive_bytes: int
    line_count: int
    source_sha256: str
    archive_sha256: str
    reason: str
    archived_at: str


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(8 * 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def _restore_empty_file(path: Path, source_stat: os.stat_result) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab"):
        pass
    os.chmod(path, stat.S_IMODE(source_stat.st_mode))
    if os.geteuid() == 0:
        os.chown(path, source_stat.st_uid, source_stat.st_gid)


def _acquire_flock(path: Path, timeout_seconds: float = LOCK_WAIT_SECONDS):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+")
    deadline = time.monotonic() + timeout_seconds
    while True:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return handle
        except BlockingIOError:
            if time.monotonic() >= deadline:
                handle.close()
                raise TimeoutError(f"lock timeout: {path}")
            time.sleep(0.2)


def _compress_and_remove(
    staged_path: Path,
    *,
    backup_root: Path,
    reason: str,
) -> ArchiveReceipt:
    backup_root.mkdir(parents=True, exist_ok=True)
    archive_name = staged_path.name.lstrip(".") + ".gz"
    archive_path = backup_root / archive_name
    temp_archive = backup_root / ("." + archive_name + ".tmp")

    source_digest = hashlib.sha256()
    line_count = 0
    source_bytes = 0

    with staged_path.open("rb") as src, temp_archive.open("wb") as raw_out:
        with gzip.GzipFile(
            filename="",
            mode="wb",
            fileobj=raw_out,
            compresslevel=COMPRESS_LEVEL,
            mtime=0,
        ) as gz:
            while True:
                chunk = src.read(8 * 1024 * 1024)
                if not chunk:
                    break
                source_digest.update(chunk)
                source_bytes += len(chunk)
                line_count += chunk.count(b"\n")
                gz.write(chunk)
        raw_out.flush()
        os.fsync(raw_out.fileno())

    os.replace(temp_archive, archive_path)
    archive_bytes = archive_path.stat().st_size
    archive_digest = sha256_file(archive_path)

    receipt = ArchiveReceipt(
        source_path=str(staged_path),
        archive_path=str(archive_path),
        source_bytes=source_bytes,
        archive_bytes=archive_bytes,
        line_count=line_count,
        source_sha256=source_digest.hexdigest(),
        archive_sha256=archive_digest,
        reason=reason,
        archived_at=utc_iso(),
    )
    manifest = archive_path.with_suffix(archive_path.suffix + ".manifest.json")
    manifest.write_text(
        json.dumps(asdict(receipt), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    staged_path.unlink()
    return receipt


def _dead_staged_fast_files(events_dir: Path) -> list[Path]:
    return sorted(events_dir.glob(".fast_strength_first.retention-*.jsonl"))


def rotate_fast_strength_first(
    runtime_root: Path,
    backup_root: Path,
    *,
    rotate_bytes: int,
    execute: bool,
) -> dict[str, Any]:
    source = runtime_root / FAST_STRENGTH_REL
    lock_path = runtime_root / SIGNAL_DEV_LOCK_REL
    events_dir = source.parent
    backup_dir = backup_root / "fast_strength_first"

    result: dict[str, Any] = {
        "target": str(source),
        "threshold_bytes": int(rotate_bytes),
        "execute": bool(execute),
        "recovered_staged": [],
        "rotated": False,
        "archive": None,
    }

    if not source.is_file():
        result["status"] = "SOURCE_MISSING"
        return result

    size = source.stat().st_size
    result["source_bytes_before"] = size

    staged_existing = _dead_staged_fast_files(events_dir)
    result["staged_existing_count"] = len(staged_existing)
    if execute:
        for staged in staged_existing:
            receipt = _compress_and_remove(
                staged,
                backup_root=backup_dir,
                reason="RECOVER_STAGED_FAST_STRENGTH_ROTATION",
            )
            result["recovered_staged"].append(asdict(receipt))

    if size < rotate_bytes:
        result["status"] = "BELOW_THRESHOLD"
        return result

    if not execute:
        result["status"] = "DRY_RUN_ROTATE_REQUIRED"
        return result

    lock = _acquire_flock(lock_path)
    staged: Path | None = None
    try:
        if not source.is_file():
            result["status"] = "SOURCE_DISAPPEARED"
            return result
        current_stat = source.stat()
        if current_stat.st_size < rotate_bytes:
            result["status"] = "BELOW_THRESHOLD_AFTER_LOCK"
            return result
        stamp = utc_stamp()
        staged = events_dir / (
            f".fast_strength_first.retention-{stamp}-{os.getpid()}.jsonl"
        )
        os.replace(source, staged)
        _restore_empty_file(source, current_stat)
        result["rotated"] = True
        result["staged_path"] = str(staged)
        result["source_bytes_rotated"] = current_stat.st_size
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()

    assert staged is not None
    receipt = _compress_and_remove(
        staged,
        backup_root=backup_dir,
        reason="FAST_STRENGTH_FIRST_SIZE_ROTATION",
    )
    result["archive"] = asdict(receipt)
    result["status"] = "ROTATED_AND_ARCHIVED"
    result["source_bytes_after"] = source.stat().st_size
    return result


def _open_by_process(path: Path) -> bool:
    target = str(path.resolve())
    proc = Path("/proc")
    if not proc.is_dir():
        return False
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        fd_root = entry / "fd"
        try:
            fds = list(fd_root.iterdir())
        except (FileNotFoundError, PermissionError):
            continue
        for fd in fds:
            try:
                resolved = os.readlink(fd)
            except (FileNotFoundError, PermissionError, OSError):
                continue
            if resolved == target:
                return True
    return False


def archive_stale_log(
    path: Path,
    backup_root: Path,
    *,
    min_bytes: int,
    min_age_seconds: int,
    execute: bool,
    now: float | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "target": str(path),
        "min_bytes": int(min_bytes),
        "min_age_seconds": int(min_age_seconds),
        "execute": bool(execute),
        "archive": None,
    }
    if not path.is_file():
        result["status"] = "SOURCE_MISSING"
        return result

    st = path.stat()
    current_time = time.time() if now is None else now
    age = max(0.0, current_time - st.st_mtime)
    result["source_bytes_before"] = st.st_size
    result["age_seconds"] = round(age, 3)

    if st.st_size < min_bytes:
        result["status"] = "BELOW_SIZE_THRESHOLD"
        return result
    if age < min_age_seconds:
        result["status"] = "TOO_RECENT"
        return result
    if _open_by_process(path):
        result["status"] = "OPEN_BY_PROCESS_SKIP"
        return result
    if not execute:
        result["status"] = "DRY_RUN_ARCHIVE_REQUIRED"
        return result

    stamp = utc_stamp()
    staged = path.with_name(f".{path.name}.retention-{stamp}-{os.getpid()}")
    os.replace(path, staged)
    _restore_empty_file(path, st)

    receipt = _compress_and_remove(
        staged,
        backup_root=backup_root / "stale_scheduler_logs" / path.parent.name,
        reason="STALE_SCHEDULER_LOG_ARCHIVE",
    )
    result["archive"] = asdict(receipt)
    result["source_bytes_after"] = path.stat().st_size
    result["status"] = "ARCHIVED_AND_RESET"
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--backup-root", type=Path, default=DEFAULT_BACKUP_ROOT)
    parser.add_argument("--rotate-bytes", type=int, default=DEFAULT_ROTATE_BYTES)
    parser.add_argument(
        "--stale-log-bytes", type=int, default=DEFAULT_STALE_LOG_BYTES
    )
    parser.add_argument(
        "--stale-log-age-seconds",
        type=int,
        default=DEFAULT_STALE_LOG_AGE_SECONDS,
    )
    parser.add_argument("--execute", action="store_true")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    runtime_root = args.runtime_root.resolve()
    backup_root = args.backup_root.resolve()

    free_before = shutil.disk_usage(runtime_root).free
    results: dict[str, Any] = {
        "model": MODEL,
        "at": utc_iso(),
        "execute": bool(args.execute),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "a2_disk_guard_change": False,
        "runtime_root": str(runtime_root),
        "backup_root": str(backup_root),
        "free_bytes_before": free_before,
        "fast_strength_first": rotate_fast_strength_first(
            runtime_root,
            backup_root,
            rotate_bytes=args.rotate_bytes,
            execute=args.execute,
        ),
        "stale_logs": [],
    }

    for rel in STALE_LOG_RELS:
        results["stale_logs"].append(
            archive_stale_log(
                runtime_root / rel,
                backup_root,
                min_bytes=args.stale_log_bytes,
                min_age_seconds=args.stale_log_age_seconds,
                execute=args.execute,
            )
        )

    results["free_bytes_after"] = shutil.disk_usage(runtime_root).free
    results["reclaimed_bytes"] = (
        results["free_bytes_after"] - results["free_bytes_before"]
    )
    results["status"] = "PASS"
    print(json.dumps(results, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
