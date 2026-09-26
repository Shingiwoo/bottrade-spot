#!/usr/bin/env python3
from __future__ import annotations

"""Persistent guarded Phase-B H2.2 raw-1m archive collector daemon.

Invokes the canonical low-impact H2.2 autocollector one symbol at a time.
It pauses on critical workloads/resource guards, retries bounded partial
errors, and exits at H2.2 COMPLETE. It never starts H2.3 automatically.

RESEARCH_ONLY. No READY/PAPER/Telegram/BE/live authority.
"""

import argparse
from datetime import UTC, datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

MODEL = "SPOT_V4_PHASE_B_H2_2_GUARDED_DAEMON_V1"
SCHEMA_VERSION = "1.0.0"


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def acquire_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def parse_last_json(stdout: str) -> dict[str, Any]:
    for line in reversed(stdout.splitlines()):
        text = line.strip()
        if not text:
            continue
        value = json.loads(text)
        if not isinstance(value, dict):
            raise RuntimeError("COLLECTOR_OUTPUT_NOT_OBJECT")
        return value
    raise RuntimeError("COLLECTOR_OUTPUT_EMPTY")


def state_payload(
    *,
    status: str,
    started_at: str,
    cycles: int,
    pass_cycles: int,
    partial_errors: int,
    consecutive_partial_errors: int,
    collector: dict[str, Any] | None,
    note: str | None = None,
) -> dict[str, Any]:
    c = collector or {}
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "pid": os.getpid(),
        "status": status,
        "started_at": started_at,
        "updated_at": iso_now(),
        "cycles": cycles,
        "pass_cycles": pass_cycles,
        "partial_errors": partial_errors,
        "consecutive_partial_errors": consecutive_partial_errors,
        "collector_status": c.get("status"),
        "cohort_symbols_sha256": c.get("cohort_symbols_sha256"),
        "completed_count": c.get("completed_count"),
        "remaining_count": c.get("remaining_count"),
        "selected_symbols": c.get("selected_symbols"),
        "active_critical_services": c.get("active_critical_services"),
        "resource_guard": c.get("resource_guard"),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    if note is not None:
        payload["note"] = note
    return payload


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo-root", type=Path, required=True)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--cohort", type=Path, required=True)
    p.add_argument("--state-root", type=Path, required=True)
    p.add_argument("--source-git-sha", required=True)
    p.add_argument("--max-symbols-per-cycle", type=int, default=1)
    p.add_argument("--max-files-per-symbol", type=int, default=8)
    p.add_argument("--runtime-max-sec", type=int, default=300)
    p.add_argument("--sleep-between-symbols", type=float, default=5.0)
    p.add_argument("--guard-wait-seconds", type=float, default=30.0)
    p.add_argument("--pass-wait-seconds", type=float, default=5.0)
    p.add_argument("--partial-error-wait-seconds", type=float, default=120.0)
    p.add_argument("--max-consecutive-partial-errors", type=int, default=5)
    p.add_argument("--max-load1", type=float, default=1.5)
    p.add_argument("--min-free-gib", type=float, default=120.0)
    p.add_argument("--min-available-memory-gib", type=float, default=3.0)
    p.add_argument("--daemon-state-file", type=Path, required=True)
    p.add_argument("--daemon-lock-file", type=Path, required=True)
    p.add_argument("--stop-file", type=Path, required=True)
    args = p.parse_args()

    daemon_lock = acquire_lock(args.daemon_lock_file)
    if daemon_lock is None:
        print(json.dumps({"model": MODEL, "status": "SKIP_DAEMON_LOCKED"}, sort_keys=True))
        return 0

    collector = args.repo_root / "scripts" / "spot_v4_h2_2_archive_autocollector_v1.py"
    downloader = args.repo_root / "scripts" / "spot_v4_h2_2_binance_spot_1m_archive_v1.py"
    if not collector.exists() or not downloader.exists():
        raise SystemExit("COLLECTOR_OR_DOWNLOADER_MISSING")

    started_at = iso_now()
    cycles = 0
    pass_cycles = 0
    partial_errors = 0
    consecutive_partial_errors = 0
    last: dict[str, Any] | None = None

    atomic_json(args.daemon_state_file, state_payload(
        status="STARTING",
        started_at=started_at,
        cycles=cycles,
        pass_cycles=pass_cycles,
        partial_errors=partial_errors,
        consecutive_partial_errors=consecutive_partial_errors,
        collector=None,
    ))

    while True:
        if args.stop_file.exists():
            atomic_json(args.daemon_state_file, state_payload(
                status="STOPPED_BY_STOP_FILE",
                started_at=started_at,
                cycles=cycles,
                pass_cycles=pass_cycles,
                partial_errors=partial_errors,
                consecutive_partial_errors=consecutive_partial_errors,
                collector=last,
                note=str(args.stop_file),
            ))
            return 0

        cmd = [
            sys.executable, str(collector),
            "--root", str(args.root),
            "--cohort", str(args.cohort),
            "--downloader", str(downloader),
            "--state-root", str(args.state_root),
            "--source-git-sha", args.source_git_sha,
            "--max-symbols-per-cycle", str(args.max_symbols_per_cycle),
            "--max-files-per-symbol", str(args.max_files_per_symbol),
            "--runtime-max-sec", str(args.runtime_max_sec),
            "--sleep-between-symbols", str(args.sleep_between_symbols),
            "--min-free-gib", str(args.min_free_gib),
            "--max-load1", str(args.max_load1),
            "--min-available-memory-gib", str(args.min_available_memory_gib),
        ]
        proc = subprocess.run(cmd, cwd=str(args.repo_root), text=True, capture_output=True, check=False)
        cycles += 1

        try:
            current = parse_last_json(proc.stdout)
        except Exception as exc:
            atomic_json(args.daemon_state_file, state_payload(
                status="HALT_COLLECTOR_OUTPUT_ERROR",
                started_at=started_at,
                cycles=cycles,
                pass_cycles=pass_cycles,
                partial_errors=partial_errors,
                consecutive_partial_errors=consecutive_partial_errors,
                collector=last,
                note=f"returncode={proc.returncode};{type(exc).__name__}:{exc};stderr={proc.stderr[-500:]}",
            ))
            return 3

        last = current
        status = str(current.get("status") or "")

        if status == "COMPLETE" and proc.returncode == 0:
            atomic_json(args.daemon_state_file, state_payload(
                status="COMPLETE",
                started_at=started_at,
                cycles=cycles,
                pass_cycles=pass_cycles,
                partial_errors=partial_errors,
                consecutive_partial_errors=consecutive_partial_errors,
                collector=current,
                note="TERMINAL_H2_2_COMPLETE_NO_AUTO_H2_3",
            ))
            return 0

        if status == "PASS" and proc.returncode == 0:
            pass_cycles += 1
            consecutive_partial_errors = 0
            atomic_json(args.daemon_state_file, state_payload(
                status="RUNNING",
                started_at=started_at,
                cycles=cycles,
                pass_cycles=pass_cycles,
                partial_errors=partial_errors,
                consecutive_partial_errors=consecutive_partial_errors,
                collector=current,
            ))
            time.sleep(args.pass_wait_seconds)
            continue

        if status in {"SKIP_CRITICAL_WORKLOAD", "SKIP_RESOURCE_GUARD", "SKIP_LOCKED"} and proc.returncode == 0:
            atomic_json(args.daemon_state_file, state_payload(
                status="WAIT_GUARD",
                started_at=started_at,
                cycles=cycles,
                pass_cycles=pass_cycles,
                partial_errors=partial_errors,
                consecutive_partial_errors=consecutive_partial_errors,
                collector=current,
            ))
            time.sleep(args.guard_wait_seconds)
            continue

        if status == "PARTIAL_ERROR":
            partial_errors += 1
            consecutive_partial_errors += 1
            if consecutive_partial_errors >= args.max_consecutive_partial_errors:
                atomic_json(args.daemon_state_file, state_payload(
                    status="HALT_REPEATED_PARTIAL_ERROR",
                    started_at=started_at,
                    cycles=cycles,
                    pass_cycles=pass_cycles,
                    partial_errors=partial_errors,
                    consecutive_partial_errors=consecutive_partial_errors,
                    collector=current,
                    note=f"returncode={proc.returncode}",
                ))
                return 4
            atomic_json(args.daemon_state_file, state_payload(
                status="WAIT_PARTIAL_ERROR",
                started_at=started_at,
                cycles=cycles,
                pass_cycles=pass_cycles,
                partial_errors=partial_errors,
                consecutive_partial_errors=consecutive_partial_errors,
                collector=current,
                note=f"returncode={proc.returncode}",
            ))
            time.sleep(args.partial_error_wait_seconds)
            continue

        atomic_json(args.daemon_state_file, state_payload(
            status="HALT_UNKNOWN_COLLECTOR_STATUS",
            started_at=started_at,
            cycles=cycles,
            pass_cycles=pass_cycles,
            partial_errors=partial_errors,
            consecutive_partial_errors=consecutive_partial_errors,
            collector=current,
            note=f"status={status};returncode={proc.returncode};stderr={proc.stderr[-500:]}",
        ))
        return 5


if __name__ == "__main__":
    raise SystemExit(main())
