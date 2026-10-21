"""Offline exact-release virtualenv launcher/metadata trust audit for WATCH.

Read-only; never runs pip, imports third-party code, modifies venv, creates
release executable, reads credentials, changes systemd or places orders.
"""
from __future__ import annotations

import argparse
import base64
import csv
from datetime import datetime, timezone
from email.parser import Parser
import hashlib
import json
import os
from pathlib import Path
import re
import stat

HEX = re.compile(r"[0-9a-f]{64}\Z")
PKG_PIN = re.compile(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.!+-]+)\Z")
MAX_FILE_SIZE = 150_000_000
MAX_FILES = 20000
MAX_RECORD_ROWS = 30000


def _regular(path: Path, limit: int = MAX_FILE_SIZE, *, allow_empty: bool = False) -> bytes:
    s = path.lstat()
    if (not stat.S_ISREG(s.st_mode) or s.st_uid != 0 or s.st_mode & 0o022
        or (s.st_size <= 0 and not allow_empty) or s.st_size > limit):
        raise ValueError("UNTRUSTED_SOURCE_FILE")
    raw = path.read_bytes()
    if len(raw) != s.st_size:
        raise ValueError("SOURCE_RACE")
    return raw


def _norm(value: str) -> str:
    return re.sub(r"[-_.]+", "-", value.lower())


def _record_integrity(raw: bytes, checksum: str, size: str) -> bool:
    """Correctly verify even zero-byte wheel RECORD entries.

    RECORD digests are internal consistency evidence, not a trusted signature.
    """
    if size and (not size.isdigit() or len(raw) != int(size)):
        return False
    if not checksum:
        return True
    try:
        algo, encoded = checksum.split("=", 1)
        if algo != "sha256":
            return False
        expected = base64.urlsafe_b64decode(
            encoded + "=" * (-len(encoded) % 4)
        )
        return hashlib.sha256(raw).digest() == expected
    except (ValueError, TypeError, base64.binascii.Error):
        return False


def _launcher_is_current(first_line: bytes, venv: Path) -> bool:
    if not first_line.startswith(b"#!"):
        return True
    try:
        executable = first_line[2:].strip().decode("utf-8")
    except UnicodeError:
        return False
    return executable.startswith(str(venv / "bin") + "/")


def audit(release: Path, expected_python_sha: str, expected_lock_sha: str) -> dict:
    if not HEX.fullmatch(expected_python_sha) or not HEX.fullmatch(expected_lock_sha):
        raise ValueError("REVIEWED_HASH_PINS_REQUIRED")
    report = {
        "model": "SPOT_V4_L0_S8_WATCH_VENV_LAUNCHER_AND_METADATA_TRUST_V1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "result": "HOLD_VENV_UNVERIFIED",
        "source_release": release.name,
        "execution_performed": False,
        "pip_executed": False,
        "market_data_calls": 0,
        "orders": 0,
        "runtime_modified": False,
        "deployment_authorized": False,
        "s8_release_approved": False,
    }
    try:
        paths = [release, release / "app", release / "venv",
                 release / "venv/bin", release / "venv/lib",
                 release / "venv/lib/python3.14",
                 release / "venv/lib/python3.14/site-packages"]
        for p in paths:
            s = p.lstat()
            if (not stat.S_ISDIR(s.st_mode) or s.st_uid != 0
                or s.st_mode & 0o022):
                report["result"] = "HOLD_UNTRUSTED_RELEASE_ANCESTOR"
                return report
        python = release / "venv/bin/python"
        cfg = release / "venv/pyvenv.cfg"
        lock = release / "app/requirements.lock.txt"
        if hashlib.sha256(_regular(python)).hexdigest() != expected_python_sha:
            report["result"] = "HOLD_PYTHON_EXECUTABLE_HASH"
            return report
        if hashlib.sha256(_regular(lock, 1_000_000)).hexdigest() != expected_lock_sha:
            report["result"] = "HOLD_LOCKFILE_HASH"
            return report
        configuration = _regular(cfg, 100000).decode("utf-8")
        report["pyvenv_declared_version"] = next((
            x.split("=",1)[1].strip() for x in configuration.splitlines()
            if x.startswith("version =")), None)
        report["pyvenv_cfg_command_points_elsewhere"] = any(
            x.startswith("command =") and str(release / "venv") not in x
            for x in configuration.splitlines()
        )
        venv = release / "venv"
        examined = 0
        unsafe = 0
        symlinks = 0
        for folder, subdirs, filenames in os.walk(venv, followlinks=False):
            for name in subdirs + filenames:
                examined += 1
                if examined > MAX_FILES:
                    raise ValueError("EXCESSIVE_VENV_ENTRY_COUNT")
                s = (Path(folder) / name).lstat()
                if stat.S_ISLNK(s.st_mode):
                    symlinks += 1
                elif s.st_uid != 0 or s.st_mode & 0o022:
                    unsafe += 1
        report["venv_entry_count"] = examined
        report["symlink_entries"] = symlinks
        report["writable_or_nonroot_entries"] = unsafe
        if unsafe or symlinks:
            report["result"] = "HOLD_VENV_SOURCE_ACL_OR_SYMLINK"
            return report

        wrappers = []
        bad = []
        for file in sorted((venv / "bin").iterdir()):
            if file.is_file():
                with file.open("rb") as h:
                    first = h.readline(300)
                if first.startswith(b"#!"):
                    wrappers.append(file.name)
                    if not _launcher_is_current(first, venv):
                        bad.append(file.name)
        report["script_launcher_count"] = len(wrappers)
        report["stale_interpreter_launchers"] = bad
        site = venv / "lib/python3.14/site-packages"
        dist_names = {}
        missing_record = []
        invalid_record = 0
        invalid_by_dist = {}
        checked_hashed_files = 0
        skipped_record_unhashed = 0
        for info in sorted(site.glob("*.dist-info")):
            if not info.is_dir() or info.is_symlink():
                raise ValueError("UNTRUSTED_DIST_INFO_DIRECTORY")
            metadata = _regular(info / "METADATA", 3_000_000).decode("utf-8")
            headers = Parser().parsestr(metadata, headersonly=True)
            name, version = headers.get("Name"), headers.get("Version")
            if not name or not version:
                invalid_record += 1
                continue
            key = _norm(name)
            if key in dist_names:
                invalid_record += 1
            dist_names[key] = version
            record = info / "RECORD"
            if not record.is_file():
                missing_record.append(info.name)
                continue
            lines = _regular(record, 5_000_000).decode("utf-8")
            for row in csv.reader(lines.splitlines()):
                if len(row) != 3:
                    invalid_record += 1
                    invalid_by_dist[key] = invalid_by_dist.get(key, 0) + 1
                    continue
                rel, checksum, size = row
                bad_before = invalid_record
                # An installer may omit hashes only on RECORD itself and
                # some generated scripts; report omitted counts separately.
                p = (site / rel).resolve()
                if not p.is_relative_to(venv):
                    invalid_record += 1
                    continue
                try:
                    raw = _regular(p, allow_empty=True)
                except (OSError, ValueError):
                    invalid_record += 1
                    continue
                if not _record_integrity(raw, checksum, size):
                    invalid_record += 1
                elif checksum:
                    checked_hashed_files += 1
                else:
                    skipped_record_unhashed += 1
                if invalid_record > bad_before:
                    invalid_by_dist[key] = invalid_by_dist.get(key, 0) + (invalid_record - bad_before)
                if checked_hashed_files + skipped_record_unhashed + invalid_record > MAX_RECORD_ROWS:
                    raise ValueError("EXCESSIVE_RECORD_ENTRIES")
        report["distribution_count"] = len(dist_names)
        report["record_dist_missing"] = missing_record
        report["record_digest_or_metadata_mismatches"] = invalid_record
        report["record_bad_packages"] = dict(sorted(invalid_by_dist.items()))
        report["record_hashed_files_verified"] = checked_hashed_files
        report["record_unhashed_entries"] = skipped_record_unhashed
        locked = {}
        for line in _regular(lock, 1_000_000).decode("utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            match = PKG_PIN.fullmatch(stripped)
            if match is None:
                report["result"] = "HOLD_REQUIREMENT_LOCK_UNSUPPORTED"
                return report
            locked[_norm(match.group(1))] = match.group(2)
        mismatched = sorted(
            name for name, ver in locked.items() if dist_names.get(name) != ver
        )
        report["pinned_requirement_count"] = len(locked)
        report["pinned_requirement_mismatch"] = mismatched
        report["extra_installed_distributions"] = sorted(set(dist_names) - set(locked))
        if invalid_record or missing_record:
            report["result"] = "HOLD_INSTALLED_DISTRIBUTION_RECORD_INTEGRITY"
        elif mismatched:
            report["result"] = "HOLD_REQUIREMENT_LOCK_VERSION_MISMATCH"
        elif bad or report["pyvenv_cfg_command_points_elsewhere"]:
            report["result"] = "HOLD_VENV_STALE_RELEASE_LAUNCHERS"
        else:
            report["result"] = "PASS_STATIC_VENV_METADATA_REVIEW_ONLY"
        return report
    except (OSError, ValueError, UnicodeError, csv.Error):
        report["result"] = "HOLD_VENV_INSPECTION_FAILED"
        return report


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("release", "expected-python-sha", "expected-lock-sha", "output"):
        p.add_argument("--" + name, required=True)
    a = p.parse_args()
    output = Path(a.output)
    if output.is_symlink() or not output.parent.is_dir():
        p.error("PROTECTED_EXISTING_REPORT_DIR_REQUIRED")
    data = audit(Path(a.release), a.expected_python_sha, a.expected_lock_sha)
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
    print(json.dumps({key:data.get(key) for key in (
        "result","distribution_count","script_launcher_count",
        "stale_interpreter_launchers","pinned_requirement_mismatch",
        "record_digest_or_metadata_mismatches","record_dist_missing",
        "deployment_authorized")}))
    return 0 if data["result"] == "PASS_STATIC_VENV_METADATA_REVIEW_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
