"""S8R-4V: read-only producer/consumer UID + ACL boundary inspection.

NO chmod/chown/setfacl/setuid/sudo, order, network, process or runtime actions.
Only metadata for named fixed paths and sanitised systemd unit directives;
never read EnvironmentFile content. All paths are observations, not authority.
The CLI deliberately fails closed. The checker never approves deployment.
"""
from __future__ import annotations

import os
from pathlib import Path
import re
import stat
import subprocess
from typing import Any

PATHS = {
    "source_worktree": Path("/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1"),
    "source_observer": Path("/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1/scripts/spot_v4_micro_sonar_observer_v1.py"),
    "research_dir": Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1"),
    "research_latest": Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1/latest.json"),
    "research_state": Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1/state.json"),
}
UNITS = {
    "bs": Path("/etc/systemd/system/spot-v4-unified-bs-v1.service"),
    "signal_dev": Path("/etc/systemd/system/spot-v4-canonical-signal-dev-paper-v1.service"),
}
SOURCE_KEYS = ("source_worktree", "source_observer")
OUTPUT_KEYS = ("research_dir", "research_latest", "research_state")
GUARD_KEYS = ("User", "NoNewPrivileges", "ProtectSystem", "ProtectHome", "PrivateTmp", "DynamicUser")


def analyze_acl(text: str | None) -> dict[str, Any]:
    """Conservative getfacl summary; no complete inter-UID enforcement proof."""
    if not isinstance(text, str):
        return {"complete": False, "named_nonroot_write": None,
                "default_nonroot_write": None, "entries": 0}
    named = False
    default = False
    entries = 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        entry = line.split("#", 1)[0].strip()
        pieces = entry.split(":")
        is_default = len(pieces) == 4 and pieces[0] == "default"
        if is_default:
            _, category, subject, granted = pieces
        elif len(pieces) == 3:
            category, subject, granted = pieces
        else:
            continue
        if category not in ("user", "group") or not subject:
            continue
        entries += 1
        match = re.search(r"#effective:([rwx-]{3})", line)
        effective = match.group(1) if match else granted
        if "w" in granted and "w" in effective:
            if is_default:
                default = True
            else:
                named = True
    return {"complete": True, "named_nonroot_write": named,
            "default_nonroot_write": default, "entries": entries}


def evidence_for_path(path: Path) -> dict[str, Any]:
    try:
        st = path.lstat()
    except OSError:
        return {"exists": False, "acl": analyze_acl(None)}
    mode = stat.S_IMODE(st.st_mode)
    acl_text = None
    try:
        r = subprocess.run(["getfacl", "-cp", str(path)], capture_output=True,
                           text=True, timeout=4, check=False)
        if r.returncode == 0:
            acl_text = r.stdout
    except (OSError, subprocess.TimeoutExpired):
        pass
    return {
        "exists": True, "uid": st.st_uid, "gid": st.st_gid,
        "mode": mode, "symlink": stat.S_ISLNK(st.st_mode),
        "auditor_writable": os.access(path, os.W_OK),
        "mode_nonowner_write": bool(mode & 0o022) and not stat.S_ISLNK(st.st_mode),
        "acl": analyze_acl(acl_text),
    }


def evidence_for_unit(unit: Path) -> dict[str, Any]:
    # Never read credential files or expose environment file values.
    try:
        contents = unit.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {"exists": False, "keys": {}, "uses_external_environment": None}
    keys: dict[str, str] = {}
    external_environment = False
    for line in contents:
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";")) or "=" not in stripped:
            continue
        k, value = stripped.split("=", 1)
        k = k.strip()
        if k in ("Environment", "EnvironmentFile", "LoadCredential",
                 "SetCredential", "LoadCredentialEncrypted"):
            external_environment = True
        if k in GUARD_KEYS:
            keys[k] = value.strip()
    return {"exists": True, "keys": keys,
            "uses_external_environment": external_environment}


def classify(paths: dict[str, dict], units: dict[str, dict]) -> dict[str, Any]:
    blockers: set[str] = set()
    if any(not p.get("exists") for p in paths.values()):
        blockers.add("REQUIRED_PATH_METADATA_MISSING")
    if any(not u.get("exists") for u in units.values()):
        blockers.add("REQUIRED_UNIT_METADATA_MISSING")
    for group_keys, prefix in ((SOURCE_KEYS, "SOURCE"), (OUTPUT_KEYS, "OUTPUT")):
        for name in group_keys:
            p = paths.get(name, {})
            acl = p.get("acl") or {}
            if not acl.get("complete"):
                blockers.add(prefix + "_ACL_INCONCLUSIVE")
            if p.get("symlink"):
                blockers.add(prefix + "_SYMLINK_PATH")
            if (p.get("auditor_writable") or p.get("mode_nonowner_write")
                    or acl.get("named_nonroot_write")
                    or acl.get("default_nonroot_write")):
                blockers.add(prefix + "_NONROOT_WRITE_POSSIBLE")
    for unit in units.values():
        keys = unit.get("keys") or {}
        if keys.get("User", "root") == "root":
            blockers.add("ROOT_SERVICE_OBSERVED")
        if keys.get("ProtectSystem") != "strict":
            blockers.add("SERVICE_STRICT_FS_SANDBOX_NOT_DECLARED")
        if keys.get("NoNewPrivileges") != "true":
            blockers.add("SERVICE_NO_NEW_PRIVILEGES_NOT_ATTESTED")
        if unit.get("uses_external_environment") is not False:
            blockers.add("SERVICE_ENVIRONMENT_OR_CREDENTIAL_NOT_ATTESTED")
    blockers.update((
        "DISTINCT_PRODUCER_UID_NOT_ATTESTED",
        "DISTINCT_CONSUMER_UID_NOT_ATTESTED",
        "PROTECTED_ANCHOR_OWNER_NOT_ATTESTED",
        "ORDER_PATH_AND_CREDENTIAL_REACHABILITY_NOT_ATTESTED",
        "RUNNING_UNIT_EFFECTIVE_SANDBOX_NOT_ATTESTED",
        "IMMUTABLE_RELEASE_PROVENANCE_NOT_ATTESTED",
    ))
    return {
        "model": "S8R_4V_READONLY_PRINCIPAL_ACL_AUDIT_V1",
        "blockers": sorted(blockers),
        "rootless_producer_attested": False,
        "independent_consumer_attested": False,
        "trusted_source_attested": False,
        "order_unreachability_attested": False,
        "deploy_authorized": False,
        "verdict": "BLOCKED_NO_DEPLOY",
    }


def inspect() -> dict[str, Any]:
    paths = {name: evidence_for_path(path) for name, path in PATHS.items()}
    units = {name: evidence_for_unit(path) for name, path in UNITS.items()}
    result = classify(paths, units)
    result["paths"] = paths
    result["units"] = units
    result["auditor_uid"] = os.geteuid()
    result["modifies_filesystem"] = False
    result["runs_observer_or_orders"] = False
    return result


if __name__ == "__main__":
    print("S8R-4V read-only inspector: direct run disabled, use isolated tests")
    raise SystemExit(4)
