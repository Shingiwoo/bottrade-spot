#!/usr/bin/env python3
"""S8 candidate-only token-isolated Telegram UDS notifier (NOT a deployed service).

Single peer, single-thread, durable at-most-once prepared/confirmed journal.
An uncertain network result remains PREPARED and requires *manual Telegram
receipt reconciliation*, never an automatic resend. No Binance/order authority.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import stat
import struct
from typing import Any, Mapping

import requests

from screener_v33.spot_v4.s8_market_only_egress_contract_v1 import MarketOnlyRejected

MAX_FRAME = 8192
MAX_REPLY = 8192
MAX_JOURNAL = 100 * 1024 * 1024
SOCKET_PARENT = Path("/run/bottrade-spot-telegram")
OPS = frozenset({"sendMessage", "editMessageText"})
FIELDS = frozenset({
    "chat_id", "message_thread_id", "message_id", "text", "parse_mode",
    "disable_web_page_preview", "reply_markup",
})
KEY_RE = re.compile(r"^[a-f0-9]{64}$")
ENDPOINT = "https://api.telegram.org"


def regular_private(path: Path, uid: int) -> None:
    """All credentials, policy and durable journal use dedicated nonroot DAC."""
    if not path.is_absolute() or path.is_symlink():
        raise MarketOnlyRejected("nonprivate file")
    st = path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != uid or
            stat.S_IMODE(st.st_mode) != 0o600 or st.st_nlink != 1):
        raise MarketOnlyRejected("unsafe private file")


def private_dir(path: Path, uid: int) -> None:
    st = path.lstat()
    if (path.is_symlink() or not stat.S_ISDIR(st.st_mode) or
            st.st_uid != uid or stat.S_IMODE(st.st_mode) != 0o700):
        raise MarketOnlyRejected("unsafe private directory")


def load_private_config(path: Path, uid: int) -> dict:
    private_dir(path.parent, uid)
    regular_private(path, uid)
    data = json.loads(path.read_bytes())
    if set(data) != {"bot_token", "chat_id", "message_thread_id"}:
        raise MarketOnlyRejected("unexpected notifier configuration keys")
    token = data["bot_token"]
    chat = str(data["chat_id"])
    thread = data["message_thread_id"]
    if (not isinstance(token, str) or not token or len(token) > 200 or
            not re.fullmatch(r"[0-9]{4,20}:[A-Za-z0-9_-]{16,}", token) or
            not re.fullmatch(r"-?[0-9]{1,25}", chat) or
            type(thread) is not int or thread <= 0):
        raise MarketOnlyRejected("invalid private notifier policy")
    return {"bot_token": token, "chat_id": chat, "message_thread_id": thread}


def validate_packet(raw: bytes, config: Mapping[str, Any]) -> tuple[str, dict, str, str]:
    if len(raw) > MAX_FRAME or not raw:
        raise MarketOnlyRejected("packet too large")
    try:
        request = json.loads(raw)
    except (UnicodeDecodeError, ValueError) as exc:
        raise MarketOnlyRejected("invalid JSON") from exc
    if not isinstance(request, dict) or set(request) != {"operation", "payload", "delivery_key"}:
        raise MarketOnlyRejected("unexpected packet keys")
    operation = request["operation"]
    payload = request["payload"]
    key = request["delivery_key"]
    if operation not in OPS or not isinstance(payload, dict) or not isinstance(key, str):
        raise MarketOnlyRejected("unknown Telegram operation or delivery identity")
    if not KEY_RE.fullmatch(key) or not set(payload).issubset(FIELDS):
        raise MarketOnlyRejected("untrusted notification fields")
    if (str(payload.get("chat_id")) != config["chat_id"] or
            payload.get("parse_mode") != "HTML" or
            payload.get("disable_web_page_preview") is not True or
            not isinstance(payload.get("text"), str) or
            not (1 <= len(payload["text"]) <= 4096)):
        raise MarketOnlyRejected("route or presentation mismatch")
    if operation == "sendMessage":
        if (set(payload) != {"chat_id", "message_thread_id", "text",
                            "parse_mode", "disable_web_page_preview"} or
                type(payload["message_thread_id"]) is not int or
                payload["message_thread_id"] != config["message_thread_id"]):
            raise MarketOnlyRejected("untrusted send target")
    else:
        if (set(payload) != {"chat_id", "message_id", "text",
                            "parse_mode", "disable_web_page_preview", "reply_markup"} or
                type(payload["message_id"]) is not int or payload["message_id"] <= 0 or
                payload["reply_markup"] != {"inline_keyboard": []}):
            raise MarketOnlyRejected("untrusted edit target")
    canonical = json.dumps({"operation": operation, "payload": payload},
                           sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return operation, payload, key, hashlib.sha256(canonical.encode()).hexdigest()


class DeliveryJournal:
    def __init__(self, path: Path, owner_uid: int):
        private_dir(path.parent, owner_uid)
        if path.exists() or path.is_symlink():
            regular_private(path, owner_uid)
        else:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                         getattr(os, "O_NOFOLLOW", 0), 0o600)
            os.close(fd)
        self.path = path
        self.rows: dict[str, dict] = {}
        if path.stat().st_size > MAX_JOURNAL:
            raise MarketOnlyRejected("journal exceeds policy")
        for line in path.read_bytes().splitlines():
            try:
                row = json.loads(line)
            except (ValueError, UnicodeDecodeError) as exc:
                raise MarketOnlyRejected("corrupt delivery journal") from exc
            if (set(row) != {"key", "packet_sha256", "state", "message_id"} or
                    not KEY_RE.fullmatch(str(row["key"])) or
                    not KEY_RE.fullmatch(str(row["packet_sha256"])) or
                    row["state"] not in ("PREPARED", "CONFIRMED") or
                    type(row["message_id"]) is not int or row["message_id"] < 0):
                raise MarketOnlyRejected("invalid delivery journal row")
            old = self.rows.get(row["key"])
            if old and (old["packet_sha256"] != row["packet_sha256"] or
                        old["state"] == "CONFIRMED" or row["state"] != "CONFIRMED"):
                raise MarketOnlyRejected("delivery journal identity mismatch")
            self.rows[row["key"]] = row

    def record(self, key: str, digest: str, state: str, message_id: int) -> None:
        row = {"key": key, "packet_sha256": digest, "state": state, "message_id": message_id}
        data = (json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n").encode()
        fd = os.open(self.path, os.O_WRONLY | os.O_APPEND | os.O_CLOEXEC |
                     getattr(os, "O_NOFOLLOW", 0))
        try:
            if os.fstat(fd).st_size + len(data) > MAX_JOURNAL:
                raise MarketOnlyRejected("journal exhausted")
            view = memoryview(data)
            while view:
                count = os.write(fd, view)
                if count <= 0:
                    raise OSError("incomplete journal write")
                view = view[count:]
            os.fsync(fd)
        finally:
            os.close(fd)
        self.rows[key] = row


def no_env_http_session() -> requests.Session:
    session = requests.Session()
    session.trust_env = False
    session.auth = None
    session.proxies.clear()
    session.cookies.clear()
    session.cert = None
    session.verify = True
    session.headers.clear()
    session.headers["Content-Type"] = "application/json"
    return session


def deliver(raw: bytes, policy: Mapping[str, Any], journal: DeliveryJournal,
            session: Any) -> dict:
    """At-most-once network attempt, including ambiguous HTTP/timeout outcomes."""
    try:
        operation, payload, key, digest = validate_packet(raw, policy)
        prior = journal.rows.get(key)
        if prior is not None:
            if prior["packet_sha256"] != digest:
                raise MarketOnlyRejected("conflicting idempotency identity")
            if prior["state"] == "CONFIRMED":
                return {"ok": True, "result": {"message_id": prior["message_id"]}}
            return {"ok": False, "reason": "OUTCOME_UNCERTAIN_MANUAL_RECONCILIATION"}
        # A compromised candidate may never edit arbitrary chat messages.
        # Existing legacy message IDs require a separately reviewed migration
        # receipt imported to the notifier's private ownership registry first.
        if operation == "editMessageText" and not any(
            row["state"] == "CONFIRMED" and row["message_id"] == payload["message_id"]
            for row in journal.rows.values()
        ):
            raise MarketOnlyRejected("edit message ID not owned by notifier")
        # Persist before outbound; crash or timeout is terminal UNCERTAIN.
        journal.record(key, digest, "PREPARED", 0)
        response = session.post(
            ENDPOINT + "/bot" + policy["bot_token"] + "/" + operation,
            json=payload, timeout=8, allow_redirects=False,
        )
        if response.status_code != 200 or len(response.content) > MAX_REPLY:
            return {"ok": False, "reason": "TELEGRAM_OUTCOME_UNCERTAIN"}
        data = response.json()
        result = data.get("result") if isinstance(data, dict) else None
        message_id = result.get("message_id") if isinstance(result, dict) else None
        if data.get("ok") is not True or type(message_id) is not int or message_id <= 0:
            return {"ok": False, "reason": "TELEGRAM_OUTCOME_UNCERTAIN"}
        journal.record(key, digest, "CONFIRMED", message_id)
        return {"ok": True, "result": {"message_id": message_id}}
    except MarketOnlyRejected:
        return {"ok": False, "reason": "NOTIFIER_DENIED"}
    except (OSError, ValueError, TypeError, requests.RequestException):
        return {"ok": False, "reason": "TELEGRAM_OUTCOME_UNCERTAIN"}


class Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        broker: "Server" = self.server
        try:
            _pid, uid, _gid = struct.unpack(
                "3i", self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
            if uid != broker.allowed_peer_uid:
                return
            self.request.settimeout(12)
            raw = self.rfile.readline(MAX_FRAME + 1)
            if len(raw) > MAX_FRAME or not raw.endswith(b"\n"):
                return
            answer = deliver(raw[:-1], broker.policy, broker.journal, broker.session)
            self.wfile.write((json.dumps(answer, separators=(",", ":")) + "\n").encode())
        except (OSError, TimeoutError):
            return


class Server(socketserver.UnixStreamServer):
    allow_reuse_address = False

    def __init__(self, path: str, allowed_peer_uid: int,
                 policy: dict, journal: DeliveryJournal, session: Any):
        self.allowed_peer_uid = allowed_peer_uid
        self.policy = policy
        self.journal = journal
        self.session = session
        super().__init__(path, Handler)


def run(socket_path: Path, policy_path: Path, journal_path: Path, peer_uid: int) -> None:
    uid = os.geteuid()
    if uid == 0 or peer_uid <= 0 or peer_uid == uid:
        raise MarketOnlyRejected("dedicated peer and notifier principals required")
    if (socket_path.parent != SOCKET_PARENT or
            not socket_path.is_absolute() or ".." in socket_path.parts):
        raise MarketOnlyRejected("notifier socket path disallowed")
    parent = socket_path.parent
    st = parent.lstat()
    if (not stat.S_ISDIR(st.st_mode) or st.st_uid != uid or
            st.st_mode & 0o007 or socket_path.exists() or socket_path.is_symlink()):
        raise MarketOnlyRejected("socket directory unsafe")
    policy = load_private_config(policy_path, uid)
    journal = DeliveryJournal(journal_path, uid)
    session = no_env_http_session()
    with Server(str(socket_path), peer_uid, policy, journal, session) as server:
        try:
            os.chmod(socket_path, 0o660)
            server.serve_forever(poll_interval=0.2)
        finally:
            socket_path.unlink(missing_ok=True)
            session.close()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--socket", required=True, type=Path)
    parser.add_argument("--policy-file", required=True, type=Path)
    parser.add_argument("--journal-file", required=True, type=Path)
    parser.add_argument("--peer-uid", required=True, type=int)
    args = parser.parse_args()
    try:
        run(args.socket, args.policy_file, args.journal_file, args.peer_uid)
    except (OSError, MarketOnlyRejected, ValueError):
        print("S8_NOTIFIER_BLOCKED")
        return 4
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
