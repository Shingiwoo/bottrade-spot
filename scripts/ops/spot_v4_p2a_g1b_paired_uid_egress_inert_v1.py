#!/usr/bin/env python3
"""P2-A G1B: two original service UID/UDS/state cutover feasibility, INERT.

Real kernel UID switch and AF_UNIX SO_PEERCRED are exercised only against
synthetic temporary source/state and the *existing* S8 broker with fake HTTP.
No production source/code/state/permissions/service/UID is changed or executed.
No Binance/Telegram/Futures requests. Receipt is root-only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import pwd
import re
import socket
import stat
import subprocess
import tempfile
import threading
from datetime import datetime, timezone
from typing import Any, Mapping

from scripts.ops.spot_v4_s8_public_market_unix_broker_v1 import PublicMarketServer

MODEL = "SPOT_V4_P2A_G1B_PAIRED_UID_EGRESS_INERT_V1"
APP = Path("/home/coin_screener_v4_0_0_rc1_1/app")
RECEIPT_ROOT = Path("/mnt/spot/research/ops_audit_receipts/root")
PINNED_ORIGINAL_CLIENT = "bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163"
OWNERS = {61501: "ORIGINAL_UNIFIED_BS", 61502: "SIGNAL_DEV_PAPER"}
UNKNOWN_UID = 61503
SYSTEMD_UNITS = (
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)

# The child can use ONLY Python stdlib, and never imports live/production code.
CHILD_SOURCE = r'''
import json,os,pathlib,socket,sys
root=pathlib.Path(sys.argv[1])
uid=int(sys.argv[2]); own=sys.argv[3]; other=sys.argv[4]
allowed=(uid in (61501,61502))
assert os.geteuid()==uid and os.getegid()==uid
def can_read(p):
    try:p.read_bytes();return True
    except (OSError,PermissionError):return False
source=can_read(root/"release"/"mock_entry.py")
ready=can_read(root/"handoff"/"ready.mock.json")
other_read=can_read(root/"states"/other/"private.mock.json")
original_code=can_read(pathlib.Path("/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_strategy_matrix_shadow_v1.py"))
original_state=can_read(pathlib.Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1/telegram/public_signal_ids_v1.json"))
own_write=False
if allowed:
    p=root/"states"/own/"write_probe.tmp"
    try:p.write_text("inert");own_write=(p.read_text()=="inert");p.unlink()
    except (OSError,PermissionError):pass
else:
    own_write=None
def query(payload):
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
            conn.settimeout(3)
            conn.connect(str(root/"broker.sock"))
            conn.sendall(json.dumps(payload).encode()+b"\n")
            data=conn.recv(2048)
            return json.loads(data) if data else None
    except (OSError,ValueError):return None
packet={"method":"GET","path":"/api/v3/ticker","params":{"symbol":"BTCUSDT"}}
response=query(packet)
spoof=query({**packet,"owner":"SIGNAL_DEV_PAPER"})
out={"uid":uid,"source_read":source,"ready_read":ready,
 "other_state_read":other_read,"original_source_read":original_code,
 "original_signal_state_read":original_state,"own_state_write":own_write,
 "fake_http_success":response=={"ok":True,"data":{"symbol":"BTCUSDT"}},
 "spoof_rejected":spoof=={"ok":False,"reason":"MARKET_ONLY_DENIED"},
 "unknown_uid_socket_denied":response is None}
print(json.dumps(out,sort_keys=True))
'''


class FakeResponse:
    status_code = 200
    headers = {"Content-Type": "application/json"}

    def iter_content(self, chunk_size: int):
        yield b'{"symbol":"BTCUSDT"}'

    def close(self) -> None:
        pass


class FakeSession:
    trust_env = False
    auth = None
    proxies: dict[str, Any] = {}
    headers = {"Accept": "application/json"}
    cookies: dict[str, Any] = {}
    cert = None

    def __init__(self):
        self.calls = 0

    def get(self, *args, **kwargs):
        self.calls += 1
        return FakeResponse()


def hash_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def original_gate() -> dict[str, Any]:
    if hash_file(APP/"screener_v33/client.py") != PINNED_ORIGINAL_CLIENT:
        raise ValueError("ACTIVE_ORIGINAL_CLIENT_VERSION_DRIFT")
    service_uids = {}
    for unit in SYSTEMD_UNITS:
        out = subprocess.run(
            ["systemctl", "show", unit, "--property=User"],
            capture_output=True, text=True, check=True, timeout=8,
        ).stdout.strip()
        if out != "User=root":
            raise ValueError("ORIGINAL_OWNER_IDENTITY_CHANGED")
        service_uids[unit] = "root"
    if (Path("/run/bottrade-spot-public-market").exists()
        and any(Path("/run/bottrade-spot-public-market").glob("*.sock"))):
        raise ValueError("S8_LIVE_SOCKET_UNEXPECTED")
    for uid in (*OWNERS, UNKNOWN_UID):
        try:
            pwd.getpwuid(uid)
        except KeyError:
            continue
        raise ValueError("SYNTHETIC_UID_ALREADY_ALLOCATED")
    return {
        "original_services": service_uids,
        "original_client_sha256": PINNED_ORIGINAL_CLIENT,
        "s8_original_socket_present": False,
    }


def ensure_private_receipt_root() -> None:
    r = RECEIPT_ROOT
    st = r.stat()
    if (r.is_symlink() or not stat.S_ISDIR(st.st_mode)
        or st.st_uid != 0 or st.st_mode & 0o027):
        raise ValueError("ROOT_RECEIPT_DIRECTORY_UNTRUSTED")


def prepare_isolated_tree(root: Path) -> None:
    """Only tmp sandbox; no links, copies or edits to original app/state."""
    root.chmod(0o711)  # transit only; contents separately controlled
    release = root/"release"
    release.mkdir(mode=0o755)
    p = release/"mock_entry.py"
    p.write_text("# synthetic source: no live imports\n", encoding="utf-8")
    p.chmod(0o444)
    handoff = root/"handoff"
    handoff.mkdir(mode=0o755)
    p = handoff/"ready.mock.json"
    p.write_text('{"fake":"ready-only"}\n', encoding="utf-8")
    p.chmod(0o444)
    states = root/"states"
    states.mkdir(mode=0o711)
    states.chmod(0o711)
    for uid, name in OWNERS.items():
        d = states/name
        d.mkdir(mode=0o700)
        os.chown(d, uid, uid)
        d.chmod(0o700)
        p = d/"private.mock.json"
        p.write_text('{"only":"synthetic-owner"}\n', encoding="utf-8")
        os.chown(p, uid, uid)
        p.chmod(0o600)


def run_child(root: Path, uid: int, owner: str, other: str) -> dict[str, Any]:
    cmd = [
        "/usr/bin/setpriv", f"--reuid={uid}", f"--regid={uid}",
        "--clear-groups", "/usr/bin/python3", "-I", "-B", "-c",
        CHILD_SOURCE, str(root), str(uid), owner, other,
    ]
    proc = subprocess.run(
        cmd, capture_output=True, text=True, timeout=14,
        env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent",
             "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if proc.returncode != 0:
        raise ValueError("INERT_UID_CHILD_CHECK_FAILED")
    try:
        data = json.loads(proc.stdout)
    except (ValueError, TypeError) as exc:
        raise ValueError("INERT_CHILD_OUTPUT_UNTRUSTED") from exc
    if not isinstance(data, dict) or data.get("uid") != uid:
        raise ValueError("INERT_CHILD_IDENTITY_MISMATCH")
    return data


def expected_child_checks(uid: int, record: Mapping[str, Any]) -> bool:
    common = (
        record.get("source_read") is True
        and record.get("ready_read") is True
        and record.get("other_state_read") is False
        and record.get("original_source_read") is False
        and record.get("original_signal_state_read") is False
    )
    if uid in OWNERS:
        return (
            common and record.get("own_state_write") is True
            and record.get("fake_http_success") is True
            and record.get("spoof_rejected") is True
            and record.get("unknown_uid_socket_denied") is False
        )
    return (
        common and record.get("own_state_write") is None
        and record.get("fake_http_success") is False
        and record.get("unknown_uid_socket_denied") is True
    )


def inert_two_owner_simulation() -> dict[str, Any]:
    if os.geteuid() != 0:
        raise ValueError("ROOT_REQUIRED_FOR_TEMPORARY_SYNTHETIC_UID_SWITCH")
    original = original_gate()
    with tempfile.TemporaryDirectory(prefix="p2a-g1b-inert-uid-", dir="/tmp") as temp:
        root = Path(temp)
        prepare_isolated_tree(root)
        fake = FakeSession()
        socket_path = root/"broker.sock"
        # Existing S8 broker; NO new daemon or network HTTP.
        with PublicMarketServer(
            str(socket_path), None, fake, trusted_owner_uids=OWNERS,
        ) as server:
            # Temporary 0666 socket ONLY in ephemeral root-controlled sandbox
            # to test SO_PEERCRED denial; NEVER a deployment permission recipe.
            socket_path.chmod(0o666)
            thread = threading.Thread(
                target=server.serve_forever, daemon=True,
                kwargs={"poll_interval": 0.01},
            )
            thread.start()
            try:
                measurements: dict[str, Any] = {}
                ids = list(OWNERS.items())
                for uid, name in ids:
                    other = ids[0][1] if name == ids[1][1] else ids[1][1]
                    measurements[name] = run_child(root, uid, name, other)
                    if not expected_child_checks(uid, measurements[name]):
                        raise ValueError("INERT_OWNER_PERMISSION_OR_KERNEL_PEER_DENIAL")
                measurements["UNKNOWN_UID"] = run_child(
                    root, UNKNOWN_UID, "UNKNOWN_UID", "ORIGINAL_UNIFIED_BS",
                )
                if not expected_child_checks(UNKNOWN_UID, measurements["UNKNOWN_UID"]):
                    raise ValueError("INERT_UNKNOWN_PEER_NOT_DENIED")
                if fake.calls != 2:
                    raise ValueError("SYNTHETIC_FAKE_HTTP_CALL_COUNT_UNEXPECTED")
            finally:
                server.shutdown()
                thread.join(timeout=4)
        return {
            "model": MODEL,
            "observed_utc": datetime.now(timezone.utc).isoformat(),
            "original_source_and_uid_gate": original,
            "temporary_synthetic_uids": {
                str(uid): name for uid, name in OWNERS.items()
            },
            "unknown_uid_denied": UNKNOWN_UID,
            "checks": measurements,
            "fake_http_calls": fake.calls,
            "source_and_handoff_readable_per_owner": True,
            "owner_state_writes_isolated": True,
            "cross_owner_state_reads_denied": True,
            "unknown_uid_uds_denied": True,
            "json_owner_spoof_denied": True,
            "original_source_and_state_unchanged": True,
            "temporary_staging_cleaned": True,
            "no_actual_trading_app_import_or_execution": True,
            "no_real_binance_or_telegram_http": True,
            "synthetic_socket_mode_is_not_a_production_recommendation": True,
            "production_socket_and_systemd_unchanged": True,
            "root_original_owner_uid_migration_tested_in_production": False,
            "authentic_ip_quota_bootstrap_and_direct_egress_proven": False,
            "original_dynamic_child_paths_and_permissions_complete": False,
            "original_service_user_change_authorized": False,
            "broker_deployment_authorized": False,
            "four_coin_pilot_authorized": False,
            "new_public_ip": False,
            "new_binance_requests": 0,
            "decision_authority": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
            "status": "PASS_INERT_PAIRED_UID_KERNEL_HANDOFF_HOLD_ORIGINAL_CUTOVER",
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--receipt", required=True, help="basename only")
    args = parser.parse_args()
    try:
        if not re.fullmatch(
            r"p2a_g1b_paired_uid_inert_20[0-9]{6}T[0-9]{4}Z\.json",
            args.receipt,
        ):
            raise ValueError("UNTRUSTED_RECEIPT_NAME")
        ensure_private_receipt_root()
        evidence = inert_two_owner_simulation()
        dest = RECEIPT_ROOT/args.receipt
        fd = os.open(dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as out:
            json.dump(evidence, out, indent=2, sort_keys=True)
            out.write("\n")
            out.flush()
            os.fsync(out.fileno())
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"model": MODEL, "status": "HOLD_INERT_PAIRED_UID_TEST_FAILURE",
                          "error_class": type(exc).__name__,
                          "error_code": str(exc) if isinstance(exc, ValueError) else "INTERNAL_IO_OR_TIMEOUT",
                          "production_cutover_authorized": False,
                          "new_binance_requests": 0}))
        return 2
    print(json.dumps({
        "model": MODEL, "status": evidence["status"],
        "fake_http_calls": evidence["fake_http_calls"],
        "synthetic_owner_count": len(OWNERS),
        "unknown_uid_denied": True,
        "receipt": str(dest),
        "receipt_sha256": hash_file(dest),
        "production_cutover_authorized": False,
        "new_binance_requests": 0,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
