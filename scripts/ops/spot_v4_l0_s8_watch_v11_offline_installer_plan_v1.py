"""Plan a new source-pinned offline WATCH v1.1 venv. NEVER execute installation.

The plan is a root-only, immutable-input bundle for independent L0/S8 release
review. It intentionally does not create an executable, venv, pip process,
network request, production release or service pointer.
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
import subprocess

from spot_v4_l0_s8_watch_local_wheel_artifact_gate_v1 import audit as attest_wheels
from spot_v4_l0_s8_watch_wheel_lock_reuse_gate_v1 import (
    inspect_installer, read_regular,
)

STAGING = Path("/mnt/spot/research/ops_audit_receipts/root/staging")
PROD_RELEASE_ROOT = Path("/opt/bottrade-spot/releases")
WATCH = "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"
HEX = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
EXPECTED_G2_COUNT = 18
EXPECTED_OVERLAY_COUNT = 21


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _root_protected(path: Path) -> None:
    if not path.is_absolute():
        raise ValueError("ABSOLUTE_PROTECTED_PATH_REQUIRED")
    ancestors = list(path.parents)[::-1] + [path]
    for p in ancestors:
        st = p.lstat()
        if (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0
            or st.st_mode & 0o022):
            raise ValueError("UNTRUSTED_OUTPUT_PARENT")


def _destination(output: Path) -> None:
    if output.parent != STAGING or not output.name.startswith("l0-s8-watch-v11-install-plan-"):
        raise ValueError("ONLY_ISOLATED_AUDIT_STAGING_ALLOWED")
    _root_protected(output.parent)
    if output.exists() or output.is_symlink():
        raise ValueError("NO_EXISTING_OUTPUT_OVERWRITE")


def _git_head(git_root: Path) -> str:
    try:
        cmd = subprocess.run(
            ["git", "-C", str(git_root), "rev-parse", "--verify", "HEAD"],
            check=False, capture_output=True, text=True, timeout=8,
        )
        return cmd.stdout.strip() if cmd.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def build_plan(*, original_installer: Path, original_installer_sha: str,
               original_lock: Path, original_lock_sha: str,
               overlay_manifest: Path, wheels: Path,
               git_root: Path, reviewed_git_head: str,
               expected_watch_sha: str,
               output: Path) -> dict:
    if (not HEX.fullmatch(original_installer_sha)
        or not HEX.fullmatch(original_lock_sha)
        or not HEX.fullmatch(expected_watch_sha)
        or not COMMIT.fullmatch(reviewed_git_head)):
        raise ValueError("EXPLICIT_VERIFIED_SOURCE_HASH_PINS_REQUIRED")
    _destination(output)
    if _git_head(git_root) != reviewed_git_head:
        raise ValueError("CURRENT_GIT_HEAD_NOT_REVIEWED")
    if _sha(read_regular(git_root / WATCH, 500000)) != expected_watch_sha:
        raise ValueError("WATCH_SOURCE_DIFFERS_FROM_REVIEWED_HASH")

    manifest_data = read_regular(overlay_manifest, 150000)
    manifest = json.loads(manifest_data)
    if (manifest.get("result") != "PASS_ISOLATED_SOURCE_OVERLAY_ONLY"
        or manifest.get("deployment_authorized") is not False
        or manifest.get("no_venv") is not True
        or manifest.get("intentional_changed_paths") != [WATCH]
        or manifest.get("original_local_dependency_file_count") != EXPECTED_OVERLAY_COUNT
        or manifest.get("overlay_local_dependency_file_count") != EXPECTED_OVERLAY_COUNT
        or manifest.get("local_dependency_manifest", {}).get(WATCH) != expected_watch_sha
        or not COMMIT.fullmatch(str(manifest.get("reviewed_git_head", "")))):
        raise ValueError("UNTRUSTED_OLD_SOURCE_OVERLAY_MANIFEST")

    source_dir = overlay_manifest.parent
    _root_protected(source_dir)
    # Old inert source receipt is not a signature: re-hash all 21 source files.
    actual = manifest["local_dependency_manifest"]
    if not isinstance(actual, dict) or len(actual) != EXPECTED_OVERLAY_COUNT:
        raise ValueError("INCOMPLETE_SOURCE_OVERLAY_FILE_MANIFEST")
    for rel, digest in sorted(actual.items()):
        relpath = Path(rel)
        if relpath.is_absolute() or ".." in relpath.parts or not HEX.fullmatch(str(digest)):
            raise ValueError("UNSAFE_OVERLAY_SOURCE_PATH_OR_DIGEST")
        if _sha(read_regular(source_dir / rel, 1_000_000)) != digest:
            raise ValueError("INERT_SOURCE_OVERLAY_BYTES_CHANGED")

    verified = attest_wheels(
        installer=original_installer, installer_sha=original_installer_sha,
        old_lock=original_lock, old_lock_sha=original_lock_sha,
        overlay_manifest=overlay_manifest, wheels=wheels,
    )
    if (verified.get("result") != "PASS_18_LOCAL_WHEEL_BINARIES_SOURCE_REVIEW_ONLY"
        or verified.get("wheel_files_sha_verified") != EXPECTED_G2_COUNT
        or verified.get("internal_record_hashes_verified", 0) < 4000):
        raise ValueError("OFFLINE_WHEEL_BINARY_TRUST_GATE_NOT_PASS")
    if verified.get("release_approved") is not False:
        raise ValueError("WHEEL_GATE_MUST_NEVER_CONFER_DEPLOYMENT_AUTHORITY")
    historical = inspect_installer(read_regular(original_installer))
    declared = historical["wheel_hash_declarations"]
    audited_by_name = {d["package"]: d for d in verified["wheel_files"]}
    if set(audited_by_name) != set(declared):
        raise ValueError("AUDITED_WHEEL_SET_NOT_DECLARED")
    requirements = "".join(
        f"{name}=={item['version']} --hash=sha256:{item['expected_wheel_sha256']}\n"
        for name, item in sorted(declared.items())
    )
    lock_hash = _sha(requirements.encode("utf-8"))
    source_hash = _sha(manifest_data)
    # Independent inert candidate identity; not historical G2 binding.
    release_id = _sha(
        b"SPOT_V4_WATCH_V11_NEW_IMMUTABLE_OFFLINE_SOURCE_PLAN\x00"
        + bytes.fromhex(source_hash)
        + bytes.fromhex(lock_hash)
        + bytes.fromhex(expected_watch_sha)
    )[:40]
    release = PROD_RELEASE_ROOT / release_id
    if release.exists() or release.is_symlink():
        raise ValueError("CANDIDATE_RELEASE_ALREADY_PRESENT_DO_NOT_TOUCH")

    # This argv is review material only; no interpreter is executed here.
    future_python = str(release / "venv/bin/python")
    pip_args = [
        future_python, "-I", "-m", "pip", "--isolated", "install",
        "--no-index", "--find-links", str(wheels),
        "--only-binary=:all:", "--require-hashes", "--no-deps",
        "--no-cache-dir", "-r", str(release / "s8-wheel-requirements.hashes.txt"),
    ]
    report = {
        "model": "SPOT_V4_L0_S8_WATCH_V11_NEW_OFFLINE_INSTALLER_PLAN_V1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "PASS_OFFLINE_INSTALLER_PLAN_ONLY_NO_EXECUTABLE_RELEASE",
        "source_main_git_head": reviewed_git_head,
        "source_overlay_original_review_head": manifest["reviewed_git_head"],
        "active_original_source_release": manifest["source_release"],
        "exact_source_overlay_manifest_sha256": source_hash,
        "candidate_release_id": release_id,
        "candidate_final_release_path": str(release),
        "watch_v11_sha256": expected_watch_sha,
        "wheel_source_directory": str(wheels),
        "wheel_hash_requirements_sha256": lock_hash,
        "wheel_file_count": len(audited_by_name),
        "internal_record_file_hashes": verified["internal_record_hashes_verified"],
        "wheel_sha256_by_filename": {
            item["filename"]: item["sha256"] for item in verified["wheel_files"]
        },
        "future_offline_pip_command_for_separate_review_only": pip_args,
        "runtime_executable_created": False,
        "venv_created": False,
        "pip_executed": False,
        "network_accessed": False,
        "source_release_modified": False,
        "original_bridge_or_web_repointed": False,
        "production_modified": False,
        "orders_created": False,
        "ready_paper_be_live_mutated": False,
        "webanalisa_activated": False,
        "s8_release_gate_satisfied": False,
        "deployment_authorized": False,
        "not_yet_verified": [
            "Independent approval of wheel publishers/platform and exact dependency metadata",
            "Final full runtime source and original 55s Stage owner budget",
            "Fresh final-path venv creation, launcher relocation and native ELF linkage",
            "Kernel/credential/network/AF_UNIX broker original S8 isolation",
            "Web 8877 native v1.0/v1.1 dual-reader-first acceptance",
            "Signed legacy ledger continuity and tested production rollback",
        ],
    }
    output.mkdir(mode=0o700)
    try:
        files = {
            "s8-wheel-requirements.hashes.txt": requirements.encode(),
            "S8_SOURCE_ONLY_INSTALLER_PLAN.json": (
                json.dumps(report, indent=2, sort_keys=True) + "\n"
            ).encode(),
        }
        for name, contents in files.items():
            path = output / name
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "wb") as f:
                f.write(contents)
                f.flush()
                os.fsync(f.fileno())
    except BaseException:
        for name in ("s8-wheel-requirements.hashes.txt", "S8_SOURCE_ONLY_INSTALLER_PLAN.json"):
            (output / name).unlink(missing_ok=True)
        output.rmdir()
        raise
    return report


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("original-installer", "original-installer-sha",
                 "original-lock", "original-lock-sha", "overlay-manifest",
                 "wheels", "git-root", "reviewed-git-head",
                 "expected-watch-sha", "output"):
        p.add_argument("--" + name, required=True)
    a = p.parse_args()
    data = build_plan(
        original_installer=Path(a.original_installer),
        original_installer_sha=a.original_installer_sha,
        original_lock=Path(a.original_lock), original_lock_sha=a.original_lock_sha,
        overlay_manifest=Path(a.overlay_manifest), wheels=Path(a.wheels),
        git_root=Path(a.git_root), reviewed_git_head=a.reviewed_git_head,
        expected_watch_sha=a.expected_watch_sha, output=Path(a.output),
    )
    print(json.dumps({
        "status": data["status"],
        "candidate_id": data["candidate_release_id"],
        "reviewed_wheels": data["wheel_file_count"],
        "venv_created": False,
        "deployment_authorized": False,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
