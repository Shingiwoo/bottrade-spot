#!/usr/bin/env python3
"""S8 isolated BS-only native discovery epoch marker, inert bootstrap.

Never creates S8 PAPER cutover approval, never enables/starts units, never
creates/changes READY or PAPER state. Operator root only, exact-release gate.
"""
from __future__ import annotations
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import pwd
import stat
import subprocess

NEW = "1dfe2c311d9a24af351d9370028224529be1340f"
OLD = "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
BASE = Path("/var/lib/bottrade-spot-s8")
BS = BASE / "bs"
MARKER = BS / "CUTOVER_AT"
RELEASE = Path("/opt/bottrade-spot/releases") / NEW
FIX = RELEASE / "app/scripts/spot_v4_bs_fresh_rotation_refresh_v1.py"
FIX_SHA = "7e320a00d8691e1b864cb60a4a4a37472dee8d2485a6f7a1fb65eb43ce18e219"
GUARD = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
LEGACY = ("spot-v4-unified-bs-v1.timer",
          "spot-v4-canonical-signal-dev-paper-v1.timer",
          "spot-v4-storage-housekeeping.timer")
CANDIDATES = ("spot-s8-unified-bs-paper.service",
              "spot-s8-signal-dev-paper.service",
              "spot-s8-public-market-bs.service",
              "spot-s8-public-market-paper.service",
              "spot-s8-telegram-notifier.service")


def show(unit: str) -> dict[str, str]:
    proc = subprocess.run(["systemctl", "show", unit, "-p",
                           "LoadState,ActiveState,UnitFileState,ExecStart"],
                          capture_output=True, text=True, timeout=6)
    if proc.returncode:
        raise RuntimeError("systemd_check_failed")
    return dict(line.split("=", 1) for line in proc.stdout.splitlines() if "=" in line)


def preflight() -> tuple[int, int]:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    if GUARD.exists() or GUARD.is_symlink():
        raise RuntimeError("paper_cutover_guard_forbidden")
    if BS.exists() or BS.is_symlink():
        raise RuntimeError("bs_state_already_exists")
    st = BASE.lstat()
    if (BASE.is_symlink() or not stat.S_ISDIR(st.st_mode) or
            st.st_uid != 0 or (st.st_mode & 0o022)):
        raise RuntimeError("state_parent_untrusted")
    for unit in LEGACY:
        info = show(unit)
        if (info.get("LoadState"), info.get("ActiveState"),
                info.get("UnitFileState")) != ("loaded", "active", "enabled"):
            raise RuntimeError("legacy_timer_changed")
    for unit in CANDIDATES:
        info = show(unit)
        if (info.get("LoadState"), info.get("ActiveState"),
                info.get("UnitFileState")) != ("loaded", "inactive", "disabled"):
            raise RuntimeError("s8_unit_not_inert")
        if unit in CANDIDATES[:2] and OLD not in info.get("ExecStart", ""):
            raise RuntimeError("s8_candidate_pointer_unexpected")
    for p in (RELEASE, RELEASE / "app", RELEASE / "venv"):
        st = p.lstat()
        if (p.is_symlink() or not stat.S_ISDIR(st.st_mode) or
                st.st_uid != 0 or st.st_mode & 0o022):
            raise RuntimeError("release_directory_untrusted")
    st = FIX.lstat()
    if (FIX.is_symlink() or not stat.S_ISREG(st.st_mode) or
            st.st_uid != 0 or st.st_mode & 0o022 or
            hashlib.sha256(FIX.read_bytes()).hexdigest() != FIX_SHA):
        raise RuntimeError("immutable_bs_fix_not_attested")
    owner = pwd.getpwnam("spotv4bs")
    if owner.pw_uid <= 0 or owner.pw_name != "spotv4bs":
        raise RuntimeError("bs_uid_invalid")
    return owner.pw_uid, owner.pw_gid


def apply() -> dict:
    uid, gid = preflight()
    created = False
    try:
        os.mkdir(BS, 0o700)
        created = True
        os.chown(BS, uid, gid)
        os.chmod(BS, 0o700)
        # Actual UTC bootstrap time; cannot admit pre-bootstrap observations.
        epoch = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        fd = os.open(MARKER, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                     getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "w", encoding="ascii") as out:
            out.write(epoch + "\n")
            out.flush()
            os.fsync(out.fileno())
        os.chown(MARKER, uid, gid)
        os.chmod(MARKER, 0o600)
        if BS.stat().st_uid != uid or MARKER.stat().st_uid != uid:
            raise RuntimeError("bs_marker_owner_invalid")
        if GUARD.exists() or GUARD.is_symlink():
            raise RuntimeError("paper_cutover_guard_race")
        for u in LEGACY:
            i = show(u)
            if (i.get("ActiveState"), i.get("UnitFileState")) != ("active", "enabled"):
                raise RuntimeError("legacy_timer_race")
        for u in CANDIDATES:
            i = show(u)
            if (i.get("ActiveState"), i.get("UnitFileState")) != ("inactive", "disabled"):
                raise RuntimeError("s8_candidate_race")
        return {"result": "PASS_INERT_S8_BS_NATIVE_EPOCH_BOOTSTRAP",
                "cutover_at_utc": epoch, "bs_uid": uid, "bs_mode": "0700",
                "native_marker_mode": "0600",
                "legacy_data_copied": False, "ready_generated": False,
                "candidate_started": False, "paper_cutover": False,
                "telegram_sent": False, "be_live_change": False}
    except BaseException:
        if created and BS.is_dir() and not BS.is_symlink():
            # Since this helper never starts BS or writes other state, reject
            # foreign writes rather than deleting an unexpected new subtree.
            names = {p.name for p in BS.iterdir()}
            if names.issubset({"CUTOVER_AT"}):
                MARKER.unlink(missing_ok=True)
                BS.rmdir()
        raise


def main() -> int:
    try:
        result = apply()
    except Exception as exc:
        why = str(exc).split(":")[0]
        if not why.replace("_", "").isalnum() or len(why) > 110:
            why = type(exc).__name__
        print(json.dumps({"result": "BLOCKED_" + why, "paper_cutover": False,
                          "candidate_started": False, "be_live_change": False}))
        return 4
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
