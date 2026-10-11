#!/usr/bin/env python3
"""S8 root-only recursive state/ledger and unit inventory, never a backup.

Scans names and metadata only, without reading state/secret contents, writing,
stopping timers or making systemd/network mutations. Always NO CUTOVER.
"""
from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research")
PROTECTED = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
DOMAINS = (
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
UNITS = (
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
)
MAX_ENTRIES = 40000
MAX_DEPTH = 14


def scan_tree(root: Path) -> dict:
    """No content reads, no following symlinks; bounded recursive metadata."""
    result = {
        "path": str(root), "exists": False, "file_count": 0,
        "dir_count": 0, "total_file_bytes": 0, "uids": {},
        "gids": {}, "nested_subdirectories": [],
        "ledger_like_files": [], "dedup_like_files": [],
        "symlinks_or_nonregular": 0, "hardlinked_files": 0,
        "errors": [], "complete": False,
    }
    try:
        base = root.lstat()
    except OSError:
        result["errors"].append("ROOT_MISSING_OR_INACCESSIBLE")
        return result
    if not stat.S_ISDIR(base.st_mode) or stat.S_ISLNK(base.st_mode):
        result["errors"].append("ROOT_NOT_TRUSTED_DIRECTORY")
        return result
    result["exists"] = True
    uids, gids = Counter(), Counter()
    queue = [(root, 0)]
    total = 0
    while queue:
        current, depth = queue.pop()
        if depth > MAX_DEPTH or total >= MAX_ENTRIES:
            result["errors"].append("SCAN_LIMIT_EXCEEDED")
            break
        try:
            with os.scandir(current) as listing:
                items = sorted(list(listing), key=lambda i: i.name)
        except OSError:
            result["errors"].append("CHILD_DIRECTORY_UNREADABLE")
            continue
        for item in items:
            total += 1
            if total > MAX_ENTRIES:
                result["errors"].append("SCAN_ENTRY_CAP")
                break
            try:
                st = item.stat(follow_symlinks=False)
            except OSError:
                result["errors"].append("CHILD_ENTRY_UNREADABLE")
                continue
            uids[str(st.st_uid)] += 1
            gids[str(st.st_gid)] += 1
            rel = Path(item.path).relative_to(root)
            rels = str(rel)
            if stat.S_ISDIR(st.st_mode):
                result["dir_count"] += 1
                if len(result["nested_subdirectories"]) < 65:
                    result["nested_subdirectories"].append(rels)
                queue.append((Path(item.path), depth + 1))
            elif stat.S_ISREG(st.st_mode):
                result["file_count"] += 1
                result["total_file_bytes"] += st.st_size
                if st.st_nlink > 1:
                    result["hardlinked_files"] += 1
                name = item.name.lower()
                if (name.endswith(".jsonl") or name.endswith(".sqlite")
                        or "ledger" in name or "event" in name):
                    if len(result["ledger_like_files"]) < 70:
                        result["ledger_like_files"].append(rels)
                if any(w in name for w in ("dedup", "message", "registry",
                                           "watermark", "offset")):
                    if len(result["dedup_like_files"]) < 70:
                        result["dedup_like_files"].append(rels)
            else:
                result["symlinks_or_nonregular"] += 1
        if total >= MAX_ENTRIES:
            break
    result["uids"] = dict(uids)
    result["gids"] = dict(gids)
    result["complete"] = (not result["errors"] and
                          not result["symlinks_or_nonregular"] and
                          not result["hardlinked_files"])
    return result


def unit_metadata(unit: str) -> dict:
    output = {"unit": unit, "active": "UNKNOWN", "source_hash": "NOT_ATTESTED",
              "error": None}
    try:
        p = subprocess.run([
            "systemctl","show",unit,"-p","ActiveState","-p","FragmentPath",
            "-p","DropInPaths","--no-pager",
        ],capture_output=True,text=True,timeout=4)
        if p.returncode:
            raise RuntimeError("SYSTEMD_QUERY_FAILED")
        props = dict(line.split("=",1) for line in p.stdout.splitlines()
                     if "=" in line)
        output["active"] = props.get("ActiveState","UNKNOWN")
        file = Path(props.get("FragmentPath",""))
        if not str(file).startswith("/etc/systemd/system/"):
            raise RuntimeError("UNIT_PATH_NOT_CANONICAL")
        st = file.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0
                or st.st_mode & 0o022):
            raise RuntimeError("UNIT_SOURCE_UNTRUSTED")
        output["source_hash"] = hashlib.sha256(file.read_bytes()).hexdigest()
        output["dropins_present"] = bool(props.get("DropInPaths"))
        # If there are drop-ins, the unit snapshot needs them as separate files.
        if output["dropins_present"]:
            output["error"] = "DROPIN_BYTES_REQUIRE_SEPARATE_COVERAGE"
    except (OSError,RuntimeError) as exc:
        output["error"] = str(exc) if isinstance(exc,RuntimeError) else "READ_ERROR"
    return output


def collect() -> dict:
    data = [scan_tree(ROOT / name) for name in DOMAINS]
    data.append(scan_tree(PROTECTED))
    units = [unit_metadata(n) for n in UNITS]
    missing = [d["path"] for d in data if not d["exists"]]
    partial = [d["path"] for d in data if not d["complete"]]
    st = os.statvfs("/opt/bottrade-spot")
    result = {
        "model": "S8_RECURSIVE_STATE_LEDGER_UNIT_READONLY_INVENTORY_V1",
        "at_utc": datetime.now(UTC).isoformat(),
        "privileged_scan": os.geteuid() == 0,
        "domains": data, "units": units,
        "missing_roots": missing,
        "incomplete_roots": partial,
        "free_bytes_at_release_fs": st.f_bavail * st.f_frsize,
        "estimated_scanned_data_bytes": sum(r["total_file_bytes"] for r in data),
        "snapshot_is_atomic": False,
        "writers_frozen": False,
        "independent_scheduler_owner_complete": False,
        "rollback_restore_tested": False,
        "rollback_release_ledger_dedup_parity": "NOT_ATTESTED",
        "transitive_live_order_block": "NOT_ATTESTED",
        "cutover_authorized": False,
        "verdict": "BLOCKED_NO_S8_PAPER_CUTOVER",
    }
    return result


def main() -> int:
    if os.geteuid() != 0:
        print(json.dumps({"verdict": "BLOCKED_ROOT_REQUIRED",
                          "cutover_authorized": False}, sort_keys=True))
        return 40
    print(json.dumps(collect(), indent=2, sort_keys=True))
    return 4


if __name__ == "__main__":
    sys.exit(main())
