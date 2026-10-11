#!/usr/bin/env python3
"""S8 P0.2: read-only production Sonar orphan evidence; fixture-only recovery.

NEVER move, modify or delete real research-state files. Only a deliberately
marked, unprivileged temporary fixture supports rename and restore rehearsal.
No source imports outside stdlib, no subprocess writers, no root actions.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
import time

MODEL = "SPOT_S8_P02_ORPHAN_RECOVERY_EVIDENCE_V1"
PRODUCTION_STATE = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_unified_attention_sonar_v1"
)
PATTERN = re.compile(
    r"^\.(forward_state|forward_latest|forward_v2_state|forward_v2_latest)\.json\.([0-9]+)\.tmp$"
)
MIN_AGE_SECONDS = 24 * 3600
MAX_ENTRIES = 6000
MAX_FIXTURE_BYTES = 8 * 1024 * 1024
FIXTURE_MARKER = ".S8_P02_SYNTHETIC_ONLY_DO_NOT_USE_PRODUCTION"


class QuarantineBlocked(RuntimeError):
    pass


def _safe_dir(path: Path) -> None:
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode):
        raise QuarantineBlocked("DIRECTORY_NOT_TRUSTED")


def _metadata(root: Path, *, now: float, owner_uid: int = 0) -> dict:
    _safe_dir(root)
    entries: dict[str, dict] = {}
    temp_bytes = 0
    unmatched = 0
    for item in sorted(root.iterdir(), key=lambda p: p.name):
        if len(entries) + unmatched >= MAX_ENTRIES:
            raise QuarantineBlocked("ENTRY_LIMIT_EXCEEDED")
        if not item.name.endswith(".tmp"):
            unmatched += 1
            continue
        st = item.lstat()  # No following links or reading file contents.
        m = PATTERN.fullmatch(item.name)
        if not m:
            entries[item.name] = {
                "status": "UNEXPECTED_TEMP_NAME",
                "size": st.st_size, "inode": st.st_ino, "device": st.st_dev,
                "uid": st.st_uid, "mode": stat.S_IMODE(st.st_mode),
                "links": st.st_nlink, "mtime_ns": st.st_mtime_ns,
                "ctime_ns": st.st_ctime_ns,
            }
            temp_bytes += st.st_size
            continue
        pid = int(m.group(2))
        age = max(0, now - st.st_mtime)
        reasons = []
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
            reasons.append("NONREGULAR_OR_HARDLINK")
        if st.st_uid != owner_uid:
            reasons.append("UNEXPECTED_OWNER")
        if age < MIN_AGE_SECONDS:
            reasons.append("TOO_RECENT")
        if (Path("/proc") / str(pid)).exists():
            reasons.append("PID_PRESENT")
        if not reasons:
            reasons.append("STALE_CANDIDATE_NOT_AUTHORIZED_FOR_MOVE")
        entries[item.name] = {
            "status": ",".join(reasons),
            "pid": pid,
            "size": st.st_size,
            "inode": st.st_ino,
            "device": st.st_dev,
            "uid": st.st_uid,
            "mode": stat.S_IMODE(st.st_mode),
            "links": st.st_nlink,
            "mtime_ns": st.st_mtime_ns,
            "ctime_ns": st.st_ctime_ns,
            "age_seconds": int(age),
        }
        temp_bytes += st.st_size
    return {"entries": entries, "temp_bytes": temp_bytes, "other_entries": unmatched}


def metadata_fingerprint(scan: dict) -> str:
    """Age is excluded to avoid false drift from elapsed test time."""
    data = {k: {f:v for f,v in d.items() if f not in ("age_seconds", "status")}
            for k,d in scan["entries"].items()}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def production_observation(*, wait_seconds: float = 1.0,
                           sleep_fn=time.sleep) -> dict:
    if not (0 <= wait_seconds <= 10):
        raise QuarantineBlocked("WAIT_OUT_OF_RANGE")
    t1 = time.time()
    first = _metadata(PRODUCTION_STATE, now=t1)
    sleep_fn(wait_seconds)
    second = _metadata(PRODUCTION_STATE, now=time.time())
    stable = metadata_fingerprint(first) == metadata_fingerprint(second)
    candidates = [
        (name, d) for name,d in second["entries"].items()
        if d["status"] == "STALE_CANDIDATE_NOT_AUTHORIZED_FOR_MOVE"
    ]
    units = {}
    for unit in (
        "spot-v4-unified-bs-v1.timer",
        "spot-v4-canonical-signal-dev-paper-v1.timer",
        "spot-v4-unified-bs-v1.service",
        "spot-v4-canonical-signal-dev-paper-v1.service",
    ):
        p = subprocess.run(
            ["systemctl","show",unit,"-p","ActiveState","--no-pager"],
            capture_output=True,text=True,timeout=4,
        )
        units[unit] = (
            next((s.partition("=")[2] for s in p.stdout.splitlines()
                  if s.startswith("ActiveState=")), "UNKNOWN")
            if p.returncode == 0 else "UNKNOWN"
        )
    return {
        "model": MODEL,
        "at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "PRODUCTION_METADATA_READONLY",
        "source_root": str(PRODUCTION_STATE),
        "file_count": len(second["entries"]),
        "temp_bytes": second["temp_bytes"],
        "metadata_stable_across_two_scans": stable,
        "metadata_sha256": metadata_fingerprint(second),
        "stale_candidates_over_24h": len(candidates),
        "stale_candidate_bytes": sum(v["size"] for _,v in candidates),
        "recent_or_unsafe": len(second["entries"]) - len(candidates),
        "candidate_names_sample": [n for n,_ in candidates[:6]],
        "units": units,
        "all_writers_frozen": False,
        "live_fd_zero_attested": False,
        "production_quarantine_performed": False,
        "snapshot_atomic": False,
        "rollback_restore_tested": False,
        "cutover_authorized": False,
        "verdict": "OBSERVATION_ONLY_WRITER_FREEZE_REQUIRED",
    }


def _fixture_root(root: Path) -> Path:
    """Unprivileged isolated /tmp fixture only. Impossible on production root."""
    if os.geteuid() == 0 or not root.is_absolute() or root.is_symlink():
        raise QuarantineBlocked("ROOT_OR_UNSAFE_FIXTURE")
    base = Path(tempfile.gettempdir()).resolve()
    real = root.resolve(strict=True)
    if (not real.is_relative_to(base)
            or not real.name.startswith("spot_s8_p02_fixture_")
            or not (real / FIXTURE_MARKER).is_file()):
        raise QuarantineBlocked("NOT_A_MARKED_TEMP_FIXTURE")
    _safe_dir(real)
    return real


def fixture_quarantine(root: Path, *, now: float) -> dict:
    """Bounded synthetic-only rename with complete recovery receipt."""
    root = _fixture_root(root)
    source = root / "state"
    vault = root / "quarantine"
    _safe_dir(source)
    if vault.exists():
        raise QuarantineBlocked("VAULT_ALREADY_PRESENT")
    manifest = _metadata(source, now=now, owner_uid=os.geteuid())
    candidates = [
        (name, row) for name,row in manifest["entries"].items()
        if row["status"] == "STALE_CANDIDATE_NOT_AUTHORIZED_FOR_MOVE"
    ]
    if not candidates or sum(d["size"] for _,d in candidates) > MAX_FIXTURE_BYTES:
        raise QuarantineBlocked("FIXTURE_EMPTY_OR_TOO_LARGE")
    # Preflight complete before the first rename; never touch non-candidates.
    for name,row in candidates:
        if (source/name).lstat().st_ino != row["inode"]:
            raise QuarantineBlocked("CANDIDATE_CHANGED")
    vault.mkdir(mode=0o700)
    record = {"model": MODEL, "fixture_only": True,
              "production_quarantine": False, "items": []}
    try:
        for name,row in candidates:
            current = (source/name).lstat()
            if (current.st_ino != row["inode"] or
                    current.st_mtime_ns != row["mtime_ns"] or
                    current.st_size != row["size"] or
                    current.st_nlink != 1):
                raise QuarantineBlocked("CANDIDATE_RACE_DETECTED")
            os.rename(source/name, vault/name)
            item = {"name":name,"sha256":None,
                    "size":row["size"],"inode":row["inode"]}
            record["items"].append(item)
            item["sha256"] = hashlib.sha256((vault/name).read_bytes()).hexdigest()
        (vault/"receipt.json").write_text(json.dumps(record, indent=2,sort_keys=True))
    except BaseException:
        # Restore only our own successful moves if receipt creation failed.
        for item in reversed(record["items"]):
            src, dst = vault/item["name"], source/item["name"]
            if src.exists() and not dst.exists():
                os.rename(src,dst)
        raise
    return record


def fixture_restore(root: Path) -> dict:
    root = _fixture_root(root)
    source, vault = root/"state", root/"quarantine"
    _safe_dir(source)
    _safe_dir(vault)
    record = json.loads((vault/"receipt.json").read_text())
    if record.get("fixture_only") is not True or record.get("production_quarantine") is not False:
        raise QuarantineBlocked("RECEIPT_NOT_SYNTHETIC")
    for item in record["items"]:
        name = item["name"]
        if not PATTERN.fullmatch(name):
            raise QuarantineBlocked("NAME_TAMPER")
        src,dst = vault/name,source/name
        if dst.exists() or not src.is_file() or src.is_symlink():
            raise QuarantineBlocked("RESTORE_COLLISION_OR_MISSING")
        st=src.lstat()
        if (st.st_ino != item["inode"] or st.st_size != item["size"] or
                hashlib.sha256(src.read_bytes()).hexdigest()!=item["sha256"]):
            raise QuarantineBlocked("RECOVERY_RECEIPT_PARITY_FAILED")
    for item in record["items"]:
        os.rename(vault/item["name"],source/item["name"])
    return {"status":"SYNTHETIC_RESTORE_PASS","restored":len(record["items"]),
            "production_rollback_tested":False}


def main() -> int:
    if len(sys.argv) != 1:
        print("USAGE: python -B script.py  # production observation only")
        return 42
    if os.geteuid() == 0:
        print("BLOCKED_ROOT_EXECUTION_NOT_REQUIRED")
        return 40
    print(json.dumps(production_observation(),sort_keys=True,indent=2))
    return 4  # Always NO-GO, never a remediation action.


if __name__=="__main__":
    sys.exit(main())
