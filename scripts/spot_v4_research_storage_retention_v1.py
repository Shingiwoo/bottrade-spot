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
import tarfile
import re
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


S8_DISCOVERY_ROOT = Path("/var/lib/bottrade-spot-s8/bs/discovery")
S8_DISCOVERY_ARCHIVE_REL = Path("s8_discovery_runs")
S8_RUN_PATTERN = re.compile(r"^run_(\d{8}T\d{6}Z)$")
S8_HOT_AGE_SECONDS = 24 * 60 * 60
S8_ARCHIVE_EXPIRE_SECONDS = 60 * 24 * 60 * 60
S8_PRESSURE_ARCHIVE_MIN_AGE_SECONDS = 7 * 24 * 60 * 60
S8_MAX_RUNS_PER_CYCLE = 96
S8_MAX_SOURCE_BYTES_PER_CYCLE = 16 * 1024 * 1024 * 1024
TARGET_FREE_RATIO = 0.50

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


def _run_stamp(name: str) -> datetime:
    match = S8_RUN_PATTERN.fullmatch(name)
    if not match:
        raise ValueError("INVALID_S8_RUN_NAME")
    return datetime.strptime(match.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)


def _s8_run_open_by_process(run_dir: Path) -> bool:
    root = str(run_dir.resolve()) + "/"
    proc = Path("/proc")
    if not proc.is_dir():
        return True
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        links = [entry / "cwd", entry / "exe"]
        fd_root = entry / "fd"
        try:
            links.extend(fd_root.iterdir())
        except (FileNotFoundError, PermissionError):
            continue
        for link in links:
            try:
                value = os.readlink(link).replace(" (deleted)", "")
            except (FileNotFoundError, PermissionError, OSError):
                continue
            if value == str(run_dir) or value.startswith(root):
                return True
    return False


def _s8_run_manifest(run_dir: Path) -> tuple[list[dict[str, Any]], int]:
    root_stat = run_dir.lstat()
    if run_dir.is_symlink() or not stat.S_ISDIR(root_stat.st_mode):
        raise ValueError("S8_RUN_NOT_REAL_DIRECTORY")
    rows: list[dict[str, Any]] = []
    total = 0
    for item in sorted(run_dir.iterdir(), key=lambda p: p.name):
        info = item.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError(f"S8_UNSAFE_MEMBER:{item.name}")
        if info.st_dev != root_stat.st_dev:
            raise ValueError(f"S8_CROSS_DEVICE_MEMBER:{item.name}")
        digest = sha256_file(item)
        rows.append({"name": item.name, "bytes": info.st_size, "sha256": digest})
        total += info.st_blocks * 512
    return rows, total


def _verify_s8_archive(archive_path: Path, expected: list[dict[str, Any]]) -> None:
    actual: list[dict[str, Any]] = []
    with tarfile.open(archive_path, "r:gz") as archive:
        for member in archive.getmembers():
            if not member.isfile() or member.name.startswith("/") or "/" in member.name:
                raise ValueError("S8_ARCHIVE_UNSAFE_MEMBER")
            handle = archive.extractfile(member)
            if handle is None:
                raise ValueError("S8_ARCHIVE_MEMBER_MISSING")
            digest = hashlib.sha256()
            size = 0
            while True:
                chunk = handle.read(8 * 1024 * 1024)
                if not chunk:
                    break
                digest.update(chunk)
                size += len(chunk)
            actual.append({"name": member.name, "bytes": size, "sha256": digest.hexdigest()})
    if actual != expected:
        raise ValueError("S8_ARCHIVE_RESTORE_MISMATCH")


def archive_s8_discovery_runs(
    *,
    backup_root: Path,
    source_root: Path = S8_DISCOVERY_ROOT,
    execute: bool,
    now: float | None = None,
    hot_age_seconds: int = S8_HOT_AGE_SECONDS,
    max_runs: int = S8_MAX_RUNS_PER_CYCLE,
    max_source_bytes: int = S8_MAX_SOURCE_BYTES_PER_CYCLE,
) -> dict[str, Any]:
    current = time.time() if now is None else now
    root = source_root
    archive_root = backup_root / S8_DISCOVERY_ARCHIVE_REL
    result: dict[str, Any] = {
        "source_root": str(root),
        "archive_root": str(archive_root),
        "execute": bool(execute),
        "hot_age_seconds": int(hot_age_seconds),
        "max_runs": int(max_runs),
        "max_source_bytes": int(max_source_bytes),
        "archived": [],
        "skipped_open": [],
        "skipped_recent": 0,
        "errors": [],
    }
    if hot_age_seconds < 24 * 60 * 60:
        raise ValueError("S8_HOT_AGE_TOO_SHORT")
    if not root.is_dir() or root.is_symlink():
        result["status"] = "SOURCE_MISSING"
        return result
    runs = sorted(
        (p for p in root.iterdir() if p.is_dir() and S8_RUN_PATTERN.fullmatch(p.name)),
        key=lambda p: p.name,
    )
    source_total = 0
    selected = 0
    for run_dir in runs:
        if selected >= max_runs or source_total >= max_source_bytes:
            break
        age = current - run_dir.stat().st_mtime
        if age < hot_age_seconds:
            result["skipped_recent"] += 1
            continue
        if _s8_run_open_by_process(run_dir):
            result["skipped_open"].append(run_dir.name)
            continue
        try:
            manifest_rows, allocated = _s8_run_manifest(run_dir)
        except (OSError, ValueError) as exc:
            result["errors"].append({"run": run_dir.name, "error": type(exc).__name__})
            continue
        if source_total + allocated > max_source_bytes and selected:
            break
        selected += 1
        source_total += allocated
        if not execute:
            result["archived"].append(
                {"run": run_dir.name, "source_allocated_bytes": allocated, "action": "DRY_RUN_ARCHIVE"}
            )
            continue

        archive_root.mkdir(parents=True, exist_ok=True)
        archive_path = archive_root / f"{run_dir.name}.tar.gz"
        manifest_path = archive_root / f"{run_dir.name}.manifest.json"
        temp_path = archive_root / f".{run_dir.name}.{os.getpid()}.tmp"
        if archive_path.exists() or manifest_path.exists():
            result["errors"].append({"run": run_dir.name, "error": "ARCHIVE_ALREADY_EXISTS"})
            continue
        before_identity = [(row["name"], row["bytes"], row["sha256"]) for row in manifest_rows]
        with temp_path.open("wb") as raw:
            with gzip.GzipFile(filename="", mode="wb", fileobj=raw, compresslevel=COMPRESS_LEVEL, mtime=0) as gz:
                with tarfile.open(fileobj=gz, mode="w|", format=tarfile.PAX_FORMAT) as tar:
                    for row in manifest_rows:
                        item = run_dir / row["name"]
                        info = item.lstat()
                        tinfo = tarfile.TarInfo(row["name"])
                        tinfo.size = info.st_size
                        tinfo.mode = stat.S_IMODE(info.st_mode)
                        tinfo.uid = tinfo.gid = 0
                        tinfo.mtime = 0
                        with item.open("rb") as handle:
                            tar.addfile(tinfo, handle)
            raw.flush()
            os.fsync(raw.fileno())
        os.replace(temp_path, archive_path)
        _verify_s8_archive(archive_path, manifest_rows)
        manifest_again, _ = _s8_run_manifest(run_dir)
        after_identity = [(row["name"], row["bytes"], row["sha256"]) for row in manifest_again]
        if after_identity != before_identity:
            raise ValueError("S8_SOURCE_CHANGED_DURING_ARCHIVE")
        if _s8_run_open_by_process(run_dir):
            raise ValueError("S8_RUN_BECAME_OPEN_DURING_ARCHIVE")
        receipt = {
            "model": "S8_DISCOVERY_RUN_ARCHIVE_V1",
            "run": run_dir.name,
            "source_root": str(root),
            "source_allocated_bytes": allocated,
            "archive_bytes": archive_path.stat().st_size,
            "source_files": manifest_rows,
            "archive_sha256": sha256_file(archive_path),
            "verified_restore": True,
            "archived_at": utc_iso(),
        }
        manifest_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        shutil.rmtree(run_dir)
        result["archived"].append(
            {"run": run_dir.name, "source_allocated_bytes": allocated,
             "archive_bytes": receipt["archive_bytes"], "action": "ARCHIVED_AND_SOURCE_REMOVED"}
        )

    result["selected_runs"] = selected
    result["source_allocated_bytes"] = source_total
    result["status"] = "PASS" if not result["errors"] else "PARTIAL_FAIL_CLOSED"
    return result


def expire_s8_archives(
    *, backup_root: Path, execute: bool, now: float | None = None,
    expire_seconds: int = S8_ARCHIVE_EXPIRE_SECONDS,
    target_free_ratio: float = TARGET_FREE_RATIO,
    pressure_min_age_seconds: int = S8_PRESSURE_ARCHIVE_MIN_AGE_SECONDS,
) -> dict[str, Any]:
    current = time.time() if now is None else now
    root = backup_root / S8_DISCOVERY_ARCHIVE_REL
    result = {
        "archive_root": str(root), "execute": bool(execute),
        "expire_seconds": int(expire_seconds),
        "target_free_ratio": float(target_free_ratio),
        "pressure_min_age_seconds": int(pressure_min_age_seconds),
        "expired": [], "pressure_expired": [], "errors": [],
    }
    if expire_seconds < 60 * 24 * 60 * 60:
        raise ValueError("S8_ARCHIVE_EXPIRY_TOO_SHORT")
    if pressure_min_age_seconds < 7 * 24 * 60 * 60:
        raise ValueError("S8_PRESSURE_ARCHIVE_AGE_TOO_SHORT")
    if not 0.10 <= target_free_ratio <= 0.90:
        raise ValueError("TARGET_FREE_RATIO_INVALID")
    if not root.is_dir():
        result["status"] = "NO_ARCHIVE_ROOT"
        return result

    usage = shutil.disk_usage(root)
    free_ratio = usage.free / usage.total if usage.total else 0.0
    result["free_ratio_before"] = free_ratio
    result["pressure_mode_initial"] = free_ratio < target_free_ratio

    for archive in sorted(root.glob("run_*.tar.gz")):
        manifest = root / (archive.name.removesuffix(".tar.gz") + ".manifest.json")
        if not manifest.is_file():
            continue
        run_name = archive.name.removesuffix(".tar.gz")
        try:
            source_age = current - _run_stamp(run_name).timestamp()
        except ValueError as exc:
            result["errors"].append({"archive": archive.name, "error": type(exc).__name__})
            continue
        normal_expired = current - archive.stat().st_mtime >= expire_seconds
        pressure_expired = free_ratio < target_free_ratio and source_age >= pressure_min_age_seconds
        if not normal_expired and not pressure_expired:
            continue
        try:
            receipt = json.loads(manifest.read_text(encoding="utf-8"))
            if not receipt.get("verified_restore") or receipt.get("archive_sha256") != sha256_file(archive):
                raise ValueError("ARCHIVE_MANIFEST_INVALID")
            action = "NORMAL_EXPIRY" if normal_expired else "PRESSURE_EXPIRY"
            archive_bytes = archive.stat().st_size
            if execute:
                archive.unlink()
                manifest.unlink()
                usage = shutil.disk_usage(root)
                free_ratio = usage.free / usage.total if usage.total else 0.0
            row = {"archive": archive.name, "archive_bytes": archive_bytes, "action": action,
                   "source_age_seconds": int(source_age)}
            result["expired"].append(row)
            if pressure_expired and not normal_expired:
                result["pressure_expired"].append(row)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            result["errors"].append({"archive": archive.name, "error": type(exc).__name__})

    result["free_ratio_after"] = free_ratio
    result["target_reached"] = free_ratio >= target_free_ratio
    result["status"] = "PASS" if not result["errors"] else "PARTIAL_FAIL_CLOSED"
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
    parser.add_argument("--s8-hot-age-seconds", type=int, default=S8_HOT_AGE_SECONDS)
    parser.add_argument("--s8-max-runs", type=int, default=S8_MAX_RUNS_PER_CYCLE)
    parser.add_argument("--s8-max-source-bytes", type=int, default=S8_MAX_SOURCE_BYTES_PER_CYCLE)
    parser.add_argument("--s8-archive-expire-seconds", type=int, default=S8_ARCHIVE_EXPIRE_SECONDS)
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

    results["s8_discovery_archive"] = archive_s8_discovery_runs(
        backup_root=backup_root,
        execute=args.execute,
        hot_age_seconds=args.s8_hot_age_seconds,
        max_runs=args.s8_max_runs,
        max_source_bytes=args.s8_max_source_bytes,
    )
    results["s8_archive_expiry"] = expire_s8_archives(
        backup_root=backup_root,
        execute=args.execute,
        expire_seconds=args.s8_archive_expire_seconds,
    )
    usage = shutil.disk_usage(runtime_root)
    results["target_free_ratio"] = TARGET_FREE_RATIO
    results["target_free_bytes"] = int(usage.total * TARGET_FREE_RATIO)
    results["target_free_shortfall_bytes_before"] = max(
        0, results["target_free_bytes"] - results["free_bytes_before"]
    )
    results["free_bytes_after"] = usage.free
    results["target_free_shortfall_bytes_after"] = max(
        0, results["target_free_bytes"] - results["free_bytes_after"]
    )
    results["reclaimed_bytes"] = (
        results["free_bytes_after"] - results["free_bytes_before"]
    )
    results["status"] = "PASS"
    print(json.dumps(results, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
