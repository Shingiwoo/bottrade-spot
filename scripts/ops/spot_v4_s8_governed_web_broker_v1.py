"""Web Spot GET owner-attested Unix forwarder, isolated from live egress.

The source contains the intended governed reserve/send/observe route. Its
systemd unit deliberately forbids IP networking and ledger state writes,
so NO real Binance request can happen in this milestone. Keep the flag OFF
in the Web process until a separately accepted all-IP cutover.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import socket
import socketserver
import stat
import struct
import threading
import uuid
from urllib.parse import urlencode

from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import (
    GovernorDenied, LockedIPGovernor, _is_verified_web_process,
)
from screener_v33.spot_v4.s8_web_rest_ip_weight_v1 import web_rest_weight
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected

ROOT = Path("/var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1")
ATTESTATION = Path("/etc/bottrade-spot/spot_v4_s8_global_ip_owners_attestation_v1.json")
SOCKET = Path("/run/bottrade-spot-public-market/governor-web/market.sock")
BROKER_UID = 977
BROKER_GID = 971
MAX_REQUEST_BYTES = 4096
MAX_BODY_BYTES = 8 * 1024 * 1024
MAX_ACTIVE = 16
ALLOWED_PATHS = frozenset({
    "/api/v3/klines", "/api/v3/ticker/price", "/api/v3/exchangeInfo",
})
HOLD = {"status": 503, "headers": {}, "body": ""}


def web_frame(raw: bytes) -> tuple[str, dict[str, str]]:
    if not isinstance(raw, bytes) or len(raw) > MAX_REQUEST_BYTES:
        raise ValueError("invalid frame")
    packet = json.loads(raw)
    if (not isinstance(packet, dict) or set(packet) != {"method", "path", "params"}
            or packet["method"] != "GET"
            or packet["path"] not in ALLOWED_PATHS or
            not isinstance(packet["params"], dict)
            or any(not isinstance(k, str) or not isinstance(v, str)
                   for k,v in packet["params"].items())):
        raise ValueError("not a public Web GET")
    path,params=packet["path"],packet["params"]
    web_rest_weight("https://data-api.binance.vision"+path+
                    ("?"+urlencode(params) if params else ""))
    return path,params


def governed_dispatch(raw: bytes, *, peer_pid: int, peer_uid: int,
                      session_factory=None) -> dict:
    """Actual governed send path; no policy/no ledger => no market request."""
    if not _is_verified_web_process(peer_pid, peer_uid):
        return dict(HOLD)
    try:
        path,params=web_frame(raw)
        gov=LockedIPGovernor(ROOT,ATTESTATION,owner_uid=BROKER_UID)
    except (OSError, ValueError, MarketOnlyRejected, GovernorDenied):
        return dict(HOLD)
    request_id="web-"+uuid.uuid4().hex
    try:
        gov.reserve_web("https://data-api.binance.vision"+path+
                        ("?"+urlencode(params) if params else ""),
                        peer_pid=peer_pid,peer_uid=peer_uid,
                        request_id=request_id)
    except (OSError, ValueError, MarketOnlyRejected, GovernorDenied):
        return dict(HOLD)

    response=None
    try:
        import requests
        if session_factory is None:
            session=requests.Session()
            session.trust_env=False
            session.auth=None
            session.cookies.clear()
            session.proxies.clear()
            session.headers.clear()
            session.headers.update({"Accept":"application/json"})
        else:
            session=session_factory()
        try:
            response=session.get(
                "https://data-api.binance.vision"+path,params=params,
                headers={"Accept":"application/json"},stream=True,
                allow_redirects=False,timeout=(3,8),verify=True,
            )
            headers=response.headers
            status=response.status_code
            # Reconcile upstream attempt before any response body is returned.
            try:
                gov.observe(request_id,status,headers)
            except GovernorDenied:
                # Preserve real Binance ban/backoff to the Web local REST
                # cooldown, while poisoning the shared global ledger.
                if status in (418,429):
                    retry=str(headers.get("Retry-After", ""))
                    safe={"Retry-After":retry} if retry.isdigit() and len(retry)<=6 else {}
                    return {"status":status,"headers":safe,"body":""}
                raise
            if status!=200:
                return dict(HOLD)
            if headers.get("Content-Type","").split(";",1)[0].lower()!="application/json":
                gov.poison()
                return dict(HOLD)
            chunks=[];n=0
            for chunk in response.iter_content(chunk_size=65536):
                if not isinstance(chunk,bytes):
                    gov.poison();return dict(HOLD)
                n+=len(chunk)
                if n>MAX_BODY_BYTES:
                    gov.poison();return dict(HOLD)
                chunks.append(chunk)
            raw_body=b"".join(chunks)
            json.loads(raw_body)
            safe={"Content-Type":"application/json"}
            used=headers.get("X-MBX-USED-WEIGHT-1M")
            if used is not None:
                safe["X-MBX-USED-WEIGHT-1M"]=str(used)[:60]
            return {"status":200,"headers":safe,
                    "body":base64.b64encode(raw_body).decode("ascii")}
        finally:
            if response is not None:response.close()
            if session_factory is None:session.close()
    except Exception:
        # A send that might have reached Binance cannot refund its budget.
        try:gov.poison()
        except (OSError,GovernorDenied):pass
        return dict(HOLD)


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        try:
            self.request.settimeout(12)
            creds=self.request.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12)
            pid,uid,_gid=struct.unpack("3i",creds)
            if not _is_verified_web_process(pid,uid):
                return
            line=self.rfile.readline(MAX_REQUEST_BYTES+2)
            if not line.endswith(b"\n") or len(line)>MAX_REQUEST_BYTES+1:
                answer=dict(HOLD)
            else:
                answer=governed_dispatch(line[:-1],peer_pid=pid,peer_uid=uid)
            encoded=json.dumps(answer,separators=(",",":"),ensure_ascii=True).encode()+b"\n"
            if len(encoded)<=(MAX_BODY_BYTES*4//3)+8192:
                self.wfile.write(encoded)
        except (OSError,TimeoutError,ValueError):
            return


class Server(socketserver.ThreadingMixIn,socketserver.UnixStreamServer):
    daemon_threads=True
    block_on_close=True
    request_queue_size=16
    def __init__(self,path):
        self._slots=threading.BoundedSemaphore(MAX_ACTIVE)
        super().__init__(path,Handler)
    def process_request(self,request,addr):
        if not self._slots.acquire(blocking=False):
            self.shutdown_request(request);return
        try:super().process_request(request,addr)
        except BaseException:
            self._slots.release();raise
    def process_request_thread(self,request,addr):
        try:super().process_request_thread(request,addr)
        finally:self._slots.release()


def main():
    if os.geteuid()!=BROKER_UID or os.getegid()!=BROKER_GID:
        raise SystemExit("G1B_WEB_BROKER_OWNER_MISMATCH")
    parent=SOCKET.parent.lstat()
    if (not stat.S_ISDIR(parent.st_mode) or parent.st_uid!=BROKER_UID
            or parent.st_gid!=BROKER_GID or parent.st_mode & 0o007
            or SOCKET.exists() or SOCKET.is_symlink()):
        raise SystemExit("G1B_WEB_BROKER_UNTRUSTED_SOCKET")
    before=os.umask(0o117)
    try:
        with Server(str(SOCKET)) as server:
            os.chmod(SOCKET,0o660)
            os.umask(before)
            print("G1B_WEB_BROKER_SOCKET_BOUND_NO_LIVE_IP_PERMIT",flush=True)
            try:server.serve_forever(poll_interval=.25)
            finally:SOCKET.unlink(missing_ok=True)
    finally:os.umask(before)


if __name__ == "__main__":
    main()
