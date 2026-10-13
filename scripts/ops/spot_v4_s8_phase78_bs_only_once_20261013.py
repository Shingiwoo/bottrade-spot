#!/usr/bin/env python3
"""S8 Phase7/8 single fresh BS-only acceptance with strict rollback.

Derived from c4ede vetted operator. Exact merged SHA supplied by CLI,
verified at staging; this script executes ONLY from root-owned immutable source.
Starts bounded BS broker and sandboxed transient; NEVER starts PAPER/Telegram/BE/LIVE.
Restores both transient drop-ins and units even if a stage fails.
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

NEW = ""  # exact merged SHA supplied by --source-sha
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
BS_DROP = BS_DROP_DIR / "53-s8-phase78-bs-only-pointer.conf"
MARKET_DROP_DIR = Path("/etc/systemd/system") / (MARKET_UNIT + ".d")
MARKET_DROP = MARKET_DROP_DIR / "33-s8-phase78-public-market-bs-only.conf"
MARKET_SOCKET = Path("/run/bottrade-spot-public-market/bs/market.sock")
BS_EPOCH = "2026-10-12T06:19:17Z"
# 17-minute systemd RuntimeMaxSec, with 60s parent wait allowance.
# S8 native 450s, Pure parent 540s, Fresh 210s, downstream bounded by
# this overall wall budget. Underlying processes are killed by the cgroup.
MAX_SECONDS = 1020
OUTER_WAIT_SECONDS = 1080
STAGE_ROOT = BS_STATE / "research" / "spot_v4_s8_bs_stage_receipts_v1"
STAGE_ARCHIVE = BS_STATE / "research" / "spot_v4_s8_bs_stage_receipts_v1_prior_c4ede_20261013"
REPORT = Path("/mnt/spot/ext/tmp/s8-diagnostics/S8_PHASE78_NATURAL_BS_20261013_R1.json")
_CYCLE_STARTED_AT = None
_ROLLBACK_OK = False
OLD_BS_ATTEMPT = BS_DROP_DIR / "52-s8-c4ede-bs-only-pointer.conf"
OLD_BROKER_ATTEMPT = MARKET_DROP_DIR / "32-s8-c4ede-public-market-bs-only.conf"

FILES = {
    "app/scripts/spot_v4_strategy_matrix_shadow_v1.py": "a0acfe9533217c7329e6e2ee2d5f259fea89f6c24db2e966170ca0bc7af4a9ee",
    "app/scripts/spot_v4_bs_pure_discovery_refresh_v1.py": "532e3bd3c2d1bc9953c2f5ed392a4aeb7f05b779c7314b92f935a2be48e91d04",
    "app/scripts/spot_v4_s8_native_subprocess_v1.py": "19af5964d4e22fe0c846c746a2bc981f9a81435e11c57186a7413f3f2b7277a0",
    "app/scripts/spot_v4_bs_fresh_rotation_refresh_v1.py": "6b11bbbfe9cac6cb3fd9d7ca641be90513c775fa591f76e9079b5194a16b78b5",
    "app/scripts/spot_v4_unified_opportunity_v1.py": "759def8d6ebf7744fc6870e62389ba2a94873d4de7ae2be12f970c71e9d4e607",
    "app/scripts/spot_v4_unified_market_context_v1.py": "fb5be96fd66768fc347a7fb9372e521e7e645738f1c7a88c33724d52918ecc28",
    "app/scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py": "cc12c569671eeda5988329cf8ef3eefa6b226e42b854904368042c6b31b02b54",
    "app/screener_v33/spot_v4/s8_public_market_uds_client_v1.py": "6c58d776d83050808b91c73ad0831a5043fa7c60ca916b983bbd3324b685087e",
    "venv/bin/python": "52e0a13e60a981d8c4b6478be2ba5176f69da07948a056bf49cf6f077e30cb41",
}
BS_OLD_DROP_SHA = "3882483e34346feda510e198c6a959a97c77ab21f05220c2396c312b8e18d56a"
STAGE_NAMES = (
    "BS_PURE_DISCOVERY_SIDECAR",
    "BS_FRESH_ROTATION_SIDECAR",
    "UNIFIED_OPPORTUNITY_SIDECAR",
    "UNIFIED_MARKET_CONTEXT_SIDECAR",
    "UNIFIED_INVALIDATION_SIDECAR",
    "UNIFIED_GENERATION_REQUALIFICATION_SIDECAR",
    "FINAL_ENTRY_POLICY_SIDECAR",
    "FINAL_QUALIFICATION_EVIDENCE_SIDECAR",
    "FINAL_QUALIFICATION_SIDECAR",
    "LANE_PARENT_THESIS_LIFECYCLE_SIDECAR",
    "LANE_ENTRY_TIMING_SIDECAR",
    "FINAL_TARGET_EXIT_PLAN_SIDECAR",
    "CANONICAL_BS_PLAN_READY_SIDECAR",
)
# Final callback emitted at end of Unified BS main(): proves the entire
# process reached its last stage, not merely six early checkpoint statuses.
TERMINAL_NAME = "P4_FAST_PULLBACK_HOLDOUT_SIDECAR"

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
    if (GUARD.exists() or GUARD.is_symlink()
            or any(p.exists() or p.is_symlink() for p in (
                BS_DROP, MARKET_DROP, OLD_BS_ATTEMPT, OLD_BROKER_ATTEMPT))
            or REPORT.exists() or REPORT.is_symlink()):
        raise RuntimeError("existing_cutover_pointer_or_report")
    # Existing b8fc stage evidence is preserved in a separate archive.
    # Refuse unexpected files/links, and never allow this release to reuse
    # the previous operator's receipts.
    if STAGE_ARCHIVE.exists() or STAGE_ARCHIVE.is_symlink():
        raise RuntimeError("prior_stage_archive_exists")
    if STAGE_ROOT.exists() or STAGE_ROOT.is_symlink():
        stage_stat = STAGE_ROOT.lstat()
        if (not stat.S_ISDIR(stage_stat.st_mode)
                or STAGE_ROOT.is_symlink() or stage_stat.st_uid != 979):
            raise RuntimeError("invalid_prior_stage_directory")
        for item in STAGE_ROOT.iterdir():
            s = item.lstat()
            if (not re.fullmatch(r"[a-z0-9_]{3,90}\.json", item.name)
                    or item.is_symlink() or not stat.S_ISREG(s.st_mode)
                    or s.st_uid != 979 or s.st_nlink != 1
                    or s.st_size > 4096):
                raise RuntimeError("invalid_prior_stage_file")
    # Fail closed before staging new unit pointers if audit output cannot be written.
    rdir = REPORT.parent
    rst = rdir.lstat()
    if (rdir.is_symlink() or not stat.S_ISDIR(rst.st_mode)
            or rst.st_uid != 0 or rst.st_mode & 0o022):
        raise RuntimeError("untrusted_report_directory")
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
    script_path = ROOT / "app/scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py"
    if Path(__file__).resolve(strict=True) != script_path:
        raise RuntimeError("operator_not_immutable_release")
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
    name = "spot-s8-p78-bs-once-" + datetime.now(timezone.utc).strftime("%H%M%S")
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
        "TimeoutStartSec": "30s", "RuntimeMaxSec": str(MAX_SECONDS) + "s",
        "TimeoutStopSec": "20s", "KillMode": "control-group",
        "SendSIGKILL": "yes",
    }
    # Do not --pipe child stdout into the root process. S8 writes sanitized,
    # durable stage receipts; raw stdout/stderr stays in the unit journal.
    argv = ["systemd-run", "--unit=" + name, "--wait", "--collect", "--quiet"]
    argv += ["--property=" + key + "=" + value for key, value in policy.items()]
    argv += ["--setenv=" + key + "=" + value for key, value in bs_environment().items()]
    argv += [str(PY), str(APP / "scripts/spot_v4_strategy_matrix_shadow_v1.py"), "--app-root", str(BS_STATE)]
    return name, argv

def _one_stage_receipt(name, started_at):
    path = STAGE_ROOT / (name.lower() + ".json")
    if not path.is_file() or path.is_symlink():
        return {"status": "MISSING"}
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "r", encoding="utf8") as f:
            st = os.fstat(f.fileno())
            if (not stat.S_ISREG(st.st_mode) or st.st_uid != 979
                    or st.st_nlink != 1 or st.st_size > 4096):
                return {"status": "INVALID_FILE"}
            raw = f.read(4097)
        data = json.loads(raw)
        if (not isinstance(data, dict) or data.get("stage") != name
                or data.get("model") != "SPOT_V4_S8_BS_STAGE_RECEIPT_V1"
                or data.get("source_release") != str(ROOT)
                or data.get("paper_mutation") is not False
                or data.get("telegram_mutation") is not False
                or data.get("be_mutation") is not False
                or data.get("live_order_change") is not False):
            return {"status": "INVALID_PROVENANCE"}
        stamp = datetime.fromisoformat(str(data.get("time_utc") or "").replace("Z", "+00:00"))
        if (stamp.tzinfo is None or started_at is None
                or stamp.astimezone(timezone.utc) < started_at
                or stamp.astimezone(timezone.utc) > datetime.now(timezone.utc)):
            return {"status": "STALE_OR_FUTURE"}
        status = str(data.get("status") or "")
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,90}", status):
            return {"status": "INVALID_STATUS"}
        result = {"status": status, "time_utc": stamp.isoformat()}
        if type(data.get("returncode")) is int:
            result["returncode"] = data["returncode"]
        error_type = data.get("error_type")
        if isinstance(error_type, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", error_type):
            result["error_type"] = error_type
        return result
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return {"status": "UNREADABLE"}


def stage_evidence(rc, started_at):
    stages = {name: _one_stage_receipt(name, started_at) for name in STAGE_NAMES}
    terminal = _one_stage_receipt(TERMINAL_NAME, started_at)
    if rc is None:
        classification = "BLOCKED_TRANSIENT_WAIT_TIMEOUT_OR_EXCEPTION"
    elif rc:
        classification = "BLOCKED_CYCLE_EXIT"
    elif any(stages[name]["status"] in ("MISSING", "RUNNING", "UNREADABLE",
                    "INVALID_FILE", "INVALID_PROVENANCE", "INVALID_STATUS",
                    "STALE_OR_FUTURE") for name in STAGE_NAMES):
        classification = "BLOCKED_STAGE_EVIDENCE_MISSING_OR_UNTRUSTED"
    elif terminal.get("status") in ("MISSING", "RUNNING", "UNREADABLE",
                                     "INVALID_FILE", "INVALID_PROVENANCE",
                                     "INVALID_STATUS", "STALE_OR_FUTURE"):
        classification = "BLOCKED_TERMINAL_RECEIPT_MISSING_OR_UNTRUSTED"
    elif any(stages[name]["status"] != "PASS" for name in STAGE_NAMES[:2]):
        classification = "BLOCKED_DISCOVERY_FAIL_CLOSED"
    elif all(stages[name]["status"] == "PASS" for name in STAGE_NAMES):
        classification = "PHASE1_TO_8_SUBPROCESS_PASS_READY_UNVERIFIED"
    else:
        classification = "BLOCKED_PHASE7_8_NOT_PASS"
    return {"s8_bs_natural_cycle": classification, "cycle_exit": rc,
            "stages": stages, "terminal_reached": terminal.get("status") not in
            ("MISSING", "RUNNING", "UNREADABLE", "INVALID_FILE",
             "INVALID_PROVENANCE", "INVALID_STATUS", "STALE_OR_FUTURE"),
            "terminal_receipt": terminal,
            "s8_ready_identity": "UNVERIFIED_NO_CUTOVER"}


def phase8_pending_artifact(started_at):
    """Proof of fresh canonical *PENDING* assembly, never READY promotion.

    The immutable Phase-8 compiler may only create a candidate under S8;
    PAPER cutover is prohibited. Export only scalar provenance, no plan data.
    """
    p = BS_STATE / "research/spot_v4_canonical_bs_plan_ready_v1/latest.json"
    try:
        if p.is_symlink():
            return {"status": "BLOCKED_SYMLINK"}
        st = p.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != 979
                or st.st_nlink != 1 or st.st_size <= 2 or st.st_size > 10_000_000
                or started_at is None or st.st_mtime < started_at.timestamp()
                or st.st_mtime > time.time() + 1):
            return {"status": "BLOCKED_OUTPUT_METADATA"}
        fd = os.open(p, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "rb") as stream:
            raw = stream.read(10_000_001)
        value = json.loads(raw)
        if not isinstance(value, dict) or value.get("model") != "SPOT_V4_CANONICAL_BS_PLAN_READY_V1":
            return {"status": "BLOCKED_MODEL"}
        stamp = datetime.fromisoformat(str(value.get("evaluated_at") or "").replace("Z", "+00:00"))
        if (stamp.tzinfo is None or stamp.astimezone(timezone.utc) < started_at
                or stamp.astimezone(timezone.utc) > datetime.now(timezone.utc)):
            return {"status": "BLOCKED_TIMESTAMP"}
        if (value.get("authority_mode") != "CANONICAL_PENDING"
                or value.get("ready_mutation") is not False
                or value.get("paper_mutation") is not False
                or value.get("be_mutation") is not False
                or value.get("live_order_change") is not False
                or len(value.get("ready_registry") or []) != 0):
            return {"status": "BLOCKED_AUTHORITY_OR_READY"}
        return {
            "status": "PASS_CANONICAL_PENDING_FRESH",
            "evaluated_at_utc": stamp.astimezone(timezone.utc).isoformat(),
            "canonical_ready_independently_verified": False,
            "paper_activation": False,
        }
    except (OSError, ValueError, TypeError, OverflowError):
        return {"status": "BLOCKED_UNREADABLE"}

def apply():
    global _CYCLE_STARTED_AT, _ROLLBACK_OK
    preflight()
    # Root-controlled rename preserves old stage evidence; fresh directory
    # starts empty so only this exact c4ede cycle can create stage receipts.
    if STAGE_ROOT.exists():
        os.rename(STAGE_ROOT, STAGE_ARCHIVE)
    STAGE_ROOT.mkdir(mode=0o700)
    os.chown(STAGE_ROOT, 979, 973)
    os.chmod(STAGE_ROOT, 0o700)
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
        _CYCLE_STARTED_AT = datetime.now(timezone.utc)
        p = run(argv, timeout=OUTER_WAIT_SECONDS, check=False)
        report = stage_evidence(p.returncode, _CYCLE_STARTED_AT)
        report["canonical_phase8_pending_artifact"] = phase8_pending_artifact(_CYCLE_STARTED_AT)
        for timer in TIMERS:
            assert_unit(timer, "active", "enabled")
        for unit in (PAPER_UNIT, *UNTOUCHED_UNITS):
            assert_unit(unit, "inactive", "disabled")
        if PAPER_OLD not in properties(PAPER_UNIT).get("ExecStart", "") or GUARD.exists():
            raise RuntimeError("paper_boundary_breached")
        if report["s8_bs_natural_cycle"].startswith("BLOCKED_"):
            raise RuntimeError("natural_cycle_" + report["s8_bs_natural_cycle"])
        if report["canonical_phase8_pending_artifact"]["status"] != "PASS_CANONICAL_PENDING_FRESH":
            raise RuntimeError("phase8_pending_artifact_not_verified")
        report.update({
            "result": ("PASS_BS_ALL_STAGES_READY_UNVERIFIED"
                       if report["s8_bs_natural_cycle"] == "PHASE1_TO_8_SUBPROCESS_PASS_READY_UNVERIFIED"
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
                _ROLLBACK_OK = True

def _write_public_report(result):
    # Receipt contains ONLY whitelisted bounded scalar statuses assembled
    # from trusted S8 receipts. Never send raw stdout, stderr or env.
    parent = REPORT.parent
    st = parent.lstat()
    if (parent.is_symlink() or not stat.S_ISDIR(st.st_mode)
            or st.st_uid != 0 or st.st_mode & 0o022):
        raise RuntimeError("untrusted_report_directory")
    fd = os.open(REPORT, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                 | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "w", encoding="utf8") as out:
        json.dump(result, out, sort_keys=True)
        out.write("\n")
        out.flush()
        os.fsync(out.fileno())
    REPORT.chmod(0o644)


def main():
    global _ROLLBACK_OK
    global NEW, ROOT, APP, PY
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--preflight", action="store_true")
    action.add_argument("--run", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.source_sha):
        return 2
    NEW = args.source_sha
    ROOT = Path("/opt/bottrade-spot/releases") / NEW
    APP = ROOT / "app"
    PY = ROOT / "venv/bin/python"
    is_run = args.run
    try:
        if not is_run:
            preflight()
            result = {"preflight": "PASS", "target_sha": NEW, "paper_cutover": "NO"}
        else:
            result = apply()
        rc = 0
    except Exception as exc:
        cause = str(exc).split(":", 1)[0]
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,130}", cause):
            cause = type(exc).__name__
        result = {"result": "BLOCKED_" + cause,
                  "paper_cutover": "NO", "be_live_change": "NO"}
        if is_run:
            result.update(stage_evidence(None, _CYCLE_STARTED_AT))
        rc = 4
    if is_run:
        result["rollback_verified"] = _ROLLBACK_OK
        result["source_sha"] = NEW
        result["systemd_runtime_max_seconds"] = MAX_SECONDS
        result["systemd_wait_timeout_seconds"] = OUTER_WAIT_SECONDS
        result["paper_cutover"] = "NO"
        result["telegram_sent"] = "NO"
        result["be_live_change"] = "NO"
        if not _ROLLBACK_OK:
            rc = 4
            result["result"] = "BLOCKED_ROLLBACK_UNVERIFIED"
        try:
            _write_public_report(result)
        except Exception:
            print(json.dumps({"result": "BLOCKED_REPORT_WRITE",
                              "rollback_verified": _ROLLBACK_OK,
                              "paper_cutover": "NO"}, sort_keys=True))
            return 4
    print(json.dumps(result, sort_keys=True))
    return rc


if __name__ == "__main__":
    sys.exit(main())
