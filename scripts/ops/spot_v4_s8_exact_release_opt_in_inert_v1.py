#!/usr/bin/env python3
"""S8 candidate-only exact-release opt-in in disabled unit drop-ins.

Requires prior 703/703 PAPER identity staging receipt. Never starts a service,
changes any legacy timer, modifies immutable release, or creates PAPER epoch.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import pwd
import stat
import subprocess

RELEASE_SHA = "3b433d6758c152d1a01166e0ae2fd08971e51303"
APP = Path("/opt/bottrade-spot/releases") / RELEASE_SHA / "app"
PYTHON = APP.parent / "venv/bin/python"
ROOT = Path("/var/lib/bottrade-spot-s8")
UNIT_DIR = Path("/etc/systemd/system")
GUARD = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
UNIT_HASHES = {
    "bs": ("spot-s8-unified-bs-paper.service",
           "346e43bb929af8cd573ba7e76e1f8c1daff2678916864c4723ebe13484aa2dc9"),
    "paper": ("spot-s8-signal-dev-paper.service",
              "8accee949d8909828a423b284651174ee44058b23767a1179f30d0ae9235c817"),
}
IDENTITY_HASHES = {
    "telegram/public_signal_ids_v1.json":
        "fb2480ae87cf64a6387f7af63c0aad24efd93dee5f22b81753f7458c741b172c",
    "telegram/messages.json":
        "261e568319757bf8b53ff1ab1ae69f05a1e72b9a664f87eeb0848d5dbac5a741",
}
EXISTING_PAPER_DROP = (UNIT_DIR / UNIT_HASHES["paper"][0]).with_name(
    UNIT_HASHES["paper"][0] + ".d"
) / "10-explicit-candidate-ready.conf"
FILENAME = "20-s8-exact-release-env.conf"
LEGACY_TIMERS = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def override(role: str) -> bytes:
    if role not in UNIT_HASHES:
        raise ValueError("unknown S8 role")
    return (
        "[Service]\n"
        f"Environment=SPOT_V4_S8_EXACT_MERGED_SHA={RELEASE_SHA}\n"
        f"Environment=SPOT_V4_S8_MUTABLE_RUNTIME_ROOT={ROOT / role}\n"
        f"Environment=SPOT_V4_S8_TRUSTED_PYTHON={PYTHON}\n"
    ).encode("ascii")


def systemctl(property_name: str, unit: str) -> str:
    p = subprocess.run(["systemctl", property_name, unit],
                       capture_output=True, text=True, timeout=7)
    # systemctl is-active/inactive and is-enabled/disabled return nonzero with a valid status.\n    return p.stdout.strip()


def trusted_regular(path: Path, expected_hash: str) -> None:
    s = path.lstat()
    if (not stat.S_ISREG(s.st_mode) or path.is_symlink() or s.st_uid != 0 or
            (s.st_mode & 0o022) or digest(path) != expected_hash):
        raise RuntimeError("unexpected_root_owned_file_" + path.name)


def gate() -> None:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    if GUARD.exists() or GUARD.is_symlink():
        raise RuntimeError("cutover_guard_exists")
    for timer in LEGACY_TIMERS:
        if (systemctl("is-active", timer) != "active" or
                systemctl("is-enabled", timer) != "enabled"):
            raise RuntimeError("legacy_timer_changed")
    for role, (unit, expected_hash) in UNIT_HASHES.items():
        if (systemctl("is-active", unit) != "inactive" or
                systemctl("is-enabled", unit) != "disabled"):
            raise RuntimeError("candidate_not_inert_" + role)
        trusted_regular(UNIT_DIR / unit, expected_hash)
    paper = ROOT / "paper"
    s = paper.lstat()
    account = pwd.getpwnam("spotv4paper")
    if (paper.is_symlink() or not stat.S_ISDIR(s.st_mode) or
            s.st_uid != account.pw_uid or s.st_gid != account.pw_gid or
            stat.S_IMODE(s.st_mode) != 0o700):
        raise RuntimeError("paper_state_identity_unsafe")
    for rel, expected_hash in IDENTITY_HASHES.items():
        path = paper / rel
        st = path.lstat()
        if (not stat.S_ISREG(st.st_mode) or path.is_symlink() or
                st.st_uid != account.pw_uid or st.st_gid != account.pw_gid or
                stat.S_IMODE(st.st_mode) != 0o600 or
                digest(path) != expected_hash):
            raise RuntimeError("staged_identity_changed_" + path.name)
    st = EXISTING_PAPER_DROP.lstat()
    data = EXISTING_PAPER_DROP.read_text(encoding="utf-8")
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or
            (st.st_mode & 0o022) or
            "--ready-feed /var/lib/bottrade-spot-s8/bs/research/" not in data or
            "--telegram-mode disabled" not in data or
            "--telegram-mode live" in data):
        raise RuntimeError("candidate_ready_override_missing")
    for path in (APP, PYTHON):
        st = path.lstat()
        if path.is_symlink() or st.st_uid != 0 or st.st_mode & 0o022:
            raise RuntimeError("immutable_release_untrusted")


def write_exclusive(path: Path, content: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "wb") as out:
        out.write(content)
        out.flush()
        os.fsync(out.fileno())


def apply() -> dict:
    gate()
    created_files: list[Path] = []
    created_dirs: list[Path] = []
    try:
        for role, (unit, _) in UNIT_HASHES.items():
            folder = UNIT_DIR / (unit + ".d")
            if folder.exists() or folder.is_symlink():
                st = folder.lstat()
                if (folder.is_symlink() or not stat.S_ISDIR(st.st_mode) or
                        st.st_uid != 0 or st.st_mode & 0o022):
                    raise RuntimeError("unit_dropin_directory_unsafe")
            else:
                os.mkdir(folder, 0o755)
                created_dirs.append(folder)
            path = folder / FILENAME
            if path.exists() or path.is_symlink():
                raise RuntimeError("unit_dropin_already_exists")
            write_exclusive(path, override(role))
            created_files.append(path)
        subprocess.run(["systemctl", "daemon-reload"], timeout=20, check=True,
                       capture_output=True, text=True)
        subprocess.run(["systemd-analyze", "verify",
                        *(str(UNIT_DIR / row[0]) for row in UNIT_HASHES.values())],
                       timeout=25, check=True, capture_output=True, text=True)
        for role, (unit, _) in UNIT_HASHES.items():
            if (systemctl("is-active", unit) != "inactive" or
                    systemctl("is-enabled", unit) != "disabled"):
                raise RuntimeError("unit_not_inert_after_reload_" + role)
        return {
            "result": "PASS_S8_INERT_EXACT_RELEASE_ENV",
            "candidate_unit_dropins": 2,
            "exact_immutable_sha": RELEASE_SHA,
            "legacy_timers_changed": False,
            "telegram_mode": "disabled",
            "candidate_started": False,
            "paper_cutover": False,
            "be_live_change": False,
        }
    except BaseException:
        for path in reversed(created_files):
            path.unlink(missing_ok=True)
        for folder in reversed(created_dirs):
            try:
                folder.rmdir()
            except OSError:
                pass
        subprocess.run(["systemctl", "daemon-reload"], timeout=20,
                       capture_output=True, check=False)
        raise


def main() -> int:
    try:
        if os.geteuid() != 0:
            raise RuntimeError("root_required")
        result = apply()
    except Exception as exc:
        kind = str(exc).split(":")[0]
        if len(kind) > 110 or not kind.replace("_", "").isalnum():
            kind = type(exc).__name__
        print(json.dumps({"result": "BLOCKED_" + kind,
                          "paper_cutover": False, "be_live_change": False}))
        return 4
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
