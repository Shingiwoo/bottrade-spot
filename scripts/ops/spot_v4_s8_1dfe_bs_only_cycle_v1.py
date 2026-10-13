#!/usr/bin/env python3
"""S8 BS-only 1dfe immutable pointer + one nonroot AF_UNIX transient smoke.

True-root operator only. No PAPER/Telegram/BE change. Does not start the
guarded installed BS unit or modify legacy timers. Failed run rolls back its
new BS-only 40-level override; public broker is always stopped after use.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone

NEW = "1dfe2c311d9a24af351d9370028224529be1340f"
OLD = "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
REL = Path("/opt/bottrade-spot/releases") / NEW
APP = REL / "app"
PY = REL / "venv/bin/python"
STATE = Path("/var/lib/bottrade-spot-s8/bs")
GUARD = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
BS = "spot-s8-unified-bs-paper.service"
PAPER = "spot-s8-signal-dev-paper.service"
BROKER = "spot-s8-public-market-bs.service"
OTHERS = ("spot-s8-public-market-paper.service", "spot-s8-telegram-notifier.service")
LEGACY = ("spot-v4-unified-bs-v1.timer", "spot-v4-canonical-signal-dev-paper-v1.timer", "spot-v4-storage-housekeeping.timer")
DROP_DIR = Path("/etc/systemd/system") / (BS + ".d")
DROP = DROP_DIR / "40-s8-1dfe-bs-only-pointer.conf"
OLD_DROP = DROP_DIR / "30-s8-51f13-release-pointer.conf"
OLD_DROP_SHA = "04b5c02fedb42c6c2a9f971f2ef5c10be97ce34e4c6d99682d5f17486498c27d"
FILES = {
    "app/scripts/spot_v4_strategy_matrix_shadow_v1.py": "dd2a62feb1caa6b25a6dbe97ab80f98825fd05a2f2112f44b8242d0d022ebead",
    "app/scripts/spot_v4_bs_pure_discovery_refresh_v1.py": "82774d295083ff641d833e7bd104074ba284bd3b787bf1b9c1a73c666f1114d5",
    "app/scripts/spot_v4_bs_fresh_rotation_refresh_v1.py": "7e320a00d8691e1b864cb60a4a4a37472dee8d2485a6f7a1fb65eb43ce18e219",
    "venv/bin/python": "52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41",
}
EPOCH = "2026-10-12T06:19:17Z"
MAX_SECONDS = 360

def cmd(argv, timeout=30, check=True):
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode:
        raise RuntimeError("command_failed_" + Path(argv[0]).name + "_" + str(p.returncode))
    return p

def show(name):
    p = cmd(["systemctl", "show", name, "--no-pager", "-p",
        "LoadState,ActiveState,UnitFileState,ExecStart,WorkingDirectory,Environment,User,Group,PrivateNetwork,RestrictAddressFamilies,IPAddressDeny,NoNewPrivileges"])
    return dict(line.split("=", 1) for line in p.stdout.splitlines() if "=" in line)

def assert_unit(name, active, enabled):
    d = show(name)
    if (d.get("LoadState"), d.get("ActiveState"), d.get("UnitFileState")) != ("loaded", active, enabled):
        raise RuntimeError("unit_drift_" + name)
    return d

def directory(path, owner=0):
    s = path.lstat()
    if path.is_symlink() or not stat.S_ISDIR(s.st_mode) or s.st_uid != owner or s.st_mode & 0o022:
        raise RuntimeError("unsafe_directory_" + path.name)

def regular(path, digest, owner=0, mode=None):
    s = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(s.st_mode) or s.st_uid != owner or s.st_mode & 0o022:
        raise RuntimeError("unsafe_file_" + path.name)
    if mode is not None and stat.S_IMODE(s.st_mode) != mode:
        raise RuntimeError("wrong_file_mode_" + path.name)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise RuntimeError("hash_mismatch_" + path.name)

def environment():
    return {
        "PYTHONPATH": str(APP),
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(APP),
        "SPOT_V4_S8_EXACT_MERGED_SHA": NEW,
        "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT": str(STATE),
        "SPOT_V4_S8_TRUSTED_PYTHON": str(PY),
        "SPOT_V4_S8_MARKET_BROKER_UID": "977",
        "SPOT_V4_S8_PUBLIC_MARKET_SOCKET": "/run/bottrade-spot-public-market/bs/market.sock",
    }

def override_bytes():
    lines = ["[Service]", "WorkingDirectory=" + str(APP)]
    lines += ["Environment=" + k + "=" + v for k, v in environment().items()]
    lines += ["ExecStart=", f"ExecStart={PY} {APP}/scripts/spot_v4_strategy_matrix_shadow_v1.py --app-root {STATE}", ""]
    return "\n".join(lines).encode("ascii")

def preflight():
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    if GUARD.exists() or GUARD.is_symlink() or DROP.exists() or DROP.is_symlink():
        raise RuntimeError("paper_guard_or_existing_bs_override")
    for u in LEGACY:
        assert_unit(u, "active", "enabled")
    for u in (BS, PAPER, BROKER, *OTHERS):
        assert_unit(u, "inactive", "disabled")
    b, p = show(BS), show(PAPER)
    if OLD not in b.get("ExecStart", "") or OLD not in p.get("ExecStart", ""):
        raise RuntimeError("candidate_pointer_drift")
    if b.get("WorkingDirectory") != "/opt/bottrade-spot/releases/" + OLD + "/app":
        raise RuntimeError("bs_workdir_drift")
    if any(b.get(k) != v for k, v in {
        "User": "spotv4bs", "Group": "spotv4bs", "PrivateNetwork": "yes",
        "RestrictAddressFamilies": "AF_UNIX", "NoNewPrivileges": "yes"}.items()):
        raise RuntimeError("bs_sandbox_drift")
    if "0.0.0.0/0" not in b.get("IPAddressDeny", ""):
        raise RuntimeError("bs_inet_deny_missing")
    if (pwd.getpwnam("spotv4bs").pw_uid, pwd.getpwnam("spotv4market").pw_uid) != (979, 977):
        raise RuntimeError("peer_uid_drift")
    for d in (REL, APP, REL / "venv", DROP_DIR):
        directory(d)
    directory(STATE, 979)
    regular(OLD_DROP, OLD_DROP_SHA, mode=0o644)
    for pth, sha in FILES.items():
        regular(REL / pth, sha)
    epoch_file = STATE / "CUTOVER_AT"
    s = epoch_file.lstat()
    if epoch_file.is_symlink() or s.st_uid != 979 or not stat.S_ISREG(s.st_mode) or stat.S_IMODE(s.st_mode) != 0o600:
        raise RuntimeError("native_marker_mode_drift")
    if epoch_file.read_text("ascii").strip() != EPOCH:
        raise RuntimeError("native_marker_identity_drift")

def pointer():
    fd = os.open(DROP, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(override_bytes())
        f.flush()
        os.fsync(f.fileno())
    os.chmod(DROP, 0o644)
    cmd(["systemctl", "daemon-reload"])
    cmd(["systemd-analyze", "verify", "/etc/systemd/system/" + BS])
    b = assert_unit(BS, "inactive", "disabled")
    assert_unit(PAPER, "inactive", "disabled")
    if NEW not in b.get("ExecStart", "") or OLD in b.get("ExecStart", "") or b.get("WorkingDirectory") != str(APP):
        raise RuntimeError("bs_effective_pointer_not_exact")
    if OLD not in show(PAPER).get("ExecStart", ""):
        raise RuntimeError("paper_pointer_changed")
    for k, v in environment().items():
        if f"{k}={v}" not in b.get("Environment", "").split():
            raise RuntimeError("bs_environment_drift_" + k)

def rollback():
    if DROP.exists() and DROP.read_bytes() == override_bytes():
        DROP.unlink()
        cmd(["systemctl", "daemon-reload"], check=False)

def socket_ready():
    path = Path(environment()["SPOT_V4_S8_PUBLIC_MARKET_SOCKET"])
    for _ in range(70):
        if show(BROKER).get("ActiveState") != "active":
            raise RuntimeError("market_broker_not_active")
        try:
            s = path.stat()
        except FileNotFoundError:
            time.sleep(0.2)
            continue
        if not stat.S_ISSOCK(s.st_mode) or s.st_uid != 977 or s.st_gid != 973 or not (s.st_mode & stat.S_IWGRP):
            raise RuntimeError("broker_uds_owner_or_mode_wrong")
        return
    raise RuntimeError("broker_uds_not_ready")

def transient():
    name = "spot-s8-bs-1dfe-once-" + datetime.now(timezone.utc).strftime("%H%M%S")
    policy = {
        "Type": "exec", "User": "spotv4bs", "Group": "spotv4bs", "WorkingDirectory": str(APP),
        "PrivateNetwork": "yes", "RestrictAddressFamilies": "AF_UNIX", "IPAddressDeny": "any",
        "NoNewPrivileges": "yes", "CapabilityBoundingSet": "", "AmbientCapabilities": "",
        "ProtectHome": "yes", "ProtectSystem": "strict", "PrivateTmp": "yes",
        "PrivateDevices": "yes", "RestrictNamespaces": "yes", "RestrictSUIDSGID": "yes",
        "LockPersonality": "yes", "ProtectKernelTunables": "yes", "ProtectKernelModules": "yes",
        "ProtectControlGroups": "yes", "StateDirectory": "bottrade-spot-s8/bs",
        "StateDirectoryMode": "0700", "UMask": "0077", "TimeoutStartSec": str(MAX_SECONDS) + "s",
    }
    argv = ["systemd-run", "--unit=" + name, "--wait", "--collect", "--pipe", "--quiet"]
    argv += ["--property=" + k + "=" + v for k, v in policy.items()]
    argv += ["--setenv=" + k + "=" + v for k, v in environment().items()]
    argv += [str(PY), str(APP / "scripts/spot_v4_strategy_matrix_shadow_v1.py"), "--app-root", str(STATE)]
    return name, argv

def evidence(stdout, code):
    names = ("BS_PURE_DISCOVERY_SIDECAR", "BS_FRESH_ROTATION_SIDECAR",
             "UNIFIED_OPPORTUNITY_SIDECAR", "UNIFIED_MARKET_CONTEXT_SIDECAR",
             "UNIFIED_GENERATION_REQUALIFICATION_SIDECAR", "FINAL_QUALIFICATION_SIDECAR")
    stages = {}
    for row in stdout.splitlines():
        key, sep, raw = row.partition("=")
        if sep and key in names:
            try:
                j = json.loads(raw)
                detail = {"status": str(j.get("status", ""))}
                if "returncode" in j:
                    detail["returncode"] = j["returncode"]
                if "error_type" in j:
                    detail["error_type"] = str(j["error_type"])
                # The orchestrator wrapper does not necessarily publish source timestamps.
                # Do not confuse a missing diagnostic field with source freshness.
                stamp = j.get("source_timestamp", j.get("captured_at_utc"))
                if stamp is not None:
                    detail["source_timestamp"] = str(stamp)
                stages[key] = detail
            except (ValueError, AttributeError, TypeError):
                stages[key] = {"status": "UNPARSEABLE"}
    # Exit zero only means the orchestrator process survived; its child stages
    # can still FAIL_CLOSED. Never report WAIT_NATURAL_EVENT in that situation.
    if code != 0:
        outcome = "BLOCKED_CYCLE_EXIT"
    elif any(n not in stages for n in names):
        outcome = "BLOCKED_STAGE_EVIDENCE_MISSING"
    elif any(stages[n]["status"] != "PASS" for n in names[:2]):
        outcome = "BLOCKED_DISCOVERY_FAIL_CLOSED"
    elif all(stages[n]["status"] == "PASS" for n in names):
        outcome = "PASS"
    else:
        outcome = "UPSTREAM_PASS_DOWNSTREAM_NOT_VERIFIED"
    return {"s8_bs_natural_cycle": outcome,
            "s8_ready_identity": "NO_NATURAL_READY_UNTIL_VERIFIED",
            "cycle_exit": code, "stages": stages,
            "cycle_output_sha256": hashlib.sha256(stdout.encode()).hexdigest()}

def apply():
    preflight()
    attempted, started, transient_name = False, False, ""
    try:
        attempted = True
        pointer()
        cmd(["systemctl", "start", BROKER])
        started = True
        socket_ready()
        transient_name, argv = transient()
        process = cmd(argv, timeout=MAX_SECONDS + 45, check=False)
        result = evidence(process.stdout, process.returncode)
        for timer in LEGACY:
            assert_unit(timer, "active", "enabled")
        for u in (PAPER, *OTHERS):
            assert_unit(u, "inactive", "disabled")
        if OLD not in show(PAPER).get("ExecStart", "") or GUARD.exists():
            raise RuntimeError("paper_boundary_breached")
        if process.returncode:
            raise RuntimeError("isolated_cycle_failed_" + str(process.returncode))
        result.update({"s8_bs_release_sha": NEW, "s8_bs_unit_pointer": "PASS",
            "s8_bs_network_isolation": "CONFIG_ENFORCED", "paper_cutover": "NO",
            "telegram_sent": "NO", "be_live_change": "NO", "bs_native_epoch": EPOCH})
        return result
    except BaseException:
        if attempted:
            rollback()
        raise
    finally:
        try:
            if transient_name and show(transient_name).get("ActiveState") in ("active", "activating", "deactivating"):
                cmd(["systemctl", "stop", transient_name], check=False)
        finally:
            if started:
                cmd(["systemctl", "stop", BROKER], check=False)

def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("--preflight", "--run"):
        print("Use --preflight or --run", file=sys.stderr)
        return 2
    try:
        if sys.argv[1] == "--preflight":
            preflight()
            result = {"preflight": "PASS", "release": NEW, "cutover": "NO"}
        else:
            result = apply()
    except Exception as e:
        why = str(e).split(":")[0]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,130}", why):
            why = type(e).__name__
        result = {"result": "BLOCKED_" + why, "paper_cutover": "NO", "be_live_change": "NO"}
        print(json.dumps(result, sort_keys=True))
        return 4
    print(json.dumps(result, sort_keys=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
