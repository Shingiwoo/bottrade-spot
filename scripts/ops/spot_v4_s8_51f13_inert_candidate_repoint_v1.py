#!/usr/bin/env python3
"""Inert S8 BS/PAPER candidate-only immutable release pointer switch.

No candidate service is started/enabled. Existing 10/20 drop-ins and original
unit files stay unchanged. Rollback removes only new 30 drop-ins and reloads.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import pwd
import stat
import subprocess

OLD = "3b433d6758c152d1a01166e0ae2fd08971e51303"
NEW = "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
ROOT = Path("/opt/bottrade-spot/releases")
OLD_ROOT = ROOT / OLD
NEW_ROOT = ROOT / NEW
STATE = Path("/var/lib/bottrade-spot-s8")
CUTOVER = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
UNIT_ROOT = Path("/etc/systemd/system")
FILENAME = "30-s8-51f13-release-pointer.conf"

UNITS = {
    "bs": (
        "spot-s8-unified-bs-paper.service",
        "346e43bb929af8cd573ba7e76e1f8c1daff2678916864c4723ebe13484aa2dc9",
    ),
    "paper": (
        "spot-s8-signal-dev-paper.service",
        "8accee949d8909828a423b284651174ee44058b23767a1179f30d0ae9235c817",
    ),
}
OLD_DROP_HASHES = {
    "bs": {
        "20-s8-exact-release-env.conf":
            "0f3c5f16533ef10f88acb86fbf300451accf19a334d8dd0d5077caeece79e9f9",
    },
    "paper": {
        "10-explicit-candidate-ready.conf":
            "16b5a8a8014d34fb6218872c8e5a207dfa11792c11518a297d168d6aa0deb379",
        "20-s8-exact-release-env.conf":
            "c420b7acb2e2e35d9e21f4ac95ba7f7e2f9d287c127cfa38b68c682e80cfa7aa",
    },
}
RELEASE_HASHES = {
    "app/scripts/spot_v4_strategy_matrix_shadow_v1.py":
        "dd2a62feb1caa6b25a6dbe97ab80f98825fd05a2f2112f44b8242d0d022ebead",
    "app/scripts/spot_v4_canonical_signal_dev_paper_v1.py":
        "4e77c930318f4e2bbb19abeb3acb5b46f4c1dc8174dc426e6572cda6e86d75db",
    "app/scripts/spot_v4_bs_pure_discovery_refresh_v1.py":
        "82774d295083ff641d833e7bd104074ba284bd3b787bf1b9c1a73c666f1114d5",
    "venv/bin/python":
        "52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41",
}
ID_HASHES = {
    "telegram/public_signal_ids_v1.json":
        "fb2480ae87cf64a6387f7af63c0aad24efd93dee5f22b81753f7458c741b172c",
    "telegram/messages.json":
        "261e568319757bf8b53ff1ab1ae69f05a1e72b9a664f87eeb0848d5dbac5a741",
}
LEGACY_TIMERS = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
)
OTHER_CANDIDATES = (
    "spot-s8-public-market-bs.service",
    "spot-s8-public-market-paper.service",
    "spot-s8-telegram-notifier.service",
)


def checksum(file: Path) -> str:
    return hashlib.sha256(file.read_bytes()).hexdigest()


def show(unit: str) -> dict[str, str]:
    proc = subprocess.run(
        ["systemctl", "show", unit, "-p",
         "LoadState,ActiveState,UnitFileState,ExecStart,WorkingDirectory,"
         "Environment,PrivateNetwork,RestrictAddressFamilies,IPAddressDeny,"
         "NoNewPrivileges,User,Group"],
        capture_output=True, text=True, timeout=8,
    )
    if proc.returncode:
        raise RuntimeError("systemd_read_failed")
    return dict(line.split("=", 1) for line in proc.stdout.splitlines() if "=" in line)


def check_unit_inert(unit: str, *, timer: bool) -> None:
    data = show(unit)
    want = ("active", "enabled") if timer else ("inactive", "disabled")
    if data.get("LoadState") != "loaded" or (
        data.get("ActiveState"), data.get("UnitFileState")
    ) != want:
        raise RuntimeError("service_state_changed")


def trusted_regular(path: Path, digest: str, *, uid: int = 0, mode: int | None = None) -> None:
    st = path.lstat()
    if (path.is_symlink() or not stat.S_ISREG(st.st_mode) or
            st.st_uid != uid or st.st_mode & 0o022 or
            (mode is not None and stat.S_IMODE(st.st_mode) != mode) or
            checksum(path) != digest):
        raise RuntimeError("release_or_unit_hash_owner_mode_mismatch")


def trusted_root_dir(path: Path) -> None:
    st = path.lstat()
    if (path.is_symlink() or not stat.S_ISDIR(st.st_mode) or
            st.st_uid != 0 or st.st_mode & 0o022):
        raise RuntimeError("release_directory_not_trusted")


def expected_argv(role: str) -> str:
    prefix = str(NEW_ROOT / "venv/bin/python")
    if role == "bs":
        return (
            f"{prefix} {NEW_ROOT}/app/scripts/spot_v4_strategy_matrix_shadow_v1.py"
            f" --app-root {STATE}/bs"
        )
    if role == "paper":
        return (
            f"{prefix} {NEW_ROOT}/app/scripts/spot_v4_canonical_signal_dev_paper_v1.py"
            f" --ready-feed {STATE}/bs/research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
            f" --state-root {STATE}/paper --telegram-mode disabled"
        )
    raise ValueError("unrecognized_role")


def render(role: str) -> bytes:
    script = expected_argv(role)
    app = NEW_ROOT / "app"
    return (
        "[Service]\n"
        f"WorkingDirectory={app}\n"
        f"Environment=PYTHONPATH={app}\n"
        f"Environment=SPOT_V4_S8_TRUSTED_CODE_ROOT={app}\n"
        f"Environment=SPOT_V4_S8_EXACT_MERGED_SHA={NEW}\n"
        f"Environment=SPOT_V4_S8_MUTABLE_RUNTIME_ROOT={STATE / role}\n"
        f"Environment=SPOT_V4_S8_TRUSTED_PYTHON={NEW_ROOT / 'venv/bin/python'}\n"
        "ExecStart=\n"
        f"ExecStart={script}\n"
    ).encode("ascii")


def preflight() -> None:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    if CUTOVER.exists() or CUTOVER.is_symlink():
        raise RuntimeError("paper_cutover_guard_exists")
    for timer in LEGACY_TIMERS:
        check_unit_inert(timer, timer=True)
    for unit in OTHER_CANDIDATES:
        check_unit_inert(unit, timer=False)
    for role, (unit, expected) in UNITS.items():
        check_unit_inert(unit, timer=False)
        trusted_regular(UNIT_ROOT / unit, expected, mode=0o644)
        data = show(unit)
        if (data.get("User") != "spotv4" + role or
                data.get("Group") != "spotv4" + role or
                data.get("PrivateNetwork") != "yes" or
                data.get("RestrictAddressFamilies") != "AF_UNIX" or
                "0.0.0.0/0" not in data.get("IPAddressDeny", "") or
                data.get("NoNewPrivileges") != "yes" or
                OLD not in data.get("ExecStart", "") or
                OLD not in data.get("WorkingDirectory", "")):
            raise RuntimeError("candidate_security_or_release_mismatch")
        folder = UNIT_ROOT / (unit + ".d")
        trusted_root_dir(folder)
        for name, digest in OLD_DROP_HASHES[role].items():
            trusted_regular(folder / name, digest, mode=0o644)
        new_file = folder / FILENAME
        if new_file.exists() or new_file.is_symlink():
            raise RuntimeError("candidate_release_dropin_already_exists")
    for sha in (OLD, NEW):
        trusted_root_dir(ROOT / sha)
        trusted_root_dir(ROOT / sha / "app")
        trusted_root_dir(ROOT / sha / "venv")
    for relative, digest in RELEASE_HASHES.items():
        trusted_regular(NEW_ROOT / relative, digest)
    # Staged immutable Python, old-root release kept byte-identical.
    trusted_regular(
        OLD_ROOT / "app/scripts/spot_v4_strategy_matrix_shadow_v1.py",
        RELEASE_HASHES["app/scripts/spot_v4_strategy_matrix_shadow_v1.py"],
    )
    trusted_regular(
        OLD_ROOT / "app/scripts/spot_v4_canonical_signal_dev_paper_v1.py",
        RELEASE_HASHES["app/scripts/spot_v4_canonical_signal_dev_paper_v1.py"],
    )
    paper = STATE / "paper"
    st = paper.lstat()
    u = pwd.getpwnam("spotv4paper")
    if (paper.is_symlink() or not stat.S_ISDIR(st.st_mode) or
            st.st_uid != u.pw_uid or st.st_gid != u.pw_gid or
            stat.S_IMODE(st.st_mode) != 0o700):
        raise RuntimeError("staged_paper_dir_ownership_mismatch")
    for relative, digest in ID_HASHES.items():
        trusted_regular(paper / relative, digest, uid=u.pw_uid, mode=0o600)


def attest_effective(role: str) -> None:
    unit = UNITS[role][0]
    values = show(unit)
    command = values.get("ExecStart", "")
    if (NEW not in command or OLD in command or
            str(NEW_ROOT / "venv/bin/python") not in command or
            str(NEW_ROOT / "app/scripts") not in command or
            expected_argv(role).split(" --", 1)[0] not in command):
        raise RuntimeError("effective_candidate_execstart_wrong_" + role)
    if values.get("WorkingDirectory") != str(NEW_ROOT / "app"):
        raise RuntimeError("effective_candidate_workdir_wrong_" + role)
    environment = values.get("Environment", "").split()
    expected = (
        f"PYTHONPATH={NEW_ROOT}/app",
        f"SPOT_V4_S8_TRUSTED_CODE_ROOT={NEW_ROOT}/app",
        f"SPOT_V4_S8_EXACT_MERGED_SHA={NEW}",
        f"SPOT_V4_S8_MUTABLE_RUNTIME_ROOT={STATE / role}",
        f"SPOT_V4_S8_TRUSTED_PYTHON={NEW_ROOT}/venv/bin/python",
    )
    if any(field not in environment for field in expected):
        raise RuntimeError("effective_candidate_env_wrong_" + role)
    if (values.get("PrivateNetwork") != "yes" or
            values.get("RestrictAddressFamilies") != "AF_UNIX" or
            values.get("NoNewPrivileges") != "yes"):
        raise RuntimeError("effective_sandbox_lost_" + role)
    check_unit_inert(unit, timer=False)


def apply() -> dict:
    preflight()
    created: list[Path] = []
    try:
        for role, (unit, _) in UNITS.items():
            file = UNIT_ROOT / (unit + ".d") / FILENAME
            fd = os.open(
                file,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
                0o644,
            )
            with os.fdopen(fd, "wb") as stream:
                stream.write(render(role))
                stream.flush()
                os.fsync(stream.fileno())
            os.chmod(file, 0o644)
            created.append(file)
        subprocess.run(["systemctl", "daemon-reload"], check=True,
                       capture_output=True, text=True, timeout=20)
        subprocess.run(
            ["systemd-analyze", "verify",
             *(str(UNIT_ROOT / UNITS[r][0]) for r in ("bs", "paper"))],
            check=True, capture_output=True, text=True, timeout=25,
        )
        attest_effective("bs")
        attest_effective("paper")
        for u in LEGACY_TIMERS:
            check_unit_inert(u, timer=True)
        for u in OTHER_CANDIDATES:
            check_unit_inert(u, timer=False)
        return {
            "result": "PASS_S8_NEW_RELEASE_UNIT_POINTERS_INERT",
            "code_sha": NEW,
            "unit_pointers_switched": 2,
            "effective_sha_and_workdir_parity": "2_OF_2_PASS",
            "old_release_preserved": True,
            "public_id_and_dedup_703_sha_preserved": True,
            "candidate_units_active": False,
            "paper_cutover": False,
            "notifier_started": False,
            "legacy_timers_changed": False,
            "be_live_change": False,
        }
    except BaseException:
        for path in reversed(created):
            path.unlink(missing_ok=True)
        subprocess.run(["systemctl", "daemon-reload"], capture_output=True,
                       timeout=20, check=False)
        raise


def main() -> int:
    try:
        result = apply()
    except Exception as exc:
        label = str(exc).split(":", 1)[0]
        if not label.replace("_", "").isalnum() or len(label) > 110:
            label = type(exc).__name__
        print(json.dumps({
            "result": "BLOCKED_" + label,
            "candidate_started": False,
            "paper_cutover": False,
            "be_live_change": False,
        }))
        return 4
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
