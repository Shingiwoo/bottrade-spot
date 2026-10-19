#!/usr/bin/env python3
"""Prepare ONLY an offline, pinned original-BS G1B source overlay.

This stage tool CANNOT write to the original app/service/Web, cannot deploy,
cannot enable canary and sends no Binance requests. The original runtime source
is authoritative for this overlay, NOT wholesale current Git client content.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
from typing import Any

MODEL = "SPOT_V4_P2A_G1B_ORIGINAL_SOURCE_OVERLAY_STAGE_V1"
PINNED_ACTIVE_ORIGINAL_SHA256 = "bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163"
PINNED_GIT_OBSERVER_SHA256 = "1a8cc5ab2cbf2be810834cb0b085408204be96f40ca02a6e2609e564f88b492f"
REL_CLIENT = "screener_v33/client.py"
REL_OBSERVER = "screener_v33/spot_v4/p2a_g1b_spot_response_telemetry_v1.py"
HUNK = (
    b'        if response.status_code in (418, 429):\n'
    b'            retry_after = response.headers.get("Retry-After", "unknown")\n'
)
INJECTION = (
    b'        # G1B opt-in final response metadata; original request count unchanged.\n'
    b'        import os\n'
    b'        if os.environ.get("SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY") == "1":\n'
    b'            try:\n'
    b'                from .spot_v4.p2a_g1b_spot_response_telemetry_v1 import observe_final_response\n'
    b'                observe_final_response(path=path, status=response.status_code,\n'
    b'                                       headers=response.headers)\n'
    b'            except Exception:\n'
    b'                pass  # Observation failure must not affect original data client.\n'
)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def minimal_injection(original: bytes) -> bytes:
    """Pure deterministic insertion, no runtime network, no owner activation."""
    if original.count(HUNK) != 1:
        raise ValueError("AMBIGUOUS_ORIGINAL_CLIENT_HUNK")
    if b"SPOT_V4_S8_TRUSTED_CODE_ROOT" in original:
        raise ValueError("S8_SOURCE_PRESENT_UNEXPECTED")
    if b"SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY" in original:
        raise ValueError("OBSERVER_ALREADY_PRESENT")
    patched = original.replace(HUNK, INJECTION + HUNK, 1)
    # Strictly verify that the original bytes are recovered exactly when
    # the one injected advisory stanza is removed.
    if patched.replace(INJECTION, b"", 1) != original:
        raise ValueError("OVERLAY_NOT_MINIMAL")
    if patched.count(b"SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY") != 1:
        raise ValueError("OVERLAY_DUPLICATED")
    if b"SPOT_V4_S8_TRUSTED_CODE_ROOT" in patched:
        raise ValueError("S8_BRIDGING_NOT_ALLOWED")
    compile(patched, "<original-g1b-client-overlay>", "exec")
    return patched


def build_overlay(original: bytes, observer: bytes) -> tuple[bytes, bytes]:
    if digest(original) != PINNED_ACTIVE_ORIGINAL_SHA256:
        raise ValueError("ORIGINAL_ACTIVE_CLIENT_HASH_DRIFT")
    if digest(observer) != PINNED_GIT_OBSERVER_SHA256:
        raise ValueError("OBSERVER_GIT_HASH_DRIFT")
    patched = minimal_injection(original)
    compile(observer, "<original-g1b-observer>", "exec")
    return patched, observer


def _read_regular_file(root: Path, relative: str) -> bytes:
    if not root.is_dir() or root.is_symlink():
        raise ValueError("UNTRUSTED_SOURCE_ROOT")
    f = root / relative
    if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(root.resolve()):
        raise ValueError("SOURCE_FILE_NOT_REGULAR")
    if f.stat().st_size > 2_000_000:
        raise ValueError("SOURCE_OVERSIZED")
    return f.read_bytes()


def _read_pinned_git(repo: Path, sha: str, relative: str) -> bytes:
    if not repo.is_dir() or repo.is_symlink() or len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("GIT_SOURCE_NOT_PINNED")
    r = subprocess.run(
        ["git", "-C", str(repo), "show", sha + ":" + relative],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=8, check=False,
    )
    if r.returncode or len(r.stdout) > 2_000_000:
        raise ValueError("GIT_BLOB_NOT_VERIFIED")
    return r.stdout


def _safe_stage_target(stage: Path) -> None:
    # Fixed protected receipt-root namespace: no app, service or Web path.
    required = Path("/mnt/spot/research/ops_audit_receipts/root/staging").resolve()
    if stage.parent.resolve() != required or not stage.name.startswith("p2a_g1b_orig_overlay_"):
        raise ValueError("STAGE_OUTSIDE_PROTECTED_RECEIPT_NAMESPACE")
    if stage.exists() or stage.is_symlink() or not stage.parent.is_dir() or stage.parent.is_symlink():
        raise ValueError("STAGE_TARGET_EXISTS_OR_UNTRUSTED")
    if stage.parent.stat().st_mode & 0o022:
        raise ValueError("STAGE_PARENT_WRITABLE_BY_OTHER_USERS")


def stage(
    *,
    original_app: Path,
    git_repo: Path,
    git_sha: str,
    dest: Path,
) -> dict[str, Any]:
    original = _read_regular_file(original_app, REL_CLIENT)
    observer = _read_pinned_git(git_repo, git_sha, REL_OBSERVER)
    patched, raw_observer = build_overlay(original, observer)
    _safe_stage_target(dest)
    # No candidate may be installed to the active original app by this tool.
    os.mkdir(dest, mode=0o700)
    for name, data in ((REL_CLIENT, patched), (REL_OBSERVER, raw_observer)):
        p = dest / name
        p.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
    manifest = {
        "model": MODEL, "generated_utc": datetime.now(timezone.utc).isoformat(),
        "pinned_git_sha": git_sha,
        "original_live_client_sha256": digest(original),
        "original_overlay_client_sha256": digest(patched),
        "git_observer_sha256": digest(raw_observer),
        "exact_minimal_reversible_hunk": True,
        "original_code_else_unchanged": True,
        "original_s8_path_imported": False,
        "stage_is_complete_deployment": False,
        "staging_only": True,
        "original_live_app_modified": False,
        "new_ip": False, "new_binance_requests": 0,
        "one_owner_canary_activated": False,
        "four_coin_pilot_authorized": False,
        "production_enforcement_installed": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "rollout_gate": "HOLD_FULL_ORIGINAL_APP_DEPENDENCY_SOURCE_AND_OWNER_BOUNDARIES",
    }
    manifest_path = dest / "manifest.json"
    fd = os.open(manifest_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")
    return manifest


def main() -> int:
    p = argparse.ArgumentParser(description="offline pinned source overlay, never deployment")
    p.add_argument("--original-app", type=Path, required=True)
    p.add_argument("--git-repo", type=Path, required=True)
    p.add_argument("--pinned-git-sha", required=True)
    p.add_argument("--stage-dir", type=Path, required=True)
    args = p.parse_args()
    try:
        result = stage(
            original_app=args.original_app, git_repo=args.git_repo,
            git_sha=args.pinned_git_sha, dest=args.stage_dir,
        )
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({
            "model": MODEL, "status": "HOLD_STAGE_REJECTED",
            "reason_class": type(exc).__name__,
            "one_owner_canary_activated": False,
            "four_coin_pilot_authorized": False,
            "new_binance_requests": 0,
        }, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
