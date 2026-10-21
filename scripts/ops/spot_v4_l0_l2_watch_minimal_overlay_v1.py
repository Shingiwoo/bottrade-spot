"""Build a root-protected NON-EXECUTABLE L2 WATCH source overlay, not a release.

Original immutable Stage owner unchanged. No Python venv, bridge, cutover,
scheduler, order or original research file is created or modified.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess

from spot_v4_l0_l2_watch_dependency_closure_audit_v1 import (
    ENTRY, NATIVE, _regular_file, _import_targets, closure,
)
from spot_v4_l2_watch_v11_runtime_preflight_v1 import (
    HEX, _active_bridge_attestation, _static_stage_schema,
)

ALLOWED_PARENT = Path("/mnt/spot/research/ops_audit_receipts/root/staging")
SCHEMA_VERSION = "1.0.0"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _validate_destination(destination: Path, parent: Path) -> None:
    # Explicit exact parent, never a mutable runtime path, no symlink ancestor.
    if parent != ALLOWED_PARENT or destination.parent != parent:
        raise ValueError("DESTINATION_MUST_BE_ISOLATED_PROTECTED_STAGING")
    if not destination.name.startswith("l2-watch-v11-overlay-") or "/" in destination.name:
        raise ValueError("DESTINATION_NAME_DENIED")
    for folder in (
        Path("/mnt"), Path("/mnt/spot"), Path("/mnt/spot/research"),
        Path("/mnt/spot/research/ops_audit_receipts"),
        Path("/mnt/spot/research/ops_audit_receipts/root"), parent
    ):
        metadata = folder.lstat()
        if (not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != 0
            or metadata.st_mode & 0o022):
            raise ValueError("UNTRUSTED_STAGING_ANCESTOR")
    if destination.exists() or destination.is_symlink():
        raise ValueError("DESTINATION_ALREADY_EXISTS_NO_OVERWRITE")


def _legacy_and_future_function_deltas(old: bytes, new: bytes) -> bool:
    old_tree, new_tree = ast.parse(old), ast.parse(new)
    original_imports, old_dynamic = _import_targets(old_tree, NATIVE)
    future_imports, new_dynamic = _import_targets(new_tree, NATIVE)
    if (old_dynamic or new_dynamic
        or future_imports - original_imports != {"re"}
        or original_imports - future_imports):
        return False
    def members(tree):
        return {
            n.name: ast.dump(n, include_attributes=False)
            for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
    original, future = members(old_tree), members(new_tree)
    return (
        set(future) - set(original) == {"_verified_source_geometry_reason"}
        and not set(original) - set(future)
        and {k for k in original if original[k] != future[k]} ==
        {"build_native_pattern_lane_watch_source_v1"}
    )


def prepare(*, bridge: Path, releases: Path, git_root: Path, destination: Path,
            expected_bridge_sha: str, expected_git_head: str,
            expected_watch_sha: str) -> dict:
    if (not HEX.fullmatch(expected_bridge_sha)
        or not HEX.fullmatch(expected_watch_sha)
        or re.fullmatch(r"[0-9a-f]{40}", expected_git_head) is None):
        raise ValueError("REVIEWED_SOURCE_SHA_OR_COMMIT_INVALID")
    _validate_destination(destination, destination.parent)
    bridge_info = _active_bridge_attestation(bridge, releases)
    if (bridge_info.get("source_owner_verified") is not True
        or bridge_info.get("bridge_sha256") != expected_bridge_sha):
        raise ValueError("ACTIVE_BRIDGE_IMMUTABLE_PINS_NOT_VERIFIED")
    reviewed = subprocess.run(
        ["git", "-C", str(git_root), "rev-parse", "HEAD"],
        capture_output=True, text=True, timeout=8, check=False,
    )
    if reviewed.returncode != 0 or reviewed.stdout.strip() != expected_git_head:
        raise ValueError("GIT_HEAD_PIN_NOT_EXACT")
    original = releases / bridge_info["release_id"] / "app"
    original_closure = closure(original)
    if original_closure["dynamic_import_modules"]:
        raise ValueError("DYNAMIC_DEPENDENCY_NOT_CLOSED")
    if NATIVE not in original_closure["files"] or ENTRY not in original_closure["files"]:
        raise ValueError("STAGE_ENTRY_OR_WATCH_NOT_IN_CLOSURE")
    if _static_stage_schema(original / NATIVE) != "1.0.0":
        raise ValueError("NOT_ORIGINAL_STAGE_WATCH_V10")
    if _static_stage_schema(git_root / NATIVE) != "1.1.0":
        raise ValueError("NOT_REVIEWED_WATCH_V11")
    new_code = _regular_file(git_root, NATIVE)
    if _sha(new_code) != expected_watch_sha:
        raise ValueError("REVIEWED_WATCH_SOURCE_HASH_DIFFERENT")
    old_code = _regular_file(original, NATIVE)
    if not _legacy_and_future_function_deltas(old_code, new_code):
        raise ValueError("UNEXPECTED_WATCH_FUNCTION_DELTA")
    pinned_files = sorted(original_closure["files"])
    # Never copy entire Git HEAD, modified market code, or the live venv.
    destination.mkdir(mode=0o700)
    try:
        for relative in pinned_files:
            source_code = new_code if relative == NATIVE else _regular_file(original, relative)
            f = destination / relative
            f.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            f.write_bytes(source_code)
            f.chmod(0o600)
        candidate = closure(destination)
        if set(candidate["files"]) != set(original_closure["files"]):
            raise ValueError("CANDIDATE_IMPORT_MODULE_CLOSURE_CHANGED")
        if candidate["dynamic_import_modules"]:
            raise ValueError("CANDIDATE_DYNAMIC_IMPORTS_NOT_ACCEPTED")
        changed = [
            k for k in pinned_files
            if candidate["files"][k] != original_closure["files"][k]
        ]
        if changed != [NATIVE]:
            raise ValueError("CANDIDATE_HAS_UNEXPECTED_SOURCE_CHANGE")
        if candidate["files"][NATIVE] != expected_watch_sha:
            raise ValueError("CANDIDATE_WATCH_SHA_INVALID")
        data = {
            "model": "SPOT_V4_L0_L2_MINIMAL_WATCH_V11_INERT_SOURCE_OVERLAY_V1",
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "result": "PASS_ISOLATED_SOURCE_OVERLAY_ONLY",
            "source_release": bridge_info["release_id"],
            "source_bridge_sha256": expected_bridge_sha,
            "reviewed_git_head": expected_git_head,
            "original_local_dependency_file_count": len(pinned_files),
            "overlay_local_dependency_file_count": len(candidate["files"]),
            "intentional_changed_paths": changed,
            "local_dependency_manifest": candidate["files"],
            "original_module_manifest": original_closure["files"],
            "no_venv": True,
            "no_new_immutable_executable_release": True,
            "no_service_or_bridge_mutation": True,
            "ready_paper_be_live_mutation": False,
            "deployment_authorized": False,
            "rollback_not_needed_for_inert_overlay": True,
            "s8_release_accepted": False,
        }
        manifest = destination / "SOURCE_ONLY_MANIFEST.json"
        manifest.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
        manifest.chmod(0o600)
        return data
    except BaseException:
        # Only newly created, source-only isolated path can be cleaned up;
        # never touch any original immutable release or other state.
        shutil.rmtree(destination)
        raise


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("bridge", "releases", "git-root", "destination",
                "expected-bridge-sha", "expected-git-head", "expected-watch-sha"):
        p.add_argument("--" + arg, required=True)
    a = p.parse_args()
    result = prepare(
        bridge=Path(a.bridge), releases=Path(a.releases), git_root=Path(a.git_root),
        destination=Path(a.destination), expected_bridge_sha=a.expected_bridge_sha,
        expected_git_head=a.expected_git_head,
        expected_watch_sha=a.expected_watch_sha,
    )
    print(json.dumps({
        "result": result["result"],
        "count": result["overlay_local_dependency_file_count"],
        "changed_paths": result["intentional_changed_paths"],
        "deployment_authorized": False,
        "no_venv": True,
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
