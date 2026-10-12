"""S8 candidate Telegram client using ONLY a dedicated Unix notification broker.

No Telegram token, HTTPS egress, arbitrary URL, or Binance order capability.
No actual notifier service is provisioned by this module.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
import socket
import stat
import struct
from typing import Any, Mapping

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected

SOCKET_ENV = "SPOT_V4_S8_TELEGRAM_SOCKET"
BROKER_UID_ENV = "SPOT_V4_S8_TELEGRAM_BROKER_UID"
DIR = Path("/run/bottrade-spot-telegram")
MAX_REPLY = 8192


def candidate_notify(operation: str, payload: Mapping[str, Any],
                     *, delivery_key: str | None = None,
                     environment: Mapping[str, str] | None = None) -> dict[str, Any]:
    env = os.environ if environment is None else environment
    if not env.get("SPOT_V4_S8_TRUSTED_CODE_ROOT"):
        raise MarketOnlyRejected("telegram IPC requires exact S8 opt-in")
    if operation not in ("sendMessage", "editMessageText") or not isinstance(payload, dict):
        raise MarketOnlyRejected("unknown Telegram operation")
    if not isinstance(delivery_key, str) or not re.fullmatch(r"[a-f0-9]{64}", delivery_key):
        raise MarketOnlyRejected("stable S8 Telegram idempotency key required")
    if set(payload) - {
        "chat_id", "message_thread_id", "message_id", "text", "parse_mode",
        "disable_web_page_preview", "reply_markup",
    }:
        raise MarketOnlyRejected("unexpected Telegram fields")
    text = payload.get("text")
    if not isinstance(text, str) or not (1 <= len(text) <= 4096):
        raise MarketOnlyRejected("invalid Telegram text")
    if payload.get("parse_mode") != "HTML" or payload.get("disable_web_page_preview") is not True:
        raise MarketOnlyRejected("Telegram presentation contract mismatch")
    if not str(payload.get("chat_id") or ""):
        raise MarketOnlyRejected("explicit Telegram target required")
    raw_uid = env.get(BROKER_UID_ENV, "")
    if not raw_uid.isdecimal() or int(raw_uid) < 1:
        raise MarketOnlyRejected("trusted nonroot notifier UID required")
    path_text = env.get(SOCKET_ENV, "")
    path = Path(path_text)
    if (not path_text or not path.is_absolute() or ".." in path.parts
            or path.parent != DIR or len(path_text) > 220):
        raise MarketOnlyRejected("notifier Unix socket outside reviewed runtime")
    try:
        pm, sm = path.parent.lstat(), path.lstat()
    except OSError as exc:
        raise MarketOnlyRejected("notifier IPC unavailable") from exc
    if (not stat.S_ISDIR(pm.st_mode) or pm.st_mode & 0o007
            or not stat.S_ISSOCK(sm.st_mode) or sm.st_mode & 0o007
            or path.is_symlink()):
        raise MarketOnlyRejected("notifier IPC filesystem boundary invalid")
    packet = json.dumps(
        {"operation": operation, "payload": payload, "delivery_key": delivery_key},
        separators=(",", ":"), ensure_ascii=True,
    ).encode() + b"\n"
    if len(packet) > 8192:
        raise MarketOnlyRejected("notifier IPC packet oversized")
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
        s.settimeout(10)
        s.connect(str(path))
        _pid, peer_uid, _gid = struct.unpack(
            "3i", s.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        if peer_uid != int(raw_uid):
            raise MarketOnlyRejected("notifier peer UID mismatch")
        s.sendall(packet)
        out = bytearray()
        while len(out) <= MAX_REPLY:
            part = s.recv(min(4096, MAX_REPLY + 1 - len(out)))
            if not part:
                break
            out.extend(part)
            if b"\n" in part:
                break
        if len(out) > MAX_REPLY or not out.endswith(b"\n") or out.count(b"\n") != 1:
            raise MarketOnlyRejected("notifier response invalid or oversized")
    try:
        response = json.loads(out)
    except (ValueError, UnicodeError) as exc:
        raise MarketOnlyRejected("notifier response not JSON") from exc
    if (not isinstance(response, dict) or response.get("ok") is not True
            or not isinstance(response.get("result"), dict)
            or not isinstance(response["result"].get("message_id"), int)
            or response["result"]["message_id"] <= 0):
        raise MarketOnlyRejected("notifier did not confirm message ID")
    return response
