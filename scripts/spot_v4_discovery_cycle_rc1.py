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
import subprocess
from typing import Any, Callable, Mapping

MODEL = "SPOT_V4_RC1_NATIVE_DISCOVERY_V1"
VERSION = "4.0.0-rc1-paper"
SCHEMA_VERSION = "1.0.0"
PAPER_OWNER = True
LIVE_ORDER_CHANGE = "NO"
DISCOVERY_POLICY = "V4_NATIVE_FRESH_STATE_INHERITED_VALIDATED_DISCOVERY"
LEGACY_RUNTIME_FRAGMENT = "/home/coin_screener_v3_3_35_package"
# POSIX shells maintain `_` as transient command bookkeeping (typically the
# last command path). It is not an application configuration dependency and may
# legitimately point at the old interpreter while tests/deploy commands are
# launched explicitly. All other environment keys remain fail-closed.
INERT_PARENT_ENV_KEYS = frozenset({"_"})
LEGACY_DISCOVERY_WORKERS = 8
S8_DISCOVERY_WORKERS = 12
DEFAULT_DISCOVERY_WORKERS = (
    S8_DISCOVERY_WORKERS
    if os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "").strip()
    else LEGACY_DISCOVERY_WORKERS
)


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


def run_cycle(
    *,
    git_root: Path,
    runtime_root: Path,
    python_path: Path | None = None,
    max_symbols: int = 400,
    workers: int = DEFAULT_DISCOVERY_WORKERS,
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
        # The inherited scanner's own READY output is diagnostic only. READY
        # ownership is resolved downstream by the shared Phase-8D authority
        # contract; discovery never owns canonical READY.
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
    # Opt-in, storage-only flag. Disabled unless the frozen S8 owner explicitly
    # enables it after scanner SHA pin and consumer contract verification.
    if os.environ.get("SPOT_V4_S8_DISCOVERY_OMIT_CSV") == "1":
        command.append("--omit-csv")
    if os.environ.get("SPOT_V4_S8_DISCOVERY_COMPACT_JSON") == "1":
        command.append("--compact-json")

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
    parser.add_argument("--workers", type=int, default=DEFAULT_DISCOVERY_WORKERS)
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
