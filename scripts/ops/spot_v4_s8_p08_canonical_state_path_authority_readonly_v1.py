#!/usr/bin/env python3
"""S8 P0.8: nonroot read-only source-backed state/dedup path evidence.

Never parses runtime state payload, reads token/route contents, walks arbitrary
state trees, starts/stops services, or authorizes production backup or cutover.
This supplements P0.7; it is NOT a state or ledger backup.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
from typing import Callable

MODEL = "S8_P08_SOURCE_BACKED_STATE_LEDGER_DEDUP_PATH_INVENTORY_V1"
RUNTIME = Path("/home/coin_screener_v4_0_0_rc1_1")
RESEARCH = RUNTIME / "research"
LEGACY_SIGNAL_DEV = Path("/home/market-intelligence-research/fresh_rotation_signal_dev_runtime")
PROTECTED = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
SOURCE_MARKERS = {
    "scripts/spot_v4_canonical_signal_dev_paper_v1.py": (
        '"spot_v4_signal_dev_paper_v1"',
        'return state_root / "telegram" / "messages.json"',
        'return state_root / "telegram" / "public_signal_ids_v1.json"',
        'return state_root / "telegram" / "route.json"',
    ),
    "scripts/spot_v4_sonar_generation_request_v1.py": (
        '"spot_v4_sonar_canonical_generation_bridge_v1"',
    ),
    "scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py": (
        '"spot_v4_multi_strategy_paper_v1"',
        'state_root / "telegram_messages.json"',
    ),
    "scripts/spot_v4_s8_hotpath_opt_in_v1.py": (
        'PROTECTED_MICRO_STATE_ROOT = Path(',
        '"/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1"',
    ),
}
# Labels are file purpose inferred from source, not a claim of active writer.
PATH_SPECS = (
    ("signal_dev_messages", "SIGNAL_DEV_MESSAGE_STATE", "signal_dev/telegram/messages.json"),
    ("signal_dev_public_ids", "SIGNAL_DEV_PUBLIC_ID_STATE", "signal_dev/telegram/public_signal_ids_v1.json"),
    ("signal_dev_route", "SIGNAL_DEV_EXPLICIT_ROUTE_METADATA", "signal_dev/telegram/route.json"),
    ("legacy_route_fallback", "LEGACY_MIGRATION_INPUT", "legacy_signal_dev/telegram/route.json"),
    ("legacy_ids_fallback", "LEGACY_MIGRATION_INPUT", "legacy_signal_dev/telegram/public_signal_ids_dev_v1.json"),
    ("multi_strategy_telegram_messages", "SEPARATE_PAPER_LIFECYCLE", "multi_strategy/telegram_messages.json"),
    ("generation_bridge_default_root", "GENERATION_REQUEST_DEFAULT_ROOT", "research/spot_v4_sonar_canonical_generation_bridge_v1"),
    ("old_telegram_inventory_root", "LEGACY_S8_INVENTORY_NAME_NOT_CONFIRMED_OWNER", "research/spot_v4_telegram_signal_lifecycle_v2"),
    ("protected_micro_root", "S8_UID980_PROTECTED_STATE_ROOT", "protected"),
    ("protected_micro_latest", "S8_UID980_PROTECTED_LATEST", "protected/latest.json"),
)


class NoGo(RuntimeError):
    pass


def code_anchor_evidence(source_root: Path) -> dict:
    """Only source bytes are read. Never open a runtime data payload."""
    result={}
    for name,markers in SOURCE_MARKERS.items():
        path=source_root/name
        try:
            st=path.lstat()
            if not stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):
                raise NoGo("UNTRUSTED_SOURCE_KIND")
            data=path.read_bytes()
            text=data.decode("utf-8")
            result[name]={
                "exists":True,
                "source_sha256":hashlib.sha256(data).hexdigest(),
                "all_markers_present":all(marker in text for marker in markers),
            }
        except (OSError,UnicodeError,NoGo):
            result[name]={"exists":False,"all_markers_present":False}
    return result


def _locations(research:Path, legacy:Path, protected:Path) -> dict[str,Path]:
    signal=research/"spot_v4_signal_dev_paper_v1"
    mapping={
        "signal_dev":signal,
        "multi_strategy":research/"spot_v4_multi_strategy_paper_v1",
        "legacy_signal_dev":legacy,
        "research":research,
        "protected":protected,
    }
    return mapping


def _resolve_relative(token:str, roots:dict[str,Path])->Path:
    anchor,_,tail=token.partition("/")
    if anchor not in roots:
        raise NoGo("UNKNOWN_LOCATION_ALIAS")
    return roots[anchor]/tail if tail else roots[anchor]


def stat_only(path:Path)->dict:
    """lstat only. Never follows a state symlink, never reads file payload."""
    try:
        st=path.lstat()
    except FileNotFoundError:
        return {"status":"MISSING","complete":False}
    except PermissionError:
        return {"status":"ACCESS_DENIED","complete":False}
    except OSError:
        return {"status":"OS_STAT_ERROR","complete":False}
    if stat.S_ISLNK(st.st_mode):
        return {"status":"UNSAFE_SYMLINK","complete":False}
    if stat.S_ISDIR(st.st_mode):
        typ="DIRECTORY"
    elif stat.S_ISREG(st.st_mode):
        typ="REGULAR_FILE"
    else:
        return {"status":"UNSAFE_SPECIAL_FILE","complete":False}
    unsafe_links=typ=="REGULAR_FILE" and st.st_nlink!=1
    return {
        "status":"UNSAFE_HARDLINK" if unsafe_links else "METADATA_PRESENT",
        "complete":not unsafe_links,
        "kind":typ,"bytes":st.st_size if typ=="REGULAR_FILE" else None,
        "uid":st.st_uid,"gid":st.st_gid,
        "mode":stat.S_IMODE(st.st_mode),
        "device":st.st_dev,"mtime_ns":st.st_mtime_ns,
    }


def snapshot(source_root:Path, research:Path=RESEARCH,
             legacy:Path=LEGACY_SIGNAL_DEV, protected:Path=PROTECTED)->dict:
    if os.geteuid()==0:
        raise NoGo("NONROOT_READONLY_ONLY")
    source=code_anchor_evidence(source_root)
    roots=_locations(research,legacy,protected)
    states={}
    for key,purpose,token in PATH_SPECS:
        row=stat_only(_resolve_relative(token,roots))
        states[key]={"purpose":purpose,**row}
    source_anchored=all(row["all_markers_present"] for row in source.values())
    return {
        "source_anchors":source,
        "source_anchors_complete":source_anchored,
        "state_paths":states,
        "telegram_signal_dev_paths_present":all(
            states[k]["status"]=="METADATA_PRESENT" for k in (
                "signal_dev_messages","signal_dev_public_ids","signal_dev_route")),
        "generation_bridge_default_root_present":
            states["generation_bridge_default_root"]["status"]=="METADATA_PRESENT",
        "protected_latest_metadata_accessible":
            states["protected_micro_latest"]["status"]=="METADATA_PRESENT",
        # Never infer which writer currently runs from a source default or file age.
        "active_writer_canonical_owner_attested":False,
        "backup_root_coverage_attested":False,
        "production_file_contents_read":False,
        "production_snapshot_taken":False,
        "real_restore_rehearsed":False,
        "production_quarantine_authorized":False,
        "s8_cutover_authorized":False,
    }


def invariant_fingerprint(result:dict)->str:
    return hashlib.sha256(json.dumps(result,sort_keys=True,
                          separators=(",",":")).encode()).hexdigest()


def observe(source_root:Path, *, gap:float=0.2,
            sleeper:Callable[[float],None]=time.sleep,
            research:Path=RESEARCH,legacy:Path=LEGACY_SIGNAL_DEV,
            protected:Path=PROTECTED)->dict:
    if not 0<=gap<=2:
        raise NoGo("INVALID_SCAN_GAP")
    first=snapshot(source_root,research,legacy,protected)
    sleeper(gap)
    second=snapshot(source_root,research,legacy,protected)
    return {
        "model":MODEL,"at_utc":datetime.now(timezone.utc).isoformat(),
        "scan_stable":invariant_fingerprint(first)==invariant_fingerprint(second),
        "snapshot":second,
        "writer_freeze":False,
        "production_backup_authorized":False,
        "production_quarantine_authorized":False,
        "s8_cutover_authorized":False,
        "verdict":"BLOCKED_PROTECTED_STATE_AND_GENERATION_OWNER_COVERAGE",
    }


def main()->int:
    if len(sys.argv)!=1:
        print(json.dumps({"verdict":"BLOCKED_NO_ARGUMENTS",
                          "s8_cutover_authorized":False}))
        return 42
    try:
        # scripts/ops/file -> repo root. Only inspect exact source checked out
        # with the diagnostic, not arbitrary argv-supplied paths.
        result=observe(Path(__file__).resolve().parents[2])
    except Exception as exc:
        result={
            "model":MODEL,"verdict":"BLOCKED_INCOMPLETE_STATE_AUTHORITY_SCAN",
            "error_class":type(exc).__name__,
            "production_backup_authorized":False,
            "production_quarantine_authorized":False,
            "s8_cutover_authorized":False,
        }
    print(json.dumps(result,sort_keys=True,indent=2))
    return 4


if __name__=="__main__":
    raise SystemExit(main())
