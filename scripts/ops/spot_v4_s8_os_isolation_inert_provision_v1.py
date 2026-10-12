#!/usr/bin/env python3
"""S8 candidate-only root systemd isolation provisioning; never cut over BS/PAPER.

--render: safe nonroot QA, stdout units, NO system calls.
--provision: root-only install (disabled/inert) and bounded safe market-broker smoke.
Does not inspect env files, credentials, legacy state, or protected ledgers.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import grp
import time
import os
from pathlib import Path
import pwd
import stat
import subprocess
import sys

SHA = "3b433d6758c152d1a01166e0ae2fd08971e51303"
RELEASE = Path("/opt/bottrade-spot/releases") / SHA
APP = RELEASE / "app"
PY = RELEASE / "venv/bin/python"
GUARD = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
PUBLIC_BASE = "/run/bottrade-spot-public-market"
NOTIFY_BASE = "/run/bottrade-spot-telegram"
SOURCE_HASHES = {
    "scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py":
        "74f741e7a19f2c6c9029e78431593be9c97f4234550d968ac3f4ded5cfbd8230",
    "scripts/ops/spot_v4_s8_telegram_unix_broker_v1.py":
        "5a87dd4bbc308e480474e621f94a82f9cc55be24befb2351673d75571cfb34a4",
}
NAMES = ("spotv4bs", "spotv4paper", "spotv4market", "spotv4notify")
UNIT_DIR = Path("/etc/systemd/system")
UNITS = (
    "spot-s8-public-market-bs.service",
    "spot-s8-public-market-paper.service",
    "spot-s8-telegram-notifier.service",
    "spot-s8-unified-bs-paper.service",
    "spot-s8-signal-dev-paper.service",
)
LEGACY = ("spot-v4-unified-bs-v1.timer",
          "spot-v4-canonical-signal-dev-paper-v1.timer",
          "spot-v4-storage-housekeeping.timer")

HARDENED = """NoNewPrivileges=yes
CapabilityBoundingSet=
AmbientCapabilities=
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ProtectControlGroups=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectProc=invisible
ProcSubset=pid
LockPersonality=yes
RestrictSUIDSGID=yes
RestrictNamespaces=yes
SystemCallArchitectures=native
UMask=0077
"""
NO_INET = """PrivateNetwork=yes
RestrictAddressFamilies=AF_UNIX
IPAddressDeny=any
"""
INET_BROKER = """PrivateNetwork=no
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
"""
# This does not pretend to provide DNS-based kernel egress allowlisting.
# Broker's reviewed exact source constrains the HTTPS host+GET endpoint.

def render(uids: dict[str, int]) -> dict[str, str]:
    bs, paper, market, notify = (uids[x] for x in NAMES)
    if len({bs, paper, market, notify}) != 4 or min(uids.values()) <= 0:
        raise ValueError("four distinct nonroot UIDs required")
    env = f"Environment=PYTHONPATH={APP}\n"
    def unit(title, user, group, networking, runtime, execstart, extra="", condition=""):
        return f"""[Unit]
Description={title} (S8 INERT candidate)
After=network.target
{condition}
[Service]
Type=simple
User={user}
Group={group}
WorkingDirectory={APP}
{env}{HARDENED}{networking}RuntimeDirectory={runtime}
RuntimeDirectoryMode=0710
{extra}ExecStart={execstart}
Restart=no
TimeoutStartSec=30s

[Install]
WantedBy=multi-user.target
"""
    pub = f"{PY} -m scripts.ops.spot_v4_s8_public_market_unix_broker_v1"
    nt = f"{PY} -m scripts.ops.spot_v4_s8_telegram_unix_broker_v1"
    bs_exe = f"{PY} {APP}/scripts/spot_v4_strategy_matrix_shadow_v1.py --app-root /var/lib/bottrade-spot-s8/bs"
    paper_exe = f"{PY} {APP}/scripts/spot_v4_canonical_signal_dev_paper_v1.py --state-root /var/lib/bottrade-spot-s8/paper --telegram-mode disabled"
    units = {}
    for peer, uid in (("bs", bs), ("paper", paper)):
        units[f"spot-s8-public-market-{peer}.service"] = unit(
            f"Restricted Binance public GET broker for S8 {peer}",
            "spotv4market", "spotv4" + peer, INET_BROKER,
            f"bottrade-spot-public-market/{peer}",
            f"{pub} --socket {PUBLIC_BASE}/{peer}/market.sock --allowed-peer-uid {uid}")
    # No token is provisioned or read. The condition must remain unsatisfied.
    units["spot-s8-telegram-notifier.service"] = unit(
        "Restricted S8 Telegram notifier", "spotv4notify", "spotv4paper",
        INET_BROKER, "bottrade-spot-telegram",
        f"{nt} --socket {NOTIFY_BASE}/notify.sock --policy-file /var/lib/bottrade-spot-s8/notifier/policy.json "
        f"--journal-file /var/lib/bottrade-spot-s8/notifier/journal.jsonl --peer-uid {paper}",
        "StateDirectory=bottrade-spot-s8/notifier\nStateDirectoryMode=0700\n",
        "ConditionPathExists=/var/lib/bottrade-spot-s8/notifier/policy.json\n")
    for peer, uid in (("bs", bs), ("paper", paper)):
        extra = (f"Environment=SPOT_V4_S8_TRUSTED_CODE_ROOT={APP}\n"
                 f"Environment=SPOT_V4_S8_MARKET_BROKER_UID={market}\n"
                 f"Environment=SPOT_V4_S8_PUBLIC_MARKET_SOCKET={PUBLIC_BASE}/{peer}/market.sock\n"
                 f"StateDirectory=bottrade-spot-s8/{peer}\nStateDirectoryMode=0700\n")
        if peer == "paper":
            extra += (f"Environment=SPOT_V4_S8_TELEGRAM_BROKER_UID={notify}\n"
                      f"Environment=SPOT_V4_S8_TELEGRAM_SOCKET={NOTIFY_BASE}/notify.sock\n")
        units[f"spot-s8-{'unified-bs' if peer == 'bs' else 'signal-dev'}-paper.service"] = unit(
            f"S8 isolated {peer} PAPER (requires independently authorized cutover marker)",
            "spotv4" + peer, "spotv4" + peer, NO_INET,
            f"bottrade-spot-s8-{peer}", bs_exe if peer == "bs" else paper_exe,
            extra, f"ConditionPathExists={GUARD}\n")
    if set(units) != set(UNITS):
        raise AssertionError("incomplete unit set")
    return units


def run(*cmd: str, timeout=20, check=True):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if check and p.returncode:
        raise RuntimeError("command_failed:" + cmd[0] + ":" + cmd[1])
    return p


def source_check() -> None:
    for p in (RELEASE, APP, PY):
        s = p.lstat()
        if s.st_uid != 0 or s.st_mode & 0o022 or p.is_symlink():
            raise RuntimeError("release_untrusted")
    for name, expected in SOURCE_HASHES.items():
        path = APP / name
        s = path.lstat()
        if (not stat.S_ISREG(s.st_mode) or s.st_uid != 0 or
                s.st_mode & 0o022 or path.is_symlink() or
                hashlib.sha256(path.read_bytes()).hexdigest() != expected):
            raise RuntimeError("trusted_source_mismatch")
    if GUARD.exists() or GUARD.is_symlink():
        raise RuntimeError("cutover_guard_present")
    for x in LEGACY:
        if run("systemctl", "is-active", x, check=False).stdout.strip() != "active":
            raise RuntimeError("legacy_timer_not_active:" + x)
        if run("systemctl", "is-enabled", x, check=False).stdout.strip() != "enabled":
            raise RuntimeError("legacy_timer_not_enabled:" + x)


def get_uids() -> dict[str, int]:
    return {name: pwd.getpwnam(name).pw_uid for name in NAMES}


def identities() -> dict[str, int]:
    for name in NAMES:
        try:
            entry = pwd.getpwnam(name)
        except KeyError:
            run("useradd", "--system", "--user-group", "--no-create-home",
                "--shell", "/usr/sbin/nologin", name)
            entry = pwd.getpwnam(name)
        if (entry.pw_uid == 0 or entry.pw_dir not in ("/home/" + name, "/nonexistent",
                                                     "/var/empty", "/") or
                entry.pw_shell != "/usr/sbin/nologin"):
            raise RuntimeError("existing_identity_not_dedicated:" + name)
    return get_uids()


def write_unit(path: Path, text: str) -> bool:
    if path.exists() or path.is_symlink():
        s = path.lstat()
        if (path.is_symlink() or not stat.S_ISREG(s.st_mode) or s.st_uid != 0
                or s.st_mode & 0o022 or path.read_text() != text):
            raise RuntimeError("existing_unit_mismatch:" + path.name)
        return False
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                 getattr(os, "O_NOFOLLOW", 0), 0o644)
    try:
        body = text.encode()
        with os.fdopen(fd, "wb", closefd=True) as f:
            f.write(body)
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    return True


def wait_market_socket(peer: str, broker_uid: int, *, attempts: int = 60) -> None:
    """Wait for a real bound socket; Type=simple start alone is NOT readiness."""
    if peer not in ("bs", "paper") or broker_uid <= 0:
        raise RuntimeError("broker_readiness_invalid_peer")
    parent = Path(PUBLIC_BASE) / peer
    socket_path = parent / "market.sock"
    expected_gid = grp.getgrnam("spotv4" + peer).gr_gid
    for _ in range(attempts):
        alive = run("systemctl", "is-active",
                    f"spot-s8-public-market-{peer}.service", check=False)
        if alive.stdout.strip() != "active":
            raise RuntimeError("broker_unit_not_active_" + peer)
        try:
            pm = parent.lstat()
            sm = socket_path.lstat()
        except FileNotFoundError:
            time.sleep(0.2)
            continue
        if (not stat.S_ISDIR(pm.st_mode) or pm.st_uid != broker_uid or
                pm.st_gid != expected_gid or
                stat.S_IMODE(pm.st_mode) != 0o710 or
                not stat.S_ISSOCK(sm.st_mode) or sm.st_uid != broker_uid or
                sm.st_gid != expected_gid or
                stat.S_IMODE(sm.st_mode) != 0o660):
            raise RuntimeError("broker_socket_dac_mismatch_" + peer)
        return
    raise RuntimeError("broker_socket_not_ready_" + peer)


def smoke(peer: str, uid: int, market_uid: int) -> dict:
    """Probe a real systemd sandbox, returning only bounded non-secret verdicts."""
    script = (
        "import json,socket\n"
        "result={'direct_inet_blocked':False,'public_broker_kline_ok':False,"
        "'failure_kind':'NONE','failure_errno':0}\n"
        "try:\n socket.socket(socket.AF_INET,socket.SOCK_STREAM).close()\n"
        "except OSError:\n result['direct_inet_blocked']=True\n"
        "if result['direct_inet_blocked']:\n"
        " try:\n"
        "  from screener_v33.spot_v4.s8_public_market_uds_client_v1 import get_public_market_json\n"
        "  data=get_public_market_json('/api/v3/klines',"
        "{'symbol':'BTCUSDT','interval':'1m','limit':1})\n"
        "  result['public_broker_kline_ok']=isinstance(data,list) and len(data)==1"
        " and isinstance(data[0],list) and len(data[0])>=6\n"
        " except Exception as exc:\n"
        "  kind=type(exc).__name__\n"
        "  result['failure_kind']=kind if kind in"
        " ('MarketOnlyRejected','PermissionError','FileNotFoundError',"
        "'ConnectionRefusedError','TimeoutError','ImportError',"
        "'ModuleNotFoundError','OSError','ValueError') else 'OTHER'\n"
        "  errno=getattr(exc,'errno',None)\n"
        "  result['failure_errno']=errno if type(errno) is int and 0<=errno<256 else 0\n"
        "print('S8_PROBE_RESULT='+json.dumps(result,sort_keys=True),flush=True)\n"
        "if not(result['direct_inet_blocked'] and result['public_broker_kline_ok']):\n"
        " raise SystemExit(7)\n"
    )
    argv = [
        "systemd-run", "--quiet", "--wait", "--collect", "--pipe",
        "--property=Type=exec", f"--property=User=spotv4{peer}",
        f"--property=Group=spotv4{peer}",
        "--property=PrivateNetwork=yes",
        "--property=RestrictAddressFamilies=AF_UNIX",
        "--property=IPAddressDeny=any",
        "--property=NoNewPrivileges=yes",
        "--property=CapabilityBoundingSet=",
        "--property=AmbientCapabilities=",
        "--property=ProtectHome=yes",
        "--property=ProtectSystem=strict",
        f"--setenv=PYTHONPATH={APP}",
        f"--setenv=SPOT_V4_S8_TRUSTED_CODE_ROOT={APP}",
        f"--setenv=SPOT_V4_S8_PUBLIC_MARKET_SOCKET={PUBLIC_BASE}/{peer}/market.sock",
        f"--setenv=SPOT_V4_S8_MARKET_BROKER_UID={market_uid}",
        str(PY), "-c", script,
    ]
    p = run(*argv, timeout=60, check=False)
    lines = [line.removeprefix("S8_PROBE_RESULT=") for line in p.stdout.splitlines()
             if line.startswith("S8_PROBE_RESULT=")]
    if len(lines) != 1:
        # Do not expose stderr/tracebacks from a privileged child.
        stderr = getattr(p, "stderr", "").lower()
        if "failed to connect to bus" in stderr:
            cause = "SYSTEMD_BUS"
        elif "permission denied" in stderr or "access denied" in stderr:
            cause = "SYSTEMD_PERMISSION"
        elif "failed to" in stderr or "invalid" in stderr:
            cause = "TRANSIENT_EXEC"
        else:
            cause = "NO_PROBE_FRAME"
        raise RuntimeError("sandbox_smoke_" + peer + "_" + cause)
    try:
        result = json.loads(lines[0])
    except ValueError:
        raise RuntimeError("sandbox_smoke_" + peer + "_MALFORMED_FRAME") from None
    if not isinstance(result, dict) or set(result) != {
        "direct_inet_blocked", "public_broker_kline_ok", "failure_kind", "failure_errno",
    }:
        raise RuntimeError("sandbox_smoke_" + peer + "_BAD_FIELDS")
    if (p.returncode or
            result["direct_inet_blocked"] is not True or
            result["public_broker_kline_ok"] is not True):
        if result["direct_inet_blocked"] is not True:
            cause = "DIRECT_INET_NOT_BLOCKED"
        else:
            kind = result["failure_kind"]
            if kind not in ("MarketOnlyRejected", "PermissionError", "FileNotFoundError",
                            "ConnectionRefusedError", "TimeoutError", "ImportError",
                            "ModuleNotFoundError", "OSError", "ValueError", "NONE"):
                kind = "OTHER"
            cause = "UDS_OR_MARKET_" + kind.upper()
        raise RuntimeError("sandbox_smoke_" + peer + "_" + cause)
    return {"peer": peer, "direct_inet_blocked": True, "public_broker_kline_ok": True}


def provision() -> dict:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    os.umask(0o022)
    source_check()
    uids = identities()
    units = render(uids)
    created: list[Path] = []
    started: list[str] = []
    try:
        for name, content in units.items():
            p = UNIT_DIR / name
            if write_unit(p, content):
                created.append(p)
        run("systemctl", "daemon-reload")
        for name in UNITS:
            p = run("systemctl", "is-enabled", name, check=False)
            if p.stdout.strip() not in ("disabled", "static"):
                raise RuntimeError("candidate_unit_already_enabled:" + name)
        # Check unit syntax before touching even candidate-only brokers.
        run("systemd-analyze", "verify", *(str(UNIT_DIR / x) for x in UNITS),
            timeout=30)
        # Only new public-data brokers run briefly. No BS/PAPER/Telegram is started.
        for peer in ("bs", "paper"):
            unit = f"spot-s8-public-market-{peer}.service"
            run("systemctl", "start", unit)
            started.append(unit)
            wait_market_socket(peer, uids["spotv4market"])
        # Internet reachable by market-only broker; direct INET denied to both clients.
        observations = [smoke(p, uids["spotv4"+p], uids["spotv4market"])
                        for p in ("bs", "paper")]
        return {"result": "PASS_INERT_S8_OS_PROVISION_AND_MARKET_SMOKE",
                "s8_paper_cutover": False, "live_order_change": False,
                "units_installed_disabled": len(UNITS),
                "direct_inet_and_public_broker_smokes": observations}
    except BaseException:
        # New service definitions are rollbackable; leave users as dormant IDs.
        for name in reversed(started):
            run("systemctl", "stop", name, check=False)
        for path in reversed(created):
            path.unlink(missing_ok=True)
        run("systemctl", "daemon-reload", check=False)
        raise
    finally:
        for name in reversed(started):
            run("systemctl", "stop", name, check=False)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--render", action="store_true")
    a.add_argument("--provision", action="store_true")
    args = a.parse_args()
    if args.render == args.provision:
        return 40
    if args.render:
        units = render(dict(zip(NAMES, (993, 992, 990, 989))))
        for name, data in sorted(units.items()):
            print("UNIT", name, hashlib.sha256(data.encode()).hexdigest())
        return 0
    try:
        result = provision()
    except Exception as exc:
        # Sanitized public error classes only; no secret paths/values.
        print(json.dumps({"result": "BLOCKED_" + str(exc).split(":")[0],
                          "s8_paper_cutover": False, "live_order_change": False},
                         sort_keys=True))
        return 4
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
