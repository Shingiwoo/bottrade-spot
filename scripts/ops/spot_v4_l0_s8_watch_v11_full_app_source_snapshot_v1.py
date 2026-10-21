"""Create root-private NONEXECUTABLE complete WATCH v1.1 source snapshot.

Copies only exact byte-verified immutable original /app files, replacing the
single SHA-pinned WATCH v1.1 module from the 21-file inert source overlay.
NEVER writes /opt, creates venv, invokes pip, opens credentials or cuts over.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat

ORIGINAL_RELEASE_ID = "ae933d84a15888a24151c02f83310042b1e15a3d"
ORIGINAL_APP = Path("/opt/bottrade-spot/releases") / ORIGINAL_RELEASE_ID / "app"
OVERLAY = Path("/mnt/spot/research/ops_audit_receipts/root/staging/l2-watch-v11-overlay-20261021T1518WIB")
STAGING = Path("/mnt/spot/research/ops_audit_receipts/root/staging")
WATCH = "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"
WATCH_V10_SHA = "cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20"
WATCH_V11_SHA = "23612687888b6337fcb365c793fcae9e221993f30a0a5b9af9a9a99f1d791f7e"
EXPECTED_TREE_SHA = "39ceda87e8e2d7d806750c68220b094558a1d330b426fb81fd19830c08490982"
EXPECTED_FILE_COUNT = 2958
BRIDGE_SHA = "72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542"
HEX = set("0123456789abcdef")


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _trust_directory(directory: Path) -> None:
    if not directory.is_absolute():
        raise ValueError("ABSOLUTE_PATH_REQUIRED")
    for p in list(directory.parents)[::-1] + [directory]:
        s = p.lstat()
        if (not stat.S_ISDIR(s.st_mode) or s.st_uid != 0
            or s.st_mode & 0o022):
            raise ValueError("UNTRUSTED_SOURCE_OR_STAGING_ANCESTOR")


def _regular(path: Path, max_size: int = 8_000_000) -> bytes:
    s = path.lstat()
    if (not stat.S_ISREG(s.st_mode) or s.st_uid != 0
        or s.st_nlink != 1 or s.st_mode & 0o022
        or s.st_size < 0 or s.st_size > max_size):
        raise ValueError("UNTRUSTED_OR_OVERSIZED_SOURCE")
    data = path.read_bytes()
    after = path.lstat()
    if len(data) != s.st_size or (
        s.st_ino, s.st_mtime_ns, s.st_ctime_ns, s.st_size
    ) != (
        after.st_ino, after.st_mtime_ns, after.st_ctime_ns, after.st_size
    ):
        raise ValueError("SOURCE_CHANGED_DURING_READ")
    return data


def _enumerate(app: Path) -> tuple[dict[str, tuple[str, int]], dict[str, bytes]]:
    _trust_directory(app)
    result: dict[str, tuple[str, int]] = {}
    payload: dict[str, bytes] = {}
    for folder, subdirs, files in os.walk(app, followlinks=False):
        for name in subdirs:
            p = Path(folder) / name
            s = p.lstat()
            if (not stat.S_ISDIR(s.st_mode) or s.st_uid != 0
                or s.st_mode & 0o022):
                raise ValueError("UNTRUSTED_APP_SUBDIR")
        for name in files:
            full = Path(folder) / name
            rel = full.relative_to(app).as_posix()
            if rel in result:
                raise ValueError("DUPLICATE_SOURCE_ENTRY")
            data = _regular(full)
            mode = stat.S_IMODE(full.lstat().st_mode)
            result[rel] = (_sha(data), mode)
            payload[rel] = data
    return result, payload


def _original_fingerprint(rows: dict[str, tuple[str, int]]) -> str:
    items = sorted((rel, sha, mode) for rel, (sha, mode) in rows.items())
    return _sha(json.dumps(items, separators=(",", ":"), ensure_ascii=True).encode())


def _validated_overlay(overlay: Path, original: dict[str, tuple[str, int]]) -> bytes:
    _trust_directory(overlay)
    meta = json.loads(_regular(overlay / "SOURCE_ONLY_MANIFEST.json", 200000))
    if (meta.get("result") != "PASS_ISOLATED_SOURCE_OVERLAY_ONLY"
        or meta.get("deployment_authorized") is not False
        or meta.get("no_venv") is not True
        or meta.get("source_release") != ORIGINAL_RELEASE_ID
        or meta.get("source_bridge_sha256") != BRIDGE_SHA
        or meta.get("intentional_changed_paths") != [WATCH]
        or meta.get("overlay_local_dependency_file_count") != 21
        or meta.get("original_local_dependency_file_count") != 21):
        raise ValueError("UNTRUSTED_SOURCE_ONLY_OVERLAY_PROVENANCE")
    listed = meta.get("local_dependency_manifest")
    if not isinstance(listed, dict) or len(listed) != 21:
        raise ValueError("UNTRUSTED_OVERLAY_FILE_SET")
    if listed.get(WATCH) != WATCH_V11_SHA:
        raise ValueError("WATCH_DELTA_NOT_REVIEWED")
    original_pins = meta.get("original_module_manifest")
    if not isinstance(original_pins, dict) or len(original_pins) != 21:
        raise ValueError("ORIGINAL_MODULE_PIN_SET_MISSING")
    names = set(listed)
    for name, digest in listed.items():
        rel = Path(name)
        if (rel.is_absolute() or any(part in ("..", ".") for part in rel.parts)
            or name not in original or len(str(digest)) != 64
            or not set(str(digest)).issubset(HEX)):
            raise ValueError("OVERLAY_MODULE_NOT_IN_ORIGINAL_RELEASE")
        observed = _sha(_regular(overlay / rel))
        if observed != digest:
            raise ValueError("OVERLAY_SOURCE_BYTES_CHANGED")
        old = original_pins.get(name)
        if name == WATCH:
            if original[name][0] != WATCH_V10_SHA:
                raise ValueError("ORIGINAL_WATCH_SOURCE_CHANGED")
        else:
            if observed != original[name][0]:
                raise ValueError("UNRELATED_IMPORTED_SOURCE_DRIFT")
    if WATCH not in names:
        raise ValueError("WATCH_MISSING_FROM_IMPORTED_SOURCE_SET")
    # Every staged file must be declared. No replacement of arbitrary hidden
    # files, symlinks, audit receipts or executable stagers.
    all_regular = set()
    for folder, dirs, files in os.walk(overlay, followlinks=False):
        for dirname in dirs:
            sd = (Path(folder) / dirname).lstat()
            if not stat.S_ISDIR(sd.st_mode):
                raise ValueError("OVERLAY_SYMLINK_DIRECTORY")
        for filename in files:
            rel = (Path(folder) / filename).relative_to(overlay).as_posix()
            all_regular.add(rel)
    if all_regular != names | {"SOURCE_ONLY_MANIFEST.json"}:
        raise ValueError("UNDECLARED_INERT_OVERLAY_FILE")
    return _regular(overlay / WATCH)


def build(output: Path, *, original_app: Path = ORIGINAL_APP,
          overlay: Path = OVERLAY) -> dict:
    if os.geteuid() != 0:
        raise ValueError("ROOT_ONLY_SNAPSHOT")
    _trust_directory(STAGING)
    if (output.parent != STAGING
        or not output.name.startswith("l0-s8-watch-v11-full-app-source-")
        or output.exists() or output.is_symlink()):
        raise ValueError("ONLY_NEW_PRIVATE_STAGING_OUTPUT_ALLOWED")
    original, payload = _enumerate(original_app)
    if len(original) != EXPECTED_FILE_COUNT:
        raise ValueError("UNEXPECTED_ORIGINAL_IMMUTABLE_APP_FILE_COUNT")
    fingerprint = _original_fingerprint(original)
    if fingerprint != EXPECTED_TREE_SHA:
        raise ValueError("ORIGINAL_RELEASE_WHOLE_APP_SHA_CHANGED")
    future_watch = _validated_overlay(overlay, original)
    if _sha(future_watch) != WATCH_V11_SHA:
        raise ValueError("UNREVIEWED_V11_WATCH_SHA")
    manifest = {rel:entry[0] for rel, entry in original.items()}
    manifest[WATCH] = _sha(future_watch)
    changed = [rel for rel in manifest if manifest[rel] != original[rel][0]]
    if changed != [WATCH]:
        raise ValueError("NOT_EXACTLY_ONE_WATCH_DELTA")
    report = {
        "model": "SPOT_V4_L0_S8_WATCH_V11_COMPLETE_INERT_APP_SNAPSHOT_V1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS_ISOLATED_COMPLETE_SOURCE_SNAPSHOT_ONLY",
        "original_release_id": ORIGINAL_RELEASE_ID,
        "original_app_source_fingerprint_sha256": fingerprint,
        "original_app_file_count": len(original),
        "candidate_app_file_count": len(manifest),
        "changed_paths": changed,
        "new_watch_source_sha256": WATCH_V11_SHA,
        "original_watch_source_sha256": WATCH_V10_SHA,
        "file_modes_of_original_release": {
            rel: mode for rel, (_, mode) in sorted(original.items())
        },
        "no_venv": True,
        "no_executable_release": True,
        "no_market_requests": True,
        "service_cutover": False,
        "deployment_authorized": False,
        "s8_release_approved": False,
    }
    output.mkdir(mode=0o700)
    root = output / "app"
    root.mkdir(mode=0o700)
    try:
        for name in sorted(manifest):
            dest = root / name
            dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            data = future_watch if name == WATCH else payload[name]
            fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as writer:
                writer.write(data)
            if _sha(_regular(dest)) != manifest[name]:
                raise ValueError("PRIVATE_COPY_CONTENT_VERIFICATION_FAILED")
        files = {
            "S8_FULL_APP_FILES.sha256.json": {
                "scope": "FULL_APP_SOURCE_ONLY", "files": dict(sorted(manifest.items()))
            },
            "S8_INERT_APP_SNAPSHOT_RECEIPT.json": report
        }
        for filename, content in files.items():
            data = (json.dumps(content, sort_keys=True, indent=2) + "\n").encode()
            fd = os.open(output / filename, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            with os.fdopen(fd, "wb") as writer:
                writer.write(data)
        if len([p for p in root.rglob("*") if p.is_file()]) != EXPECTED_FILE_COUNT:
            raise ValueError("PRIVATE_COPY_FILE_COUNT_FAILED")
        return report
    except BaseException:
        # Only the newly created private snapshot may be removed; do not
        # touch original release, inert 21-module overlay or any production dir.
        shutil.rmtree(output)
        raise


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    data = build(args.output)
    print(json.dumps({
        "status": data["status"],
        "files": data["candidate_app_file_count"],
        "changed_paths": data["changed_paths"],
        "deployment_authorized": False
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
