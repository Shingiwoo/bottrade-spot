#!/usr/bin/env python3
"""S8 P0.7 metadata-only snapshot sizing and isolated tiny restore rehearsal.

NEVER freezes timers, snapshots actual runtime files, reads JSON/ledger/dedup
contents, renames/deletes state, or authorizes S8 / cleanup / LIVE behavior.
The optional fixture-only restore helper is strictly nonroot and limited to
a marked ephemeral /tmp/spot_s8_p07_fixture_* directory.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile

MODEL = "S8_P07_SNAPSHOT_CAPACITY_AND_RESTORE_FIXTURE_V1"
RESEARCH = Path("/home/coin_screener_v4_0_0_rc1_1/research")
PROTECTED = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
BACKUP_PARENT = Path("/mnt/spot/ext/tmp")
RESEARCH_DOMAINS = (
    "spot_v4_signal_dev_paper_v1",
    "spot_v4_canonical_bs_plan_ready_v1",
    "spot_v4_fast_strength_ingress_v1",
    "spot_v4_sonar_entry_decision_v1",
    "spot_v4_micro_sonar_observer_v1",
    "spot_v4_sonar_canonical_generation_bridge_v1",
    "spot_v4_unified_generation_requalification_v1",
    "spot_v4_sonar_fast_qualification_v1",
    "spot_v4_unified_opportunity_v1",
    "spot_v4_unified_attention_sonar_v1",
    "spot_v4_sonar_generation_entry_timing_v1",
    "spot_v4_telegram_signal_lifecycle_v2",
)
MAX_ENTRIES_PER_DOMAIN = 50000
MAX_DEPTH = 14
FIXTURE_MARKER = ".S8_P07_SYNTHETIC_ONLY"
FIXTURE_DATA = ("state", "ledger", "telegram", "units", "timers")
FIXTURE_LIMIT_BYTES = 4 * 1024 * 1024
GIB = 1024 ** 3


class NoGo(RuntimeError):
    pass


def _trusted_directory(path: Path) -> os.stat_result:
    st=path.lstat()
    if not stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode):
        raise NoGo("UNTRUSTED_DIRECTORY")
    return st


def scan_domain(path: Path) -> dict:
    """Bounded lstat metadata walk; follow no links, read no file contents."""
    result={
        "exists":False,"complete":False,"file_count":0,
        "directory_count":0,"active_file_bytes":0,
        "temporary_file_count":0,"temporary_file_bytes":0,
        "ledger_name_count":0,"dedup_name_count":0,
        "unsafe_entry_count":0,"errors":[],
        "device":None,
    }
    try:
        st=_trusted_directory(path)
    except FileNotFoundError:
        result["errors"].append("ROOT_MISSING")
        return result
    except (NoGo,OSError):
        result["errors"].append("ROOT_UNTRUSTED_OR_UNREADABLE")
        return result
    result["exists"]=True
    result["device"]=st.st_dev
    queue=[(path,0)]
    entries=0
    while queue:
        folder,depth=queue.pop()
        if depth>MAX_DEPTH:
            result["errors"].append("DEPTH_LIMIT")
            break
        try:
            with os.scandir(folder) as it:
                batch=sorted(it,key=lambda x:x.name)
        except OSError:
            result["errors"].append("DIRECTORY_UNREADABLE")
            continue
        for item in batch:
            entries+=1
            if entries>MAX_ENTRIES_PER_DOMAIN:
                result["errors"].append("ENTRY_LIMIT")
                break
            try:
                entry_stat=item.stat(follow_symlinks=False)
            except OSError:
                result["errors"].append("ENTRY_STAT_FAILED")
                continue
            if stat.S_ISDIR(entry_stat.st_mode):
                result["directory_count"]+=1
                if entry_stat.st_dev!=st.st_dev:
                    result["unsafe_entry_count"]+=1
                else:
                    queue.append((Path(item.path),depth+1))
            elif stat.S_ISREG(entry_stat.st_mode):
                result["file_count"]+=1
                if entry_stat.st_nlink!=1 or entry_stat.st_dev!=st.st_dev:
                    result["unsafe_entry_count"]+=1
                if item.name.endswith(".tmp"):
                    result["temporary_file_count"]+=1
                    result["temporary_file_bytes"]+=entry_stat.st_size
                else:
                    result["active_file_bytes"]+=entry_stat.st_size
                lower=item.name.lower()
                result["ledger_name_count"]+=int("ledger" in lower or lower.endswith(".jsonl"))
                result["dedup_name_count"]+=int("dedup" in lower or "telegram" in lower)
            else:
                # Symlink, FIFO, socket etc is a blocker, never followed.
                result["unsafe_entry_count"]+=1
        if entries>MAX_ENTRIES_PER_DOMAIN:
            break
    result["complete"]=not result["errors"] and result["unsafe_entry_count"]==0
    return result


def capacity_plan(scans:dict[str,dict], *, free_bytes:int) -> dict:
    if free_bytes<0:
        raise NoGo("NEGATIVE_FREE_SPACE")
    active=sum(s["active_file_bytes"] for s in scans.values())
    temp=sum(s["temporary_file_bytes"] for s in scans.values())
    # Planning reserve only. 2x active *and* 2x whole roots show the
    # full-copy risk and independent restore rehearsal overhead; no actual
    # backup ever occurs, and allocated blocks can exceed apparent sizes.
    active_budget=max(active*2,active+4*GIB)
    full_budget=max((active+temp)*2,active+temp+4*GIB)
    ready_for_snapshot=all(s["complete"] for s in scans.values())
    return {
        "active_bytes":active,
        "temporary_bytes":temp,
        "full_bytes_if_temps_included":active+temp,
        "active_budget_estimate_bytes":active_budget,
        "full_budget_estimate_bytes":full_budget,
        "backup_available_bytes":free_bytes,
        "active_estimate_fits":free_bytes>=active_budget,
        "full_estimate_fits":free_bytes>=full_budget,
        "all_declared_roots_traversable_and_safe":ready_for_snapshot,
        "real_snapshot_taken":False,
        "real_restore_rehearsed":False,
        "production_backup_authorized":False,
    }


def observe(*,research:Path=RESEARCH,protected:Path=PROTECTED,
            backup_parent:Path=BACKUP_PARENT) -> dict:
    if os.geteuid()==0:
        raise NoGo("NONROOT_READONLY_ONLY")
    scans={name:scan_domain(research/name) for name in RESEARCH_DOMAINS}
    scans["protected_micro_sonar"]=scan_domain(protected)
    try:
        _trusted_directory(backup_parent)
        fs=os.statvfs(backup_parent)
        available=fs.f_bavail*fs.f_frsize
        target_device=backup_parent.stat().st_dev
        disk_error=None
    except OSError:
        available=0
        target_device=None
        disk_error="BACKUP_DESTINATION_UNREADABLE"
    plan=capacity_plan(scans,free_bytes=available)
    return {
        "model":MODEL,"at_utc":datetime.now(timezone.utc).isoformat(),
        "domains":scans,"capacity":plan,
        "backup_target_device":target_device,
        "backup_target_error":disk_error,
        "runtime_writer_owner_completeness":False,
        "active_writers_drained":False,
        "coherent_snapshot_attested":False,
        "backup_copy_taken":False,
        "restore_verified_on_independent_copy":False,
        "quarantine_authorized":False,
        "s8_cutover_authorized":False,
        "verdict":"BLOCKED_FREEZE_AND_ATOMIC_BACKUP_RESTORE",
    }


def _fixture_root(root:Path)->Path:
    if os.geteuid()==0:
        raise NoGo("FIXTURE_NONROOT_ONLY")
    if not root.is_absolute() or root.is_symlink():
        raise NoGo("BAD_FIXTURE_ROOT")
    resolved=root.resolve(strict=True)
    temporary=Path(tempfile.gettempdir()).resolve(strict=True)
    if (resolved.parent!=temporary or
        not resolved.name.startswith("spot_s8_p07_fixture_") or
        not (resolved/FIXTURE_MARKER).is_file()):
        raise NoGo("FIXTURE_MARKER_OR_ROOT_INVALID")
    _trusted_directory(resolved)
    return resolved


def _fixture_manifest(root:Path)->dict[str,str]:
    manifest={}
    byte_count=0
    for dirname in FIXTURE_DATA:
        folder=root/dirname
        _trusted_directory(folder)
        for p in sorted(folder.rglob("*")):
            st=p.lstat()
            if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1:
                raise NoGo("UNSAFE_FIXTURE_CONTENT")
            byte_count+=st.st_size
            if byte_count>FIXTURE_LIMIT_BYTES:
                raise NoGo("FIXTURE_TOO_LARGE")
            manifest[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
    if any(not any(k.startswith(name+"/") for k in manifest)
           for name in FIXTURE_DATA):
        raise NoGo("FIXTURE_MISSING_CRITICAL_SECTOR")
    return manifest


def restore_rehearsal_fixture(root:Path,*,corrupt_copy:bool=False)->dict:
    """Copy and restore ONLY tiny temporary fixture; never touch production."""
    r=_fixture_root(root)
    if (r/"backup").exists() or (r/"restored").exists():
        raise NoGo("FIXTURE_ALREADY_HAS_COPY")
    before=_fixture_manifest(r)
    try:
        (r/"backup").mkdir(mode=0o700)
        for n in FIXTURE_DATA:
            shutil.copytree(r/n,r/"backup"/n,symlinks=False)
        if corrupt_copy:
            item=next(iter((r/"backup"/"ledger").iterdir()))
            item.write_bytes(b"CORRUPTED_FIXTURE_LEDGER")
        backup_manifest=_fixture_manifest(r/"backup")
        if backup_manifest!=before:
            raise NoGo("BACKUP_HASH_MISMATCH")
        (r/"restored").mkdir(mode=0o700)
        for n in FIXTURE_DATA:
            shutil.copytree(r/"backup"/n,r/"restored"/n,symlinks=False)
        restored=_fixture_manifest(r/"restored")
        if restored!=before:
            raise NoGo("RESTORE_HASH_MISMATCH")
        return {
            "fixture_only":True,
            "backup_matches":True,"restored_matches":True,
            "production_files_read":False,
            "production_writer_drained":False,
            "production_restore_tested":False,
        }
    finally:
        # Never delete caller input, even on fault. Clean synthetic-only copies.
        for dirname in ("restored","backup"):
            p=r/dirname
            if p.is_dir() and not p.is_symlink():
                shutil.rmtree(p)


def main()->int:
    if len(sys.argv)!=1:
        print(json.dumps({"verdict":"BLOCKED_ARGUMENTS","s8_cutover_authorized":False}))
        return 42
    try:
        result=observe()
    except Exception as exc:
        result={
            "model":MODEL,"verdict":"BLOCKED_INCOMPLETE_CAPACITY_PREFLIGHT",
            "error_class":type(exc).__name__,
            "quarantine_authorized":False,
            "s8_cutover_authorized":False,
        }
    print(json.dumps(result,indent=2,sort_keys=True))
    return 4


if __name__=="__main__":
    raise SystemExit(main())
