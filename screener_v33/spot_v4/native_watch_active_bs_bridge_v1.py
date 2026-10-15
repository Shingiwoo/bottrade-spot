"""Existing live BS Stage subprocess -> exact immutable Native WATCH source.

Not a scanner, daemon or stage. It is called only in the original Unified
BS parent after its Phase3/Generation PASS and writes to that SAME owner's
research root. Never publishes READY, PAPER, BE or LIVE.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess

ACTIVE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
RELEASE_SHA = "5fa1d5ee355d768b8b19e2865023fd224c0c8c87"
RELEASE = Path("/opt/bottrade-spot/releases") / RELEASE_SHA
CODE_ROOT = RELEASE / "app"
PYTHON = RELEASE / "venv/bin/python"
MODE_ENV = "SPOT_V4_ACTIVE_NATIVE_WATCH_MODE"
PINS = {
    "scripts/spot_v4_unified_opportunity_v1.py":
        "352cbf86f909f9a6d5ad9cce2eb9472cf29a59ade25e47a864fdb2d32ab66057",
    "screener_v33/spot_v4/unified_opportunity_v1.py":
        "b46d24cb1c9d623e1835d3dedf13cb38164bb9c515b2ec7b32734e77208f85e8",
    "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py":
        "cd01a7bc1840d77dcbad3eeff99fa3e0689dfa056e5abc8e1e148112d6c36c20",
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py":
        "f98b1975c1e0aeb3553f15832073bd6e5751922c5df5d7f2184433fde115dc36",
}


def _denied(reason):
    return {
        "status": "FAIL_CLOSED_STAGE_RESEARCH_ONLY", "reason": reason,
        "decision_authority": "NONE", "execution_effect": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
    }


def exact_source_verified(app_root):
    if Path(app_root) != ACTIVE_ROOT:
        return False
    for folder in (RELEASE, CODE_ROOT, RELEASE / "venv"):
        info = folder.lstat()
        if (folder.is_symlink() or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != 0 or info.st_mode & 0o022):
            return False
    if PYTHON.is_symlink() or not PYTHON.is_file():
        return False
    for name, expected in PINS.items():
        file = CODE_ROOT / name
        info = file.lstat()
        if (file.is_symlink() or not stat.S_ISREG(info.st_mode)
            or info.st_uid != 0 or info.st_nlink != 1
            or info.st_mode & 0o022):
            return False
        if hashlib.sha256(file.read_bytes()).hexdigest() != expected:
            return False
    return True


def emit_from_existing_active_bs_owner(app_root):
    """Original parent invokes *one* trusted Stage+Native child in this cycle."""
    mode = os.environ.get(MODE_ENV, "")
    if mode != "WATCH_ONLY":
        return _denied("ACTIVE_BS_NATIVE_WATCH_MODE_INVALID")
    try:
        if Path(app_root) != ACTIVE_ROOT:
            return _denied("ACTIVE_BS_NATIVE_NOT_ORIGINAL_OWNER_ROOT")
        if not exact_source_verified(app_root):
            return _denied("ACTIVE_BS_NATIVE_IMMUTABLE_CODE_NOT_ATTESTED")
        root = ACTIVE_ROOT / "research/spot_v4_unified_opportunity_v1"
        info = root.lstat()
        if (root.is_symlink() or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != 0 or info.st_mode & 0o002):
            return _denied("ACTIVE_BS_NATIVE_OWNER_ROOT_UNTRUSTED")
        script = CODE_ROOT / "scripts/spot_v4_unified_opportunity_v1.py"
        env = {
            "PATH": "/usr/bin:/bin", "HOME": "/nonexistent",
            "PYTHONPATH": str(CODE_ROOT), "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "BLOCK_LIVE_ORDER": "true", "LIVE_TRADING": "false",
        }
        proc = subprocess.run(
            [str(PYTHON), "-B", str(script), "--state-root", str(root),
             "--stage-receipts-only", "--emit-native-lane-watch"],
            check=False, capture_output=True, text=True, timeout=55, env=env,
        )
        if proc.returncode != 0:
            return {**_denied("ACTIVE_BS_NATIVE_CHILD_EXIT_NONZERO"),
                    "returncode": int(proc.returncode)}
        data = json.loads(proc.stdout.strip())
        path = root / "stage_provenance_cycle_diagnostics.json"
        stored = json.loads(path.read_text(encoding="utf-8"))
        if (data.get("status") != "PASS_RESEARCH_STAGE_RECEIPT_CYCLE"
            or stored.get("status") != data["status"]
            or stored.get("evaluated_at") != data.get("evaluated_at")
            or stored.get("native_watch_enabled") is not True
            or data.get("native_watch_enabled") is not True
            or type(data.get("checked")) is not int
            or not 0 <= data["checked"] <= 5
            or type(data.get("native_watch_checked")) is not int
            or data["native_watch_checked"] != data["checked"]
            or type(data.get("native_watch_appended")) is not int
            or not 0 <= data["native_watch_appended"] <= data["checked"]
            or any(stored.get(k) != data.get(k) for k in (
                "checked", "native_watch_checked", "native_watch_appended",
                "native_watch_blocker_counts"))
            or any(doc.get(k) is not False for doc in (data,stored)
                for k in ("ready_mutation", "paper_mutation", "be_mutation",
                          "live_order_change", "stage_carryover_authorized"))
            or any(doc.get("decision_authority") != "NONE"
                or doc.get("execution_effect") != "NONE"
                for doc in (data,stored))
            or stored.get("model") != "SPOT_V4_STAGE_RECEIPT_CYCLE_DIAGNOSTICS_V1"
            or stored.get("schema_version") != "1.0.0"):
            return _denied("ACTIVE_BS_NATIVE_DIAGNOSTICS_NOT_ATTESTED")
        return {
            "status": "PASS", "returncode": 0,
            "checked": data["checked"],
            "native_watch_appended": data["native_watch_appended"],
            "native_watch_blocker_counts": data["native_watch_blocker_counts"],
            "execution_effect": "NONE", "decision_authority": "NONE",
            "ready_mutation": False, "paper_mutation": False,
            "be_mutation": False, "live_order_change": False,
        }
    except (OSError, ValueError, TypeError, KeyError,
            subprocess.SubprocessError) as exc:
        return {**_denied("ACTIVE_BS_NATIVE_OWNER_FAIL_CLOSED"),
                "error_type": type(exc).__name__}
