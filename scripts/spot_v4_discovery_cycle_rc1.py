#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4.0.0-rc1 native discovery producer.

This producer deliberately does not read or bootstrap mutable v3.3.35 runtime
state. It reuses the validated scanner/discovery implementation from the V4 app
snapshot, but gives it a fresh V4-owned lifecycle, gainer persistence and
high-mover journal. Any legacy/core READY output created by the inherited
scanner cycle is retained only as diagnostic evidence and is never a V4 paper
signal source.
"""

import argparse
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Callable, Mapping

MODEL = "SPOT_V4_RC1_NATIVE_DISCOVERY_V1"
VERSION = "4.0.0-rc1-paper"
SCHEMA_VERSION = "1.0.0"
PAPER_OWNER = True
LIVE_ORDER_CHANGE = "NO"
DISCOVERY_POLICY = "V4_NATIVE_FRESH_STATE_INHERITED_VALIDATED_DISCOVERY"
LEGACY_RUNTIME_FRAGMENT = "/home/coin_screener_v3_3_35_package"
# Discovery run directories are diagnostic cycle artifacts, not canonical
# paper/research evidence. Keep a six-hour operational window while always
# retaining at least the newest 24 valid runs (roughly six hours at 15m cadence).
DISCOVERY_RUN_RETENTION_MODEL = "SPOT_V4_DISCOVERY_RUN_RETENTION_V1"
DISCOVERY_RUN_RETENTION_HOURS = 6
DISCOVERY_RUN_RETENTION_MIN_RUNS = 24
DISCOVERY_RUN_NAME_RE = re.compile(r"^run_([0-9]{8}T[0-9]{6}Z)$")
RETENTION_ERROR_LIMIT = 8
# POSIX shells maintain `_` as transient command bookkeeping (typically the
# last command path). It is not an application configuration dependency and may
# legitimately point at the old interpreter while tests/deploy commands are
# launched explicitly. All other environment keys remain fail-closed.
INERT_PARENT_ENV_KEYS = frozenset({"_"})


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(dict(payload), ensure_ascii=False, sort_keys=True, default=str) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def parse_ts(value: str) -> datetime:
    stamp = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def read_cutover(runtime_root: Path) -> datetime:
    path = runtime_root / "CUTOVER_AT"
    if not path.is_file():
        raise RuntimeError(f"CUTOVER_REQUIRED:{path}")
    try:
        return parse_ts(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise RuntimeError(f"CUTOVER_INVALID:{path}") from exc


def count_ready(path: Path) -> int:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    return len(payload) if isinstance(payload, list) else 0


def legacy_runtime_env_keys(env: Mapping[str, Any]) -> list[str]:
    """Return config-like key names only; never expose env values/secrets.

    The shell-maintained `_` key is intentionally ignored because it records
    process-launch bookkeeping rather than an application configuration input.
    Every other key containing the legacy runtime path remains forbidden.
    """
    return sorted(
        str(key)
        for key, value in env.items()
        if str(key) not in INERT_PARENT_ENV_KEYS
        and LEGACY_RUNTIME_FRAGMENT in str(value or "")
    )


def parse_discovery_run_timestamp(name: str) -> datetime | None:
    """Parse only canonical ``run_YYYYMMDDTHHMMSSZ`` directory names."""
    match = DISCOVERY_RUN_NAME_RE.fullmatch(str(name))
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)
    except ValueError:
        return None


def _valid_discovery_run_dirs(discovery_dir: Path) -> tuple[list[tuple[datetime, Path]], list[str]]:
    """Enumerate bounded deletion candidates without following symlink dirs."""
    runs: list[tuple[datetime, Path]] = []
    errors: list[str] = []
    try:
        children = list(discovery_dir.iterdir()) if discovery_dir.is_dir() else []
    except OSError as exc:
        return [], [f"ENUMERATION:{type(exc).__name__}"]

    for child in children:
        try:
            if child.is_symlink() or not child.is_dir():
                continue
            timestamp = parse_discovery_run_timestamp(child.name)
            if timestamp is None:
                continue
            runs.append((timestamp, child))
        except OSError as exc:
            if len(errors) < RETENTION_ERROR_LIMIT:
                errors.append(f"ENTRY:{child.name}:{type(exc).__name__}")
    runs.sort(key=lambda item: (item[0], item[1].name))
    return runs, errors


def apply_discovery_run_retention(
    discovery_dir: Path,
    *,
    retention_now: datetime | None = None,
) -> dict[str, Any]:
    """Prune old diagnostic run directories with a time window plus floor.

    A run is removable only when BOTH are true:
      1. its timestamp is older than ``DISCOVERY_RUN_RETENTION_HOURS``; and
      2. it is not among the newest ``DISCOVERY_RUN_RETENTION_MIN_RUNS``.

    This function never scans outside ``discovery_dir`` and ignores anything
    that is not a canonical run directory. Canonical paper/research/state
    evidence therefore remains outside its deletion scope.
    """
    now = retention_now or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)
    else:
        now = now.astimezone(UTC)

    valid_runs, errors = _valid_discovery_run_dirs(discovery_dir)
    cutoff = now - timedelta(hours=DISCOVERY_RUN_RETENTION_HOURS)
    protected = {
        path
        for _, path in valid_runs[-DISCOVERY_RUN_RETENTION_MIN_RUNS:]
    }
    candidates = [
        path for timestamp, path in valid_runs
        if timestamp < cutoff and path not in protected
    ]

    deleted = 0
    delete_errors: list[str] = []
    root = discovery_dir.resolve()
    for candidate in candidates:
        try:
            if candidate.is_symlink():
                raise RuntimeError("SYMLINK_BLOCKED")
            if candidate.parent.resolve() != root:
                raise RuntimeError("PARENT_GUARD")
            if parse_discovery_run_timestamp(candidate.name) is None:
                raise RuntimeError("NAME_GUARD")
            shutil.rmtree(candidate)
            deleted += 1
        except Exception as exc:
            if len(delete_errors) < RETENTION_ERROR_LIMIT:
                delete_errors.append(f"DELETE:{candidate.name}:{type(exc).__name__}")

    all_errors = (errors + delete_errors)[:RETENTION_ERROR_LIMIT]
    valid_after, after_errors = _valid_discovery_run_dirs(discovery_dir)
    for error in after_errors:
        if len(all_errors) < RETENTION_ERROR_LIMIT:
            all_errors.append(error)

    if all_errors:
        retention_status = "PARTIAL_ERROR"
    elif candidates:
        retention_status = "PASS_PRUNED"
    else:
        retention_status = "PASS_NOOP"

    return {
        "retention_model": DISCOVERY_RUN_RETENTION_MODEL,
        "retention_status": retention_status,
        "retention_hours": DISCOVERY_RUN_RETENTION_HOURS,
        "retention_min_runs": DISCOVERY_RUN_RETENTION_MIN_RUNS,
        "retention_valid_run_count_before": len(valid_runs),
        "retention_candidate_count": len(candidates),
        "retention_deleted_count": deleted,
        "retention_delete_failed_count": max(0, len(candidates) - deleted),
        "retention_retained_count": len(valid_after),
        "retention_errors": all_errors,
    }


def run_cycle(
    *,
    git_root: Path,
    runtime_root: Path,
    python_path: Path | None = None,
    max_symbols: int = 400,
    workers: int = 8,
    revalidation_workers: int = 6,
    observed_at: datetime | None = None,
    runner: Callable[..., Any] = subprocess.run,
) -> tuple[int, dict[str, Any]]:
    git_root = git_root.resolve()
    runtime_root = runtime_root.resolve()
    cutover = read_cutover(runtime_root)
    now = observed_at or datetime.now(UTC)
    if now + timedelta(seconds=1) < cutover:
        raise RuntimeError("CYCLE_BEFORE_CUTOVER")

    scanner = git_root / "coin_screener_v3_3.py"
    # Do not call Path.resolve() on a virtualenv interpreter. On Linux the
    # venv's bin/python is normally a symlink to /usr/bin/python3; resolving it
    # before exec bypasses pyvenv.cfg and therefore the venv site-packages.
    # Keep the absolute venv path while preserving the symlink itself.
    python = (python_path or runtime_root / ".venv" / "bin" / "python").absolute()
    if not scanner.is_file():
        raise RuntimeError(f"V4_SCANNER_NOT_FOUND:{scanner}")
    if not python.is_file():
        raise RuntimeError(f"V4_PYTHON_NOT_FOUND:{python}")

    state_dir = runtime_root / "state"
    discovery_dir = runtime_root / "discovery"
    logs_dir = runtime_root / "logs"
    state_dir.mkdir(parents=True, exist_ok=True)
    discovery_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    output_dir = discovery_dir / f"run_{stamp}"
    log_path = logs_dir / f"discovery_{stamp}.log"
    tracker = state_dir / "forward_high_mover_v4.json"
    tracker_journal = state_dir / "forward_high_mover_v4.jsonl"

    child_env = dict(os.environ)
    child_env.update({
        "SPOT_ACTIVE_VERSION": VERSION,
        "SPOT_V4_PAPER_OWNER": "true",
        "LIVE_TRADING": "false",
        "BLOCK_LIVE_ORDER": "true",
        "SCREENER_LIFECYCLE_STORE": str(state_dir / "lifecycle_store_v4.json"),
        "SCREENER_SHADOW_MODE": "1",
        "SCREENER_ENFORCE_MODE_QUARANTINE": "1",
        "SCREENER_GAINER_PERSISTENCE_STORE": str(state_dir / "gainer_persistence_v4.json"),
        "SCREENER_FORWARD_TRACKER_STORE": str(tracker),
        "SCREENER_FORWARD_TRACKER_JOURNAL": str(tracker_journal),
        # The inherited scanner's own READY output is diagnostic only. V4 RC1
        # paper READY ownership belongs to the generation-rearm cycle.
        "SPOT_V4_LEGACY_READY_DIAGNOSTIC_ONLY": "true",
    })
    legacy_env_keys = legacy_runtime_env_keys(child_env)
    if legacy_env_keys:
        raise RuntimeError("V3335_ENV_DEPENDENCY_FORBIDDEN_KEYS:" + ",".join(legacy_env_keys))

    command = [
        str(python), str(scanner),
        "--max-symbols", str(max(1, int(max_symbols))),
        "--workers", str(max(1, int(workers))),
        "--revalidation-workers", str(max(1, int(revalidation_workers))),
        "--pump-table-mode", "compact",
        "--output-dir", str(output_dir),
        "--log-level", "INFO",
    ]

    started_at = datetime.now(UTC)
    with log_path.open("w", encoding="utf-8") as log_handle:
        completed = runner(
            command,
            cwd=git_root,
            env=child_env,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            check=False,
        )
    completed_at = datetime.now(UTC)
    child_rc = int(getattr(completed, "returncode", 1))
    legacy_ready = output_dir / "hasil_ready_signal_v3_3.json"
    legacy_ready_count = count_ready(legacy_ready)
    retention = apply_discovery_run_retention(discovery_dir, retention_now=completed_at)

    row = {
        "model": MODEL,
        "version": VERSION,
        "schema_version": SCHEMA_VERSION,
        "started_at": started_at.isoformat(),
        "completed_at": completed_at.isoformat(),
        "cutover_at": cutover.isoformat(),
        "exit_code": child_rc,
        "python_executable": str(python),
        "python_symlink_preserved": python.is_symlink(),
        "output_dir": str(output_dir),
        "log_path": str(log_path),
        "tracker": str(tracker),
        "tracker_journal": str(tracker_journal),
        "legacy_ready_diagnostic_count": legacy_ready_count,
        "legacy_ready_used_by_v4": False,
        "legacy_runtime_env_dependency": False,
        **retention,
    }
    append_jsonl(state_dir / "discovery_runs.jsonl", row)

    status = {
        **row,
        "cycle_status": "PASS" if child_rc == 0 else "ERROR",
        "discovery_policy": DISCOVERY_POLICY,
        "paper_owner": PAPER_OWNER,
        "v3335_runtime_state_bootstrapped": False,
        "v3335_forward_tracker_consumed": False,
        "v3335_env_path_dependency": False,
        "v4_tracker_owned": True,
        "live_order_change": LIVE_ORDER_CHANGE,
    }
    atomic_json(state_dir / "discovery_status.json", status)
    if child_rc == 0:
        atomic_json(state_dir / "DISCOVERY_READY.json", {
            "model": MODEL,
            "version": VERSION,
            "last_success_at": completed_at.isoformat(),
            "tracker": str(tracker),
            "cutover_at": cutover.isoformat(),
            "python_executable": str(python),
            "legacy_ready_used_by_v4": False,
            "v3335_env_path_dependency": False,
            "live_order_change": LIVE_ORDER_CHANGE,
            "retention_model": retention["retention_model"],
            "retention_hours": retention["retention_hours"],
            "retention_min_runs": retention["retention_min_runs"],
        })
    return (0 if child_rc == 0 else 2), status


def print_compact(status: Mapping[str, Any]) -> None:
    print(MODEL)
    print(f"VERSION={VERSION}")
    print(f"CYCLE_STATUS={status.get('cycle_status')}")
    print(f"CUTOVER_AT={status.get('cutover_at')}")
    print(f"PYTHON_EXECUTABLE={status.get('python_executable')}")
    print(f"PYTHON_SYMLINK_PRESERVED={str(bool(status.get('python_symlink_preserved'))).upper()}")
    print(f"TRACKER={status.get('tracker')}")
    print(f"LEGACY_READY_DIAGNOSTIC_COUNT={status.get('legacy_ready_diagnostic_count', 0)}")
    print(f"RETENTION_MODEL={status.get('retention_model')}")
    print(f"RETENTION_STATUS={status.get('retention_status')}")
    print(f"RETENTION_HOURS={status.get('retention_hours')}")
    print(f"RETENTION_MIN_RUNS={status.get('retention_min_runs')}")
    print(f"RETENTION_VALID_RUN_COUNT_BEFORE={status.get('retention_valid_run_count_before', 0)}")
    print(f"RETENTION_CANDIDATE_COUNT={status.get('retention_candidate_count', 0)}")
    print(f"RETENTION_DELETED_COUNT={status.get('retention_deleted_count', 0)}")
    print(f"RETENTION_DELETE_FAILED_COUNT={status.get('retention_delete_failed_count', 0)}")
    print(f"RETENTION_RETAINED_COUNT={status.get('retention_retained_count', 0)}")
    print("LEGACY_READY_USED_BY_V4=FALSE")
    print("V3335_RUNTIME_STATE_BOOTSTRAPPED=FALSE")
    print("V3335_FORWARD_TRACKER_CONSUMED=FALSE")
    print("V3335_ENV_PATH_DEPENDENCY=FALSE")
    print("V4_TRACKER_OWNED=TRUE")
    print("PAPER_OWNER=TRUE")
    print("LIVE_ORDER_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="Run one V4.0.0-rc1 native discovery cycle")
    parser.add_argument("--git-root", type=Path, default=Path("/home/bottrade-spot-sync"))
    parser.add_argument("--runtime-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1"))
    parser.add_argument("--python", type=Path, default=None)
    parser.add_argument("--max-symbols", type=int, default=400)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--revalidation-workers", type=int, default=6)
    args = parser.parse_args()
    try:
        rc, status = run_cycle(
            git_root=args.git_root,
            runtime_root=args.runtime_root,
            python_path=args.python,
            max_symbols=args.max_symbols,
            workers=args.workers,
            revalidation_workers=args.revalidation_workers,
        )
    except Exception as exc:
        print(MODEL)
        print("CYCLE_STATUS=FATAL")
        print(f"ERROR={type(exc).__name__}:{exc}")
        print("LIVE_ORDER_CHANGE=NO")
        return 2
    print_compact(status)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
