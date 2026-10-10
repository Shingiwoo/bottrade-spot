#!/usr/bin/env python3
"""S8R-4 exact Git SHA preflight, strictly read-only and never a cutover runner.

Never starts/stops services, overlays source, reads keys into logs, writes state,
replays Signal Dev, or authorizes LIVE / PAPER orders. BLOCKED is intentional.
"""
from __future__ import annotations

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any

MERGED_S8_SHA = "0e964f822a0e43780b243b5b06d51778a0139f5d"
RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
REPO_ROOT = Path("/home/bottrade-spot-sync")
MODULES = (
    "screener_v33/spot_v4/sonar_generation_request_v1.py",
    "screener_v33/spot_v4/unified_generation_requalification_v1.py",
    "screener_v33/spot_v4/final_entry_policy_research_v1.py",
    "screener_v33/spot_v4/final_qualification_research_v1.py",
    "screener_v33/spot_v4/final_target_exit_plan_research_v1.py",
    "screener_v33/spot_v4/canonical_bs_plan_ready_v1.py",
    "screener_v33/spot_v4/fast_strength_first_admission_v1.py",
    "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
    "scripts/spot_v4_sonar_generation_request_v1.py",
    "scripts/spot_v4_unified_generation_requalification_v1.py",
)
SERVICES = (
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)
TIMERS = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
)
# Expected effective paper safety MUST be resolved from units/env files with
# root-authorized access. Unknown, inaccessible, or unresolved is not PASS.
EXPECTED_ENV = {
    "SPOT_V4_FAST_STRENGTH_FIRST_MODE": "PAPER_ENFORCE",
    "SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE": "true",
    "SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING": "true",
    "SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS": "120",
    "PYTHONPATH": str(RUNTIME_ROOT / "app"),
    # These are only aggregate HINT keys. The selected two service
    # entrypoints do not consume legacy PAPER_TRADING / LIVE_TRADING /
    # BLOCK_LIVE_ORDER directly. Per-service root attestation and a distinct
    # full order-capability proof are separate mandatory blockers.
}

def _run(*argv: str) -> tuple[bool, str]:
    try:
        p = subprocess.run(argv, text=True, stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL, timeout=12, check=False)
        return p.returncode == 0, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return False, ""

def _parity(repo: Path, app: Path, sha: str) -> dict[str, str]:
    result = {}
    for item in MODULES:
        ok, expected = _run("git", "-C", str(repo), "rev-parse", f"{sha}:{item}")
        path = app / item
        if not ok or not re.fullmatch("[a-f0-9]{40}", expected):
            result[item] = "EXPECTED_GIT_BLOB_UNAVAILABLE"
        elif not path.is_file():
            result[item] = "RUNTIME_NOT_PRESENT_OR_INACCESSIBLE"
        elif not os.access(path, os.R_OK):
            result[item] = "RUNTIME_NOT_READABLE"
        else:
            ok2, actual = _run("git", "-C", str(repo), "hash-object", str(path))
            result[item] = ("MATCH" if ok2 and expected == actual
                            else "MISMATCH_OR_UNVERIFIABLE")
    return result

def _unit_metadata(unit: str, *, read_text: bool = False) -> tuple[dict[str, Any], str]:
    ok, data = _run("systemctl", "show", unit, "-p", "LoadState", "-p",
                    "ActiveState", "-p", "WorkingDirectory", "-p", "User")
    fields = dict(line.split("=", 1) for line in data.splitlines() if "=" in line)
    meta = {
        "readable": ok, "loaded": fields.get("LoadState") == "loaded",
        "active": fields.get("ActiveState") == "active",
        "workdir_matches": fields.get("WorkingDirectory") == str(RUNTIME_ROOT / "app")
        if unit.endswith(".service") else None,
        "user_is_root": fields.get("User") == "root" if unit.endswith(".service") else None,
    }
    if not read_text:
        return meta, ""
    ok2, text = _run("systemctl", "cat", unit)
    return meta, text if ok2 else ""

def _effective_config(services: tuple[str, ...] = SERVICES) -> dict[str, str]:
    """Inspect only whitelisted keys; never return, print or persist raw env."""
    bindings: dict[str, str] = {}
    unreadable = False
    for unit in services:
        _, config = _unit_metadata(unit, read_text=True)
        if not config:
            unreadable = True
            continue
        for raw in config.splitlines():
            stripped = raw.strip()
            if stripped.startswith("EnvironmentFile="):
                location = stripped.partition("=")[2].strip().lstrip("-").strip('"').strip("'")
                path = Path(location)
                if not path.is_file() or not os.access(path, os.R_OK):
                    unreadable = True
                    continue
                try:
                    lines = path.read_text(encoding="utf-8").splitlines()
                except (OSError, UnicodeError):
                    unreadable = True
                    continue
                for line in lines:
                    entry = line.strip()
                    if entry.startswith("export "):
                        entry = entry[7:]
                    if entry.startswith("#") or "=" not in entry:
                        continue
                    key, _, value = entry.partition("=")
                    key = key.strip()
                    if key in EXPECTED_ENV:
                        bindings[key] = value.strip().strip('"').strip("'")
            elif stripped.startswith("Environment="):
                # Not an arbitrary shell evaluator. Inline unsupported quoting is
                # unverified, not guessed; never disclose raw environment.
                inline = stripped.partition("=")[2].strip().strip('"').strip("'")
                if "=" in inline:
                    key, _, value = inline.partition("=")
                    if key in EXPECTED_ENV:
                        bindings[key] = value.strip().strip('"').strip("'")
    evaluated = {}
    for key, expected in EXPECTED_ENV.items():
        value = bindings.get(key)
        evaluated[key] = ("MATCH" if value is not None and value.lower() == expected.lower()
                          else "UNVERIFIED_OR_MISMATCH")
    if unreadable:
        evaluated["_environment_files_complete"] = "UNVERIFIED_ACCESS"
    else:
        evaluated["_environment_files_complete"] = "READABLE"
    return evaluated

# S8-1: Git exact-source inventory for an OFFLINE extracted candidate only.
# It is not an ACL, interpreter, sidecar, or deploy/merge attestation.
_RELEASE_GIT_ROOTS = ("scripts", "screener_v33")


def inspect_offline_release_source(
    repo: Path, app: Path, sha: str,
) -> dict[str, Any]:
    """Read-only byte parity of *every* tracked source, not just 10 modules.

    Reject Git symlinks/submodules, extracted symlinks, code-file extras and
    unexpected modes; never use/execute/import candidate code. The candidate
    can be nonroot-writable: that is **NOT** a trusted root-owned release.
    """
    result: dict[str, Any] = {
        "model": "S8_OFFLINE_SOURCE_TREE_GIT_PARITY_V1",
        "source_sha": sha,
        "source_root_count": len(_RELEASE_GIT_ROOTS),
        "tracked_files": 0,
        "git_blob_match": 0,
        "git_blob_mismatch": 0,
        "unsafe_git_entries": 0,
        "unexpected_import_targets": 0,
        "missing_or_unreadable": 0,
        "git_executable_mode_mismatch": 0,
        "staging_group_or_other_writable_files": 0,
        "source_parity_pass": False,
        "root_ownership_or_acl_attested": False,
        "interpreter_and_site_packages_attested": False,
        "external_micro_sonar_attested": False,
        "activation_or_deployment_authorized": False,
        "sample_failures": [],
    }
    def fail(reason: str) -> None:
        if len(result["sample_failures"]) < 12:
            result["sample_failures"].append(reason)

    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        fail("INVALID_EXACT_SHA")
        return result
    if not app.is_dir() or app.is_symlink():
        fail("SOURCE_APP_ROOT_MISSING_OR_SYMLINK")
        return result
    if any(x.is_symlink() for x in app.parents):
        fail("SOURCE_ROOT_ANCESTOR_SYMLINK")
        return result
    ok, data = _run("git", "-C", str(repo), "ls-tree", "-r", "-z",
                    sha, "--", *_RELEASE_GIT_ROOTS)
    if not ok or not data:
        fail("GIT_EXACT_TREE_UNAVAILABLE")
        return result
    expected_paths: set[str] = set()
    for entry in data.split("\0"):
        if not entry:
            continue
        try:
            meta, rel = entry.split("\t", 1)
            mode, kind, blob = meta.split(" ")
        except ValueError:
            result["unsafe_git_entries"] += 1
            fail("INVALID_GIT_TREE_RECORD")
            continue
        parts = Path(rel).parts
        if not (len(parts) > 1 and parts[0] in _RELEASE_GIT_ROOTS
                and ".." not in parts and "." not in parts
                and not Path(rel).is_absolute()
                and re.fullmatch(r"[a-f0-9]{40}", blob)):
            result["unsafe_git_entries"] += 1
            fail("INVALID_GIT_SOURCE_PATH")
            continue
        expected_paths.add(rel)
        result["tracked_files"] += 1
        if mode not in ("100644", "100755") or kind != "blob":
            result["unsafe_git_entries"] += 1
            fail("UNSAFE_GIT_MODE:" + rel)
            continue
        source = app / rel
        if source.is_symlink() or any(x.is_symlink() for x in source.parents if x != app):
            result["unsafe_git_entries"] += 1
            fail("SYMLINK_IN_EXTRACTED_SOURCE:" + rel)
            continue
        if not source.is_file() or not os.access(source, os.R_OK):
            result["missing_or_unreadable"] += 1
            fail("SOURCE_MISSING_OR_UNREADABLE:" + rel)
            continue
        # Git tracks only the executable bit, NOT group ownership, umask,
        # default ACL, or full POSIX mode. Source parity checks executable
        # bit consistency, and separately inventories unsafe staging writes;
        # positive byte parity never attests root ownership/ACL.
        actual_mode = source.stat().st_mode & 0o777
        if bool(actual_mode & 0o111) != (mode == "100755"):
            result["git_executable_mode_mismatch"] += 1
            fail("GIT_EXECUTABLE_BIT_MISMATCH:" + rel)
            continue
        if actual_mode & 0o022:
            result["staging_group_or_other_writable_files"] += 1
        ok, actual = _run("git", "-C", str(repo), "hash-object", "--no-filters", str(source))
        if ok and actual == blob:
            result["git_blob_match"] += 1
        else:
            result["git_blob_mismatch"] += 1
            fail("SOURCE_BLOB_MISMATCH:" + rel)
    for rel_root in _RELEASE_GIT_ROOTS:
        directory = app / rel_root
        if not directory.is_dir() or directory.is_symlink():
            result["missing_or_unreadable"] += 1
            fail("SOURCE_ROOT_MISSING:" + rel_root)
            continue
        for candidate in directory.rglob("*"):
            if candidate.is_symlink():
                result["unexpected_import_targets"] += 1
                fail("EXTRA_SYMLINK:" + str(candidate.relative_to(app)))
            elif candidate.is_file():
                rel = candidate.relative_to(app).as_posix()
                if rel not in expected_paths:
                    result["unexpected_import_targets"] += 1
                    fail("UNTRACKED_SOURCE_OR_DATA:" + rel)
    result["source_parity_pass"] = (
        result["tracked_files"] > 0
        and result["tracked_files"] == result["git_blob_match"]
        and all(not result[k] for k in (
            "git_blob_mismatch", "unsafe_git_entries", "unexpected_import_targets",
            "git_executable_mode_mismatch", "missing_or_unreadable"))
    )
    # Positive parity alone NEVER authorizes root execution or a rollout.
    return result


def inspect(repo: Path = REPO_ROOT, runtime: Path = RUNTIME_ROOT) -> dict[str, Any]:
    ok, kind = _run("git", "-C", str(repo), "cat-file", "-t", MERGED_S8_SHA)
    parity = _parity(repo, runtime / "app", MERGED_S8_SHA)
    units = {}
    for unit in (*SERVICES, *TIMERS):
        meta, _ = _unit_metadata(unit)
        units[unit] = meta
    config = _effective_config()
    backup_root = Path("/mnt/spot/ext/tmp")
    try:
        free_gib = round(shutil.disk_usage(backup_root).free / (1024 ** 3), 2)
    except OSError:
        free_gib = None
    guard_path = Path("/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh")
    try:
        old_guard_present = "S8_CUTOVER_BLOCKED" in guard_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        old_guard_present = False
    runtime_sha_file = runtime / "SOURCE_GIT_SHA"
    try:
        active_sha = runtime_sha_file.read_text().strip()
    except OSError:
        active_sha = None
    request_file = runtime / "research" / "spot_v4_sonar_generation_request_v1" / "latest.json"
    match = sum(s == "MATCH" for s in parity.values())
    blockers = []
    if not ok or kind != "commit": blockers.append("SOURCE_COMMIT_NOT_VERIFIED")
    if match != len(MODULES): blockers.append("TEN_COMPONENT_EXACT_SOURCE_PARITY_NOT_MET")
    if any(item != "MATCH" for k, item in config.items() if not k.startswith("_")) or config["_environment_files_complete"] != "READABLE":
        blockers.append("ENTRYPOINT_ENV_AGGREGATE_HINT_INCOMPLETE")
    if any(not units[u]["loaded"] for u in SERVICES + TIMERS) or any(not units[u]["active"] for u in TIMERS):
        blockers.append("SERVICE_OR_TIMER_LOAD_ACTIVE_NOT_VERIFIED")
    if not old_guard_present: blockers.append("OLD_CUTOVER_GUARD_NOT_VERIFIED")
    if free_gib is None or free_gib < 1: blockers.append("BACKUP_FREE_SPACE_UNVERIFIED")
    if not request_file.is_file(): blockers.append("NATURAL_REQUEST_BRIDGE_OUTPUT_NOT_OBSERVED")
    blockers += [
        "PR988_MERGE_AND_REVIEW_NOT_ATTESTED",
        "FULL_S2_S7_AND_865_916_REGRESSION_NOT_ATTESTED",
        "NATURAL_ACTIONABLE_REQUEST_CONSUMED_NOT_ATTESTED",
        "BACKUP_RESTORE_AND_ROLLBACK_NOT_EXECUTED",
        "PER_SERVICE_ROOT_ENV_ATTESTATION_NOT_PROVEN",
        "ROOT_OPERATOR_AUTHORIZATION_REQUIRED",
    ]
    return {
        "model": "SPOT_V4_S8_EXACT_SHA_PREFLIGHT_READONLY_V1",
        "evaluated_at": datetime.now(UTC).isoformat(),
        "source_sha_expected": MERGED_S8_SHA,
        "source_sha_runtime_declared": active_sha,
        "source_exact_git_object_verified": ok and kind == "commit",
        "component_parity": parity,
        "component_parity_match_count": match,
        "component_parity_denominator": len(MODULES),
        "systemd_unit_metadata": units,
        "expected_effective_environment": config,
        "environment_observation_scope": "AGGREGATE_ENTRYPOINT_HINT_NOT_PER_SERVICE_ATTESTATION",
        "live_order_capability": "NOT_ATTESTED",
        "per_service_root_attestation": "PENDING_OPERATOR_READONLY",
        "old_s8_cutover_guard_present": old_guard_present,
        "backup_free_gib": free_gib,
        "natural_request_file_observed": request_file.is_file(),
        "blockers": blockers,
        "verdict": "BLOCKED_NO_DEPLOY",
        "natural_paper_acceptance": "NOT_EVALUATED",
        "deployment_acceptance": "NOT_AUTHORIZED",
        "mutates_production": False,
        "performs_service_lifecycle_action": False,
        "executes_paper_or_live_order": False,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=REPO_ROOT)
    parser.add_argument("--runtime-root", type=Path, default=RUNTIME_ROOT)
    parser.add_argument("--offline-source-app", type=Path, default=None,
                        help="Inspect an isolated extracted source tree; never deploy it")
    parser.add_argument("--offline-source-sha", default=None)
    a = parser.parse_args()
    if a.offline_source_app is not None and not a.offline_source_sha:
        parser.error("--offline-source-sha is mandatory with --offline-source-app")
    try:
        if a.offline_source_app is not None:
            report = inspect_offline_release_source(a.repo_root, a.offline_source_app,
                                                    a.offline_source_sha)
            report["verdict"] = "BLOCKED_NO_DEPLOY"
            report["deployment_acceptance"] = "NOT_AUTHORIZED"
            report["mutates_production"] = False
        else:
            report = inspect(a.repo_root, a.runtime_root)
    except Exception as exc:
        report = {"verdict": "BLOCKED_NO_DEPLOY",
                  "deployment_acceptance": "NOT_AUTHORIZED",
                  "blockers": [f"PREFLIGHT_ERROR:{type(exc).__name__}"],
                  "mutates_production": False}
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 4  # Never emit a deployment-success status.

if __name__ == "__main__":
    raise SystemExit(main())
