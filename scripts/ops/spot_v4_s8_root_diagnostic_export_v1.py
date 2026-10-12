#!/usr/bin/env python3
"""Read-only S8 evidence collector; exports bounded, sanitized reports for UID994.

Reads existing journal/systemd/candidate state. Never starts or stops services.
Output: /mnt/spot/ext/tmp/s8-diagnostics/<run-id>/summary.json.
No raw journal, env variables, credentials, stderr/stdout tails or trade payloads
are written to the shared report directory.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

ROOT = Path("/mnt/spot/ext/tmp/s8-diagnostics")
STATE = Path("/var/lib/bottrade-spot-s8/bs")
STAMP_UNIT = "spot-s8-80f-bs-once-104335.service"
BROKER = "spot-s8-public-market-bs.service"
PAPER_GUARD = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
BS_DROP = Path("/etc/systemd/system/spot-s8-unified-bs-paper.service.d/50-s8-80f-bs-only-pointer.conf")
BROKER_DROP = Path("/etc/systemd/system/spot-s8-public-market-bs.service.d/30-s8-80f-public-market-bs-only.conf")
STAGES = (
    "BS_PURE_DISCOVERY_SIDECAR", "BS_FRESH_ROTATION_SIDECAR",
    "UNIFIED_OPPORTUNITY_SIDECAR", "UNIFIED_MARKET_CONTEXT_SIDECAR",
    "UNIFIED_GENERATION_REQUALIFICATION_SIDECAR", "FINAL_QUALIFICATION_SIDECAR",
)
UNITS = (
    "spot-s8-unified-bs-paper.service", BROKER,
    "spot-s8-signal-dev-paper.service",
    "spot-s8-public-market-paper.service",
    "spot-s8-telegram-notifier.service",
)
TIMERS = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
)
SENSITIVE = re.compile(r"(?i)secret|credential|token|auth|password|api.?key|cookie|bearer")

def call(args, *, limit=18):
    # No shell, inherited secrets are never exported; TZ applies to parsing.
    p = subprocess.run(args, capture_output=True, text=True, timeout=limit,
                       env={**os.environ, "TZ": "UTC"}, check=False)
    if p.returncode:
        raise RuntimeError("read_failed_" + Path(args[0]).name + "_" + str(p.returncode))
    return p.stdout

def journal(unit: str, start: str, end: str):
    raw = call(["journalctl", "--utc", "--no-pager", "-o", "json",
                "--since", start + " UTC", "--until", end + " UTC",
                "-u", unit, "-n", "800"])
    rows = []
    for line in raw.splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        stamp = obj.get("__REALTIME_TIMESTAMP")
        try:
            utc = datetime.fromtimestamp(int(stamp) / 1000000,
                                         timezone.utc).isoformat()
        except (ValueError, TypeError, OverflowError, OSError):
            continue
        rows.append({"time_utc": utc, "message": str(obj.get("MESSAGE", "")),
                     "unit": str(obj.get("_SYSTEMD_UNIT", "")),
                     "identifier": str(obj.get("SYSLOG_IDENTIFIER", ""))})
    return rows

def safe_stage_rows(rows, exact_unit=STAMP_UNIT):
    result = {}
    # If transient stdout is logged only to a pipe, these may be empty.
    for row in rows:
        if row.get("unit") != exact_unit:
            continue
        message = row.get("message", "")
        key, separator, blob = message.partition("=")
        if not separator or key not in STAGES:
            continue
        try:
            item = json.loads(blob)
        except ValueError:
            result[key] = {"status": "UNPARSEABLE", "time_utc": row["time_utc"]}
            continue
        if not isinstance(item, dict):
            continue
        record = {"time_utc": row["time_utc"]}
        for k in ("status", "returncode", "refreshed", "refresh_reason",
                  "error_type"):
            if k in item and not SENSITIVE.search(k):
                val = item[k]
                if isinstance(val, (int, float, bool)) or val is None:
                    record[k] = val
                elif isinstance(val, str):
                    record[k] = val[:90] if (not SENSITIVE.search(val)
                        and re.fullmatch(r"[A-Za-z0-9_ .:-]{1,90}", val)
                        ) else "REDACTED"
        result[key] = record
    return result

def lifecycle(rows):
    events = []
    for row in rows:
        message = row["message"]
        # Only systemd manager lifecycle; ignore command lines/child payloads.
        if row["identifier"] != "systemd":
            continue
        for verb in ("Starting", "Started", "Stopping", "Stopped"):
            if message.startswith(verb + " spot-s8-"):
                events.append({"time_utc": row["time_utc"], "event": verb})
                break
        if "Consumed" in message and "wall clock time" in message:
            match = re.search(r"over (?:(\d+)min )?([0-9.]+)s wall clock time",
                              message)
            if match:
                events.append({"time_utc": row["time_utc"],
                               "event": "ResourceSummary",
                               "wall_seconds": round(60 * int(match[1] or 0)
                                                     + float(match[2]), 3)})
    return events

def show(name):
    props = ("LoadState,ActiveState,UnitFileState,WorkingDirectory")
    lines = call(["systemctl", "show", name, "--no-pager", "-p", props])
    return dict(line.split("=", 1) for line in lines.splitlines() if "=" in line)

def state_metadata(start: str, end: str):
    # Filenames/size/time only, no protected file contents, bounded scan.
    base = STATE
    if not base.is_dir():
        return {"state_directory_exists": False, "files_examined": 0,
                "files_in_window": []}
    window_start = datetime.strptime(start, "%Y-%m-%d %H:%M:%S").replace(
        tzinfo=timezone.utc).timestamp()
    window_end = datetime.strptime(end, "%Y-%m-%d %H:%M:%S").replace(
        tzinfo=timezone.utc).timestamp()
    examined, found = 0, []
    for current, dirs, files in os.walk(base, followlinks=False):
        dirs[:] = [d for d in dirs if not Path(current, d).is_symlink()]
        for name in files:
            examined += 1
            if examined > 5000:
                return {"state_directory_exists": True, "files_examined": examined,
                        "scan_truncated": True, "files_in_window": found[:60]}
            p = Path(current, name)
            try:
                st = p.lstat()
            except OSError:
                continue
            if not stat.S_ISREG(st.st_mode) or not window_start <= st.st_mtime <= window_end:
                continue
            rel = str(p.relative_to(base))
            if SENSITIVE.search(rel):
                continue
            found.append({"path": rel[:160], "mtime_utc":
                          datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
                          "bytes": st.st_size})
    found.sort(key=lambda obj: obj["mtime_utc"])
    return {"state_directory_exists": True, "files_examined": examined,
            "scan_truncated": False, "files_in_window": found[-60:]}

def output_location(run_id):
    # root creates only a new one-shot report folder, not app/runtime state.
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", run_id):
        raise ValueError("invalid_report_id")
    parent = ROOT.parent
    for p in (Path("/mnt/spot"), Path("/mnt/spot/ext"), parent):
        s = p.lstat()
        if not stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode):
            raise RuntimeError("unsafe_report_parent")
    if ROOT.is_symlink():
        raise RuntimeError("unsafe_report_root")
    created = not ROOT.exists()
    ROOT.mkdir(mode=0o755, exist_ok=True)
    root_mode = ROOT.lstat()
    if not stat.S_ISDIR(root_mode.st_mode) or stat.S_ISLNK(root_mode.st_mode):
        raise RuntimeError("unsafe_report_root")
    if created:
        # Root's login umask may be 0077; publish ONLY sanitized reports.
        os.chmod(ROOT, 0o755)
    destination = ROOT / run_id
    destination.mkdir(mode=0o755, exist_ok=False)
    os.chmod(destination, 0o755)
    return destination / "summary.json"

def export(summary, path):
    payload = (json.dumps(summary, ensure_ascii=True, sort_keys=True,
                          indent=2) + "\n").encode("ascii")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                 | getattr(os, "O_NOFOLLOW", 0), 0o644)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(path, 0o644)
    except BaseException:
        path.unlink(missing_ok=True)
        raise

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--since", default="2026-10-12 10:42:00")
    parser.add_argument("--until", default="2026-10-12 10:52:00")
    args = parser.parse_args(argv)
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    since = datetime.strptime(args.since, "%Y-%m-%d %H:%M:%S")
    until = datetime.strptime(args.until, "%Y-%m-%d %H:%M:%S")
    if not since < until or (until - since).total_seconds() > 7200:
        raise ValueError("invalid_utc_window")
    raw = journal(STAMP_UNIT, args.since, args.until)
    broker_rows = journal(BROKER, args.since, args.until)
    candidate_events = lifecycle(raw)
    resource = [e["wall_seconds"] for e in candidate_events
                if e["event"] == "ResourceSummary"]
    summary = {
        "model": "S8_READ_ONLY_TIMEOUT_EVIDENCE_EXPORT_V1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "target_release": "80f22e9ab00776d017f25d38b360307877e691f1",
        "operator_result_as_reported": "BLOCKED_TimeoutExpired",
        "transient_unit": STAMP_UNIT,
        "window_utc": {"since": args.since + "Z", "until": args.until + "Z"},
        "candidate_journal_rows": len(raw),
        "candidate_lifecycle": candidate_events,
        "candidate_stages_from_exact_transient": safe_stage_rows(raw),
        "candidate_wall_seconds_journal": resource,
        "configured_outer_wait_timeout_seconds": 405,
        "timeout_alignment": "MATCH_WITHIN_2S" if any(abs(sec - 405) <= 2
                                                   for sec in resource)
                             else "NOT_ESTABLISHED",
        "broker_journal_rows": len(broker_rows),
        "broker_lifecycle": lifecycle(broker_rows),
        "effective_units": {u: show(u) for u in UNITS},
        "legacy_timers": {u: show(u) for u in TIMERS},
        "paper_guard_present": PAPER_GUARD.exists() or PAPER_GUARD.is_symlink(),
        "bs_pointer_dropin_present": BS_DROP.exists() or BS_DROP.is_symlink(),
        "broker_pointer_dropin_present": BROKER_DROP.exists() or BROKER_DROP.is_symlink(),
        "candidate_state_metadata": state_metadata(args.since, args.until),
        "receipt_classification": "S8_NATURAL_UNVERIFIED_WITHOUT_EXACT_UNIT_STAGE_RECEIPTS",
        "raw_journal_exported": False,
        "credentials_exported": False,
        "runtime_mutation": False,
    }
    output = output_location(args.run_id)
    export(summary, output)
    print("S8_DIAGNOSTIC_REPORT=" + str(output))
    print("TIMEOUT_ALIGNMENT=" + summary["timeout_alignment"])
    print("EXACT_TRANSIENT_STAGES=" +
          str(len(summary["candidate_stages_from_exact_transient"])))
    print("RAW_LOG_EXPORTED=NO PAPER_CUTOVER=NO")
    return 0

if __name__ == "__main__":
    sys.exit(main())
