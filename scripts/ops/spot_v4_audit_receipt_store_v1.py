#!/usr/bin/env python3
"""Store non-secret BOTTRADE-SPOT audit receipts for SentinelX readback.

Never executes commands or handles credentials. The root-owned receipt tree is
provisioned separately by the human operator; no permission auto-repair here.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import grp
import hashlib
import os
from pathlib import Path
import re
import secrets
import stat
import sys

BASE = Path("/mnt/spot/research/ops_audit_receipts")
ROOT = BASE / "root"
AGENT = BASE / "agent"
GROUP = "bottrade-data"
MAX_BYTES = 8 * 1024 * 1024
LABEL_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,47}$")
# Conservative warning signs; reject instead of trying to redact secrets.
SENSITIVE = (
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----", re.I),
    re.compile(rb"(?i)\b(?:api[_-]?key|api[_-]?secret|access[_-]?token|"
               rb"refresh[_-]?token|password|private[_-]?key|authorization)"
               rb"\s*[:=]\s*[^\s]{1,}"),
    re.compile(rb"(?i)\bbearer\s+[A-Za-z0-9_.\-]{8,}"),
    re.compile(rb"(?i)\bbot\d{5,}:[A-Za-z0-9_-]{8,}"),
    re.compile(rb"(?i)\bx-mbx-apikey\s*[:=]\s*[^\s]+"),
)


def _validate_tree() -> None:
    gid = grp.getgrnam(GROUP).gr_gid
    for path, mode in ((BASE, 0o2750), (ROOT, 0o2750), (AGENT, 0o2770)):
        info = path.lstat()  # Symlinks are NEVER accepted.
        if (not stat.S_ISDIR(info.st_mode) or info.st_uid != 0
                or info.st_gid != gid or stat.S_IMODE(info.st_mode) != mode):
            raise ValueError("unsafe_receipt_directory:" + path.name)
    if not os.access(ROOT, os.R_OK | os.X_OK):
        raise PermissionError("sentinelx_cannot_read_root_receipts")
    if not os.access(AGENT, os.R_OK | os.W_OK | os.X_OK):
        raise PermissionError("sentinelx_cannot_write_agent_receipts")


def _screen(data: bytes) -> None:
    if not data:
        raise ValueError("empty_receipt")
    if len(data) > MAX_BYTES:
        raise ValueError("receipt_too_large")
    data.decode("utf-8", errors="strict")
    for pattern in SENSITIVE:
        if pattern.search(data):
            raise ValueError("potential_secret_in_receipt_refused")


def _write_one(directory: Path, label: str, data: bytes) -> tuple[Path, str]:
    if not LABEL_RE.fullmatch(label):
        raise ValueError("invalid_receipt_label")
    _screen(data)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    basename = stamp + "-" + label + "-" + secrets.token_hex(4) + ".txt"
    dirflags = os.O_RDONLY | os.O_DIRECTORY | getattr(os, "O_NOFOLLOW", 0)
    dfd = os.open(directory, dirflags)
    fd = -1
    created = False
    try:
        fd = os.open(
            basename,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0),
            0o640,
            dir_fd=dfd,
        )
        created = True
        with os.fdopen(fd, "wb", closefd=True) as handle:
            fd = -1
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        return directory / basename, hashlib.sha256(data).hexdigest()
    except BaseException:
        if fd >= 0:
            os.close(fd)
        if created:
            try:
                os.unlink(basename, dir_fd=dfd)
            except FileNotFoundError:
                pass
        raise
    finally:
        os.close(dfd)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    m = parser.add_mutually_exclusive_group(required=True)
    m.add_argument("--check", action="store_true")
    m.add_argument("--save", action="store_true")
    parser.add_argument("--label", help="Lowercase alphanumeric, dot, underscore, hyphen")
    args = parser.parse_args()
    try:
        _validate_tree()
        if args.check:
            print("AUDIT_RECEIPT_STORE=READY")
            print("AUDIT_RECEIPT_ROOT_READ=PASS")
            print("AUDIT_RECEIPT_AGENT_WRITE=PASS")
            print("AUDIT_RECEIPT_BASE=" + str(BASE))
            return 0
        if not args.label:
            raise ValueError("label_required_for_save")
        os.umask(0o027)
        data = sys.stdin.buffer.read(MAX_BYTES + 1)
        target = ROOT if os.geteuid() == 0 else AGENT
        path, sha = _write_one(target, args.label, data)
        print("AUDIT_RECEIPT_SAVED=PASS")
        print("AUDIT_RECEIPT_PATH=" + str(path))
        print("AUDIT_RECEIPT_SHA256=" + sha)
        print("AUDIT_RECEIPT_BYTES=" + str(len(data)))
        return 0
    except (ValueError, PermissionError, OSError, UnicodeError, KeyError) as exc:
        print("AUDIT_RECEIPT_STATUS=BLOCKED_" + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
