"""Offline review of old S8 wheel hash declarations for WATCH v1.1.

Never execute a historical installer, pip, scripts, package imports or Binance.
A hash in an installer is not evidence that an independently verified wheel
artifact exists. No executable/release/rollback approval can be produced.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat

PIN = re.compile(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.!+]+) --hash=sha256:([0-9a-f]{64})\Z")
REQ = re.compile(r"([A-Za-z0-9_.-]+)==([A-Za-z0-9_.!+]+)\Z")
SHA = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
BEGIN = """cat > "$DEST/s8_wheels.require_hashes.txt" <<'S8_WHEEL_LOCK'\n"""
END = "\nS8_WHEEL_LOCK\n"
WATCH = "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.lower())


def read_regular(path: Path, limit=500000) -> bytes:
    item = path.lstat()
    if not stat.S_ISREG(item.st_mode) or item.st_size > limit or item.st_size <= 0 or item.st_mode & 0o022:
        raise ValueError("UNTRUSTED_INPUT_FILE")
    body = path.read_bytes()
    if len(body) != item.st_size:
        raise ValueError("INPUT_FILE_CHANGED")
    return body


def inspect_installer(source: bytes) -> dict:
    text = source.decode("utf-8")
    if text.count(BEGIN) != 1:
        raise ValueError("WHEEL_LOCK_BLOCK_NOT_EXACT")
    start = text.index(BEGIN) + len(BEGIN)
    if text[start:].count(END) != 1:
        raise ValueError("WHEEL_LOCK_TERMINATOR_NOT_EXACT")
    stop = text.index(END, start)
    block = text[start:stop] + "\n"
    digest = hashlib.sha256(block.encode()).hexdigest()
    sha_fields = re.findall(r"(?m)^SHA=([a-f0-9]{40})$", text)
    wheel_hashes = re.findall(r"(?m)^LOCK_SHA=([a-f0-9]{64})$", text)
    if len(sha_fields) != 1 or len(wheel_hashes) != 1:
        raise ValueError("HISTORICAL_SOURCE_LOCK_PINS_MISSING")
    if digest != wheel_hashes[0]:
        raise ValueError("EMBEDDED_WHEEL_BLOCK_SHA_MISMATCH")
    pins: dict[str, dict] = {}
    for line in block.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        match = PIN.fullmatch(s)
        if match is None:
            raise ValueError("WHEEL_LINE_NOT_EXPLICIT_SINGLE_SHA_PIN")
        name, version, sha = match.groups()
        key = _norm(name)
        if key in pins:
            raise ValueError("DUPLICATE_WHEEL_NAME")
        pins[key] = {"version": version, "expected_wheel_sha256": sha}
    if len(pins) != 18:
        raise ValueError("WHEEL_PIN_SET_NOT_EXACT_18")
    # Inherits installer provenance ONLY; does not attest PyPI wheel bytes.
    return {
        "installer_bound_release": sha_fields[0],
        "embedded_wheel_lock_sha256": digest,
        "wheel_hash_declarations": dict(sorted(pins.items())),
    }


def check(installer: Path, expected_installer_sha: str,
          legacy_lock: Path, expected_lock_sha: str,
          overlay_manifest: Path) -> dict:
    if not SHA.fullmatch(expected_installer_sha) or not SHA.fullmatch(expected_lock_sha):
        raise ValueError("EXPLICIT_HASH_SOURCE_PIN_REQUIRED")
    result = {
        "model": "SPOT_V4_L0_S8_WATCH_V11_HISTORICAL_WHEEL_LOCK_REUSE_GATE_V1",
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "result": "HOLD_WHEEL_PROVENANCE_NOT_ATTESTED",
        "release_approved": False,
        "installer_executed": False,
        "pip_executed": False,
        "network_request": False,
        "wheel_artifact_files_verified": 0,
        "production_modified": False,
        "orders": 0,
    }
    try:
        ins = read_regular(installer)
        old = read_regular(legacy_lock)
        manifest_source = read_regular(overlay_manifest, 100000)
        if hashlib.sha256(ins).hexdigest() != expected_installer_sha:
            result["result"] = "HOLD_HISTORICAL_INSTALLER_SHA_MISMATCH"
            return result
        if hashlib.sha256(old).hexdigest() != expected_lock_sha:
            result["result"] = "HOLD_ACTIVE_REQUIREMENT_LOCK_SHA_MISMATCH"
            return result
        parsed = inspect_installer(ins)
        req: dict[str,str] = {}
        for raw in old.decode("utf-8").splitlines():
            entry = raw.strip()
            if not entry or entry.startswith("#"):
                continue
            m=REQ.fullmatch(entry)
            if m is None or _norm(m.group(1)) in req:
                result["result"] = "HOLD_UNSUPPORTED_REQUIREMENT_LOCK"
                return result
            req[_norm(m.group(1))] = m.group(2)
        manifest = json.loads(manifest_source)
        if (
            not isinstance(manifest, dict)
            or manifest.get("result") != "PASS_ISOLATED_SOURCE_OVERLAY_ONLY"
            or manifest.get("deployment_authorized") is not False
            or manifest.get("no_venv") is not True
            or manifest.get("intentional_changed_paths") != [WATCH]
            or manifest.get("original_local_dependency_file_count") != 21
            or manifest.get("overlay_local_dependency_file_count") != 21
        ):
            result["result"] = "HOLD_SOURCE_OVERLAY_PROVENANCE_NOT_ESTABLISHED"
            return result
        for name, version in req.items():
            if name not in parsed["wheel_hash_declarations"] or parsed["wheel_hash_declarations"][name]["version"] != version:
                result["result"] = "HOLD_DIRECT_REQUIREMENTS_NOT_COVERED_BY_WHEEL_PINS"
                return result
        result.update({
            "historical_installer_sha256": expected_installer_sha,
            "historical_installer_bound_release": parsed["installer_bound_release"],
            "historical_wheel_lock_sha256": parsed["embedded_wheel_lock_sha256"],
            "wheel_hash_declaration_count": len(parsed["wheel_hash_declarations"]),
            "covered_direct_requirement_versions": len(req),
            "additional_wheel_declaration_names": sorted(
                set(parsed["wheel_hash_declarations"]) - set(req)
            ),
            "overlay_source_reviewed_git_head": manifest.get("reviewed_git_head"),
            "overlay_source_release_id": manifest.get("source_release"),
            "overlay_watch_sha256": manifest["local_dependency_manifest"].get(WATCH),
            "candidate_venv_created": False,
        })
        if not COMMIT.fullmatch(str(result["overlay_source_reviewed_git_head"])):
            result["result"] = "HOLD_OVERLAY_GIT_IDENTITY_INVALID"
        elif parsed["installer_bound_release"] == result["overlay_source_reviewed_git_head"]:
            result["result"] = "HOLD_REVIEW_SOURCE_PROVENANCE_STILL_UNATTESTED"
        else:
            result["result"] = "PASS_DECLARED_WHEEL_HASHES_COVER_LOCK_HISTORICAL_INSTALLER_HOLD"
        return result
    except (OSError, ValueError, UnicodeError, TypeError, json.JSONDecodeError, KeyError):
        result["result"] = "HOLD_WHEEL_LOCK_EVIDENCE_MALFORMED"
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("installer", "expected-installer-sha", "legacy-lock",
                 "expected-lock-sha", "overlay-manifest", "output"):
        parser.add_argument("--" + name, required=True)
    a = parser.parse_args()
    report = check(Path(a.installer), a.expected_installer_sha,
                   Path(a.legacy_lock), a.expected_lock_sha,
                   Path(a.overlay_manifest))
    output = Path(a.output)
    if output.is_symlink() or not output.parent.is_dir():
        parser.error("OUTPUT_PARENT_PROTECTED_EXISTING_DIRECTORY_REQUIRED")
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    print(json.dumps({
        "result":report["result"],
        "wheel_declarations":report.get("wheel_hash_declaration_count"),
        "direct_requirements":report.get("covered_direct_requirement_versions"),
        "wheel_files_verified":0,
        "release_approved":False,
    }))
    return 0 if report["result"] == "PASS_DECLARED_WHEEL_HASHES_COVER_LOCK_HISTORICAL_INSTALLER_HOLD" else 2


if __name__ == "__main__":
    raise SystemExit(main())
