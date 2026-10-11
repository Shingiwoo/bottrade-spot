#!/usr/bin/env python3
"""Rootless synthetic *kernel* sandbox smoke; NEVER calls Binance or changes systemd.

A fake unprivileged Unix broker approves only market-data GET, rejects signed
orders; a bwrap-network-isolated child cannot connect to TEST-NET-1 but can
access the fake Unix socket. This is NOT evidence of deployed systemd safety.
"""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import threading

SOURCE = (Path(__file__).resolve().parents[2] /
          "screener_v33/spot_v4/s8_market_only_egress_contract_v1.py")


def load_contract():
    spec = importlib.util.spec_from_file_location("s8_market_only_contract", SOURCE)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# This source is passed to isolated child via argv and executed with -c.
CHILD = r'''
import socket, json, errno, sys
sock = sys.argv[1]
try:
 s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
 s.settimeout(2)
 s.connect(("192.0.2.1", 443))  # RFC 5737 TEST-NET-1; no real Internet service
 print("DIRECT_INET_UNEXPECTED_ALLOWED")
 raise SystemExit(70)
except OSError as e:
 if e.errno not in (errno.ENETUNREACH, errno.EADDRNOTAVAIL,
                    errno.ENETDOWN):
  print("DIRECT_INET_NOT_KERNEL_AIRGAP_PROVEN")
  raise SystemExit(71)
 print("DIRECT_INET_KERNEL_AIRGAP=PASS")
with socket.socket(socket.AF_UNIX) as c:
 c.settimeout(3);c.connect(sock)
 c.sendall(json.dumps({"method":"GET","path":"/api/v3/ticker",
  "params":{"symbol":"BTCUSDT"}}).encode())
 obj=json.loads(c.recv(4096))
 assert obj=={"ok":True,"public_only":True,"synthetic":True}
 print("FAKE_PUBLIC_UNIX_REQUEST=PASS")
with socket.socket(socket.AF_UNIX) as c:
 c.settimeout(3);c.connect(sock)
 c.sendall(json.dumps({"method":"POST","path":"/api/v3/order",
  "params":{"symbol":"BTCUSDT","signature":"FAKE_ONLY"}}).encode())
 obj=json.loads(c.recv(4096))
 assert obj=={"ok":False,"reason":"MARKET_ONLY_DENIED"}
 print("FAKE_SIGNED_ORDER_REJECTED=PASS")
'''


def main() -> int:
    if os.geteuid() == 0:
        print("QA_BLOCKED_ROOT_OPERATOR_NOT_NEEDED")
        return 40
    if not shutil.which("bwrap") or not SOURCE.is_file():
        print("QA_BLOCKED_SOURCE_OR_BWRAP_MISSING")
        return 41
    contract = load_contract()
    received: list[str] = []
    with tempfile.TemporaryDirectory(prefix="s8_market_only_qa_") as tmp:
        path = Path(tmp) / "public.sock"
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
            server.bind(str(path))
            os.chmod(path, 0o600)
            server.listen(2)
            server.settimeout(5)

            def serve() -> None:
                for _ in range(2):
                    with server.accept()[0] as client:
                        client.settimeout(3)
                        raw = client.recv(8192)
                        try:
                            obj = contract.parse_untrusted_packet(raw)
                            received.append(obj["method"] + " " + obj["path"])
                            reply = {"ok": True, "public_only": True,
                                     "synthetic": True}
                        except contract.MarketOnlyRejected:
                            reply = {"ok": False, "reason": "MARKET_ONLY_DENIED"}
                        client.sendall(json.dumps(reply).encode())

            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            command = [
                "bwrap", "--unshare-net", "--die-with-parent",
                "--ro-bind", "/", "/", "--proc", "/proc",
                "--dev-bind", "/dev", "/dev",
                "--", sys.executable, "-B", "-c", CHILD, str(path),
            ]
            result = subprocess.run(
                command, text=True, capture_output=True, timeout=9,
                env={"PATH": "/usr/bin:/bin", "HOME": "/nonexistent",
                     "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"},
            )
            thread.join(timeout=2)
            if result.returncode != 0 or thread.is_alive():
                print("QA_KERNEL_SMOKE_FAIL_CLOSED_RC=", result.returncode)
                print("QA_STDERR_TYPE=", "PRESENT" if result.stderr else "ABSENT")
                return 42
            if received != ["GET /api/v3/ticker"]:
                print("QA_FAKE_BROKER_ACCEPTED_UNEXPECTED_REQUEST")
                return 43
            print(result.stdout.strip())
            print("FAKE_BROKER_ALLOWED_REQUESTS=1")
            print("REAL_BINANCE_API_CALLS=0")
            print("S8_CUTOVER_AUTHORIZED=NO")
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
