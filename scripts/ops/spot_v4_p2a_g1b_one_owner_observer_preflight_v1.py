#!/usr/bin/env python3
"""Read-only preflight for a possible future G1B one-owner opt-in.

Never modifies app files, units, environment, timers, scanners or Binance.
No pilot activation; the report is only source/release parity evidence.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
from typing import Any, Mapping

MODEL = "SPOT_V4_P2A_G1B_ONE_OWNER_PREFLIGHT_V1"
APP_CLIENT = "screener_v33/client.py"
APP_OBSERVER = "screener_v33/spot_v4/p2a_g1b_spot_response_telemetry_v1.py"
TARGET_SERVICE = "spot-v4-unified-bs-v1.service"
TARGET_TIMER = "spot-v4-unified-bs-v1.timer"
TARGET_OWNER = "ORIGINAL_UNIFIED_BS"
OBSERVER_FLAG = "SPOT_V4_P2A_G1B_FINAL_RESPONSE_TELEMETRY"
OWNER_FLAG = "SPOT_V4_P2A_G1B_OWNER"


def sha256_content(content: bytes | None) -> str | None:
    return hashlib.sha256(content).hexdigest() if isinstance(content, bytes) else None


def _safe_file(root: Path, relative: str) -> bytes | None:
    path = root / relative
    try:
        if not root.is_dir() or root.is_symlink() or path.is_symlink() or not path.is_file():
            return None
        if not path.resolve().is_relative_to(root.resolve()):
            return None
        if path.stat().st_size > 2_000_000:
            return None
        return path.read_bytes()
    except OSError:
        return None


def _run(argv: list[str], timeout: float = 8) -> str:
    cmd = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    if cmd.returncode:
        raise RuntimeError("READ_ONLY_METADATA_COMMAND_FAILED")
    return cmd.stdout.rstrip()


def _git_source(repo: Path, sha: str, file: str) -> bytes:
    # SHA is supplied internally from Git, validated below before reaching git show.
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("INVALID_GIT_SHA")
    cmd = subprocess.run(
        ["git", "-C", str(repo), "show", sha + ":" + file],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=8, check=False,
    )
    if cmd.returncode or len(cmd.stdout) > 2_000_000:
        raise RuntimeError("SOURCE_UNAVAILABLE")
    return cmd.stdout


def _props(output: str) -> dict[str, str]:
    return dict(line.split("=", 1) for line in output.splitlines() if "=" in line)


def evaluate_preflight(
    *,
    git_sha: str,
    git_client: bytes | None,
    live_client: bytes | None,
    git_observer: bytes | None,
    live_observer: bytes | None,
    service_properties: Mapping[str, str],
    timer_active: bool,
    app_root: str,
    flag_state: str = "UNKNOWN",
) -> dict[str, Any]:
    """Never returns live-enable permission, even when source files align."""
    reasons: list[str] = []
    if not git_sha or len(git_sha) != 40 or any(c not in "0123456789abcdef" for c in git_sha):
        reasons.append("GIT_SHA_INVALID")
    if sha256_content(git_client) is None:
        reasons.append("GIT_CLIENT_UNAVAILABLE")
    if sha256_content(live_client) != sha256_content(git_client):
        reasons.append("APP_CLIENT_NOT_EXACT_GIT")
    if sha256_content(git_observer) is None:
        reasons.append("GIT_OBSERVER_UNAVAILABLE")
    if sha256_content(live_observer) != sha256_content(git_observer):
        reasons.append("APP_OBSERVER_NOT_EXACT_GIT")
    if service_properties.get("Id") != TARGET_SERVICE:
        reasons.append("WRONG_OWNER_SERVICE")
    if not timer_active:
        reasons.append("NATURAL_OWNER_TIMER_NOT_ACTIVE")
    if service_properties.get("User") != "root":
        reasons.append("OWNER_SERVICE_USER_UNEXPECTED")
    if service_properties.get("WorkingDirectory") != app_root:
        reasons.append("OWNER_SERVICE_ROOT_UNEXPECTED")
    cmd = service_properties.get("ExecStart", "")
    if app_root not in cmd or "spot_v4_strategy_matrix_shadow_v1.py" not in cmd:
        reasons.append("OWNER_EXECUTABLE_NOT_VERIFIED")
    if flag_state == "ON":
        reasons.append("EXISTING_OPTIN_ALREADY_ON_UNRECONCILED")
    elif flag_state not in ("OFF", "UNKNOWN"):
        reasons.append("UNKNOWN_OPTIN_FLAG_STATE")
    if flag_state == "UNKNOWN":
        reasons.append("OWNER_ENVFILE_OPTIN_NOT_EXHAUSTIVELY_VERIFIED")
    return {
        "model": MODEL,
        "audit_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "git_main_sha": git_sha,
        "owner": TARGET_OWNER,
        "service": TARGET_SERVICE,
        "client_git_sha256": sha256_content(git_client),
        "client_app_sha256": sha256_content(live_client),
        "observer_git_sha256": sha256_content(git_observer),
        "observer_app_sha256": sha256_content(live_observer),
        "unit_active_state": service_properties.get("ActiveState", "UNKNOWN"),
        "natural_timer_active": bool(timer_active),
        "optin_flag_state": flag_state,
        "preflight_status": "HOLD_EXACT_SOURCE_AND_OWNER_GATES" if reasons else "SOURCE_PARITY_ONLY_NEEDS_SEPARATE_APPROVAL",
        "blockers": reasons,
        "can_activate_optin_now": False,
        "production_enforcement_installed": False,
        "new_binance_requests": 0,
        "new_public_ip": False,
        "four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "scope_note": "READ_ONLY_NO_AUTO_DEPLOY_NO_ENV_CHANGE_IP_WEIGHT_IS_GLOBAL",
    }


def run(repo: Path, app: Path) -> dict[str, Any]:
    sha = _run(["git", "-C", str(repo), "rev-parse", "origin/main"])
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("INVALID_REMOTE_MAIN_SHA")
    props = _props(_run(["systemctl", "show", TARGET_SERVICE, "-p",
                         "Id", "-p", "ActiveState", "-p", "User",
                         "-p", "WorkingDirectory", "-p", "ExecStart"]))
    timer = _run(["systemctl", "is-active", TARGET_TIMER]) == "active"
    # systemctl show environment is not the whole EnvironmentFile content.
    # Never read/echo secrets from /etc or app .env. Unknown => HOLD.
    return evaluate_preflight(
        git_sha=sha, git_client=_git_source(repo, sha, APP_CLIENT),
        live_client=_safe_file(app, APP_CLIENT),
        git_observer=_git_source(repo, sha, APP_OBSERVER),
        live_observer=_safe_file(app, APP_OBSERVER),
        service_properties=props, timer_active=timer,
        app_root=str(app), flag_state="UNKNOWN",
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="P2-A G1B read-only natural-owner preflight")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--app-root", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args()
    try:
        result = run(args.repo_root, args.app_root)
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        result = {
            "model": MODEL, "preflight_status": "HOLD_AUDIT_FAILED",
            "error_class": type(exc).__name__, "can_activate_optin_now": False,
            "production_enforcement_installed": False,
            "new_binance_requests": 0, "four_coin_pilot_authorized": False,
            "decision_authority": "NONE",
            "ready_mutation": False, "paper_mutation": False,
            "be_mutation": False, "live_order_change": False,
        }
    if args.receipt is not None:
        if args.receipt.exists() or args.receipt.is_symlink():
            raise SystemExit("RECEIPT_EXISTS_FAIL_CLOSED")
        parent = args.receipt.parent
        if not parent.is_dir() or parent.is_symlink():
            raise SystemExit("RECEIPT_PARENT_UNTRUSTED")
        mode = parent.stat().st_mode
        if mode & 0o002:
            raise SystemExit("RECEIPT_PARENT_WORLD_WRITABLE")
        fd = os.open(args.receipt, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(result, fh, sort_keys=True, indent=2)
            fh.write("\n")
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
