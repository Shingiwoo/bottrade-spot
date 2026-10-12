#!/usr/bin/env python3
"""Root-gated S8 BS-only 80f22 pointer+one natural UDS cycle. Never PAPER/LIVE.

Commit-pinned operator utility: never execute from mutable /mnt staging.
It adds only two new, exclusive systemd drop-ins: candidate BS and BS market
broker, then briefly starts the BS broker and a sandboxed nonroot BS transient.
Failure to pass both discovery sidecars rolls back only these two new drop-ins.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import pwd
import grp
import re
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone

NEW = "80f22e9ab00776d017f25d38b360307877e691f1"
BS_OLD = "1dfe2c311d9a24af351d9370028224529be1340f"
MARKET_OLD = "3b433d6758c152d1a01166e0ae2fd08971e51303"
PAPER_OLD = "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
ROOT = Path("/opt/bottrade-spot/releases") / NEW
APP = ROOT / "app"
PY = ROOT / "venv/bin/python"
BS_STATE = Path("/var/lib/bottrade-spot-s8/bs")
BS_UNIT = "spot-s8-unified-bs-paper.service"
MARKET_UNIT = "spot-s8-public-market-bs.service"
PAPER_UNIT = "spot-s8-signal-dev-paper.service"
UNTOUCHED_UNITS = ("spot-s8-public-market-paper.service", "spot-s8-telegram-notifier.service")
TIMERS = ("spot-v4-unified-bs-v1.timer", "spot-v4-canonical-signal-dev-paper-v1.timer", "spot-v4-storage-housekeeping.timer")
GUARD = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
BS_DROP_DIR = Path("/etc/systemd/system") / (BS_UNIT + ".d")
BS_OLD_DROP = BS_DROP_DIR / "40-s8-1dfe-bs-only-pointer.conf"
BS_DROP = BS_DROP_DIR / "50-s8-80f-bs-only-pointer.conf"
MARKET_DROP_DIR = Path("/etc/systemd/system") / (MARKET_UNIT + ".d")
MARKET_DROP = MARKET_DROP_DIR / "30-s8-80f-public-market-bs-only.conf"
MARKET_SOCKET = Path("/run/bottrade-spot-public-market/bs/market.sock")
BS_EPOCH = "2026-10-12T06:19:17Z"
MAX_SECONDS = 360

FILES = {
    "app/scripts/spot_v4_strategy_matrix_shadow_v1.py": "dd2a62feb1caa6b25a6dbe97ab80f98825fd05a2f2112f44b8242d0d022ebead",
    "app/scripts/spot_v4_bs_fresh_rotation_refresh_v1.py": "6b11bbbfe9cac6cb3fd9d7ca641be90513c775fa591f76e9079b5194a16b78b5",
    "app/scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py": "cc12c569671eeda5988329cf8ef3eefa6b226e42b854904368042c6b31b02b54",
    "app/screener_v33/spot_v4/s8_public_market_uds_client_v1.py": "6c58d776d83050808b91c73ad0831a5043fa7c60ca916b983bbd3324b685087e",
    "venv/bin/python": "52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41",
}
BS_OLD_DROP_SHA = "3882483e34346feda510e198c6a959a97c77ab21f05220c2396c312b8e18d56a"
STAGE_NAMES = ("BS_PURE_DISCOVERY_SIDECAR", "BS_FRESH_ROTATION_SIDECAR",
               "UNIFIED_OPPORTUNITY_SIDECAR", "UNIFIED_MARKET_CONTEXT_SIDECAR",
               "UNIFIED_GENERATION_REQUALIFICATION_SIDECAR", "FINAL_QUALIFICATION_SIDECAR")

def run(argv, *, timeout=30, check=True):
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode:
        raise RuntimeError("command_failed_" + Path(argv[0]).name + "_" + str(p.returncode))
    return p

def properties(name):
    p = run(["systemctl", "show", name, "--no-pager", "-p",
             "LoadState,ActiveState,UnitFileState,ExecStart,WorkingDirectory,Environment,"
             "User,Group,PrivateNetwork,RestrictAddressFamilies,IPAddressDeny,NoNewPrivileges"])
    return dict(line.split("=", 1) for line in p.stdout.splitlines() if "=" in line)

def assert_unit(name, active, enabled):
    obj = properties(name)
    if (obj.get("LoadState"), obj.get("ActiveState"), obj.get("UnitFileState")) != ("loaded", active, enabled):
        raise RuntimeError("unit_drift_" + name)
    return obj

def dir_safe(path, owner=0):
    s = path.lstat()
    if path.is_symlink() or not stat.S_ISDIR(s.st_mode) or s.st_uid != owner or s.st_mode & 0o022:
        raise RuntimeError("unsafe_directory_" + path.name)

def file_safe(path, expected, owner=0, mode=None):
    s = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(s.st_mode) or s.st_uid != owner or s.st_mode & 0o022:
        raise RuntimeError("unsafe_file_" + path.name)
    if mode is not None and stat.S_IMODE(s.st_mode) != mode:
        raise RuntimeError("invalid_file_mode_" + path.name)
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise RuntimeError("hash_mismatch_" + path.name)

def bs_environment():
    return {
        "PYTHONPATH": str(APP),
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(APP),
        "SPOT_V4_S8_EXACT_MERGED_SHA": NEW,
        "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT": str(BS_STATE),
        "SPOT_V4_S8_TRUSTED_PYTHON": str(PY),
        "SPOT_V4_S8_MARKET_BROKER_UID": "977",
        "SPOT_V4_S8_PUBLIC_MARKET_SOCKET": str(MARKET_SOCKET),
        "BLOCK_LIVE_ORDER": "true",
        "LIVE_TRADING": "false",
    }

def bs_drop_bytes():
    lines = ["[Service]", "WorkingDirectory=" + str(APP)]
    lines += ["Environment=" + k + "=" + v for k, v in bs_environment().items()]
    lines += ["ExecStart=", f"ExecStart={PY} {APP}/scripts/spot_v4_strategy_matrix_shadow_v1.py --app-root {BS_STATE}", ""]
    return "\n".join(lines).encode("ascii")

def market_drop_bytes():
    return ("\n".join((
        "[Service]",
        "WorkingDirectory=" + str(APP),
        "Environment=PYTHONPATH=" + str(APP),
        "ExecStart=",
        f"ExecStart={PY} -m scripts.ops.spot_v4_s8_public_market_unix_broker_v1 --socket {MARKET_SOCKET} --allowed-peer-uid 979",
        "",
    ))).encode("ascii")

def preflight():
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    if GUARD.exists() or GUARD.is_symlink() or BS_DROP.exists() or BS_DROP.is_symlink() or MARKET_DROP.exists() or MARKET_DROP.is_symlink():
        raise RuntimeError("paper_guard_or_existing_new_override")
    for timer in TIMERS:
        assert_unit(timer, "active", "enabled")
    for unit in (BS_UNIT, MARKET_UNIT, PAPER_UNIT, *UNTOUCHED_UNITS):
        assert_unit(unit, "inactive", "disabled")
    bs, market, paper = properties(BS_UNIT), properties(MARKET_UNIT), properties(PAPER_UNIT)
    if BS_OLD not in bs.get("ExecStart", "") or bs.get("WorkingDirectory") != "/opt/bottrade-spot/releases/" + BS_OLD + "/app":
        raise RuntimeError("bs_old_pointer_drift")
    if MARKET_OLD not in market.get("ExecStart", "") or market.get("WorkingDirectory") != "/opt/bottrade-spot/releases/" + MARKET_OLD + "/app":
        raise RuntimeError("broker_old_pointer_drift")
    if PAPER_OLD not in paper.get("ExecStart", ""):
        raise RuntimeError("paper_old_pointer_drift")
    if (bs.get("User"), bs.get("Group"), bs.get("PrivateNetwork"),
        bs.get("RestrictAddressFamilies"), bs.get("NoNewPrivileges")) != (
        "spotv4bs", "spotv4bs", "yes", "AF_UNIX", "yes"):
        raise RuntimeError("bs_network_sandbox_drift")
    if "0.0.0.0/0" not in bs.get("IPAddressDeny", ""):
        raise RuntimeError("bs_ip_deny_drift")
    if (market.get("User"), market.get("Group"), market.get("PrivateNetwork"),
        market.get("NoNewPrivileges")) != ("spotv4market", "spotv4bs", "no", "yes"):
        raise RuntimeError("market_identity_drift")
    if not all(f in market.get("RestrictAddressFamilies", "").split()
               for f in ("AF_UNIX", "AF_INET", "AF_INET6")):
        raise RuntimeError("market_address_family_drift")
    if (pwd.getpwnam("spotv4bs").pw_uid, pwd.getpwnam("spotv4market").pw_uid,
        grp.getgrnam("spotv4bs").gr_gid) != (979, 977, 973):
        raise RuntimeError("uid_gid_drift")
    for d in (ROOT, APP, ROOT / "venv", BS_DROP_DIR):
        dir_safe(d)
    dir_safe(BS_STATE, owner=979)
    if MARKET_DROP_DIR.exists() or MARKET_DROP_DIR.is_symlink():
        dir_safe(MARKET_DROP_DIR)
        if any(MARKET_DROP_DIR.iterdir()):
            raise RuntimeError("market_unit_dropin_drift")
    file_safe(BS_OLD_DROP, BS_OLD_DROP_SHA, mode=0o644)
    # Trust only the reviewed immutable S8 source/venv, not a mutable worktree.
    for name, digest in FILES.items():
        file_safe(ROOT / name, digest)
    # Explicitly prove the new all-symbol Binance public transport opt-out
    # landed; never weaken the 16 MiB cap or accept a direct HTTP fallback.
    uds_src = (APP / "screener_v33/spot_v4/s8_public_market_uds_client_v1.py").read_text()
    if ('if permitted_path == "/api/v3/exchangeInfo":' not in uds_src
            or 'permitted_params.setdefault("showPermissionSets", "false")' not in uds_src):
        raise RuntimeError("s8_exchangeinfo_fix_absent")
    marker = BS_STATE / "CUTOVER_AT"
    ms = marker.lstat()
    if marker.is_symlink() or not stat.S_ISREG(ms.st_mode) or ms.st_uid != 979 or stat.S_IMODE(ms.st_mode) != 0o600:
        raise RuntimeError("bs_native_marker_integrity")
    if marker.read_text("ascii").strip() != BS_EPOCH:
        raise RuntimeError("bs_native_epoch_drift")

def write_exclusive(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "wb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    os.chmod(path, 0o644)

def assert_post_pointers():
    bs = assert_unit(BS_UNIT, "inactive", "disabled")
    market = assert_unit(MARKET_UNIT, "inactive", "disabled")
    paper = assert_unit(PAPER_UNIT, "inactive", "disabled")
    if NEW not in bs.get("ExecStart", "") or bs.get("WorkingDirectory") != str(APP):
        raise RuntimeError("bs_new_pointer_not_effective")
    if NEW not in market.get("ExecStart", "") or market.get("WorkingDirectory") != str(APP):
        raise RuntimeError("market_new_pointer_not_effective")
    if PAPER_OLD not in paper.get("ExecStart", "") or GUARD.exists():
        raise RuntimeError("paper_boundary_breached")
    for k, v in bs_environment().items():
        if f"{k}={v}" not in bs.get("Environment", "").split():
            raise RuntimeError("bs_env_" + k)
    if "PYTHONPATH=" + str(APP) not in market.get("Environment", "").split():
        raise RuntimeError("broker_py_path_wrong")

def rollback(created_market_dir=False):
    for path, data in ((BS_DROP, bs_drop_bytes()), (MARKET_DROP, market_drop_bytes())):
        if path.exists():
            if path.is_symlink() or path.read_bytes() != data:
                raise RuntimeError("rollback_dropin_identity_drift")
            path.unlink()
    if created_market_dir and MARKET_DROP_DIR.is_dir() and not any(MARKET_DROP_DIR.iterdir()):
        MARKET_DROP_DIR.rmdir()
    run(["systemctl", "daemon-reload"], check=False)

def wait_socket():
    for _ in range(70):
        if properties(MARKET_UNIT).get("ActiveState") != "active":
            raise RuntimeError("market_broker_inactive")
        try:
            s = MARKET_SOCKET.lstat()
        except FileNotFoundError:
            time.sleep(0.2)
            continue
        if not stat.S_ISSOCK(s.st_mode) or s.st_uid != 977 or s.st_gid != 973 or not (s.st_mode & stat.S_IWGRP) or (s.st_mode & 0o007):
            raise RuntimeError("market_socket_identity_wrong")
        return
    raise RuntimeError("market_socket_unavailable")

def transient_command():
    name = "spot-s8-80f-bs-once-" + datetime.now(timezone.utc).strftime("%H%M%S")
    policy = {
        "Type": "exec", "User": "spotv4bs", "Group": "spotv4bs",
        "WorkingDirectory": str(APP), "PrivateNetwork": "yes",
        "RestrictAddressFamilies": "AF_UNIX", "IPAddressDeny": "any",
        "NoNewPrivileges": "yes", "CapabilityBoundingSet": "", "AmbientCapabilities": "",
        "ProtectHome": "yes", "ProtectSystem": "strict", "PrivateTmp": "yes",
        "PrivateDevices": "yes", "RestrictNamespaces": "yes",
        "RestrictSUIDSGID": "yes", "LockPersonality": "yes",
        "ProtectKernelTunables": "yes", "ProtectKernelModules": "yes",
        "ProtectControlGroups": "yes", "StateDirectory": "bottrade-spot-s8/bs",
        "StateDirectoryMode": "0700", "UMask": "0077",
        "TimeoutStartSec": str(MAX_SECONDS) + "s",
    }
    argv = ["systemd-run", "--unit=" + name, "--wait", "--collect", "--pipe", "--quiet"]
    argv += ["--property=" + key + "=" + value for key, value in policy.items()]
    argv += ["--setenv=" + key + "=" + value for key, value in bs_environment().items()]
    argv += [str(PY), str(APP / "scripts/spot_v4_strategy_matrix_shadow_v1.py"), "--app-root", str(BS_STATE)]
    return name, argv

def stage_evidence(stdout, rc):
    stages = {}
    for row in stdout.splitlines():
        key, sep, raw = row.partition("=")
        if not sep or key not in STAGE_NAMES:
            continue
        try:
            data = json.loads(raw)
            stages[key] = {"status": str(data.get("status", ""))}
            for field in ("returncode", "error_type", "refreshed", "refresh_reason"):
                if field in data:
                    stages[key][field] = data[field]
        except (ValueError, AttributeError, TypeError):
            stages[key] = {"status": "UNPARSEABLE"}
    if rc:
        classification = "BLOCKED_CYCLE_EXIT"
    elif any(name not in stages for name in STAGE_NAMES):
        classification = "BLOCKED_STAGE_EVIDENCE_MISSING"
    elif any(stages[name]["status"] != "PASS" for name in STAGE_NAMES[:2]):
        classification = "BLOCKED_DISCOVERY_FAIL_CLOSED"
    elif all(stages[name]["status"] == "PASS" for name in STAGE_NAMES):
        classification = "UPSTREAM_AND_DOWNSTREAM_PASS_READY_UNVERIFIED"
    else:
        classification = "UPSTREAM_PASS_DOWNSTREAM_NOT_VERIFIED"
    return {"s8_bs_natural_cycle": classification, "cycle_exit": rc,
            "stages": stages, "cycle_output_sha256": hashlib.sha256(stdout.encode()).hexdigest(),
            "s8_ready_identity": "NO_NATURAL_READY_UNTIL_INDEPENDENTLY_VERIFIED"}

def apply():
    preflight()
    broker_attempted = False
    transient_name = ""
    drop_written = False
    created_market_dir = False
    try:
        if not MARKET_DROP_DIR.exists():
            MARKET_DROP_DIR.mkdir(mode=0o755)
            created_market_dir = True
        dir_safe(MARKET_DROP_DIR)
        write_exclusive(BS_DROP, bs_drop_bytes())
        drop_written = True
        write_exclusive(MARKET_DROP, market_drop_bytes())
        run(["systemctl", "daemon-reload"])
        for unit in (BS_UNIT, MARKET_UNIT):
            run(["systemd-analyze", "verify", "/etc/systemd/system/" + unit])
        assert_post_pointers()
        broker_attempted = True
        run(["systemctl", "start", MARKET_UNIT])
        wait_socket()
        transient_name, argv = transient_command()
        p = run(argv, timeout=MAX_SECONDS + 45, check=False)
        report = stage_evidence(p.stdout, p.returncode)
        for timer in TIMERS:
            assert_unit(timer, "active", "enabled")
        for unit in (PAPER_UNIT, *UNTOUCHED_UNITS):
            assert_unit(unit, "inactive", "disabled")
        if PAPER_OLD not in properties(PAPER_UNIT).get("ExecStart", "") or GUARD.exists():
            raise RuntimeError("paper_boundary_breached")
        if report["s8_bs_natural_cycle"].startswith("BLOCKED_"):
            print(json.dumps({"stage_receipt": report}, sort_keys=True), flush=True)
            raise RuntimeError("natural_cycle_" + report["s8_bs_natural_cycle"])
        report.update({
            "result": ("PASS_BS_ALL_STAGES_READY_UNVERIFIED"
                       if report["s8_bs_natural_cycle"] == "UPSTREAM_AND_DOWNSTREAM_PASS_READY_UNVERIFIED"
                       else "PARTIAL_BS_DISCOVERY_PASS_DOWNSTREAM_NOT_VERIFIED"),
            "bs_release_sha": NEW, "market_broker_sha": NEW,
            "bs_network_isolation": "CONFIG_ENFORCED",
            "paper_cutover": "NO", "telegram_sent": "NO", "be_live_change": "NO",
            "legacy_timers": "PRESERVED_ACTIVE_ENABLED",
            "bs_native_epoch": BS_EPOCH,
            "scoped_pointers_rolled_back": True,
        })
        # The finally block MUST restore BOTH pointers before this receipt
        # can be returned, even when all natural stages are PASS.
        return report
    finally:
        # One owned cleanup transaction for SUCCESS, PARTIAL and FAILURE.
        # Stop the transient first, then the broker, then remove only our
        # two exact-content drop-ins. Failure to restore blocks the receipt.
        try:
            if transient_name:
                unit_state = properties(transient_name).get("ActiveState")
                if unit_state in ("active", "activating", "deactivating"):
                    run(["systemctl", "stop", transient_name], check=False)
        finally:
            try:
                if broker_attempted:
                    run(["systemctl", "stop", MARKET_UNIT], check=False)
            finally:
                if (drop_written or created_market_dir or BS_DROP.exists()
                        or MARKET_DROP.exists()):
                    rollback(created_market_dir)
                bs = assert_unit(BS_UNIT, "inactive", "disabled")
                market = assert_unit(MARKET_UNIT, "inactive", "disabled")
                paper = assert_unit(PAPER_UNIT, "inactive", "disabled")
                if (BS_OLD not in bs.get("ExecStart", "")
                        or bs.get("WorkingDirectory") !=
                        "/opt/bottrade-spot/releases/" + BS_OLD + "/app"
                        or MARKET_OLD not in market.get("ExecStart", "")
                        or market.get("WorkingDirectory") !=
                        "/opt/bottrade-spot/releases/" + MARKET_OLD + "/app"
                        or PAPER_OLD not in paper.get("ExecStart", "")
                        or GUARD.exists() or GUARD.is_symlink()
                        or BS_DROP.exists() or BS_DROP.is_symlink()
                        or MARKET_DROP.exists() or MARKET_DROP.is_symlink()):
                    raise RuntimeError("rollback_postcondition_failed")
                for timer in TIMERS:
                    assert_unit(timer, "active", "enabled")
                for unit in UNTOUCHED_UNITS:
                    assert_unit(unit, "inactive", "disabled")

def main():
    try:
        if len(sys.argv) != 2 or sys.argv[1] not in ("--preflight", "--run"):
            return 2
        if sys.argv[1] == "--preflight":
            preflight()
            result = {"preflight": "PASS", "target_sha": NEW, "paper_cutover": "NO"}
        else:
            result = apply()
    except Exception as exc:
        cause = str(exc).split(":", 1)[0]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,130}", cause):
            cause = type(exc).__name__
        result = {"result": "BLOCKED_" + cause,
                  "paper_cutover": "NO", "be_live_change": "NO"}
        print(json.dumps(result, sort_keys=True))
        return 4
    print(json.dumps(result, sort_keys=True))
    return 0

if __name__ == "__main__":
    sys.exit(main())
