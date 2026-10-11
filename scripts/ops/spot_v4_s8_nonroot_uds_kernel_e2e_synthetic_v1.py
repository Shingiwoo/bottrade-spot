#!/usr/bin/env python3
"""S8 rootless end-to-end *synthetic* child boundary acceptance.

Executes the actual BinancePublicClient and Telegram UDS transport in a kernel
network namespace via bubblewrap, backed by local fake Unix responders.
NEVER contacts Binance or Telegram; NEVER changes any service or live state.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading


CANDIDATE_SHA = "044de338988050e0f7628f5c7be5e564e1ae98b1"
ROOT = Path("/opt/bottrade-spot/releases") / CANDIDATE_SHA
SOURCE = ROOT / "app"
PY = ROOT / "venv/bin/python"
MAX_BYTES = 8192

CHILD_CODE = r"""
import json,os,socket,errno
from screener_v33.client import BinancePublicClient
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected
from screener_v33.spot_v4.s8_telegram_uds_client_v1 import candidate_notify

try:
    s=socket.socket(socket.AF_INET,socket.SOCK_STREAM)
    s.settimeout(1)
    s.connect(("192.0.2.1",443))
    raise RuntimeError("DIRECT_INET_UNEXPECTEDLY_ACCESSIBLE")
except OSError as e:
    if e.errno not in (errno.ENETUNREACH,errno.ENETDOWN,errno.EADDRNOTAVAIL):
        raise RuntimeError("NETWORK_NOT_PROVEN_AIRGAPPED") from e
print("KERNEL_DIRECT_INET_DENIED=PASS")
client=BinancePublicClient()
assert client.session is None,"DIRECT_HTTP_SESSION_CREATED"
res=client._get_json("/api/v3/ticker/24hr",{"symbol":"BTCUSDT"})
assert res=={"symbol":"BTCUSDT","lastPrice":"1"},"BAD_SYNTHETIC_MARKET_RESPONSE"
print("CANONICAL_CLIENT_UDS_PUBLIC_GET=PASS")
try:
    client._get_json("/api/v3/order",{"symbol":"BTCUSDT"})
    raise RuntimeError("ORDER_PATH_NOT_REJECTED")
except MarketOnlyRejected:
    print("CANONICAL_CLIENT_ORDER_DENIED=PASS")
notify=candidate_notify("sendMessage",{
    "chat_id":"-1000000000001","message_thread_id":1,
    "text":"SYNTHETIC_ONLY_NO_REAL_SEND","parse_mode":"HTML",
    "disable_web_page_preview":True,
})
assert notify=={"ok":True,"result":{"message_id":4242}}
print("CANONICAL_TELEGRAM_UDS_NO_TOKEN=PASS")
"""


def _serve(path: Path, kind: str, got: list, errors: list) -> None:
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        sock.bind(str(path))
        path.chmod(0o660)
        sock.listen(1)
        sock.settimeout(8)
        conn, _ = sock.accept()
        with conn:
            conn.settimeout(5)
            received = bytearray()
            while not received.endswith(b"\n") and len(received) <= MAX_BYTES:
                chunk = conn.recv(4096)
                if not chunk:
                    break
                received.extend(chunk)
            msg = json.loads(received)
            if kind == "market":
                assert set(msg) == {"method","path","params"}
                assert msg["method"] == "GET"
                assert msg["path"] == "/api/v3/ticker/24hr"
                assert msg["params"] == {"symbol":"BTCUSDT"}
                answer = {"ok":True,"data":{"symbol":"BTCUSDT","lastPrice":"1"}}
            else:
                assert set(msg) == {"operation","payload"}
                assert msg["operation"] == "sendMessage"
                assert set(msg["payload"]).isdisjoint(
                    {"token","api_key","signature","url","host"})
                answer = {"ok":True,"result":{"message_id":4242}}
            got.append(kind)
            conn.sendall(json.dumps(answer).encode()+b"\n")
    except Exception as exc:
        errors.append(type(exc).__name__)
    finally:
        sock.close()


def main() -> int:
    if os.geteuid() == 0:
        print("BLOCKED_ROOT_EXECUTION")
        return 40
    if not (SOURCE / "screener_v33/client.py").is_file() or not PY.is_file():
        print("BLOCKED_NEW_RELEASE_UNAVAILABLE")
        return 41
    if shutil.which("bwrap") != "/usr/bin/bwrap":
        print("BLOCKED_BWRAP_UNAVAILABLE")
        return 42
    with tempfile.TemporaryDirectory(prefix="spot_s8_nonroot_qa_") as tmp:
        base = Path(tmp)
        dirs = {k:base / k for k in ("market","telegram")}
        for d in dirs.values():
            d.mkdir(mode=0o750)
            d.chmod(0o750)
        files = {"market": dirs["market"] / "public.sock",
                 "telegram":dirs["telegram"] / "notify.sock"}
        got: list[str] = []
        errors: list[str] = []
        threads = [threading.Thread(
            target=_serve,args=(files[k],k,got,errors),daemon=True
        ) for k in ("market","telegram")]
        for t in threads: t.start()
        try:
            for file in files.values():
                # Only localhost Unix sockets, never external services.
                import time
                for _ in range(100):
                    if file.is_socket(): break
                    time.sleep(0.01)
                if not file.is_socket():
                    print("QA_FAKE_BROKER_NOT_READY")
                    return 43
            # Each candidate process sees only explicit sockets under its
            # own private /run, with no direct INET access.
            cmd = [
                "/usr/bin/bwrap","--unshare-net","--die-with-parent",
                "--ro-bind","/","/","--tmpfs","/run",
                "--dir","/run/bottrade-spot-public-market",
                "--bind",str(dirs["market"]),"/run/bottrade-spot-public-market",
                "--dir","/run/bottrade-spot-telegram",
                "--bind",str(dirs["telegram"]),"/run/bottrade-spot-telegram",
                "--proc","/proc","--dev-bind","/dev","/dev","--",
                str(PY),"-B","-c",CHILD_CODE,
            ]
            env = {
                "PATH":"/usr/bin:/bin",
                "PYTHONPATH":str(SOURCE),
                "PYTHONNOUSERSITE":"1",
                "PYTHONDONTWRITEBYTECODE":"1",
                "SPOT_V4_S8_TRUSTED_CODE_ROOT":str(SOURCE),
                "SPOT_V4_S8_MARKET_BROKER_UID":str(os.geteuid()),
                "SPOT_V4_S8_PUBLIC_MARKET_SOCKET":"/run/bottrade-spot-public-market/public.sock",
                "SPOT_V4_S8_TELEGRAM_BROKER_UID":str(os.geteuid()),
                "SPOT_V4_S8_TELEGRAM_SOCKET":"/run/bottrade-spot-telegram/notify.sock",
                "BINANCE_API_KEY":"FAKE_QA_ONLY_CANNOT_TRADE",
            }
            result = subprocess.run(cmd,env=env,capture_output=True,
                                    text=True,timeout=14)
            for t in threads: t.join(timeout=2)
            if result.returncode or errors or sorted(got)!=["market","telegram"]:
                print("S8_ROOTLESS_QA_FAILED", "RC",result.returncode,
                      "ERROR_CLASSES",errors,"ACCEPTED",len(got))
                print("STDERR_PRESENT",bool(result.stderr))
                return 44
            print(result.stdout.strip())
            print("FAKE_BROKERS_ACCEPTED=2")
            print("REAL_EXCHANGE_OR_TELEGRAM_CALLS=0")
            print("PRODUCTION_SERVICE_ISOLATION=NOT_ATTESTED")
            print("S8_CUTOVER_AUTHORIZED=NO")
            return 0
        finally:
            for t in threads: t.join(timeout=0.2)


if __name__ == "__main__":
    sys.exit(main())
