#!/usr/bin/env python3
from __future__ import annotations

"""Persistent guarded daemon for the Phase-B monthly historical audit.

The daemon repeatedly invokes the bounded cached-prefilter monthly runner.
It never relaxes the runner resource guard, never promotes trading authority,
and exits only on terminal audit COMPLETE, explicit stop-file, or fail-closed
unexpected/error conditions.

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

MODEL = "SPOT_V4_PHASE_B_40_MONTHLY_GUARDED_DAEMON_V1"
SCHEMA_VERSION = "1.0.0"
EXPECTED_TOTAL_PERIOD_TASKS = 3960
EXPECTED_PREFILTER_DIGEST = "3b38d4e0da6c9d956ea5a4655bbeb1d9cdcdb3581daf6a765af42a48f68171d6"


def iso_now() -> str:
    return datetime.now(UTC).isoformat()


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, sort_keys=True) + "\n", encoding="utf-8")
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
            raise RuntimeError("RUNNER_OUTPUT_NOT_OBJECT")
        return value
    raise RuntimeError("RUNNER_OUTPUT_EMPTY")


def state_payload(
    *,
    status: str,
    started_at: str,
    cycles: int,
    accepted_cycles: int,
    runner: dict[str, Any] | None,
    note: str | None = None,
) -> dict[str, Any]:
    monthly = (runner or {}).get("monthly_audit") or {}
    prefilter = (runner or {}).get("prefilter") or {}
    guard = monthly.get("resource_guard") or {}
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "pid": os.getpid(),
        "status": status,
        "started_at": started_at,
        "updated_at": iso_now(),
        "cycles": cycles,
        "accepted_cycles": accepted_cycles,
        "runner_status": (runner or {}).get("status"),
        "cached_period_tasks": monthly.get("cached_period_tasks"),
        "total_period_tasks": monthly.get("total_period_tasks"),
        "remaining_period_tasks": monthly.get("remaining_period_tasks"),
        "completed_symbol_count": monthly.get("completed_symbol_count"),
        "transient_error_count": monthly.get("transient_error_count"),
        "load1": guard.get("load1"),
        "guard_reasons": guard.get("reasons"),
        "prefilter_digest_sha256": prefilter.get("prefilter_digest_sha256"),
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
    p.add_argument("--cache-dir", type=Path, required=True)
    p.add_argument("--runner-max-period-tasks", type=int, default=3)
    p.add_argument("--max-load1", type=float, default=1.5)
    p.add_argument("--guard-wait-seconds", type=float, default=20.0)
    p.add_argument("--cycle-wait-seconds", type=float, default=1.0)
    p.add_argument("--transient-wait-seconds", type=float, default=120.0)
    p.add_argument("--state-file", type=Path, required=True)
    p.add_argument("--daemon-lock-file", type=Path, required=True)
    p.add_argument("--stop-file", type=Path, required=True)
    p.add_argument("--expected-total-period-tasks", type=int, default=EXPECTED_TOTAL_PERIOD_TASKS)
    p.add_argument("--expected-prefilter-digest", default=EXPECTED_PREFILTER_DIGEST)
    args = p.parse_args()

    if args.runner_max_period_tasks < 1:
        raise SystemExit("RUNNER_MAX_PERIOD_TASKS_MUST_BE_POSITIVE")
    if args.guard_wait_seconds <= 0 or args.cycle_wait_seconds < 0 or args.transient_wait_seconds <= 0:
        raise SystemExit("WAIT_SECONDS_INVALID")

    daemon_lock = acquire_lock(args.daemon_lock_file)
    if daemon_lock is None:
        print(json.dumps({"model": MODEL, "status": "SKIP_DAEMON_LOCKED"}, sort_keys=True))
        return 0

    started_at = iso_now()
    cycles = 0
    accepted_cycles = 0
    last_runner: dict[str, Any] | None = None
    atomic_json(args.state_file, state_payload(
        status="STARTING",
        started_at=started_at,
        cycles=cycles,
        accepted_cycles=accepted_cycles,
        runner=None,
    ))

    runner_path = args.repo_root / "scripts" / "spot_v4_phase_b_40_monthly_runner_v1.py"
    if not runner_path.exists():
        atomic_json(args.state_file, state_payload(
            status="HALT_RUNNER_MISSING",
            started_at=started_at,
            cycles=cycles,
            accepted_cycles=accepted_cycles,
            runner=None,
            note=str(runner_path),
        ))
        return 2

    while True:
        if args.stop_file.exists():
            atomic_json(args.state_file, state_payload(
                status="STOPPED_BY_STOP_FILE",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=last_runner,
                note=str(args.stop_file),
            ))
            return 0

        load1 = os.getloadavg()[0]
        if load1 > args.max_load1:
            payload = state_payload(
                status="WAIT_RESOURCE_GUARD",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=last_runner,
                note=f"PRECHECK_LOAD1:{load1:.6f}>{args.max_load1:.6f}",
            )
            payload["load1"] = load1
            atomic_json(args.state_file, payload)
            time.sleep(args.guard_wait_seconds)
            continue

        cmd = [
            sys.executable,
            str(runner_path),
            "--cache-dir", str(args.cache_dir),
            "--max-period-tasks", str(args.runner_max_period_tasks),
            "--max-load1", str(args.max_load1),
        ]
        proc = subprocess.run(
            cmd,
            cwd=str(args.repo_root),
            text=True,
            capture_output=True,
            check=False,
        )
        cycles += 1

        if proc.returncode != 0:
            atomic_json(args.state_file, state_payload(
                status="HALT_RUNNER_PROCESS_ERROR",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=last_runner,
                note=f"returncode={proc.returncode};stderr={proc.stderr[-500:]}",
            ))
            return 3

        try:
            current = parse_last_json(proc.stdout)
        except Exception as exc:
            atomic_json(args.state_file, state_payload(
                status="HALT_RUNNER_OUTPUT_ERROR",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=last_runner,
                note=f"{type(exc).__name__}:{exc}",
            ))
            return 4

        last_runner = current
        status = str(current.get("status") or "")
        prefilter = current.get("prefilter") or {}
        monthly = current.get("monthly_audit") or {}

        digest = prefilter.get("prefilter_digest_sha256")
        if digest is not None and digest != args.expected_prefilter_digest:
            atomic_json(args.state_file, state_payload(
                status="HALT_PREFILTER_DIGEST_MISMATCH",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=current,
                note=f"{digest}!={args.expected_prefilter_digest}",
            ))
            return 5

        total = monthly.get("total_period_tasks")
        if total is not None and int(total) != args.expected_total_period_tasks:
            atomic_json(args.state_file, state_payload(
                status="HALT_TOTAL_PERIOD_TASKS_MISMATCH",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=current,
                note=f"{total}!={args.expected_total_period_tasks}",
            ))
            return 6

        if status == "COMPLETE":
            atomic_json(args.state_file, state_payload(
                status="COMPLETE",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=current,
                note="TERMINAL_MONTHLY_AUDIT_COMPLETE_NO_AUTO_FINALIZER_NO_RAW1M",
            ))
            return 0

        if status == "IN_PROGRESS_BOUNDED":
            accepted_cycles += 1
            atomic_json(args.state_file, state_payload(
                status="RUNNING",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=current,
            ))
            time.sleep(args.cycle_wait_seconds)
            continue

        if status in {"SKIP_RESOURCE_GUARD", "DEFER_RESOURCE_GUARD"}:
            atomic_json(args.state_file, state_payload(
                status="WAIT_RESOURCE_GUARD",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=current,
            ))
            time.sleep(args.guard_wait_seconds)
            continue

        if status == "DEFER_TRANSIENT_SOURCE_ERROR":
            atomic_json(args.state_file, state_payload(
                status="WAIT_TRANSIENT_SOURCE_ERROR",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=current,
            ))
            time.sleep(args.transient_wait_seconds)
            continue

        if status == "SKIP_LOCKED":
            atomic_json(args.state_file, state_payload(
                status="WAIT_RUNNER_LOCK",
                started_at=started_at,
                cycles=cycles,
                accepted_cycles=accepted_cycles,
                runner=current,
            ))
            time.sleep(args.guard_wait_seconds)
            continue

        atomic_json(args.state_file, state_payload(
            status="HALT_UNKNOWN_RUNNER_STATUS",
            started_at=started_at,
            cycles=cycles,
            accepted_cycles=accepted_cycles,
            runner=current,
            note=status,
        ))
        return 7


if __name__ == "__main__":
    raise SystemExit(main())
