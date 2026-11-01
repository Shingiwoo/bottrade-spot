#!/usr/bin/env python3
"""Bounded cleanup of ONLY /mnt/spot/ext/tmp after 14 days of inactivity.

No discovery, canonical, backup, Git worktree, symlink, mount, hardlink or
open process file may be deleted. Dry-run unless --execute is supplied.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import shutil
import stat
import sys

ROOT = Path("/mnt/spot/ext/tmp")
AGE_DAYS = 14
MAX_ITEMS = 500
MAX_BYTES = 1024 * 1024 * 1024
GIT_MARKERS = {".git", ".gitmodules", ".gitfile", ".gitkeep"}
SCHEMA = "SPOT_V4_SAFE_SCRATCH_RETENTION_V1"


def _candidate(path: Path, root_dev: int, cutoff: float) -> tuple[int, int] | None:
    try:
        item = path.lstat()
        if item.st_dev != root_dev or not (stat.S_ISREG(item.st_mode) or stat.S_ISDIR(item.st_mode)):
            return None
        if item.st_mtime >= cutoff or path.name in GIT_MARKERS:
            return None
        used = 0
        checked = 0
        nodes = [path]
        if stat.S_ISDIR(item.st_mode):
            for base, dirs, files in os.walk(path, topdown=True, followlinks=False):
                dirs.sort();files.sort()
                if any(name in GIT_MARKERS for name in dirs + files):
                    return None
                nodes.extend(Path(base)/name for name in dirs + files)
                if len(nodes) > 15000:
                    return None
        for node in nodes:
            info = node.lstat()
            if info.st_dev != root_dev or info.st_mtime >= cutoff:
                return None
            if stat.S_ISREG(info.st_mode):
                if info.st_nlink != 1:
                    return None
            elif not stat.S_ISDIR(info.st_mode):
                return None
            checked += 1
            used += info.st_blocks * 512
        return used, checked
    except (OSError, ValueError):
        return None


def _busy_paths() -> set[Path]:
    """Conservatively mark all open cwd/fd paths, with no process changes."""
    busy: set[Path] = set()
    for proc in Path("/proc").iterdir():
        if not proc.name.isdecimal():
            continue
        for parent in (proc / "fd",):
            try:
                entries = list(parent.iterdir())
            except FileNotFoundError:
                continue
            except (PermissionError, OSError):
                raise RuntimeError("PROC_FD_UNREADABLE")
            for fd in [proc / "cwd", *entries]:
                try:
                    value = os.readlink(fd)
                except (OSError, PermissionError):
                    continue
                if value.startswith(str(ROOT) + "/"):
                    busy.add(Path(value.replace(" (deleted)", "")))
    return busy


def sweep(root: Path = ROOT, *, execute: bool = False,
          now: datetime | None = None, fixture: bool = False,
          busy: set[Path] | None = None) -> dict:
    if fixture:
        if root.name != "tmp" or root.parent.name != "scratch_fixture":
            raise ValueError("INVALID_FIXTURE_ROOT")
    elif root != ROOT or os.geteuid() != 0:
        raise ValueError("INVALID_ROOT_OR_EXECUTION_UID")
    if root.is_symlink() or not root.is_dir():
        raise ValueError("SCRATCH_ROOT_UNSAFE")
    cutoff = ((now or datetime.now(timezone.utc)) - timedelta(days=AGE_DAYS)).timestamp()
    root_dev = root.lstat().st_dev
    if not fixture:
        busy = _busy_paths()
    else:
        busy = busy or set()
    scanned=0;skipped=0;eligible=0;reclaimed=0;failures=0
    for path in sorted(root.iterdir(),key=lambda p:p.name):
        scanned+=1
        if eligible>=MAX_ITEMS or reclaimed>=MAX_BYTES:
            break
        check=_candidate(path,root_dev,cutoff)
        if check is None or any(q == path or path in q.parents for q in busy):
            skipped+=1
            continue
        size,_ =check
        if size > MAX_BYTES - reclaimed:
            skipped+=1
            continue
        if execute:
            # Recheck immediately before deletion; preserve on any race.
            if _candidate(path,root_dev,cutoff) != check:
                skipped+=1
                continue
            try:
                if path.is_dir():
                    shutil.rmtree(path)
                else:
                    path.unlink()
            except (OSError,PermissionError):
                failures+=1
                continue
        eligible+=1
        reclaimed+=size
    return {
        "schema": SCHEMA, "status": "PASS" if failures==0 else "PARTIAL_FAILURE",
        "execute":execute, "source":str(root),"age_days":AGE_DAYS,
        "scanned":scanned,"skipped":skipped,"processed":eligible,
        "estimated_allocated_bytes":reclaimed,
        "failures":failures,
        "canonical_data_touched":False,"discovery_data_touched":False,
    }


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    try:
        result=sweep(execute=args.execute)
        code=0 if result["status"]=="PASS" else 4
    except (RuntimeError,OSError,ValueError) as exc:
        result={"schema":SCHEMA,"status":"NO_GO","error_type":type(exc).__name__,
                "execute":args.execute,"canonical_data_touched":False}
        code=4
    print(json.dumps(result,sort_keys=True),flush=True)
    return code


if __name__=="__main__":
    sys.exit(main())
