#!/usr/bin/env python3
"""Operator-only S8 PAPER identity staging; never starts or enables S8.

Copies only locked legacy ID/message metadata into NEW nonroot-owned PAPER
namespace, pins PAPER --ready-feed to S8 BS root, and leaves epoch activation
absent. No secret .env, Telegram bot token, root ledger copy, or service stop.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import pwd
import shutil
import stat
import subprocess
import sys

SOURCE_SHA = "3b433d6758c152d1a01166e0ae2fd08971e51303"
APP = Path("/opt/bottrade-spot/releases") / SOURCE_SHA / "app"
PYTHON = APP.parent / "venv/bin/python"
LEGACY = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1")
CANDIDATE_PARENT = Path("/var/lib/bottrade-spot-s8")
PAPER = CANDIDATE_PARENT / "paper"
IDENTITIES = (
    "telegram/public_signal_ids_v1.json",
    "telegram/messages.json",
)
ROUTE = "telegram/route.json"
STATUS = "latest_status.json"
FEED = CANDIDATE_PARENT / "bs/research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json"
UNIT = Path("/etc/systemd/system/spot-s8-signal-dev-paper.service")
UNIT_SHA256 = "8accee949d8909828a423b284651174ee44058b23767a1179f30d0ae9235c817"
DROP_DIR = Path(str(UNIT) + ".d")
DROP = DROP_DIR / "10-explicit-candidate-ready.conf"
GUARD = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
EXPECTED = {
    IDENTITIES[0]: "fb2480ae87cf64a6387f7af63c0aad24efd93dee5f22b81753f7458c741b172c",
    IDENTITIES[1]: "261e568319757bf8b53ff1ab1ae69f05a1e72b9a664f87eeb0848d5dbac5a741",
}
COUNT = 703
UNITS = ("spot-s8-unified-bs-paper.service", "spot-s8-signal-dev-paper.service")
TIMERS = ("spot-v4-unified-bs-v1.timer",
          "spot-v4-canonical-signal-dev-paper-v1.timer",
          "spot-v4-storage-housekeeping.timer")


def sha(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def read_private(relative: str, *, max_bytes: int = 64 * 1024 * 1024) -> bytes:
    file = LEGACY / relative
    s = file.lstat()
    if not stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode) or s.st_uid != 0:
        raise RuntimeError("legacy_file_not_root_regular_" + relative.replace("/", "_"))
    if s.st_size > max_bytes or s.st_nlink != 1:
        raise RuntimeError("legacy_file_size_or_link_rejected")
    return file.read_bytes()


def validate_state(raw: dict[str, bytes]) -> dict:
    status = json.loads(raw[STATUS])
    ids = json.loads(raw[IDENTITIES[0]])
    messages = json.loads(raw[IDENTITIES[1]])
    if (not isinstance(status.get("active_signals"), list) or
            not isinstance(status.get("active_positions"), list) or
            status.get("active_signal_count") != len(status["active_signals"]) or
            status.get("active_position_count") != len(status["active_positions"])):
        raise RuntimeError("active_paper_counts_inconsistent")
    if status["active_signal_count"] or status["active_position_count"]:
        raise RuntimeError("paper_continuous_required")
    assigns = ids.get("assignments")
    sent = messages.get("messages")
    if not isinstance(assigns, dict) or not isinstance(sent, dict):
        raise RuntimeError("identity_registry_invalid")
    if len(assigns) != COUNT or len(sent) != COUNT or not set(sent).issubset(assigns):
        raise RuntimeError("identity_registry_count_or_keys_mismatch")
    public_ids = [r.get("public_signal_id") for r in assigns.values() if isinstance(r, dict)]
    if len(public_ids) != COUNT or len(set(public_ids)) != COUNT:
        raise RuntimeError("public_ids_nonunique")
    seq = ids.get("next_sequence")
    if type(seq) is not int or seq <= 0 or len(str(seq)) > 15:
        raise RuntimeError("public_id_allocator_invalid")
    for rel, expected in EXPECTED.items():
        if sha(raw[rel]) != expected:
            raise RuntimeError("identity_changed_since_operator_preflight_" + rel.split("/")[-1])
    route = json.loads(raw[ROUTE])
    if (not isinstance(route, dict) or
            not str(route.get("chat_id", "")).lstrip("-").isdigit() or
            type(route.get("message_thread_id")) is not int or
            route["message_thread_id"] <= 0):
        raise RuntimeError("telegram_route_invalid")
    # Only target metadata, never copy foreign keys or credential-bearing policy.
    selected_route = {
        "topic_name": "Signal Dev",
        "chat_id": str(route["chat_id"]),
        "message_thread_id": route["message_thread_id"],
        "source": "S8_ROOT_IDENTITY_HANDOFF_FROM_CANONICAL_LEGACY",
    }
    return {"ids": len(assigns), "messages": len(sent),
            "active_signal_count": 0, "active_position_count": 0,
            "selected_route": selected_route}


def unit_override() -> bytes:
    cmd = (f"{PYTHON} {APP}/scripts/spot_v4_canonical_signal_dev_paper_v1.py "
           f"--ready-feed {FEED} --state-root {PAPER} --telegram-mode disabled")
    return ("[Service]\nExecStart=\nExecStart=" + cmd + "\n").encode()


def system_status() -> None:
    for u in TIMERS:
        for mode, expected in (("is-active", "active"), ("is-enabled", "enabled")):
            p = subprocess.run(["systemctl", mode, u], capture_output=True,
                               text=True, timeout=6)
            if p.returncode or p.stdout.strip() != expected:
                raise RuntimeError("legacy_timer_changed_" + u)
    for u in UNITS:
        p = subprocess.run(["systemctl", "is-active", u], capture_output=True,
                           text=True, timeout=6)
        if p.stdout.strip() != "inactive":
            raise RuntimeError("candidate_running_" + u)
        p = subprocess.run(["systemctl", "is-enabled", u], capture_output=True,
                           text=True, timeout=6)
        if p.stdout.strip() != "disabled":
            raise RuntimeError("candidate_enabled_" + u)


def validate_paths() -> None:
    if GUARD.exists() or GUARD.is_symlink() or PAPER.exists() or PAPER.is_symlink():
        raise RuntimeError("candidate_already_initialized_or_cutover_guard")
    if DROP_DIR.exists() or DROP_DIR.is_symlink():
        raise RuntimeError("existing_unit_drop_in_refused")
    st = UNIT.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or
            st.st_mode & 0o022 or sha(UNIT.read_bytes()) != UNIT_SHA256):
        raise RuntimeError("candidate_unit_byte_mismatch")
    for path in (APP, PYTHON):
        st = path.lstat()
        if st.st_uid != 0 or st.st_mode & 0o022 or path.is_symlink():
            raise RuntimeError("immutable_candidate_untrusted")
    if CANDIDATE_PARENT.exists():
        st = CANDIDATE_PARENT.lstat()
        if (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0 or
                st.st_mode & 0o022 or CANDIDATE_PARENT.is_symlink()):
            raise RuntimeError("candidate_state_parent_untrusted")


def put(path: Path, value: bytes, uid: int, gid: int) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(fd, "wb") as out:
        out.write(value)
        out.flush()
        os.fsync(out.fileno())
    os.chown(path, uid, gid)
    os.chmod(path, 0o600)


def stage() -> dict:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    system_status()
    validate_paths()
    entry = pwd.getpwnam("spotv4paper")
    if entry.pw_uid <= 0 or entry.pw_name != "spotv4paper":
        raise RuntimeError("paper_identity_invalid")
    raw = {name: read_private(name) for name in (*IDENTITIES, ROUTE, STATUS)}
    state = validate_state(raw)
    parent_created = False
    paper_created = False
    drop_created = False
    try:
        if not CANDIDATE_PARENT.exists():
            os.mkdir(CANDIDATE_PARENT, 0o755)
            parent_created = True
        os.mkdir(PAPER, 0o700)
        paper_created = True
        os.chown(PAPER, entry.pw_uid, entry.pw_gid)
        os.chmod(PAPER, 0o700)
        td = PAPER / "telegram"
        os.mkdir(td, 0o700)
        os.chown(td, entry.pw_uid, entry.pw_gid)
        for rel in IDENTITIES:
            put(PAPER / rel, raw[rel], entry.pw_uid, entry.pw_gid)
        route_bytes = (json.dumps(state["selected_route"], sort_keys=True,
                                  separators=(",", ":")) + "\n").encode()
        put(PAPER / ROUTE, route_bytes, entry.pw_uid, entry.pw_gid)
        # Ensure source files still match after snapshot; no active writer raced.
        for rel in (*IDENTITIES, ROUTE, STATUS):
            if sha(read_private(rel)) != sha(raw[rel]):
                raise RuntimeError("legacy_state_changed_during_projection")
        os.mkdir(DROP_DIR, 0o755)
        drop_created = True
        put(DROP, unit_override(), 0, 0)
        os.chmod(DROP, 0o644)
        p = subprocess.run(["systemctl", "daemon-reload"], capture_output=True,
                           text=True, timeout=15)
        if p.returncode:
            raise RuntimeError("systemd_reload_rejected")
        p = subprocess.run(["systemd-analyze", "verify", str(UNIT)],
                           capture_output=True, text=True, timeout=15)
        if p.returncode:
            raise RuntimeError("systemd_override_invalid")
        system_status()
        return {"result": "PASS_S8_PAPER_IDENTITY_INERT_STAGE_ONLY",
                "copied_identity_files": 2, "public_id_count": state["ids"],
                "telegram_dedup_count": state["messages"],
                "public_id_sha256": sha(raw[IDENTITIES[0]]),
                "telegram_dedup_sha256": sha(raw[IDENTITIES[1]]),
                "candidate_ready_feed": str(FEED),
                "activation_created": False, "terminal_history_copied": False,
                "live_state_modified": False, "telegram_notifier_started": False,
                "paper_cutover": False, "live_order_change": False}
    except BaseException:
        if drop_created:
            DROP.unlink(missing_ok=True)
            DROP_DIR.rmdir()
            subprocess.run(["systemctl", "daemon-reload"], capture_output=True,
                           timeout=15, check=False)
        if paper_created:
            shutil.rmtree(PAPER)
        if parent_created:
            try: CANDIDATE_PARENT.rmdir()
            except OSError: pass
        raise


def main() -> int:
    try:
        data = stage()
    except Exception as exc:
        label = str(exc).split(":")[0]
        if not label.replace("_", "").isalnum() or len(label) > 105:
            label = type(exc).__name__
        print(json.dumps({"result": "BLOCKED_" + label,
                          "paper_cutover": False, "live_order_change": False}))
        return 4
    print(json.dumps(data, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
