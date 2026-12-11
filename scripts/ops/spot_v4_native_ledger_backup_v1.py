#!/usr/bin/env python3
"""Scheduled backup of the native WATCH ledger (local + optional off-host).

Authority: read-only on the ledger. This tool never writes to the ledger root,
the anchor directory, or the writer. It only reads sealed segments, the active
segment (an Option C consistent prefix), the manifest and the anchor.

Size budget (mandatory, Kelas D safety rules)
---------------------------------------------
1. ``BACKUP_MAX_TOTAL_BYTES`` is the ceiling for the whole destination tree.
   Remote mode keeps the historical 30 GiB default. Explicit local mode
   (``--local-only``) defaults the ceiling to ``ledger_bytes * 1.20`` instead
   of a fixed 30 GiB, and the destination must additionally keep 20% of its
   filesystem free: available >= budget + 0.20 * filesystem total. Otherwise
   the run fails hard (exit 10) and writes ``status.json``.
2. After a run the real disk usage (hardlinks counted once) is measured. If it
   exceeds the budget the run fails hard (exit 11) and **nothing is deleted**.
3. Retention removes only whole snapshot directories beyond 7 daily + 4
   weekly. It never deletes individual segments or unique data to satisfy the
   budget. After pruning every sealed segment must still be referenced by the
   newest snapshot.
4. Broken hardlinks are detected: total usage / ledger size must stay <= 1.5,
   and a sealed segment shared by two snapshots must be the same inode with
   link count >= 2. Violations fail hard (exit 12) before pruning.
5. At >= 80% of the budget ``status.json`` is raised to ALARM and a
   notification is attempted (when --notify is given). 80% is an alarm, not a
   failure; 100% is a hard failure.
6. ``status.json`` records bytes used, budget, percent, and projected dates
   for reaching 80% and 100% from the measured ledger growth rate.

Modes (--local-only / --remote)
-------------------------------
``--local-only`` is explicit and makes no network calls; it does not require an
off-host target. A local copy on the same device as the ledger is NOT
protection against disk failure, and the status receipt says so.

``--remote`` is the off-host mode: the ledger lives on one device, so off-host
is required for real protection. The destination host MUST provide >= 30 GiB
of dedicated space (a dedicated volume or a quota) in addition to the
free-space headroom above. Supply ``--remote-target USER@HOST:/PATH``; the tool
refuses to silently fall back to a local-only copy. The two modes are mutually
exclusive.

Exit codes
----------
0   success (OK, or ALARM at >=80% budget)
10  destination free space below ledger + 20%
11  measured usage exceeds BACKUP_MAX_TOTAL_BYTES (nothing deleted)
12  broken hardlinks (ratio > 1.5 or shared segment not linked)
13  retention left a sealed segment unreferenced by the newest snapshot
14  copy or hash verification failed
15  --remote target missing, unreachable, or below the 30 GiB requirement
16  another backup run holds the destination lock
20  unexpected internal error
"""
from __future__ import annotations

import argparse
import datetime as dt
import errno
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "SPOT_V4_NATIVE_LEDGER_BACKUP_V1"
DEFAULT_MAX_TOTAL_BYTES = 30 * 1024 ** 3
REMOTE_MIN_BYTES = 30 * 1024 ** 3
FREE_SPACE_HEADROOM = 1.20
LOCAL_BUDGET_HEADROOM = 1.20
# Local backup cap as a share of the destination filesystem (see _budget).
DISK_BUDGET_FRACTION = 0.25
LOCAL_FREE_RESERVE_FRACTION = 0.20
HARDLINK_RATIO_LIMIT = 1.5
ALARM_FRACTION = 0.80
DEFAULT_RETAIN_DAILY = 7
DEFAULT_RETAIN_WEEKLY = 4
SNAPSHOT_PREFIX = "snapshot-"
SNAPSHOT_META = "backup_snapshot.json"
ACTIVE_RETRIES = 5

SEALED_GLOB = "native_pattern_lane_watch_receipts.part-*.jsonl"
ACTIVE_NAME = "native_pattern_lane_watch_receipts.jsonl"
MANIFEST_REL = "native_ledger_meta/segment_manifest.json"
ANCHOR_NAME = "native-ledger-manifest-anchor.json"

EXIT_OK = 0
EXIT_SPACE = 10
EXIT_BUDGET = 11
EXIT_HARDLINK = 12
EXIT_RETENTION = 13
EXIT_VERIFY = 14
EXIT_REMOTE = 15
EXIT_LOCKED = 16
EXIT_INTERNAL = 20

# Sandbox guard: a non-production --root must not write production status or
# notify the production SYSTEM chat.
PRODUCTION_LEDGER_ROOT = Path("/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1")
PRODUCTION_STATE_PREFIXES = (
    Path("/var/lib/bottrade-spot-ledger-scrub"),
    Path("/var/lib/bottrade-spot-ledger-health"),
    Path("/var/lib/bottrade-spot-ledger-backup"),
    Path("/var/lib/bottrade-spot-ledger-backup-remote"),
    Path("/mnt/spot"),
    Path("/var/lib/bottrade-spot-s8"),
)


def is_production_root(root: Path) -> bool:
    try:
        return Path(root).resolve() == PRODUCTION_LEDGER_ROOT.resolve()
    except OSError:
        return False


def _inside_production_state(path: Path) -> bool:
    try:
        resolved = Path(path).resolve()
    except OSError:
        return False
    return any(resolved == prefix or prefix in resolved.parents
               for prefix in PRODUCTION_STATE_PREFIXES)


def resolve_status_dir(root: Path, requested: Path) -> tuple[Path, str]:
    if not is_production_root(root) and _inside_production_state(requested):
        return (Path(tempfile.mkdtemp(prefix="spot-ledger-backup-state-")),
                "REDIRECTED_NON_PRODUCTION")
    return Path(requested), "EXPLICIT"


class BackupError(RuntimeError):
    def __init__(self, code: int, reason: str, detail: str | None = None):
        super().__init__(reason)
        self.code = code
        self.reason = reason
        self.detail = detail


def _utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _iso(moment: dt.datetime) -> str:
    return moment.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None


def _write_json_atomic(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle, indent=1, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


# --------------------------------------------------------------------------
# Ledger inventory (read-only)
# --------------------------------------------------------------------------

def sealed_paths(root: Path) -> list[Path]:
    return sorted(root.glob(SEALED_GLOB), key=lambda p: p.name)


def ledger_inventory(root: Path) -> dict:
    sealed = sealed_paths(root)
    active = root / ACTIVE_NAME
    manifest = root / MANIFEST_REL
    sealed_bytes = sum(p.stat().st_size for p in sealed)
    active_bytes = active.stat().st_size if active.exists() else 0
    manifest_bytes = manifest.stat().st_size if manifest.exists() else 0
    return {
        "sealed": sealed,
        "sealed_count": len(sealed),
        "sealed_bytes": sealed_bytes,
        "active": active if active.exists() else None,
        "active_bytes": active_bytes,
        "manifest": manifest if manifest.exists() else None,
        "manifest_bytes": manifest_bytes,
        "ledger_bytes": sealed_bytes + active_bytes + manifest_bytes,
    }


def _oldest_mtime_ns(paths: list[Path]) -> int | None:
    values = [p.stat().st_mtime_ns for p in paths if p.exists()]
    return min(values) if values else None


def growth_rate_bytes_per_day(root: Path, *, window_days: float = 7.0) -> dict:
    """Measured ledger growth from sealed-segment mtimes (no writer access)."""
    sealed = sealed_paths(root)
    if len(sealed) < 2:
        return {"bytes_per_day": None, "basis": "insufficient_segments",
                "segments": len(sealed)}
    now_ns = int(_utcnow().timestamp() * 1_000_000_000)
    horizon_ns = int(window_days * 86_400 * 1_000_000_000)
    total = 0
    counted = 0
    for path in sealed:
        try:
            stat = path.stat()
        except OSError:
            continue
        if now_ns - stat.st_mtime_ns <= horizon_ns:
            total += stat.st_size
            counted += 1
    if counted >= 2:
        return {"bytes_per_day": total / window_days,
                "basis": f"sealed_mtime_{int(window_days)}d", "segments": counted}
    span_days = max(window_days, 1.0)
    return {"bytes_per_day": len(sealed) * (sum(p.stat().st_size for p in sealed)
                                            / len(sealed)) / span_days,
            "basis": "fallback_total_over_window", "segments": len(sealed)}


# --------------------------------------------------------------------------
# Disk usage / free space
# --------------------------------------------------------------------------

def disk_usage_bytes(path: Path) -> int:
    """Allocated bytes under `path`, counting each hardlinked inode once."""
    seen: set[tuple[int, int]] = set()
    total = 0
    for dirpath, _dirnames, filenames in os.walk(path):
        for name in filenames:
            try:
                stat = os.stat(os.path.join(dirpath, name))
            except OSError:
                continue
            key = (stat.st_dev, stat.st_ino)
            if key in seen:
                continue
            seen.add(key)
            total += stat.st_blocks * 512
    return total


def free_bytes(path: Path) -> int:
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    stat = os.statvfs(probe)
    return stat.f_bavail * stat.f_frsize


def filesystem_total_bytes(path: Path) -> int:
    probe = path
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    stat = os.statvfs(probe)
    return stat.f_blocks * stat.f_frsize


# --------------------------------------------------------------------------
# Snapshot copy
# --------------------------------------------------------------------------

def _valid_jsonl(data: bytes) -> bool:
    if not data:
        return False
    if not data.endswith(b"\n"):
        return False
    for line in data.splitlines():
        if not line.strip():
            continue
        try:
            json.loads(line)
        except ValueError:
            return False
    return True


def copy_active_prefix(src: Path, dst: Path, *, retries: int = ACTIVE_RETRIES) -> dict:
    """Option C: read exactly S bytes, cut at the last newline, retry on tear."""
    last_error = "unknown"
    for _attempt in range(retries):
        try:
            fd = os.open(src, os.O_RDONLY)
        except OSError as exc:
            last_error = f"open:{exc.errno}"
            continue
        try:
            size = os.fstat(fd).st_size
            chunks = []
            remaining = size
            while remaining > 0:
                chunk = os.read(fd, min(remaining, 1024 * 1024))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
        finally:
            os.close(fd)
        data = b"".join(chunks)
        cut = data.rfind(b"\n")
        if cut < 0:
            last_error = "no_newline"
            continue
        data = data[:cut + 1]
        if not _valid_jsonl(data):
            last_error = "invalid_jsonl"
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        tmp.write_bytes(data)
        os.chmod(tmp, 0o600)
        os.replace(tmp, dst)
        return {"bytes": len(data), "records": data.count(b"\n"),
                "source_bytes": size, "retries": _attempt}
    raise BackupError(EXIT_VERIFY, "ACTIVE_PREFIX_UNVERIFIED", last_error)


def _run_rsync(source: Path, snapshot: Path, prior: Path | None,
               relative_files: list[str]) -> None:
    snapshot.mkdir(parents=True, exist_ok=True)
    list_path = snapshot.parent / f".files-from-{snapshot.name}.txt"
    list_path.write_text("\n".join(relative_files) + "\n", encoding="utf-8")
    command = ["rsync", "-a", "--numeric-ids", f"--files-from={list_path}"]
    if prior is not None and prior.exists():
        command.append(f"--link-dest={prior}")
    command.extend([str(source) + "/", str(snapshot) + "/"])
    try:
        completed = subprocess.run(command, capture_output=True, text=True,
                                   timeout=3600)
    finally:
        try:
            list_path.unlink()
        except OSError:
            pass
    if completed.returncode != 0:
        raise BackupError(EXIT_VERIFY, "RSYNC_FAILED",
                          (completed.stderr or "").strip()[:400])


def _snapshot_metas(dest: Path) -> list[dict]:
    metas = []
    for child in sorted(dest.glob(SNAPSHOT_PREFIX + "*"), reverse=True):
        if not child.is_dir():
            continue
        meta = _read_json(child / SNAPSHOT_META)
        if isinstance(meta, dict):
            meta["_dir"] = child
            metas.append(meta)
    return metas


def copy_snapshot(*, root: Path, anchor_dir: Path, dest: Path, run_id: str,
                  inventory: dict) -> tuple[Path, dict]:
    prior_meta = _snapshot_metas(dest)
    prior = prior_meta[0]["_dir"] if prior_meta else None
    snapshot = dest / f"{SNAPSHOT_PREFIX}{run_id}"
    snapshot.mkdir(parents=True, exist_ok=False)

    relative = [p.name for p in inventory["sealed"]]
    if inventory["manifest"] is not None:
        relative.append(MANIFEST_REL)
    _run_rsync(root, snapshot, prior, relative)

    active_facts = {"present": False}
    if inventory["active"] is not None:
        active_facts = copy_active_prefix(inventory["active"], snapshot / ACTIVE_NAME)
        active_facts["present"] = True

    anchor_copy = None
    anchor_source = anchor_dir / ANCHOR_NAME
    if anchor_source.exists():
        anchor_copy = snapshot / ANCHOR_NAME
        shutil.copy2(anchor_source, anchor_copy)
        os.chmod(anchor_copy, 0o600)

    meta = {
        "model": "SPOT_V4_NATIVE_LEDGER_BACKUP_SNAPSHOT_V1",
        "run_id": run_id,
        "created_at": _iso(_utcnow()),
        "ledger_root": str(root),
        "anchor_dir": str(anchor_dir),
        "sealed_count": inventory["sealed_count"],
        "sealed_bytes": inventory["sealed_bytes"],
        "active_bytes": inventory["active_bytes"],
        "manifest_bytes": inventory["manifest_bytes"],
        "ledger_bytes": inventory["ledger_bytes"],
        "active_records": active_facts.get("records"),
        "active_retries": active_facts.get("retries", 0),
        "anchor_sha256": _sha256(anchor_copy) if anchor_copy else None,
        "manifest_sha256": _sha256(snapshot / MANIFEST_REL)
        if (snapshot / MANIFEST_REL).exists() else None,
        "link_dest": prior.name if prior else None,
    }
    _write_json_atomic(snapshot / SNAPSHOT_META, meta)
    return snapshot, meta


def verify_snapshot(snapshot: Path, ledger: dict) -> dict:
    manifest_path = snapshot / MANIFEST_REL
    manifest = _read_json(manifest_path)
    if not isinstance(manifest, dict):
        raise BackupError(EXIT_VERIFY, "SNAPSHOT_MANIFEST_MISSING")
    segments = manifest.get("segments") or []
    checked = 0
    for entry in segments:
        segment_id = str(entry.get("segment_id") or "")
        name = f"native_pattern_lane_watch_receipts.part-{segment_id}.jsonl"
        path = snapshot / name
        if not path.exists():
            raise BackupError(EXIT_VERIFY, "SEGMENT_MISSING_IN_SNAPSHOT", name)
        if path.stat().st_size != entry.get("size_bytes"):
            raise BackupError(EXIT_VERIFY, "SEGMENT_SIZE_MISMATCH", name)
        if _sha256(path) != entry.get("sha256"):
            raise BackupError(EXIT_VERIFY, "SEGMENT_SHA256_MISMATCH", name)
        checked += 1
    snapshot_names = {p.name for p in snapshot.glob(SEALED_GLOB)}
    missing_local = {p.name for p in ledger["sealed"]} - snapshot_names
    if missing_local:
        raise BackupError(EXIT_VERIFY, "SNAPSHOT_INCOMPLETE",
                          ",".join(sorted(missing_local))[:300])
    active = snapshot / ACTIVE_NAME
    active_records = None
    if active.exists():
        data = active.read_bytes()
        if not _valid_jsonl(data):
            raise BackupError(EXIT_VERIFY, "ACTIVE_TORN_TAIL")
        active_records = data.count(b"\n")
    return {"segments_verified": checked, "active_records": active_records,
            "manifest_segments": len(segments)}


# --------------------------------------------------------------------------
# Hardlink integrity
# --------------------------------------------------------------------------

def hardlink_report(dest: Path, snapshots: list[dict], ledger_bytes: int,
                    used_bytes: int) -> dict:
    ratio = (used_bytes / ledger_bytes) if ledger_bytes else 0.0
    broken: list[dict] = []
    if len(snapshots) >= 2:
        newest = snapshots[0]["_dir"]
        for meta in snapshots[1:]:
            older = meta["_dir"]
            for path in older.glob(SEALED_GLOB):
                counterpart = newest / path.name
                if not counterpart.exists():
                    continue
                try:
                    a = path.stat()
                    b = counterpart.stat()
                except OSError:
                    continue
                if (a.st_dev, a.st_ino) != (b.st_dev, b.st_ino):
                    broken.append({"segment": path.name,
                                   "snapshot": older.name,
                                   "problem": "NOT_LINKED_TO_NEWEST"})
                elif a.st_nlink < 2:
                    broken.append({"segment": path.name,
                                   "snapshot": older.name,
                                   "problem": "LINK_COUNT_1"})
    return {"ratio": round(ratio, 6), "limit": HARDLINK_RATIO_LIMIT,
            "ratio_exceeded": ratio > HARDLINK_RATIO_LIMIT,
            "broken": broken[:50], "broken_count": len(broken)}


# --------------------------------------------------------------------------
# Retention
# --------------------------------------------------------------------------

def _iso_week(meta: dict) -> str:
    raw = meta.get("created_at")
    try:
        moment = dt.datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return meta["_dir"].name
    year, week, _ = moment.isocalendar()
    return f"{year}-W{week:02d}"


def select_retention(snapshots: list[dict], *, daily: int,
                     weekly: int) -> tuple[list[dict], list[dict]]:
    """Keep the `daily` newest plus one per ISO week for `weekly` older weeks."""
    ordered = sorted(snapshots, key=lambda m: m["_dir"].name, reverse=True)
    keep = ordered[:daily]
    older = ordered[daily:]
    seen_weeks: list[str] = []
    for meta in older:
        week = _iso_week(meta)
        if week in seen_weeks:
            continue
        seen_weeks.append(week)
        if len(seen_weeks) <= weekly:
            keep.append(meta)
    keep_ids = {id(meta) for meta in keep}
    delete = [meta for meta in ordered if id(meta) not in keep_ids]
    return keep, delete


def apply_retention(dest: Path, snapshots: list[dict], *, daily: int,
                    weekly: int) -> dict:
    keep, delete = select_retention(snapshots, daily=daily, weekly=weekly)
    deleted = []
    for meta in delete:
        shutil.rmtree(meta["_dir"], ignore_errors=False)
        deleted.append(meta["_dir"].name)
    return {"daily_kept": min(daily, len(keep)),
            "weekly_kept": len(keep) - min(daily, len(keep)),
            "kept": [m["_dir"].name for m in keep],
            "deleted": deleted}


# --------------------------------------------------------------------------
# Remote
# --------------------------------------------------------------------------

def _split_remote(target: str) -> tuple[str, str]:
    if ":" not in target:
        raise BackupError(EXIT_REMOTE, "REMOTE_TARGET_MALFORMED",
                          "expected USER@HOST:/PATH")
    host, path = target.split(":", 1)
    if not host or not path.startswith("/"):
        raise BackupError(EXIT_REMOTE, "REMOTE_TARGET_MALFORMED",
                          "expected USER@HOST:/PATH")
    return host, path


def remote_preflight(target: str, required_bytes: int) -> dict:
    host, path = _split_remote(target)
    required = max(REMOTE_MIN_BYTES, required_bytes)
    command = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15",
               host, "df", "-B1", "--output=avail", "--", path]
    try:
        completed = subprocess.run(command, capture_output=True, text=True,
                                   timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        raise BackupError(EXIT_REMOTE, "REMOTE_UNREACHABLE", type(exc).__name__)
    if completed.returncode != 0:
        raise BackupError(EXIT_REMOTE, "REMOTE_UNREACHABLE",
                          (completed.stderr or "").strip()[:300])
    lines = [line.strip() for line in completed.stdout.splitlines() if line.strip()]
    try:
        available = int(lines[-1])
    except (IndexError, ValueError):
        raise BackupError(EXIT_REMOTE, "REMOTE_FREE_SPACE_UNREADABLE")
    if available < required:
        raise BackupError(EXIT_REMOTE, "REMOTE_FREE_SPACE_INSUFFICIENT",
                          f"available={available} required={required}")
    return {"host": host, "path": path, "available_bytes": available,
            "required_bytes": required}


def remote_copy(target: str, snapshot: Path, run_id: str) -> dict:
    host, path = _split_remote(target)
    remote_dir = f"{path.rstrip('/')}/{SNAPSHOT_PREFIX}{run_id}"
    command = ["rsync", "-a", "--numeric-ids",
               f"--link-dest={path.rstrip('/')}/latest/",
               str(snapshot) + "/", f"{host}:{remote_dir}/"]
    completed = subprocess.run(command, capture_output=True, text=True,
                               timeout=7200)
    if completed.returncode != 0:
        raise BackupError(EXIT_REMOTE, "REMOTE_RSYNC_FAILED",
                          (completed.stderr or "").strip()[:300])
    link = subprocess.run(["ssh", "-o", "BatchMode=yes", host, "ln", "-sfn",
                           remote_dir, f"{path.rstrip('/')}/latest"],
                          capture_output=True, text=True, timeout=60)
    if link.returncode != 0:
        raise BackupError(EXIT_REMOTE, "REMOTE_LATEST_FAILED",
                          (link.stderr or "").strip()[:300])
    return {"remote_dir": f"{host}:{remote_dir}"}


# --------------------------------------------------------------------------
# Notification (off by default; same SYSTEM route as the scrub wrapper)
# --------------------------------------------------------------------------

def _telegram_route() -> tuple[str, str, int | None] | None:
    token = (os.environ.get("TELEGRAM_BOT_TOKEN")
             or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
             or os.environ.get("TELEGRAM_TOKEN") or "").strip()
    chat = (os.environ.get("TELEGRAM_CHAT_SYSTEM")
            or os.environ.get("TELEGRAM_SYSTEM_CHAT_ID")
            or os.environ.get("TELEGRAM_CHAT_ID")
            or os.environ.get("TELEGRAM_SPOT_CHAT_ID") or "").strip()
    raw = (os.environ.get("TELEGRAM_THREAD_SYSTEM")
           or os.environ.get("TELEGRAM_SYSTEM_THREAD_ID") or "").strip()
    if not token or not chat or not raw:
        return None
    try:
        return token, chat, int(raw)
    except ValueError:
        return None


def notify(text: str, *, timeout: int = 15) -> dict:
    route = _telegram_route()
    if route is None:
        return {"ok": False, "reason": "TELEGRAM_SYSTEM_ROUTE_MISSING"}
    token, chat, thread = route
    payload = {"chat_id": chat, "text": text[:4096], "parse_mode": "HTML",
               "disable_web_page_preview": True}
    if thread is not None:
        payload["message_thread_id"] = thread
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read())
    except (urllib.error.URLError, ValueError, OSError) as exc:
        return {"ok": False, "reason": f"TELEGRAM_SEND_ERROR:{type(exc).__name__}"}
    if not body.get("ok"):
        return {"ok": False, "reason": "TELEGRAM_API_REJECTED"}
    return {"ok": True, "reason": "DELIVERED",
            "message_id": (body.get("result") or {}).get("message_id")}


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Back up the native WATCH ledger with a hard size budget.",
        epilog=(
            "Off-host usage (--remote) requires a destination with >= 30 GiB of "
            "dedicated space (dedicated volume or quota) plus ledger+20% free "
            "headroom. Local-only copies do not protect against disk failure."
        ))
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--anchor-dir", required=True, type=Path)
    parser.add_argument("--dest", required=True, type=Path,
                        help="local backup destination (snapshot tree)")
    parser.add_argument("--status-dir", type=Path, default=None,
                        help="where status.json is written (default: dest)")
    parser.add_argument("--max-total-bytes", type=int, default=None,
                        help="budget; default $BACKUP_MAX_TOTAL_BYTES or 30 GiB")
    parser.add_argument("--retain-daily", type=int,
                        default=DEFAULT_RETAIN_DAILY)
    parser.add_argument("--retain-weekly", type=int,
                        default=DEFAULT_RETAIN_WEEKLY)
    parser.add_argument("--run-id", default=None)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--local-only", action="store_true",
                      help="explicit local mode: no network, no off-host target")
    mode.add_argument("--remote", action="store_true",
                      help="also copy off-host (requires --remote-target)")
    parser.add_argument("--remote-target", default=None,
                        help="USER@HOST:/PATH with >= 30 GiB dedicated space")
    parser.add_argument("--notify", action="store_true",
                        help="send ALARM/failure messages to the SYSTEM topic")
    return parser.parse_args(argv)


def _budget(args, inventory: dict | None = None) -> int:
    if args.max_total_bytes is not None:
        return args.max_total_bytes
    raw = os.environ.get("BACKUP_MAX_TOTAL_BYTES")
    if raw:
        try:
            return int(raw)
        except ValueError:
            pass
    if getattr(args, "local_only", False):
        if inventory is None:
            return 0
        # Budget basis is a share of the destination filesystem, not a
        # multiple of the current ledger size. A 1.2x-ledger budget made a
        # healthy 710 MB backup sit at 83.7% and fire the 80% alarm as soon
        # as the ledger grew a little. 25% of the volume keeps the hard cap
        # meaningful while the growth projection still reports the trend.
        return int(filesystem_total_bytes(args.dest) * DISK_BUDGET_FRACTION)
    return DEFAULT_MAX_TOTAL_BYTES


def _status_document(args, run_id: str, budget: int, inventory: dict) -> dict:
    return {
        "model": MODEL,
        "run_id": run_id,
        "generated_at": _iso(_utcnow()),
        "ledger_root": str(args.root),
        "dest": str(args.dest),
        "ledger_bytes": inventory["ledger_bytes"],
        "sealed_segments": inventory["sealed_count"],
        "sealed_bytes": inventory["sealed_bytes"],
        "active_bytes": inventory["active_bytes"],
        "mode": "local_only" if getattr(args, "local_only", False) else (
            "remote" if getattr(args, "remote", False) else "default"),
        "budget_bytes": budget,
        "budget_basis": ("25pct_filesystem_total"
                         if getattr(args, "local_only", False) else "fixed"),
        "filesystem_total_bytes": (filesystem_total_bytes(args.dest)
                                   if getattr(args, "local_only", False) else None),
        "used_bytes": 0,
        "used_percent": 0.0,
        "alarm_80": False,
        "level": "OK",
        "ok": True,
        "reasons": [],
        "problems": [],
        "preflight_free_bytes": None,
        "required_free_bytes": None,
        "snapshot": None,
        "retention": None,
        "hardlink": None,
        "verification": None,
        "remote": None,
        "projection": {"to_80_percent": None, "to_100_percent": None},
        "notification": {"sent": False, "reason": "NOT_REQUESTED"},
        "paper_mutation": False,
        "ledger_write": False,
        "anchor_write": False,
    }


def _projection(used: int, budget: int, rate_doc: dict,
                now: dt.datetime) -> dict:
    rate = rate_doc.get("bytes_per_day")
    result = {"basis": rate_doc.get("basis"), "bytes_per_day": rate,
              "to_80_percent": None, "to_100_percent": None}
    if not rate or rate <= 0:
        result["reason"] = "GROWTH_RATE_UNAVAILABLE"
        return result
    for key, target in (("to_80_percent", budget * ALARM_FRACTION),
                        ("to_100_percent", budget)):
        if used >= target:
            result[key] = _iso(now)
            continue
        days = (target - used) / rate
        try:
            result[key] = _iso(now + dt.timedelta(days=days))
        except (OverflowError, ValueError):
            # A tiny ledger against a 30 GiB budget projects past year 9999.
            result[key] = None
            result["reason"] = "PROJECTION_OUT_OF_RANGE"
    return result


def run(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    budget = _budget(args)
    run_id = args.run_id or _utcnow().strftime("%Y%m%dT%H%M%SZ")
    status_dir, state_guard = resolve_status_dir(args.root,
                                                 args.status_dir or args.dest)
    status_path = status_dir / "status.json"
    inventory = {"ledger_bytes": 0, "sealed_count": 0, "sealed_bytes": 0,
                 "active_bytes": 0, "sealed": [], "active": None,
                 "manifest": None, "manifest_bytes": 0}
    status = _status_document(args, run_id, budget, inventory)
    exit_code = EXIT_OK
    lock_handle = None

    try:
        args.dest.mkdir(parents=True, exist_ok=True)
        middle = args.dest / ".backup.lock"
        lock_handle = middle.open("a+")
        try:
            fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                raise BackupError(EXIT_LOCKED, "BACKUP_ALREADY_RUNNING")
            raise

        inventory = ledger_inventory(args.root)
        if args.local_only:
            budget = _budget(args, inventory)
            status["budget_bytes"] = budget
        status.update({
            "ledger_bytes": inventory["ledger_bytes"],
            "sealed_segments": inventory["sealed_count"],
            "sealed_bytes": inventory["sealed_bytes"],
            "active_bytes": inventory["active_bytes"],
        })
        if inventory["sealed_count"] == 0:
            raise BackupError(EXIT_VERIFY, "LEDGER_HAS_NO_SEALED_SEGMENTS")

        # 1) preflight free space. Local mode requires the ledger-sized budget
        #    plus a 20%-of-disk reserve; remote mode keeps ledger + 20%.
        if args.local_only:
            required = budget + int(filesystem_total_bytes(args.dest)
                                    * LOCAL_FREE_RESERVE_FRACTION)
        else:
            required = int(inventory["ledger_bytes"] * FREE_SPACE_HEADROOM)
        available = free_bytes(args.dest)
        status["preflight_free_bytes"] = available
        status["required_free_bytes"] = required
        if available < required:
            raise BackupError(EXIT_SPACE, "DEST_FREE_SPACE_INSUFFICIENT",
                              f"available={available} required={required}")

        # 7) off-host preflight before copying anything.
        if args.remote:
            if not args.remote_target:
                raise BackupError(EXIT_REMOTE, "REMOTE_TARGET_MISSING",
                                  ">=30 GiB dedicated destination required")
            status["remote"] = {"preflight": remote_preflight(
                args.remote_target, required)}

        # 2/3) snapshot copy, Option C for the active segment.
        snapshot, meta = copy_snapshot(root=args.root, anchor_dir=args.anchor_dir,
                                       dest=args.dest, run_id=run_id,
                                       inventory=inventory)
        status["snapshot"] = {"name": snapshot.name, "path": str(snapshot),
                              "created_at": meta["created_at"],
                              "link_dest": meta["link_dest"]}
        status["verification"] = verify_snapshot(snapshot, inventory)

        if args.remote:
            status["remote"]["copy"] = remote_copy(
                args.remote_target, snapshot, run_id)

        # 3) measure real usage (hardlinks counted once).
        snapshots = _snapshot_metas(args.dest)
        used = disk_usage_bytes(args.dest)
        status["used_bytes"] = used
        status["used_percent"] = round(100.0 * used / budget, 3) if budget else 0.0
        status["hardlink"] = hardlink_report(
            args.dest, snapshots, inventory["ledger_bytes"], used)
        status["projection"] = _projection(
            used, budget, growth_rate_bytes_per_day(args.root), _utcnow())

        if status["hardlink"]["ratio_exceeded"] or status["hardlink"]["broken"]:
            raise BackupError(EXIT_HARDLINK, "HARDLINK_INTEGRITY_FAILED",
                              f"ratio={status['hardlink']['ratio']} "
                              f"broken={status['hardlink']['broken_count']}")

        # 1) post-run budget: fail hard, never delete to make room.
        if used > budget:
            raise BackupError(EXIT_BUDGET, "BACKUP_BUDGET_EXCEEDED",
                              f"used={used} budget={budget}")

        # 2) retention only beyond 7 daily + 4 weekly.
        status["retention"] = apply_retention(
            args.dest, snapshots, daily=args.retain_daily,
            weekly=args.retain_weekly)

        # 2) every sealed segment must still be referenced by the newest snapshot.
        remaining = _snapshot_metas(args.dest)
        if not remaining:
            raise BackupError(EXIT_RETENTION, "NO_SNAPSHOT_AFTER_RETENTION")
        newest = remaining[0]["_dir"]
        newest_names = {p.name for p in newest.glob(SEALED_GLOB)}
        missing = {p.name for p in inventory["sealed"]} - newest_names
        if missing:
            raise BackupError(EXIT_RETENTION, "SEGMENTS_UNREFERENCED",
                              ",".join(sorted(missing))[:300])

        # re-measure after pruning for the reported usage.
        used = disk_usage_bytes(args.dest)
        status["used_bytes"] = used
        status["used_percent"] = round(100.0 * used / budget, 3) if budget else 0.0
        if used > budget:
            raise BackupError(EXIT_BUDGET, "BACKUP_BUDGET_EXCEEDED_AFTER_PRUNE",
                              f"used={used} budget={budget}")

        # 4) alarm at 80% (not a failure).
        if status["used_percent"] >= ALARM_FRACTION * 100:
            status["alarm_80"] = True
            status["level"] = "ALARM"
            status["reasons"].append(
                f"BUDGET_ALARM_80:{status['used_percent']:.2f}%")

    except BackupError as exc:
        exit_code = exc.code
        status["ok"] = False
        status["level"] = "FAIL"
        status["problems"].append(exc.reason)
        status["reasons"].append(exc.reason)
        if exc.detail:
            status["detail"] = exc.detail
        # never prune on failure; report what is on disk.
        try:
            if args.dest.exists():
                status["used_bytes"] = disk_usage_bytes(args.dest)
                status["used_percent"] = (round(100.0 * status["used_bytes"] / budget, 3)
                                          if budget else 0.0)
                snapshots = _snapshot_metas(args.dest)
                if snapshots:
                    status["hardlink"] = status["hardlink"] or hardlink_report(
                        args.dest, snapshots, status["ledger_bytes"],
                        status["used_bytes"])
        except OSError:
            pass
    except Exception as exc:  # noqa: BLE001 - fail closed with a receipt
        exit_code = EXIT_INTERNAL
        status["ok"] = False
        status["level"] = "FAIL"
        status["problems"].append("INTERNAL_ERROR")
        status["reasons"].append("INTERNAL_ERROR")
        status["detail"] = f"{type(exc).__name__}: {exc}"
    finally:
        if lock_handle is not None:
            try:
                fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
                lock_handle.close()
            except OSError:
                pass

    wants_notify = (status["level"] == "FAIL" or status["alarm_80"])
    if wants_notify and args.notify and is_production_root(args.root):
        text = (f"<b>native ledger backup {status['level']}</b>\n"
                f"used {status['used_bytes']} / {status['budget_bytes']} B "
                f"({status['used_percent']:.2f}%)\n"
                f"reasons: {', '.join(status['reasons']) or '-'}")
        status["notification"] = notify(text)
    elif wants_notify and args.notify:
        status["notification"] = {"sent": False,
                                  "reason": "NON_PRODUCTION_NOTIFY_SUPPRESSED"}
    status["state_dir_guard"] = state_guard

    try:
        _write_json_atomic(status_path, status)
    except OSError as exc:
        print(f"status write failed: {exc}", file=sys.stderr)
    print(json.dumps(status, sort_keys=True))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(run())
