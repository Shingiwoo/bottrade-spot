#!/usr/bin/env python3
"""Simple secret scanner for exported logs before they are shared.

Scans text files for password/token/private-key patterns and prints
`path:line: RULE` with the matched secret masked. Exit 1 when anything is
found, 0 when clean, 2 on usage errors.

It deliberately does not decrypt anything and does not follow symlinks.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

MODEL = "SPOT_V4_SECRET_SCAN_V1"
MAX_FILE_BYTES = 64 * 1024 * 1024
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".cache"}

RULES = (
    ("PRIVATE_KEY", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("TELEGRAM_TOKEN", re.compile(r"\bbot[0-9]{6,}:[A-Za-z0-9_-]{20,}")),
    ("TELEGRAM_TOKEN_ALT", re.compile(r"\b[0-9]{8,12}:[A-Za-z0-9_-]{30,}")),
    ("GITHUB_TOKEN", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}")),
    ("AWS_KEY", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("PASSWORD_ASSIGN", re.compile(
        r"(?i)\b(pass(word|wd)?|sandi)\b\s*[:=]\s*[\"']?([^\s\"',;]{6,})")),
    ("SSH_PASSWORD_PROMPT", re.compile(
        r"(?i)\bsshpass\s+-p\s*[\"']?([^\s\"']{6,})")),
)


def mask(value: str) -> str:
    if len(value) <= 4:
        return "*" * len(value)
    return value[:1] + "*" * (len(value) - 2) + value[-1]


def scan_line(line: str) -> list[str]:
    hits = []
    for name, pattern in RULES:
        match = pattern.search(line)
        if not match:
            continue
        secret = match.group(match.lastindex or 0)
        hits.append(f"{name}:{mask(secret)}")
    return hits


def iter_files(paths: list[Path]):
    for path in paths:
        if path.is_file() and not path.is_symlink():
            yield path
        elif path.is_dir():
            for base, dirs, names in os.walk(path):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for name in names:
                    candidate = Path(base) / name
                    if candidate.is_symlink() or not candidate.is_file():
                        continue
                    yield candidate


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)
    findings = 0
    scanned = 0
    for path in iter_files(args.paths):
        try:
            if path.stat().st_size > MAX_FILE_BYTES:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        scanned += 1
        if b"\x00" in data[:4096]:
            continue
        for number, raw in enumerate(
                data.decode("utf-8", "replace").splitlines(), 1):
            for hit in scan_line(raw):
                findings += 1
                if not args.quiet:
                    print(f"{path}:{number}: {hit}")
    print(f"{MODEL}: scanned={scanned} findings={findings}")
    return 1 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
