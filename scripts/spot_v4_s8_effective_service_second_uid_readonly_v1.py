"""S8R-4W: read-only effective systemd snapshot and synthetic DAC denial.

Do NOT read or display Environment/EnvironmentFiles, ExecStart arguments,
LoadCredential content, /proc/*/environ, socket endpoints, or private keys.
No setuid/runuser/sudo/chmod/chown/ACL mutations; no service lifecycle ops.
All results BLOCKED_NO_DEPLOY. Static role simulation is not real 2-UID test.
"""
from __future__ import annotations

import os
import re
import subprocess
from typing import Any

SERVICES = (
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)
PROPERTIES = (
    "Id", "LoadState", "ActiveState", "SubState", "User", "Group",
    "DynamicUser", "NoNewPrivileges", "ProtectSystem", "ProtectHome",
    "PrivateTmp", "PrivateNetwork", "RestrictAddressFamilies",
    "IPAddressDeny", "InaccessiblePaths", "ReadWritePaths",
    "ReadOnlyPaths", "SupplementaryGroups", "FragmentPath",
    "DropInPaths", "NeedDaemonReload", "MainPID",
)
# Explicit allowlist excludes Environment, EnvironmentFiles, credentials,
# ExecStart, and sensitive process/job state.
NO_RUNTIME_AUTHORITY = (
    "SEPARATE_NONROOT_PRODUCER_NOT_ATTESTED",
    "SEPARATE_NONROOT_CONSUMER_NOT_ATTESTED",
    "ACTUAL_SECOND_UID_DENIAL_NOT_TESTED",
    "IMMUTABLE_SOURCE_AND_DEPENDENCIES_NOT_ATTESTED",
    "PROTECTED_MONOTONIC_ANCHOR_NOT_INSTALLED",
    "BE_ORDER_PATH_AND_CREDENTIAL_REACHABILITY_NOT_ATTESTED",
    "PROCESS_NAMESPACE_AND_SOCKET_REACHABILITY_NOT_ATTESTED",
)


def parse_show(output: str) -> dict[str, str]:
    if not isinstance(output, str):
        return {}
    result: dict[str, str] = {}
    allowed = frozenset(PROPERTIES)
    for line in output.splitlines():
        k, sep, v = line.partition("=")
        if sep and k in allowed and k not in result and len(v) <= 4096:
            result[k] = v
    if "MainPID" in result:
        result["MainPID"] = "PRESENT" if result["MainPID"].isdigit() and int(result["MainPID"]) > 0 else "NONE"
    return result


def read_effective(service: str, *, run=subprocess.run) -> dict[str, Any]:
    if service not in SERVICES:
        return {"available": False, "reason": "SERVICE_NOT_ALLOWLISTED"}
    args = [
        "/usr/bin/systemctl", "show", service, "--no-pager",
        "--property=" + ",".join(PROPERTIES),
    ]
    try:
        p = run(args, text=True, capture_output=True, timeout=8, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return {"available": False, "reason": "SYSTEMCTL_UNAVAILABLE"}
    if p.returncode != 0:
        return {"available": False, "reason": "SYSTEMCTL_RETURNED_NONZERO"}
    parsed = parse_show(p.stdout)
    if parsed.get("Id") != service or parsed.get("LoadState") != "loaded":
        return {"available": False, "reason": "EFFECTIVE_UNIT_NOT_LOADED"}
    return {"available": True, "properties": parsed}


def predict_writable_by_other_uid(
    *,
    actor_uid: int,
    actor_groups: frozenset[int],
    object_uid: int,
    object_gid: int,
    mode: int,
    named_user_permissions: str | None,
    acl_mask: str | None,
) -> dict[str, Any]:
    """Conservative *hypothetical* DAC check, not a kernel access attempt.

    Denial only considers the named file, not its parent or group/named
    group ACL. A "not writable" result is NOT an actual denial proof.
    """
    if (type(actor_uid) is not int or type(object_uid) is not int
            or type(object_gid) is not int or type(mode) is not int
            or actor_uid < 0 or object_uid < 0 or object_gid < 0
            or mode < 0 or mode > 0o7777
            or not isinstance(actor_groups, frozenset)
            or any(type(x) is not int or x < 0 for x in actor_groups)):
        return {"status": "INCONCLUSIVE", "reason": "BAD_SIMULATION_INPUT"}
    if actor_uid == 0:
        return {"status": "WRITE_POSSIBLE", "reason": "ROOT_IDENTITY"}
    if actor_uid == object_uid:
        return {"status": "WRITE_POSSIBLE" if mode & 0o200 else "NO_FILE_WRITE_IN_MODEL",
                "reason": "OWNER_PERMISSION_ONLY"}
    if named_user_permissions is not None:
        if not re.fullmatch(r"[r-][w-][x-]", named_user_permissions):
            return {"status": "INCONCLUSIVE", "reason": "INVALID_NAMED_USER_ACL"}
        if acl_mask is None or not re.fullmatch(r"[r-][w-][x-]", acl_mask):
            return {"status": "INCONCLUSIVE", "reason": "MASK_NOT_ATTESTED"}
        return {
            "status": "WRITE_POSSIBLE" if "w" in named_user_permissions and "w" in acl_mask else "NO_FILE_WRITE_IN_MODEL",
            "reason": "NAMED_USER_ACL_WITH_MASK",
        }
    if actor_groups and object_gid in actor_groups:
        return {"status": "WRITE_POSSIBLE" if mode & 0o020 else "NO_FILE_WRITE_IN_MODEL",
                "reason": "PRIMARY_OR_SUPPLEMENTAL_GROUP_MODE_ONLY"}
    return {"status": "WRITE_POSSIBLE" if mode & 0o002 else "NO_FILE_WRITE_IN_MODEL",
            "reason": "OTHER_MODE_ONLY"}


def classify(effective: dict[str, dict[str, Any]]) -> dict[str, Any]:
    blockers: set[str] = set(NO_RUNTIME_AUTHORITY)
    for unit in SERVICES:
        record = effective.get(unit) or {}
        if not record.get("available"):
            blockers.add("EFFECTIVE_UNIT_UNAVAILABLE")
            continue
        p = record.get("properties") or {}
        if p.get("User", "root") in ("", "root", "0"):
            blockers.add("CURRENT_BS_SERVICES_USE_ROOT")
        if p.get("ProtectSystem") != "strict":
            blockers.add("EFFECTIVE_PROTECTSYSTEM_NOT_STRICT")
        if p.get("NoNewPrivileges") not in ("yes", "true"):
            blockers.add("EFFECTIVE_NO_NEW_PRIVILEGES_NOT_ENABLED")
        if p.get("DropInPaths"):
            blockers.add("OVERRIDE_REQUIRES_SEPARATE_REVIEW")
        if p.get("NeedDaemonReload") != "no":
            blockers.add("SERVICE_MANAGER_CONFIGURATION_NOT_STABLE")
    return {
        "model": "S8R4W_EFFECTIVE_SYSTEMD_AND_SECOND_UID_DENIAL_READONLY_V1",
        "effective_units": effective,
        "blockers": sorted(blockers),
        "second_uid_denial_attested": False,
        "rootless_producer_attested": False,
        "rootless_consumer_attested": False,
        "binance_trade_credential_isolation_attested": False,
        "order_unreachability_attested": False,
        "runtime_changed": False,
        "deployment_authorized": False,
        "verdict": "BLOCKED_NO_DEPLOY",
    }


def inspect() -> dict[str, Any]:
    return classify({unit: read_effective(unit) for unit in SERVICES})


if __name__ == "__main__":
    print("S8R-4W test-only observer; no standalone production entrypoint")
    raise SystemExit(4)
