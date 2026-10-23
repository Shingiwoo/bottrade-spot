"""Single approved market-only Binance exchangeInfo probe per minute via BS UDS.

This worker cannot open IP sockets; its systemd unit permits AF_UNIX only.
It never supplies a synthetic quota, fallback GET, or a private API credential.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys

SOCKET = "/run/bottrade-spot-public-market/bs/market.sock"
UNIT = "spot-s8-public-market-bs.service"
MODE_ENV = "SPOT_V4_G1B_MINUTE_HEARTBEAT"
FRAME = b'{"method":"GET","path":"/api/v3/exchangeInfo","params":{"symbol":"BTCUSDT"}}\n'
# Original BS market-only UDS accepts MAX_RESPONSE_BYTES=16 MiB plus JSON envelope.
MAX_REPLY = 16 * 1024 * 1024 + 2048
MAX_CHUNK = 65536


class HeartbeatDenied(RuntimeError):
    pass


def verified_broker(pid: int, uid: int, gid: int) -> bool:
    if type(pid) is not int or pid <= 1 or uid != 977 or gid != 973:
        return False
    try:
        r=subprocess.run(
            ["/usr/bin/systemctl","show",UNIT,"-p","MainPID","-p","ActiveState",
             "-p","Environment","-p","PrivateNetwork","--no-pager"],
            capture_output=True,text=True,check=True,timeout=3,
            env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
        vals=dict(line.split("=",1) for line in r.stdout.splitlines() if "=" in line)
        if vals.get("ActiveState")!="active" or vals.get("MainPID")!=str(pid):
            return False
        if os.environ.get(MODE_ENV)=="governed":
            if (vals.get("PrivateNetwork")!="yes" or
                    "SPOT_V4_G1B_PUBLIC_SENDER_MODE=governed_uds" not in vals.get("Environment","")):
                return False
        return True
    except (OSError,ValueError,subprocess.SubprocessError):
        return False


def validate_reply(raw: bytes) -> tuple[int,int]:
    if not isinstance(raw,bytes) or len(raw)>MAX_REPLY or not raw.endswith(b"\n"):
        raise HeartbeatDenied("HEARTBEAT_RESPONSE_FRAME_INVALID")
    try:
        obj=json.loads(raw)
        if obj.get("ok") is not True:
            raise HeartbeatDenied("HEARTBEAT_MARKET_ONLY_DENIED")
        info=obj["data"]
        limits=[x for x in info["rateLimits"]
                if x.get("rateLimitType")=="REQUEST_WEIGHT"
                and x.get("interval")=="MINUTE" and x.get("intervalNum")==1
                and type(x.get("limit")) is int and x["limit"]>0]
        if len(limits)!=1:
            raise HeartbeatDenied("HEARTBEAT_NO_DYNAMIC_LIMIT")
        return limits[0]["limit"],len(info.get("symbols",[]))
    except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        raise HeartbeatDenied("HEARTBEAT_RESPONSE_UNTRUSTED") from exc


def heartbeat() -> tuple[int,int]:
    mode=os.environ.get(MODE_ENV,"hold")
    if mode not in ("governed","diagnostic"):
        raise HeartbeatDenied("HEARTBEAT_NOT_ACTIVATED")
    # This process never touches IP sockets; the only possible market GET
    # happens from the independent protected BS->global-governor sender.
    with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as c:
        c.settimeout(11)
        c.connect(SOCKET)
        pid,uid,gid=struct.unpack("3i",c.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        if not verified_broker(pid,uid,gid):
            raise HeartbeatDenied("HEARTBEAT_BROKER_PID_NOT_ATTESTED")
        c.sendall(FRAME)
        data=bytearray()
        while len(data)<MAX_REPLY:
            chunk=c.recv(min(MAX_CHUNK,MAX_REPLY-len(data)))
            if not chunk:break
            data.extend(chunk)
            if chunk.endswith(b"\n"):break
        return validate_reply(bytes(data))


def main() -> int:
    if os.geteuid()!=979:
        print("HEARTBEAT_PEER_UID_DENIED",flush=True)
        return 4
    try:
        limit,count=heartbeat()
    except (OSError,HeartbeatDenied) as exc:
        print("HEARTBEAT_HOLD_"+type(exc).__name__,flush=True)
        return 3
    print("G1B_REAL_EXCHANGEINFO_HEARTBEAT_ACCEPTED limit="+str(limit)+
          " count="+str(count),flush=True)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
