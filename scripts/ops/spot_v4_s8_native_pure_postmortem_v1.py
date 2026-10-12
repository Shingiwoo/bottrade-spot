#!/usr/bin/env python3
"""Read-only, root-gated native Pure-BS postmortem from an existing S8 cycle.

No scanner/scheduler invocation and no raw log/signal/credential export.
Reports only trusted allowlisted metadata, never entire source JSON fields.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import stat
import sys

RUNTIME = Path("/var/lib/bottrade-spot-s8/bs")
REPORTS = Path("/mnt/spot/ext/tmp/s8-diagnostics")
RUN = "run_20261012T104339Z"
NATIVE_START = dt.datetime(2026, 10, 12, 10, 43, 35, tzinfo=dt.timezone.utc)
NATIVE_STOP = dt.datetime(2026, 10, 12, 10, 50, 20, tzinfo=dt.timezone.utc)
FILES = {
    "discovery_status": "state/discovery_status.json",
    "discovery_ready_diagnostic": "state/DISCOVERY_READY.json",
    "native_scan_progress": "discovery/" + RUN + "/scan_progress_v3_3.json",
    "native_scan_metrics": "discovery/" + RUN + "/hasil_scan_metrics_v3_3.json",
    "pure_summary": "research/spot_v4_bs_pure_discovery_refresh_v1/latest_summary.json",
    "fresh_summary": "research/spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json",
}
ALLOWED = {
    "discovery_status": ("model", "version", "schema_version", "cycle_status",
                         "exit_code", "started_at", "completed_at",
                         "legacy_ready_diagnostic_count", "legacy_ready_used_by_v4",
                         "v4_tracker_owned", "live_order_change"),
    "discovery_ready_diagnostic": ("model", "version", "last_success_at",
                                  "legacy_ready_used_by_v4", "live_order_change"),
    "native_scan_progress": ("status", "phase", "stage", "started_at", "completed_at",
                             "processed", "total", "elapsed_seconds", "elapsed_sec",
                             "completed_symbols", "total_symbols", "failed_symbols"),
    "native_scan_metrics": ("model", "status", "started_at", "completed_at",
                            "duration_seconds", "elapsed_seconds", "total_symbols",
                            "processed_symbols", "failed_symbols"),
    "pure_summary": ("model", "schema_version", "status", "evaluated_at",
                     "refreshed", "refresh_reason", "scanner_returncode",
                     "tracker_age_minutes_before", "tracker_age_minutes_after",
                     "selected_count", "eligible_count"),
    "fresh_summary": ("model", "schema_version", "status", "evaluated_at",
                      "refreshed", "refresh_reason", "scanner_returncode",
                      "snapshot_age_minutes_before", "snapshot_age_minutes_after",
                      "top_n", "candidate_pool_n"),
}
STRING_ONLY = re.compile(r"[A-Za-z0-9_+. :TZ-]{1,120}\Z", re.ASCII)

def eligible_scalar(value):
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (float, int)):
        return value if abs(value) < 1e12 else "OMITTED"
    if isinstance(value, str) and STRING_ONLY.fullmatch(value):
        if re.search(r"(?i)secret|token|bearer|api.?key|password|auth|credential", value):
            return "REDACTED"
        return value
    return "OMITTED"

def open_trusted(relative):
    """No symlink resolution, only named files inside root's private state tree."""
    parts = Path(relative).parts
    if (not parts or any(p in ("..", ".", "") for p in parts)
            or Path(relative).is_absolute()):
        raise ValueError("unsafe_relative_path")
    root = RUNTIME
    s = root.lstat()
    if not stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode):
        raise ValueError("unsafe_runtime_root")
    for component in parts[:-1]:
        root = root / component
        try:
            s = root.lstat()
        except FileNotFoundError:
            return None
        if not stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode):
            raise ValueError("unsafe_parent")
    path = root / parts[-1]
    try:
        s = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(s.st_mode) or stat.S_ISLNK(s.st_mode) or s.st_size > 2000000:
        return {"source_invalid": True}
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
        with os.fdopen(fd, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeError):
        return {"invalid_json": True, "mtime_utc": stamp(s.st_mtime), "bytes": s.st_size}
    if not isinstance(data, dict):
        return {"invalid_shape": True, "mtime_utc": stamp(s.st_mtime), "bytes": s.st_size}
    return {"data": data, "mtime_utc": stamp(s.st_mtime), "bytes": s.st_size}

def stamp(seconds):
    return dt.datetime.fromtimestamp(seconds, dt.timezone.utc).isoformat()

def timestamp(raw):
    if not isinstance(raw, str):
        return None
    try:
        return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(
            dt.timezone.utc)
    except (ValueError, OverflowError):
        return None

def summarize(label, raw):
    if raw is None:
        return {"present": False}
    if "data" not in raw:
        return {"present": False, **raw}
    data = raw["data"]
    result = {"present": True, "mtime_utc": raw["mtime_utc"], "bytes": raw["bytes"]}
    result["allowed"] = {key: eligible_scalar(data[key]) for key in ALLOWED[label]
                         if key in data}
    # No unrestricted nested payload; field names only as proof of schema.
    result["keys"] = sorted(key for key in data if re.fullmatch(
        r"[A-Za-z_][A-Za-z0-9_]{0,64}", key))[:50]
    return result

def classify(report):
    d = report["files"]["discovery_status"]
    pure = report["files"]["pure_summary"]
    fresh = report["files"]["fresh_summary"]
    if not d.get("present"):
        return "NATIVE_DISCOVERY_STATUS_MISSING"
    status = d["allowed"].get("cycle_status")
    completed = timestamp(d["allowed"].get("completed_at"))
    started = timestamp(d["allowed"].get("started_at"))
    if started and completed and completed >= started:
        report["native_discovery_elapsed_seconds"] = round((completed-started).total_seconds(), 3)
    if status != "PASS":
        return "NATIVE_DISCOVERY_DID_NOT_PASS"
    if not completed or not (NATIVE_START <= completed <= NATIVE_STOP):
        return "NATIVE_DISCOVERY_PASS_NOT_FROM_TARGET_WINDOW"
    report["native_discovery_completed_before_operator_stop_sec"] = round(
        (NATIVE_STOP-completed).total_seconds(),3)
    if not pure.get("present") or timestamp(pure.get("mtime_utc")) < NATIVE_START:
        return "NATIVE_DISCOVERY_PASS_PURE_SUMMARY_NOT_COMMITTED"
    if pure["allowed"].get("status") != "PASS":
        return "PURE_SUMMARY_NOT_PASS"
    if not fresh.get("present") or timestamp(fresh.get("mtime_utc")) < NATIVE_START:
        return "PURE_PASS_FRESH_SUMMARY_NOT_COMMITTED"
    return "NATIVE_AND_PURE_FRESH_SUMMARIES_EXIST_VERIFY_RECEIPTS_SEPARATELY"

def output(run_id):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise ValueError("invalid_report_id")
    for parent in (Path("/mnt/spot"), Path("/mnt/spot/ext"), REPORTS.parent):
        s=parent.lstat()
        if not stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode):
            raise ValueError("unsafe_parent")
    if REPORTS.is_symlink() or not REPORTS.is_dir():
        raise ValueError("missing_or_symlink_report_root")
    folder=REPORTS/run_id
    folder.mkdir(mode=0o755, exist_ok=False)
    os.chmod(folder, 0o755)
    return folder/"native_phase.json"

def main(argv=None):
    p=argparse.ArgumentParser()
    p.add_argument("--run-id", required=True)
    args=p.parse_args(argv)
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    evidence = {"model": "S8_NATIVE_PURE_POSTMORTEM_V1",
                "target_release": "80f22e9ab00776d017f25d38b360307877e691f1",
                "run": RUN,
                "cycle_result": "BLOCKED_TimeoutExpired",
                "window_utc": ["2026-10-12T10:43:35Z","2026-10-12T10:50:20Z"],
                "files": {key: summarize(key, open_trusted(rel))
                          for key, rel in FILES.items()},
                "raw_log_exported": False, "raw_signal_payload_exported": False,
                "production_mutation": False, "canonical_ready_verification": "NOT_AUTHORIZED"}
    evidence["diagnostic_classification"]=classify(evidence)
    path=output(args.run_id)
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|getattr(os,"O_NOFOLLOW",0),0o644)
    with os.fdopen(fd,"w",encoding="utf-8") as f:
        json.dump(evidence,f,sort_keys=True,indent=2)
        f.write("\n")
    os.chmod(path,0o644)
    print("S8_NATIVE_PHASE_REPORT="+str(path))
    print("CLASSIFICATION="+evidence["diagnostic_classification"])
    print("LIVE_ORDER_CHANGE=NO PAPER_CUTOVER=NO")
    return 0

if __name__=="__main__":
    sys.exit(main())
