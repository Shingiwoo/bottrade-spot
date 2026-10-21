"""Offline original S8 18-wheel *binary artifact* verification for WATCH v1.1.

Verifies bytes, package metadata and ZIP safety, without pip/network/install.
An actual wheel hash match is necessary but NOT release/S8/rollback approval.
"""
from __future__ import annotations

import argparse
import base64
import csv
from email.parser import Parser
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import zipfile

from spot_v4_l0_s8_watch_wheel_lock_reuse_gate_v1 import (
    check as declaration_check,
    inspect_installer,
    read_regular,
    _norm,
)

MAX_WHEEL_BYTES = 105_000_000
MAX_UNPACK_BYTES = 500_000_000
MAX_MEMBER_COUNT = 16000
MAX_ARCHIVE_RATIO = 1500
EXPECTED_WHEEL_COUNT = 18


def _protected_tree(path: Path) -> None:
    """Reject symlink, unsafe owner/mode all the way to wheel folder."""
    if not path.is_absolute():
        raise ValueError("ABSOLUTE_WHEEL_FOLDER_REQUIRED")
    for prefix in list(path.parents)[::-1] + [path]:
        st = prefix.lstat()
        if (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0
            or st.st_mode & 0o022):
            raise ValueError("UNTRUSTED_WHEEL_DIRECTORY_ANCESTOR")


def _verify_internal_record(zipf: zipfile.ZipFile, members: list[zipfile.ZipInfo],
                            metadata_root: str) -> int:
    """Validate WHEEL's internal RECORD, not just the outer file checksum."""
    paths = {x.filename for x in members if not x.is_dir()}
    record_path = metadata_root + "/RECORD"
    if record_path not in paths:
        raise ValueError("WHEEL_RECORD_MISSING")
    rows = list(csv.reader(zipf.read(record_path).decode("utf-8").splitlines()))
    if len(rows) > MAX_MEMBER_COUNT or not rows:
        raise ValueError("WHEEL_RECORD_ROW_COUNT")
    recorded = set()
    valid_hash_count = 0
    exempt = {record_path, record_path + ".jws", record_path + ".p7s"}
    for row in rows:
        if len(row) != 3:
            raise ValueError("WHEEL_RECORD_ROW_FORMAT")
        rel, encoded_hash, size = row
        if rel in recorded or rel not in paths:
            raise ValueError("WHEEL_RECORD_ENTRY_UNTRUSTED")
        recorded.add(rel)
        if rel in exempt:
            continue
        if not encoded_hash or not size.isdigit():
            raise ValueError("WHEEL_RECORD_FILE_UNHASHED")
        try:
            algorithm, encoded = encoded_hash.split("=", 1)
            if algorithm not in ("sha256", "sha384", "sha512"):
                raise ValueError("WHEEL_RECORD_ALGORITHM_NOT_ALLOWED")
            expected = base64.urlsafe_b64decode(
                encoded + "=" * (-len(encoded) % 4)
            )
            raw = zipf.read(rel)
            if len(raw) != int(size) or hashlib.new(algorithm, raw).digest() != expected:
                raise ValueError("WHEEL_RECORD_CONTENT_MISMATCH")
        except (ValueError, TypeError, base64.binascii.Error):
            raise ValueError("WHEEL_RECORD_INVALID_CHECKSUM") from None
        valid_hash_count += 1
    if recorded != paths:
        raise ValueError("WHEEL_RECORD_INCOMPLETE_FILE_SET")
    return valid_hash_count


def _verify_wheel(wheel: Path, pinned: dict,
                  python_tag: str, platform_fragment: str) -> dict:
    st = wheel.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022
        or st.st_nlink != 1 or not 0 < st.st_size <= MAX_WHEEL_BYTES):
        raise ValueError("UNTRUSTED_WHEEL_FILE")
    parts = wheel.name.split("-")
    if len(parts) < 5 or not parts[-1].endswith(".whl"):
        raise ValueError("INVALID_WHEEL_FILENAME")
    name = _norm(parts[0])
    version = parts[1]
    if name not in pinned or pinned[name]["version"] != version:
        raise ValueError("WHEEL_NAME_OR_VERSION_NOT_PINNED")
    tags = {
        f"{p}-{a}-{plat}"
        for p in parts[-3].split(".")
        for a in parts[-2].split(".")
        for plat in parts[-1][:-4].split(".")
    }
    filename_pythons = parts[-3].split(".")
    filename_abis = parts[-2].split(".")
    filename_platforms = parts[-1][:-4].split(".")
    if not (
        any(t == python_tag or t == "py3" or t == "py314" for t in filename_pythons)
        and any(t == python_tag or t == "none" for t in filename_abis)
        and any(t == "any" or (platform_fragment in t and
             (t.startswith("manylinux") or t.startswith("linux")))
             for t in filename_platforms)
    ):
        raise ValueError("WHEEL_PLATFORM_OR_PYTHON_INCOMPATIBLE")

    digest = hashlib.sha256()
    with wheel.open("rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != pinned[name]["expected_wheel_sha256"]:
        raise ValueError("WHEEL_BYTES_SHA256_MISMATCH")

    with zipfile.ZipFile(wheel) as zipf:
        members = zipf.infolist()
        if not 0 < len(members) <= MAX_MEMBER_COUNT:
            raise ValueError("WHEEL_ENTRY_COUNT_INVALID")
        paths = set()
        size_unpacked = 0
        for item in members:
            path = item.filename
            pure = PurePosixPath(path)
            if (not path or path.startswith("/") or "\\" in path
                or ".." in path.split("/") or "." in path.split("/")
                or path in paths):
                raise ValueError("WHEEL_ARCHIVE_UNSAFE_MEMBER_PATH")
            paths.add(path)
            if (item.create_system == 3 and
                stat.S_IFMT(item.external_attr >> 16) == stat.S_IFLNK):
                raise ValueError("WHEEL_ARCHIVE_SYMLINK_MEMBER")
            size_unpacked += item.file_size
            if size_unpacked > MAX_UNPACK_BYTES:
                raise ValueError("WHEEL_ARCHIVE_EXPANDED_TOO_LARGE")
            if item.file_size and item.compress_size and item.file_size / item.compress_size > MAX_ARCHIVE_RATIO:
                raise ValueError("WHEEL_ARCHIVE_COMPRESSION_RATIO_UNSAFE")
        dist = [
            x for x in paths if x.endswith(".dist-info/METADATA")
        ]
        wheel_info = [
            x for x in paths if x.endswith(".dist-info/WHEEL")
        ]
        if len(dist) != 1 or len(wheel_info) != 1:
            raise ValueError("WHEEL_PACKAGE_METADATA_PATH_INVALID")
        if dist[0].removesuffix("/METADATA") != wheel_info[0].removesuffix("/WHEEL"):
            raise ValueError("WHEEL_METADATA_ROOT_INCONSISTENT")
        metadata = Parser().parsestr(
            zipf.read(dist[0]).decode("utf-8"), headersonly=True)
        wheel_headers = Parser().parsestr(
            zipf.read(wheel_info[0]).decode("utf-8"), headersonly=True)
        if (_norm(metadata.get("Name", "")) != name or
            metadata.get("Version") != version):
            raise ValueError("WHEEL_INTERNAL_PACKAGE_ID_MISMATCH")
        if not set(wheel_headers.get_all("Tag", [])).intersection(tags):
            raise ValueError("WHEEL_INTERNAL_TAG_MISMATCH")
        if wheel_headers.get("Wheel-Version") != "1.0":
            raise ValueError("WHEEL_MAJOR_VERSION_UNSUPPORTED")
        internal_records_verified = _verify_internal_record(
            zipf, members, dist[0].removesuffix("/METADATA"))
        if zipf.testzip() is not None:
            raise ValueError("WHEEL_CRC_INTEGRITY_FAIL")
    return {
        "filename": wheel.name,
        "package": name,
        "version": version,
        "sha256": actual,
        "file_bytes": st.st_size,
        "archive_entries": len(members),
        "internal_record_hashes_verified": internal_records_verified,
        "zip_integrity": "PASS",
        "metadata_name_version": "PASS",
        "tag_compatible_target": True,
    }


def audit(*, installer: Path, installer_sha: str, old_lock: Path,
          old_lock_sha: str, overlay_manifest: Path, wheels: Path,
          target_python: str = "cp314", target_arch: str = "x86_64") -> dict:
    report = {
        "model": "SPOT_V4_L0_S8_NATIVE_WATCH_LOCAL_WHEEL_BINARY_GATE_V1",
        "result": "HOLD_LOCAL_WHEEL_BINARY_AUDIT_NOT_COMPLETE",
        "read_only": True,
        "pip_called": False, "network_used": False, "installed": False,
        "venv_created": False, "release_approved": False,
        "services_modified": False, "orders": 0,
        "wheel_files_sha_verified": 0, "wheel_files": [],
    }
    try:
        if target_python != "cp314" or target_arch != "x86_64":
            report["result"] = "HOLD_TARGET_PYTHON_OR_PLATFORM_UNSUPPORTED"
            return report
        decl = declaration_check(installer, installer_sha, old_lock,
                                 old_lock_sha, overlay_manifest)
        if decl["result"] != "PASS_DECLARED_WHEEL_HASHES_COVER_LOCK_HISTORICAL_INSTALLER_HOLD":
            report["result"] = "HOLD_HISTORICAL_DECLARATION_GATE_FAILED"
            return report
        pinned = inspect_installer(read_regular(installer))["wheel_hash_declarations"]
        _protected_tree(wheels)
        local = sorted(wheels.iterdir())
        if len(local) != EXPECTED_WHEEL_COUNT or any(
                f.suffix != ".whl" or f.is_symlink() for f in local):
            report["result"] = "HOLD_WHEEL_DIRECTORY_EXTRA_MISSING_OR_SYMLINK"
            return report
        for item in local:
            report["wheel_files"].append(
                _verify_wheel(item, pinned, target_python, target_arch))
        names = [x["package"] for x in report["wheel_files"]]
        if len(set(names)) != EXPECTED_WHEEL_COUNT or set(names) != set(pinned):
            report["result"] = "HOLD_WHEEL_PACKAGE_SET_NOT_EXACT"
            return report
        report["internal_record_hashes_verified"] = sum(
            entry["internal_record_hashes_verified"]
            for entry in report["wheel_files"])
        report["wheel_files_sha_verified"] = EXPECTED_WHEEL_COUNT
        report["historical_installer_sha256"] = installer_sha
        report["original_requirements_sha256"] = old_lock_sha
        report["source_only_overlay_sha256"] = hashlib.sha256(
            read_regular(overlay_manifest)).hexdigest()
        report["wheel_tree_root"] = str(wheels)
        report["target"] = f"{target_python}-{target_arch}"
        report["result"] = "PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY"
    except (OSError, ValueError, UnicodeError, zipfile.BadZipFile,
            RuntimeError, TypeError, KeyError):
        report["result"] = "HOLD_LOCAL_WHEEL_BYTE_OR_METADATA_ATTESTATION_FAILED"
        # No unsafe source path, secrets, command traces or external URLs in report.
    return report


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("installer", "installer-sha", "old-lock", "old-lock-sha",
                "overlay-manifest", "wheels", "output"):
        p.add_argument("--" + arg, required=True)
    a=p.parse_args()
    result = audit(installer=Path(a.installer), installer_sha=a.installer_sha,
                   old_lock=Path(a.old_lock), old_lock_sha=a.old_lock_sha,
                   overlay_manifest=Path(a.overlay_manifest),
                   wheels=Path(a.wheels))
    out=Path(a.output)
    if out.is_symlink() or not out.parent.is_dir():
        p.error("PROTECTED_EXISTING_OUTPUT_DIRECTORY_REQUIRED")
    fd=os.open(out, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(result,f,indent=2,sort_keys=True)
        f.write("\n")
        f.flush();os.fsync(f.fileno())
    print(json.dumps({
        "result":result["result"],
        "wheel_binary_hash_verified":result["wheel_files_sha_verified"],
        "release_approved":False,"pip_called":False,
    }))
    return 0 if result["result"]=="PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY" else 2


if __name__=="__main__":
    raise SystemExit(main())
