#!/usr/bin/env python3
"""S8 P0.6: root-only, read-only cron/cgroup/writer-owner coverage evidence.

Never starts, stops, disables, reloads, or restarts jobs. Never reads a Sonar
state payload, credentials, env, or argv; never cleans temporary files.
Run only an exact-SHA checked COPY within a root-owned private directory.
Every outcome keeps writer freeze / quarantine / S8 cutover as NO-GO.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

MODEL = "SPOT_V4_S8_P06_CRON_CGROUP_OWNER_READONLY_V1"
RUNTIME = Path("/home/coin_screener_v4_0_0_rc1_1")
RESEARCH = RUNTIME / "research" / "spot_v4_unified_attention_sonar_v1"
ROOT_SPOOL = Path("/var/spool/cron/crontabs")
ROOT_SPOOL_ALTERNATE = Path("/var/spool/cron")
ETC_CRON = Path("/etc/cron.d")
SYSTEMD = Path("/etc/systemd/system")
PROC = Path("/proc")
MAX_CRON_FILES = 250
MAX_CRON_BYTES = 2_000_000
MAX_PROC_COUNT = 100000
WATCHED_UNITS = (
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
    "spot-v4-storage-housekeeping.service",
)
WATCHED_TIMERS = tuple(unit.replace(".service", ".timer") for unit in WATCHED_UNITS)
TOKENS = (
    b"spot_v4_unified_attention_sonar",
    b"spot_v4_strategy_matrix_shadow",
    b"spot-v4-unified-bs",
    b"spot_v4_research_storage_retention",
    b"spot-v4-storage-housekeeping",
)
EXPECTED_UNIT_HASHES = {
    "spot-v4-unified-bs-v1.service": "6851a3e84ed5d4b70259e11d9cad786897e650f4041c9d4f57614da17730b872",
    "spot-v4-unified-bs-v1.timer": "cd683b92d01b8e406e57d524076d1df69ca9fb48bc932aedc85ab7c3dd082767",
    "spot-v4-canonical-signal-dev-paper-v1.service": "e5358f7a5de1e5066207efe1b04d88026a30617853fb7c79a62b78df8beb8cdf",
    "spot-v4-canonical-signal-dev-paper-v1.timer": "8c4bfa882438cee79a7fef51475f65f8d70aeb438bfdde54c7a3c7548b4734cd",
    "spot-v4-storage-housekeeping.service": "2222cf93c7928c00375947e3bbec2e8bb13a9015ae36e942216168b533eaf8e2",
    "spot-v4-storage-housekeeping.timer": "29bf1018cf1198e2de99f9c2af846c1b85568ed49a1eb9d0f6278a41c2ecf072",
}


class Blocked(RuntimeError):
    pass


def _safe_regular(path: Path, *, allowed_uid: int | None = None) -> bytes:
    s = path.lstat()
    if not stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode) or s.st_nlink != 1:
        raise Blocked("UNSAFE_FILE_TYPE")
    if allowed_uid is not None and s.st_uid != allowed_uid:
        raise Blocked("UNTRUSTED_FILE_OWNER")
    if allowed_uid is not None and s.st_mode & 0o022:
        raise Blocked("UNIT_FRAGMENT_GROUP_OR_WORLD_WRITABLE")
    if s.st_size > MAX_CRON_BYTES:
        raise Blocked("FILE_EXCEEDS_BOUND")
    with path.open("rb") as h:
        return h.read(MAX_CRON_BYTES+1)


def read_cron_metadata(paths: list[Path]) -> dict:
    """No cron commands exposed; hashes and exact token counts only."""
    if len(paths) > MAX_CRON_FILES:
        raise Blocked("CRON_FILE_COUNT_EXCEEDED")
    out: dict[str, dict] = {}
    for p in sorted(paths, key=str):
        key = str(p)
        try:
            raw = _safe_regular(p)
            if len(raw) > MAX_CRON_BYTES:
                raise Blocked("CRON_CONTENT_EXCEEDS_BOUND")
            out[key] = {
                "sha256": hashlib.sha256(raw).hexdigest(),
                "size": len(raw),
                "reference_counts": {token.decode(): raw.count(token) for token in TOKENS},
            }
        except (OSError, Blocked) as exc:
            out[key] = {"incomplete": True, "error_type": type(exc).__name__}
    return out


def collect_cron_paths(*, etc: Path = ETC_CRON,
                       spool: Path = ROOT_SPOOL,
                       alternate: Path = ROOT_SPOOL_ALTERNATE,
                       periodic: tuple[Path, ...] | None = None) -> tuple[list[Path],list[str]]:
    gaps=[]
    paths=[Path("/etc/crontab")]
    if Path("/etc/anacrontab").exists():
        paths.append(Path("/etc/anacrontab"))
    if periodic is None:
        periodic = tuple(Path("/etc")/("cron."+kind) for kind in (
            "hourly", "daily", "weekly", "monthly", "yearly"))
    for root in (etc, spool, alternate, *periodic):
        try:
            st=root.lstat()
            if not stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode):
                gaps.append("CRON_DIRECTORY_NOT_TRUSTED:"+root.name)
                continue
            if root == alternate and spool.exists() and spool.parent == alternate:
                # Don't treat the nested crontabs directory as a cron file.
                files=[f for f in root.iterdir() if f.name!="crontabs" and f.is_file()]
            else:
                files=[f for f in root.iterdir() if f.is_file()]
            paths.extend(files)
        except FileNotFoundError:
            gaps.append("CRON_DIRECTORY_MISSING:"+root.name)
        except OSError:
            gaps.append("CRON_DIRECTORY_UNREADABLE:"+root.name)
    return sorted(set(paths),key=str),gaps


def _systemctl(*args: str) -> dict[str,str]:
    p = subprocess.run(["systemctl","show",*args, "--no-pager"],
                       check=False,capture_output=True,text=True,timeout=8)
    if p.returncode != 0:
        raise Blocked("SYSTEMCTL_READ_FAILED")
    return dict(line.split("=",1) for line in p.stdout.splitlines() if "=" in line)


def unit_metadata(*, root: Path = SYSTEMD, reader=_systemctl) -> dict:
    result={}
    for unit, expected in sorted(EXPECTED_UNIT_HASHES.items()):
        props=reader(unit,"-p","ActiveState","-p","SubState","-p",
                     "MainPID","-p","ControlGroup","-p","FragmentPath","-p",
                     "DropInPaths","-p","UnitFileState")
        path=root / unit
        if props.get("FragmentPath") != str(path) or props.get("DropInPaths"):
            raise Blocked("UNPINNED_SYSTEMD_FRAGMENT")
        data=_safe_regular(path,allowed_uid=0)
        digest=hashlib.sha256(data).hexdigest()
        pid=props.get("MainPID","0")
        result[unit]={
            "active":props.get("ActiveState","UNKNOWN"),
            "substate":props.get("SubState","UNKNOWN"),
            "enabled":props.get("UnitFileState","UNKNOWN"),
            "main_pid_present":pid.isdecimal() and int(pid)>0,
            "control_group":props.get("ControlGroup",""),
            "unit_sha256":digest,
            "unit_sha256_matches":digest==expected,
            "has_dropins":False,
        }
    return result


def process_cgroup_counts(*, proc:Path=PROC, groups:tuple[str,...]) -> dict:
    """Count process membership, not argv/environment/credentials."""
    expected={g for g in groups if g}
    counts=Counter({g:0 for g in expected})
    errors=Counter()
    scanned=0
    for entry in proc.iterdir():
        if not entry.name.isdecimal():
            continue
        scanned+=1
        if scanned>MAX_PROC_COUNT:
            raise Blocked("PROC_COUNT_LIMIT")
        try:
            payload=(entry/"cgroup").read_text(encoding="utf-8",errors="replace")
        except FileNotFoundError:
            errors["PROCESS_VANISHED"]+=1
            continue
        except PermissionError:
            errors["ACCESS_DENIED"]+=1
            continue
        except OSError:
            errors["OTHER_READ_ERROR"]+=1
            continue
        # Match full systemd cgroup path segment or descendants; no substring
        # match against unrelated units with overlapping names.
        paths=[s.split(":", 2)[2] for s in payload.splitlines() if s.count(":") >= 2]
        for group in expected:
            if any(p==group or p.startswith(group.rstrip("/")+"/") for p in paths):
                counts[group]+=1
    return {
        "processes_scanned":scanned,
        "group_process_counts":dict(sorted(counts.items())),
        "proc_coverage_errors":dict(sorted(errors.items())),
        "complete":sum(errors.values())==0,
    }


def snapshot(*, cron_paths: list[Path], cron_directory_gaps:list[str],
             root:Path=SYSTEMD, proc:Path=PROC,
             reader=_systemctl) -> dict:
    units=unit_metadata(root=root,reader=reader)
    groups=tuple(row["control_group"] for name,row in units.items()
                 if name in WATCHED_UNITS)
    proc_counts=process_cgroup_counts(proc=proc,groups=groups)
    crons=read_cron_metadata(cron_paths)
    if cron_directory_gaps:
        # A missing root spool needs explicit operator explanation; do not
        # silently declare the cron inventory complete.
        pass
    return {
        "model":MODEL,
        "observed_at_utc":datetime.now(timezone.utc).isoformat(),
        "units":units,
        "all_six_fragments_pinned":all(x["unit_sha256_matches"] for x in units.values()),
        "cron_entries":crons,
        "cron_directory_gaps":cron_directory_gaps,
        "cron_entries_with_known_refs":sum(
            any(v>0 for v in val.get("reference_counts",{}).values())
            for val in crons.values()),
        "cron_files_accessible_in_scanned_scopes":not cron_directory_gaps and all(
            "incomplete" not in val for val in crons.values()),
        # Even after every scanned file is readable, cron script indirection,
        # at jobs, timers outside Spot and third-party orchestrators remain.
        "cron_inventory_complete":False,
        "cgroup_scan":proc_counts,
        "service_source_writer_mapping_complete":False,
        "cron_indirections_ruled_out":False,
        "writer_drained":False,
        "production_timer_stopped":False,
        "freeze_authorized":False,
        "quarantine_performed":False,
        "s8_cutover_authorized":False,
        "verdict":"BLOCKED_OWNER_COMPLETENESS_AND_WRITER_FREEZE",
    }


def main() -> int:
    if os.geteuid()!=0:
        print(json.dumps({"verdict":"BLOCKED_ROOT_REQUIRED","quarantine_performed":False,
                          "freeze_authorized":False,"s8_cutover_authorized":False}))
        return 40
    if len(sys.argv)!=1:
        print(json.dumps({"verdict":"BLOCKED_ARGUMENTS_FORBIDDEN","quarantine_performed":False}))
        return 42
    try:
        paths,gaps=collect_cron_paths()
        result=snapshot(cron_paths=paths,cron_directory_gaps=gaps)
    except Exception as exc:
        result={
            "model":MODEL,"verdict":"BLOCKED_INCOMPLETE_READONLY_OWNER_AUDIT",
            "error_type":type(exc).__name__,
            "writer_drained":False,"freeze_authorized":False,
            "quarantine_performed":False,"s8_cutover_authorized":False,
        }
    print(json.dumps(result,indent=2,sort_keys=True))
    return 4


if __name__=="__main__":
    raise SystemExit(main())
