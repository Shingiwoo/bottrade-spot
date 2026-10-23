"""No-fallback Unix broker session for future network-isolated BS/PAPER.

Never issue an IP packet from the original market broker in this mode.
"""
from __future__ import annotations

import base64
import binascii
import json
import socket
import struct
import subprocess
from urllib.parse import urlsplit
from typing import Any

import requests
from requests.structures import CaseInsensitiveDict
from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import (
    MarketOnlyRejected, MARKET_DATA_ORIGIN, public_request_path,
)

SOCKET_PATH = "/run/bottrade-spot-public-market/governor-all/market.sock"
GATEWAY_SERVICE = "spot-v4-s8-global-market-egress-hold.service"
GATEWAY_UID = 977
GATEWAY_GID = 971
MAX_REPLY = 12 * 1024 * 1024
FIXED_UIDS = frozenset((978,979))


def verified_server_identity(conn) -> bool:
    try:
        pid,uid,gid = struct.unpack(
            "3i",conn.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))
        if uid != GATEWAY_UID or gid != GATEWAY_GID or pid <= 1:
            return False
        p=subprocess.run(
            ["/usr/bin/systemctl","show",GATEWAY_SERVICE,
             "-p","MainPID","-p","ActiveState","--no-pager"],
            capture_output=True,text=True,check=True,timeout=2,
            env={"PATH":"/usr/bin:/bin","LC_ALL":"C"},
        )
        values=dict(x.split("=",1) for x in p.stdout.splitlines() if "=" in x)
        return values.get("MainPID")==str(pid) and values.get("ActiveState")=="active"
    except (OSError,ValueError,subprocess.SubprocessError):
        return False


def attach(session: Any, *, fixed_owner_uid: int) -> Any:
    if type(fixed_owner_uid) is not int or fixed_owner_uid not in FIXED_UIDS:
        raise MarketOnlyRejected("G1B_UNIFIED_UDS_OWNER_INVALID")
    def udsonly_get(url: str, *args: Any, **kwargs: Any) -> requests.Response:
        p=urlsplit(url)
        if (args or p.scheme!="https" or p.netloc!=urlsplit(MARKET_DATA_ORIGIN).netloc
                or p.query or p.fragment or p.username or p.password or
                set(kwargs)!={"params","headers","allow_redirects",
                               "verify","timeout","stream"} or
                kwargs["headers"]!={"Accept":"application/json"} or
                kwargs["allow_redirects"] is not False or
                kwargs["verify"] is not True or
                kwargs["stream"] is not True or
                kwargs["timeout"]!=(3,8)):
            raise MarketOnlyRejected("G1B_UNIFIED_UDS_MARKET_GET_CONTRACT_MISMATCH")
        path,params=public_request_path({
            "method":"GET","path":p.path,"params":kwargs["params"]})
        frame=json.dumps({"method":"GET","path":path,"params":params},
                         separators=(",",":"),sort_keys=True).encode()+b"\n"
        if len(frame)>4096:
            raise MarketOnlyRejected("G1B_UNIFIED_UDS_FRAME_OVERSIZE")
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
                conn.settimeout(11)
                conn.connect(SOCKET_PATH)
                if not verified_server_identity(conn):
                    raise MarketOnlyRejected("G1B_UNIFIED_UDS_SERVER_NOT_ATTESTED")
                conn.sendall(frame)
                parts=bytearray()
                while len(parts) < MAX_REPLY:
                    chunk=conn.recv(min(65536,MAX_REPLY-len(parts)))
                    if not chunk:break
                    parts.extend(chunk)
                    if chunk.endswith(b"\n"):break
            if not parts.endswith(b"\n") or len(parts)>=MAX_REPLY:
                raise MarketOnlyRejected("G1B_UNIFIED_UDS_RESPONSE_INVALID")
            doc=json.loads(parts)
            if (not isinstance(doc,dict) or set(doc)!={"status","headers","body"}
                    or type(doc["status"]) is not int
                    or doc["status"] not in (200,418,429,503)
                    or not isinstance(doc["headers"],dict)
                    or any(str(k).lower() not in
                           ("content-type","x-mbx-used-weight-1m","retry-after")
                           for k in doc["headers"])
                    or not isinstance(doc["body"],str)):
                raise MarketOnlyRejected("G1B_UNIFIED_UDS_REPLY_SCHEMA")
            raw=base64.b64decode(doc["body"],validate=True)
            if len(raw)>8*1024*1024:
                raise MarketOnlyRejected("G1B_UNIFIED_UDS_REPLY_TOO_LARGE")
            resp=requests.Response()
            resp.status_code=doc["status"]
            resp.headers=CaseInsensitiveDict(doc["headers"])
            resp._content=raw
            resp._content_consumed=True
            resp.url=url
            return resp
        except (OSError,ValueError,TypeError,binascii.Error) as exc:
            raise MarketOnlyRejected("G1B_UNIFIED_UDS_NO_DIRECT_FALLBACK") from exc
    session.get=udsonly_get
    return session
