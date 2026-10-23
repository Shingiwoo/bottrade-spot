"""One attested, market-only network egress point for Web/BS/PAPER.

Staged systemd unit has PrivateNetwork=yes and lacks a quota policy.
Real network cutover requires a separate, verified whole-IP admission.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import stat
import struct
import subprocess
import threading
import uuid
from urllib.parse import urlencode

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MarketOnlyRejected, public_request_path,
)
from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import (
    GovernorDenied, LockedIPGovernor, _is_verified_web_process,
)
from scripts.ops.spot_v4_s8_governed_web_broker_v1 import web_frame

ROOT = Path("/var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1")
ATTESTATION = Path("/etc/bottrade-spot/spot_v4_s8_global_ip_owners_attestation_v1.json")
SOCKET = Path("/run/bottrade-spot-public-market/governor-all/market.sock")
OWNER_UID = 977
OWNER_GID = 971
MAX_FRAME = 4096
MAX_BODY = 8 * 1024 * 1024
MAX_THREADS = 16
# Binance rateLimits are returned even for a single verified symbol.
FIXED_MINUTE_BOOTSTRAP_PARAMS = {"symbol": "BTCUSDT"}
HOLD = {"status": 503, "headers": {}, "body": ""}
KNOWN_PEERS = {
    "BS": (977, 973, "spot-s8-public-market-bs.service", 979),
    "PAPER": (977, 972, "spot-s8-public-market-paper.service", 978),
}


def verified_peer(pid: int, uid: int, gid: int) -> tuple[str, int] | None:
    if _is_verified_web_process(pid, uid):
        return "WEB_REST", 0
    if type(pid) is not int or pid < 2:
        return None
    for name, (expected_uid, expected_gid, unit, owner_uid) in KNOWN_PEERS.items():
        if uid != expected_uid or gid != expected_gid:
            continue
        try:
            cp = subprocess.run(
                ["/usr/bin/systemctl", "show", unit, "-p", "MainPID",
                 "-p", "ActiveState", "--no-pager"],
                capture_output=True, text=True, check=True, timeout=3,
                env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            )
            settings=dict(line.split("=",1) for line in cp.stdout.splitlines() if "=" in line)
            if settings.get("ActiveState") != "active" or settings.get("MainPID") != str(pid):
                continue
            proc=Path("/proc")/str(pid)
            status=(proc/"status").read_text()
            real_uid=re.search(r"^Uid:\s+(\d+)",status,re.M)
            real_gid=re.search(r"^Gid:\s+(\d+)",status,re.M)
            if (real_uid is None or real_gid is None or
                    int(real_uid.group(1)) != uid or int(real_gid.group(1)) != gid):
                continue
            cgroup=(proc/"cgroup").read_text()
            if unit not in cgroup.replace("\n","/").split("/"):
                continue
            return name, owner_uid
        except (OSError, ValueError, subprocess.SubprocessError):
            continue
    return None


def validate_frame(raw: bytes, owner: str) -> tuple[str, dict]:
    if not isinstance(raw, bytes) or len(raw) > MAX_FRAME:
        raise MarketOnlyRejected("governor request oversized")
    request=json.loads(raw)
    if owner == "WEB_REST":
        return web_frame(raw)
    if owner not in KNOWN_PEERS:
        raise MarketOnlyRejected("invalid actual market owner")
    return public_request_path(request)


def dispatch(raw: bytes, *, pid: int, uid: int, gid: int,
             sender_factory=None) -> dict:
    identity=verified_peer(pid,uid,gid)
    if identity is None:
        return dict(HOLD)
    owner, owner_uid=identity
    first_minute_probe = False
    next_minute_probe = False
    try:
        path, params = validate_frame(raw, owner)
        governor=LockedIPGovernor(ROOT,ATTESTATION,owner_uid=OWNER_UID)
        request_id="one-ip-"+uuid.uuid4().hex
        if owner == "WEB_REST":
            governor.reserve_web(
                "https://data-api.binance.vision"+path+
                ("?"+urlencode(params) if params else ""),
                peer_pid=pid,peer_uid=uid,request_id=request_id,
            )
        else:
            try:
                governor.reserve(path,params,peer_uid=owner_uid,request_id=request_id)
            except FileNotFoundError:
                # Only the fixed BS principal's real, fixed-symbol first
                # exchangeInfo GET may create a durable initial intent.
                if owner != "BS" or path != "/api/v3/exchangeInfo" or params != FIXED_MINUTE_BOOTSTRAP_PARAMS:
                    raise
                governor.begin_initial_probe(
                    peer_uid=owner_uid,request_id=request_id)
                first_minute_probe = True
            except GovernorDenied:
                # The same fixed BS single-symbol exchangeInfo send may
                # bootstrap NEXT minute, but ONLY after the existing core
                # verifies real minute advancement, zero pending sends,
                # zero other probe and no global ban. No clock-only refill.
                if owner != "BS" or path != "/api/v3/exchangeInfo" or params != FIXED_MINUTE_BOOTSTRAP_PARAMS:
                    raise
                governor.begin_minute_probe(
                    peer_uid=owner_uid,request_id=request_id)
                next_minute_probe = True
    except (OSError,ValueError,TypeError,MarketOnlyRejected,GovernorDenied):
        return dict(HOLD)

    response=None
    session=None
    try:
        import requests
        if sender_factory is None:
            session=requests.Session()
            session.trust_env=False
            session.auth=None
            session.proxies.clear()
            session.cookies.clear()
            session.headers.clear()
            session.headers.update({"Accept":"application/json"})
        else:
            session=sender_factory()
        response=session.get(
            "https://data-api.binance.vision"+path,params=params,
            headers={"Accept":"application/json"},verify=True,
            allow_redirects=False,stream=True,timeout=(3,8),
        )
        status=response.status_code
        headers=response.headers
        try:
            if first_minute_probe or next_minute_probe:
                # No new-minute state exists until SAME upstream body
                # and actual used-weight header have passed verification.
                if status != 200:
                    if next_minute_probe:
                        governor.poison(headers=headers)
                    raise GovernorDenied("reserved minute probe HTTP failure")
            else:
                governor.observe(request_id,status,headers)
        except GovernorDenied:
            if status in (429,418):
                wait=str(headers.get("Retry-After",""))
                safe={"Retry-After":wait} if wait.isdigit() and len(wait)<=6 else {}
                return {"status":status,"headers":safe,"body":""}
            raise
        if status!=200 or str(headers.get("Content-Type","")).split(";",1)[0].lower()!="application/json":
            governor.poison()
            return dict(HOLD)
        chunks=[];amount=0
        for chunk in response.iter_content(chunk_size=65536):
            if not isinstance(chunk,bytes):
                raise ValueError("upstream chunk invalid")
            amount+=len(chunk)
            if amount>MAX_BODY:
                raise ValueError("upstream response overrun")
            chunks.append(chunk)
        body=b"".join(chunks)
        decoded=json.loads(body)
        if first_minute_probe:
            governor.complete_initial_probe(
                request_id,decoded,headers,status=status)
        if next_minute_probe:
            governor.complete_minute_probe(
                request_id,decoded,headers,status=status)
        safe={"Content-Type":"application/json"}
        weight=headers.get("X-MBX-USED-WEIGHT-1M")
        if weight is not None:
            safe["X-MBX-USED-WEIGHT-1M"]=str(weight)[:64]
        return {"status":200,"headers":safe,
                "body":base64.b64encode(body).decode("ascii")}
    except Exception:
        try:governor.poison()
        except (OSError,GovernorDenied):pass
        return dict(HOLD)
    finally:
        if response is not None:response.close()
        if session is not None and hasattr(session,"close"):session.close()


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            self.request.settimeout(12)
            pid,uid,gid=struct.unpack(
                "3i",self.request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
            if verified_peer(pid,uid,gid) is None:
                return
            raw=self.rfile.readline(MAX_FRAME+2)
            if not raw.endswith(b"\n") or len(raw)>MAX_FRAME+1:
                answer=dict(HOLD)
            else:
                answer=dispatch(raw[:-1],pid=pid,uid=uid,gid=gid)
            encoded=json.dumps(answer,separators=(",",":")).encode()+b"\n"
            if len(encoded) <= (MAX_BODY * 4 // 3)+8192:
                self.wfile.write(encoded)
        except (OSError,ValueError,TimeoutError):
            pass


class Server(socketserver.ThreadingMixIn,socketserver.UnixStreamServer):
    daemon_threads=True
    block_on_close=True
    request_queue_size=16
    def __init__(self,path):
        self._slots=threading.BoundedSemaphore(MAX_THREADS)
        super().__init__(path,Handler)
    def process_request(self,req,addr):
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(req);return
        try:super().process_request(req,addr)
        except BaseException:
            self._slots.release();raise
    def process_request_thread(self,req,addr):
        try:super().process_request_thread(req,addr)
        finally:self._slots.release()


def main():
    if os.geteuid()!=OWNER_UID or os.getegid()!=OWNER_GID:
        raise SystemExit("GLOBAL_GATEWAY_OWNER_DENIED")
    parent=SOCKET.parent.lstat()
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid!=OWNER_UID or
            parent.st_gid!=OWNER_GID or parent.st_mode&0o007 or
            SOCKET.exists() or SOCKET.is_symlink()):
        raise SystemExit("GLOBAL_GATEWAY_SOCKET_ROOT_UNTRUSTED")
    oldmask=os.umask(0o117)
    try:
        with Server(str(SOCKET)) as server:
            os.chmod(SOCKET,0o660)
            os.umask(oldmask)
            print("G1B_SINGLE_EGRESS_GATEWAY_STATIC_NO_NETWORK",flush=True)
            try:server.serve_forever(poll_interval=.25)
            finally:SOCKET.unlink(missing_ok=True)
    finally:os.umask(oldmask)


if __name__=="__main__":
    main()
