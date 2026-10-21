"""Offline L0/S8 review: one-file immutable native WATCH v1.1 candidate delta.

Does not create or activate a release, start processes, send traffic, import
writer code, change ledgers, or grant S8/release/trading authorization.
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
import stat
from typing import Any

from spot_v4_l2_watch_v11_runtime_preflight_v1 import (
    ACTIVE_STAGE_REL,
    HEX,
    _active_bridge_attestation,
    _static_stage_schema,
)

BRIDGE_SOURCE_REL = "screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py"
WEB_SOURCE_REL = "spot_v4_web/native_watch_read_model.py"
EXPECTED_FIVE = frozenset({
    ACTIVE_STAGE_REL,
    "scripts/spot_v4_unified_opportunity_v1.py",
    "screener_v33/spot_v4/unified_opportunity_v1.py",
    "screener_v33/spot_v4/native_watch_ledger_rotation_v1.py",
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
})


def _sha_regular(path: Path) -> str:
    st = path.lstat()
    if (not stat.S_ISREG(st.st_mode) or st.st_size <= 0 or
        st.st_size > 1_000_000 or st.st_mode & 0o022):
        raise ValueError("UNTRUSTED_FILE_FOR_SOURCE_GATE")
    with path.open("rb") as f:
        body = f.read(1_000_001)
    if len(body) != st.st_size:
        raise ValueError("FILE_CHANGED_DURING_SOURCE_GATE")
    return hashlib.sha256(body).hexdigest()


def _functions(path: Path) -> dict[str, str]:
    tree = ast.parse(path.read_bytes(), filename=str(path))
    return {
        entry.name: ast.dump(entry, include_attributes=False)
        for entry in tree.body if isinstance(entry, (ast.FunctionDef, ast.AsyncFunctionDef))
    }


def check(
    *, bridge_path: Path,
    active_release_root: Path,
    git_source_root: Path,
    expected_bridge_sha: str,
    expected_stage_v11_sha: str,
    expected_web_dual_sha: str,
) -> dict[str, Any]:
    if any(HEX.fullmatch(x) is None for x in (
        expected_bridge_sha, expected_stage_v11_sha, expected_web_dual_sha
    )):
        raise ValueError("REVIEWED_HASH_PIN_REQUIRED")
    bridge = _active_bridge_attestation(bridge_path, active_release_root)
    result: dict[str, Any] = {
        "model": "SPOT_V4_L2_WATCH_V11_SINGLE_DELTA_IMMUTABLE_REVIEW_V1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": "HOLD_SINGLE_DELTA_SOURCE_NOT_ATTESTED",
        "bridge_status": bridge["status"],
        "bridge_sha256": bridge.get("bridge_sha256"),
        "active_release_id": bridge.get("release_id"),
        "original_pins": {},
        "expected_source_delta_paths": [ACTIVE_STAGE_REL],
        "approved_stage_schema": "1.1.0",
        "deployment_authorized": False,
        "s8_release_approved": False,
        "writer_executed": False,
        "market_requests": 0,
        "order_created": False,
        "runtime_changed": False,
        "webanalisa_changed": False,
    }
    if bridge.get("source_owner_verified") is not True:
        return result
    if bridge.get("bridge_sha256") != expected_bridge_sha:
        result["status"] = "HOLD_ACTIVE_BRIDGE_SOURCE_HASH_MISMATCH"
        return result
    # Read the existing immutable pins, already verified by the original bridge.
    tree = ast.parse(bridge_path.read_bytes())
    pin_nodes = [
        n.value for n in tree.body
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "PINS" for t in n.targets)
    ]
    if len(pin_nodes) != 1:
        result["status"] = "HOLD_BRIDGE_PIN_SET_INVALID"
        return result
    pins = ast.literal_eval(pin_nodes[0])
    if set(pins) != EXPECTED_FIVE:
        result["status"] = "HOLD_BRIDGE_RELEASE_FIVE_PIN_SCOPE_DRIFT"
        return result

    release_stage = Path(bridge["active_stage_source"])
    active_app = release_stage.parents[2]
    if _static_stage_schema(release_stage) != "1.0.0":
        result["status"] = "HOLD_ACTIVE_STAGE_NOT_V10"
        return result
    git_stage = git_source_root / ACTIVE_STAGE_REL
    git_web = git_source_root / WEB_SOURCE_REL
    try:
        if (_sha_regular(git_stage) != expected_stage_v11_sha or
            _sha_regular(git_web) != expected_web_dual_sha or
            _static_stage_schema(git_stage) != "1.1.0"):
            result["status"] = "HOLD_CANDIDATE_GIT_STAGE_OR_WEB_SOURCE_MISMATCH"
            return result
        changed: list[str] = []
        for rel in sorted(EXPECTED_FIVE):
            old_sha = pins[rel]
            active_sha = _sha_regular(active_app / rel)
            git_sha = _sha_regular(git_source_root / rel)
            result["original_pins"][rel] = {
                "active_sha256": active_sha,
                "candidate_sha256": git_sha,
                "bridge_pin_matches": active_sha == old_sha,
            }
            if active_sha != old_sha:
                result["status"] = "HOLD_ACTIVE_RELEASE_SOURCE_TAMPERED"
                return result
            if git_sha != old_sha:
                changed.append(rel)
        result["changed_pinned_files"] = changed
        if changed != [ACTIVE_STAGE_REL]:
            result["status"] = "HOLD_MORE_THAN_ONE_PINNED_SOURCE_CHANGED"
            return result
        original = _functions(release_stage)
        future = _functions(git_stage)
        if (set(future) - set(original) != {"_verified_source_geometry_reason"}
            or set(original) - set(future)
            or {k for k in original if original[k] != future[k]}
               != {"build_native_pattern_lane_watch_source_v1"}):
            result["status"] = "HOLD_UNEXPECTED_NATIVE_BUILDER_FUNCTION_DELTA"
            return result
    except (OSError, SyntaxError, ValueError, KeyError, TypeError):
        result["status"] = "HOLD_SOURCE_ACCESS_OR_AST_VERIFICATION_FAILED"
        return result

    result["candidate_stage_sha256"] = expected_stage_v11_sha
    result["candidate_web_reader_sha256"] = expected_web_dual_sha
    result["status"] = "PASS_ONE_PINNED_STAGE_BUILDER_DELTA_REVIEW_ONLY"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "bridge-path", "active-release-root", "git-source-root",
        "expected-bridge-sha", "expected-stage-v11-sha", "expected-web-dual-sha",
        "output"
    ):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    report = check(
        bridge_path=Path(args.bridge_path),
        active_release_root=Path(args.active_release_root),
        git_source_root=Path(args.git_source_root),
        expected_bridge_sha=args.expected_bridge_sha,
        expected_stage_v11_sha=args.expected_stage_v11_sha,
        expected_web_dual_sha=args.expected_web_dual_sha,
    )
    output = Path(args.output)
    if not output.parent.is_dir() or output.is_symlink():
        parser.error("OUTPUT_PARENT_REQUIRED_OR_SYMLINK_FORBIDDEN")
    fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        output.unlink(missing_ok=True)
        raise
    print(json.dumps({
        "result": report["status"],
        "changed_pinned_files": report.get("changed_pinned_files", []),
        "s8_release_approved": False,
        "deployment_authorized": False,
    }))
    return 0 if report["status"] == "PASS_ONE_PINNED_STAGE_BUILDER_DELTA_REVIEW_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
