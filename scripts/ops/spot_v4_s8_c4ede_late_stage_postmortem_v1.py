#!/usr/bin/env python3
"""Read-only S8 late-stage status postmortem: bounded, sanitized root export.

Inspect existing exact c4ede receipts; never execute a scanner, stage or service.
The only mutation is exclusive creation of a nonsecret readback JSON file.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import re
import stat

SOURCE = "c4ede52ea40b041528158a6e33daccfefe4b7c70"
BS = Path("/var/lib/bottrade-spot-s8/bs")
DIR = BS / "research" / "spot_v4_s8_bs_stage_receipts_v1"
OUT = Path("/mnt/spot/ext/tmp/s8-diagnostics/S8_C4EDE_LATE_STAGE_FORENSICS_20261012.json")
START = dt.datetime.fromisoformat("2026-10-12T16:25:00+00:00")
STOP = dt.datetime.fromisoformat("2026-10-12T16:40:00+00:00")
STAGES = (
    "BS_PURE_DISCOVERY_SIDECAR",
    "BS_FRESH_ROTATION_SIDECAR",
    "UNIFIED_OPPORTUNITY_SIDECAR",
    "UNIFIED_MARKET_CONTEXT_SIDECAR",
    "UNIFIED_INVALIDATION_SIDECAR",
    "UNIFIED_GENERATION_REQUALIFICATION_SIDECAR",
    "FINAL_ENTRY_POLICY_SIDECAR",
    "FINAL_QUALIFICATION_EVIDENCE_SIDECAR",
    "FINAL_QUALIFICATION_SIDECAR",
    "LANE_PARENT_THESIS_LIFECYCLE_SIDECAR",
    "LANE_ENTRY_TIMING_SIDECAR",
    "LANE_REGIME_REMAINING_MOVE_SIDECAR",
    "FINAL_TARGET_EXIT_PLAN_SIDECAR",
    "LANE_NATIVE_TARGET_EXIT_SIDECAR",
    "CANONICAL_BS_PLAN_READY_SIDECAR",
    "BLOCKER_TAXONOMY_RESEARCH_SIDECAR",
    "RESEARCH_CONTINUATION_LANE_SIDECAR",
    "RESEARCH_CONVERSION_EVIDENCE_SIDECAR",
    "STRATEGY_FORWARD_VALIDATION_SIDECAR",
    "P4_FAST_PULLBACK_HOLDOUT_SIDECAR",
)
# These are scalar metadata only. Never copy a full READY or strategy plan.
OUTPUT_METADATA = (
    "spot_v4_final_target_exit_plan_v1/latest.json",
    "spot_v4_canonical_bs_plan_ready_v1/latest.json",
    "spot_v4_canonical_bs_plan_ready_v1/latest_summary.json",
    "spot_v4_strategy_forward_validation_v1/latest.json",
    "spot_v4_strategy_forward_validation_v1/latest_summary.json",
    "spot_v4_lane_parent_thesis_lifecycle_v1/latest.json",
    "spot_v4_lane_entry_timing_v1/latest.json",
)


def _safe_dir(path: Path, *, uid: int) -> None:
    info = path.lstat()
    if path.is_symlink() or not stat.S_ISDIR(info.st_mode) or info.st_uid != uid:
        raise RuntimeError("invalid_directory_provenance")


def _read_receipt(name: str) -> dict:
    p = DIR / (name.lower() + ".json")
    try:
        s = p.lstat()
    except FileNotFoundError:
        return {"status": "MISSING"}
    if (not stat.S_ISREG(s.st_mode) or p.is_symlink() or s.st_uid != 979
            or s.st_nlink != 1 or s.st_size < 2 or s.st_size > 4096):
        return {"status": "INVALID_FILE"}
    try:
        with p.open("rb") as fd:
            obj = json.loads(fd.read(4097))
        if not isinstance(obj, dict) or any((
            obj.get("model") != "SPOT_V4_S8_BS_STAGE_RECEIPT_V1",
            obj.get("stage") != name,
            obj.get("source_release") != "/opt/bottrade-spot/releases/" + SOURCE,
            obj.get("paper_mutation") is not False,
            obj.get("telegram_mutation") is not False,
            obj.get("be_mutation") is not False,
            obj.get("live_order_change") is not False,
        )):
            return {"status": "INVALID_PROVENANCE"}
        when = dt.datetime.fromisoformat(str(obj.get("time_utc", "")).replace("Z", "+00:00"))
        if when.tzinfo is None or not START <= when.astimezone(dt.timezone.utc) <= STOP:
            return {"status": "OUTSIDE_TARGET_CYCLE"}
        status = str(obj.get("status") or "")
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,90}", status):
            return {"status": "INVALID_STATUS"}
        result = {"status": status, "time_utc": when.isoformat()}
        if type(obj.get("returncode")) is int and -255 <= obj["returncode"] <= 255:
            result["returncode"] = obj["returncode"]
        error = obj.get("error_type")
        if isinstance(error, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", error):
            result["error_type"] = error
        return result
    except (OSError, ValueError, TypeError, KeyError):
        return {"status": "UNREADABLE"}


def _file_meta(relative: str) -> dict:
    p = BS / "research" / relative
    try:
        s = p.lstat()
    except FileNotFoundError:
        return {"present": False}
    if p.is_symlink() or not stat.S_ISREG(s.st_mode) or s.st_uid != 979 or s.st_nlink != 1:
        return {"present": False, "provenance": "INVALID"}
    return {
        "present": True, "bytes": s.st_size,
        "mtime_utc": dt.datetime.fromtimestamp(s.st_mtime, tz=dt.timezone.utc).isoformat(),
        "within_cycle": START.timestamp() <= s.st_mtime <= STOP.timestamp(),
    }


def report() -> dict:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    _safe_dir(BS, uid=979)
    _safe_dir(BS / "research", uid=979)
    _safe_dir(DIR, uid=979)
    _safe_dir(OUT.parent, uid=0)
    if OUT.exists() or OUT.is_symlink():
        raise RuntimeError("report_already_exists")
    rows = {name: _read_receipt(name) for name in STAGES}
    files = {name: _file_meta(name) for name in OUTPUT_METADATA}
    strategy = rows["STRATEGY_FORWARD_VALIDATION_SIDECAR"]["status"]
    terminal = rows["P4_FAST_PULLBACK_HOLDOUT_SIDECAR"]["status"]
    canonical = rows["CANONICAL_BS_PLAN_READY_SIDECAR"]["status"]
    return {
        "model": "S8_C4EDE_LATE_STAGE_FORENSICS_V1",
        "source_sha": SOURCE,
        "source_cycle_window_utc": [START.isoformat(), STOP.isoformat()],
        "diagnostic": "NO_EXECUTION_EVIDENCE_ONLY",
        "stages": rows,
        "files": files,
        "terminal_upstream_strategy_forward_status": strategy,
        "terminal_callback_status": terminal,
        "canonical_plan_sidecar_status": canonical,
        "canonical_ready_independently_verified": False,
        "paper_cutover": False,
        "telegram_sent": False,
        "be_live_change": False,
        "raw_payload_exported": False,
    }


def main() -> int:
    payload = report()
    fd = os.open(OUT, os.O_CREAT | os.O_EXCL | os.O_WRONLY
                 | getattr(os, "O_NOFOLLOW", 0), 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(payload, stream, sort_keys=True)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    os.chmod(OUT, 0o644)
    print("REPORT=" + str(OUT))
    print("CANONICAL=" + payload["canonical_plan_sidecar_status"])
    print("STRATEGY_FORWARD=" + payload["terminal_upstream_strategy_forward_status"])
    print("TERMINAL=" + payload["terminal_callback_status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
