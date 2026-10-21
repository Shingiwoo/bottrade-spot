#!/usr/bin/env python3
"""S8 P0.12B: four external Spot timers, read-only write-scope evidence only.

Never starts/stops units, copies ledger data, reads environment/secrets, uses
exchange APIs, or authorizes a maintenance/production restore. One successful
unit/path census does NOT prove nested processes or CAP_SYS_ADMIN isolation.
"""
from __future__ import annotations

import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

MODEL = "SPOT_V4_S8_P012B_FOREIGN_TIMER_BOUNDARY_AUDIT_V1"
APP = Path("/home/coin_screener_v4_0_0_rc1_1")
OPERATOR = Path(__file__).resolve().parents[1] / "ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py"
PROTECTED = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
LEGACY = Path("/home/market-intelligence-research/fresh_rotation_signal_dev_runtime/telegram")
SERVICES = {
    "spot-v4-custom-signal-healthcheck": {
        "user": "root",
        "writable": "/var/lib/bottrade-spot-alarm-watchdog",
        "script": "/usr/local/libexec/spot-v4-custom-signal-healthcheck.py",
        "unit_sha256": "07e773882c169a716e9df008659db4a11570d36fdc93f994c33458dd76d04490",
        "script_sha256": "017bef4c59ceb7c50b3e5e29e2c7d03352c6a114e4d1ec6873bb6934b1788859",
    },
    "spot-v4-custom-signal-v1": {
        "user": "root",
        "writable": str(APP / "research/spot_v4_custom_signal_v1"),
        "script": str(APP / "custom_signal/current/scripts/spot_v4_custom_signal_tracker_v1.py"),
        "unit_sha256": "088e4110dcc9b9fdf14a56bb8001af9e1c4222994f0d9ebd2694305af5515580",
        "script_sha256": "50778daf0579b5376af7bdda7e92c99f32f7f8ab321e0cedc2d5d80000e982aa",
    },
    "spot-v4-etf-institutional-flow-v1": {
        "user": "sentinelx",
        "writable": str(APP / "research/spot_v4_institutional_flow_radar_v1"),
        "script": str(APP / "app/scripts/spot_v4_etf_flow_radar_v1.py"),
        "unit_sha256": "fb1db0a5075d16ead2107574d3bb8c1eecd4db12b0d8861bac98ce6fbca52043",
        "script_sha256": "6fab5252e6dc8348e2c464d6d45e099f4a1dd655e47a4f3fbc84a6d25c23dc31",
    },
    "spot-v4-fred-daily-v1": {
        "user": "root",
        "writable": str(APP / "research/spot_v4_fred_daily_history_v1"),
        "script": "/opt/spot-v4-macro-fred-daily-v1/scripts/spot_v4_macro_fred_daily_refresh_v1.py",
        "unit_sha256": "81c920080a5f92a172732efcdf5b33eb992acaf4904074707701fad14dfbe4ab",
        "script_sha256": "76bc0c7f759eb2f376a547c21d2879dc3f04e8f47daa4981379a1dcd1ae8ab3e",
    },
}
MAX_UNIT_BYTES = 65_536
MAX_P012B_SOURCE = 150_000


class AuditHold(RuntimeError):
    pass


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _run(unit: str, *fields: str) -> dict[str, str]:
    args = ["systemctl", "show", unit, "--no-pager"]
    for field in fields:
        args.extend(("-p", field))
    p = subprocess.run(args, check=False, capture_output=True, text=True, timeout=7)
    if p.returncode:
        raise AuditHold("SYSTEMD_SHOW_FAILED")
    return dict(line.split("=", 1) for line in p.stdout.splitlines() if "=" in line)


def _source_domains(source: Path) -> tuple[str, ...]:
    metadata = source.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_P012B_SOURCE:
        raise AuditHold("CHECKPOINT_SOURCE_INVALID")
    tree = ast.parse(source.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "DOMAINS" for t in node.targets
        ):
            val = ast.literal_eval(node.value)
            if not isinstance(val, tuple) or len(val) != 31 or not all(
                isinstance(x, str) and x.startswith("spot_v4_") for x in val
            ) or len(set(val)) != len(val):
                raise AuditHold("CHECKPOINT_SCOPE_NOT_31_UNIQUE")
            return val
    raise AuditHold("CHECKPOINT_DOMAINS_MISSING")


def _is_overlap(a: str, b: str) -> bool:
    # Neither prefix-string approximations nor mere folder-name differences
    # prove disjointness; respect component boundaries.
    return os.path.commonpath((a, b)) in (a, b)


def classify_write_scope(write_path: str, roots: tuple[str, ...]) -> dict:
    p = Path(write_path)
    if not p.is_absolute() or ".." in p.parts or not p.exists() or p.is_symlink():
        return {"path_trusted": False, "overlap": None}
    try:
        resolved = str(p.resolve(strict=True))
        trusted = resolved == str(p) and stat.S_ISDIR(p.lstat().st_mode)
        overlaps = any(_is_overlap(resolved, r) for r in roots)
    except (OSError, ValueError):
        return {"path_trusted": False, "overlap": None}
    return {"path_trusted": trusted, "overlap": overlaps}


def evaluate(observed: dict[str, dict], roots: tuple[str, ...]) -> dict:
    results = {}
    for name, policy in SERVICES.items():
        row = observed.get(name, {})
        write_path = row.get("ReadWritePaths", "")
        scope = classify_write_scope(write_path, roots)
        errors = []
        for key, expected in (
            ("User", policy["user"]), ("ProtectSystem", "strict"),
            ("NoNewPrivileges", "yes"), ("ReadWritePaths", policy["writable"]),
        ):
            if row.get(key) != expected:
                errors.append("UNIT_PROPERTY_UNEXPECTED:" + key)
        if row.get("DropInPaths"):
            errors.append("UNREVIEWED_DROPIN")
        if row.get("BindPaths") or row.get("BindReadOnlyPaths"):
            errors.append("UNREVIEWED_BIND_MOUNT")
        if row.get("PrivateMounts") != "no":
            errors.append("MOUNT_NAMESPACE_UNKNOWN")
        if row.get("timer_active") != "active" or row.get("timer_enabled") != "enabled":
            errors.append("TIMER_STATE_CHANGED")
        if row.get("fragment_matches") is not True:
            errors.append("UNIT_FRAGMENT_NOT_PINNED")
        if row.get("script_matches") is not True:
            errors.append("ENTRYPOINT_UNVERIFIED")
        if not scope["path_trusted"]:
            errors.append("WRITE_PATH_UNTRUSTED")
        if scope["overlap"] is not False:
            errors.append("WRITE_PATH_OVERLAP_OR_UNKNOWN")
        results[name] = {
            "timer_active": row.get("timer_active"),
            "declared_writable": write_path if write_path == policy["writable"] else "UNEXPECTED",
            "scope_disjoint": scope["overlap"] is False,
            "root_cap_sys_admin_present": (
                row.get("User") == "root"
                and "cap_sys_admin" in row.get("CapabilityBoundingSet", "").split()
            ),
            "unit_fragment_sha256": row.get("unit_sha256"),
            "entrypoint_sha256": row.get("script_sha256"),
            "issues": errors,
        }
    all_declared_disjoint = all(r["scope_disjoint"] and not r["issues"]
                                for r in results.values())
    return {
        "model": MODEL,
        "scope_root_count": len(roots),
        "external_timers": results,
        "all_declared_writable_paths_disjoint": all_declared_disjoint,
        "root_cap_sys_admin_seen": any(r["root_cap_sys_admin_present"]
                                       for r in results.values()),
        "all_transitive_writers_proven_isolated": False,
        "root_cron_and_indirect_writers_closed": False,
        "external_telegram_effects_reconciled": False,
        "full_checkpoint_authorized": False,
        "s8_cutover_authorized": False,
        "production_mutated": False,
        "verdict": "HOLD_TRANSITIVE_WRITERS_AND_EXTERNAL_EFFECTS",
    }


def collect_observed() -> dict[str, dict]:
    out = {}
    for name, policy in SERVICES.items():
        service = _run(name + ".service", "User", "ProtectSystem",
                       "ReadWritePaths", "DropInPaths", "NoNewPrivileges",
                       "BindPaths", "BindReadOnlyPaths", "PrivateMounts",
                       "CapabilityBoundingSet", "FragmentPath")
        timer = _run(name + ".timer", "ActiveState", "UnitFileState")
        fragment = Path("/etc/systemd/system") / (name + ".service")
        script = Path(policy["script"])
        service["timer_active"] = timer.get("ActiveState")
        service["timer_enabled"] = timer.get("UnitFileState")
        try:
            st = fragment.lstat()
            if (service.get("FragmentPath") != str(fragment)
                or not stat.S_ISREG(st.st_mode) or st.st_uid != 0
                or st.st_mode & 0o022 or st.st_size > MAX_UNIT_BYTES):
                raise AuditHold("UNIT_FRAGMENT_UNSAFE")
            contents = fragment.read_bytes()
            service["unit_sha256"] = _sha(contents)
            service["fragment_matches"] = (
                b"ExecStart=" in contents and policy["script"].encode() in contents
                and service["unit_sha256"] == policy["unit_sha256"]
            )
            st2 = script.lstat()
            if not stat.S_ISREG(st2.st_mode) or st2.st_size <= 0:
                raise AuditHold("ENTRYPOINT_NOT_REGULAR")
            service["script_sha256"] = _sha(script.read_bytes())
            service["script_matches"] = (
                service["script_sha256"] == policy["script_sha256"]
            )
        except (OSError, AuditHold):
            service["fragment_matches"] = False
            service["script_matches"] = False
        out[name] = service
    return out


def main() -> int:
    try:
        domains = _source_domains(OPERATOR)
        roots = tuple(str(APP / "research" / d) for d in domains) + (
            str(PROTECTED), str(LEGACY)
        )
        observed = collect_observed()
        result = evaluate(observed, roots)
        result["observed_at_utc"] = datetime.now(timezone.utc).isoformat()
    except (AuditHold, OSError, SyntaxError, ValueError,
            subprocess.TimeoutExpired) as exc:
        result = {
            "model": MODEL, "verdict": "HOLD_INCOMPLETE_READ_ONLY_AUDIT",
            "error_type": type(exc).__name__,
            "full_checkpoint_authorized": False,
            "s8_cutover_authorized": False,
            "production_mutated": False,
        }
    print(json.dumps(result, sort_keys=True))
    return 4  # Even a perfectly disjoint declared path is not full isolation.


if __name__ == "__main__":
    raise SystemExit(main())
