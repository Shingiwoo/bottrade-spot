#!/usr/bin/env python3
from __future__ import annotations

"""Continuous, execution-neutral v3.3.35 run producer for forward consumers.

This is deliberately separate from the completed 168h acceptance service. One
invocation runs exactly one canonical scanner cycle into a dedicated producer
root and appends a compact completed-run record only after the child exits.
It does not resolve acceptance outcomes, notify Telegram, execute orders, or
mutate the frozen acceptance root.

On the first cycle only, selected mutable scanner state is copied from the
completed acceptance root so lifecycle/gainer/forward episode continuity is not
silently reset. Raw acceptance run directories are never copied.
"""

import argparse
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any, Callable, Mapping

MODEL = "SPOT_FORWARD_READY_PRODUCER_V3335_V1"
SCHEMA_VERSION = "1.1.0"
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
BOOTSTRAP_NAMES = (
    "lifecycle_store_v3335.json",
    "gainer_persistence_v3335.json",
    "forward_high_mover_v3335.json",
    "forward_high_mover_v3335.jsonl",
)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    temp.replace(path)


def _append_jsonl(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


def _count_ready(path: Path) -> int:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    return len(payload) if isinstance(payload, list) else 0


def bootstrap_state(*, source_root: Path, producer_root: Path) -> list[str]:
    """Copy only known mutable state into an empty/new producer root.

    Existing destination files are never overwritten. Symlink sources are
    rejected so bootstrap cannot escape the frozen acceptance root.
    """
    copied: list[str] = []
    if not source_root.is_dir():
        return copied
    producer_root.mkdir(parents=True, exist_ok=True)
    for name in BOOTSTRAP_NAMES:
        source = source_root / name
        destination = producer_root / name
        if destination.exists():
            continue
        if source.is_symlink() or not source.is_file():
            continue
        shutil.copy2(source, destination, follow_symlinks=False)
        copied.append(name)
    return copied


def run_cycle(
    *,
    target: Path,
    producer_root: Path,
    bootstrap_root: Path | None = None,
    max_symbols: int = 400,
    workers: int = 8,
    revalidation_workers: int = 6,
    observed_at: datetime | None = None,
    runner: Callable[..., Any] = subprocess.run,
) -> tuple[int, dict[str, Any]]:
    if not target.is_dir():
        raise RuntimeError(f"TARGET_NOT_FOUND:{target}")
    python = target / ".venv" / "bin" / "python"
    scanner = target / "coin_screener_v3_3.py"
    if not python.is_file():
        raise RuntimeError(f"PYTHON_NOT_FOUND:{python}")
    if not scanner.is_file():
        raise RuntimeError(f"SCANNER_NOT_FOUND:{scanner}")

    producer_root.mkdir(parents=True, exist_ok=True)
    marker_path = producer_root / "PRODUCER_READY.json"
    source_root = bootstrap_root or target / "shadow_acceptance_v3335"
    bootstrapped = [] if marker_path.exists() else bootstrap_state(
        source_root=source_root,
        producer_root=producer_root,
    )

    now = observed_at or datetime.now(UTC)
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    output_dir = producer_root / f"run_{stamp}"
    log_path = producer_root / f"run_{stamp}.log"
    runs_path = producer_root / "runs.jsonl"
    status_path = producer_root / "producer_status.json"

    child_env = dict(os.environ)
    child_env["SCREENER_LIFECYCLE_STORE"] = str((producer_root / "lifecycle_store_v3335.json").resolve())
    child_env["SCREENER_SHADOW_MODE"] = "1"
    child_env["SCREENER_ENFORCE_MODE_QUARANTINE"] = "1"
    child_env["SCREENER_GAINER_PERSISTENCE_STORE"] = str((producer_root / "gainer_persistence_v3335.json").resolve())
    child_env["SCREENER_FORWARD_TRACKER_STORE"] = str((producer_root / "forward_high_mover_v3335.json").resolve())
    child_env["SCREENER_FORWARD_TRACKER_JOURNAL"] = str((producer_root / "forward_high_mover_v3335.jsonl").resolve())

    command = [
        str(python),
        str(scanner),
        "--max-symbols",
        str(max(1, int(max_symbols))),
        "--workers",
        str(max(1, int(workers))),
        "--revalidation-workers",
        str(max(1, int(revalidation_workers))),
        "--pump-table-mode",
        "compact",
        "--output-dir",
        str(output_dir),
        "--log-level",
        "INFO",
    ]

    started_at = datetime.now(UTC)
    with log_path.open("w", encoding="utf-8") as log_handle:
        completed = runner(
            command,
            cwd=target,
            env=child_env,
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            check=False,
        )
    completed_at = datetime.now(UTC)
    child_rc = int(getattr(completed, "returncode", 1))
    ready_file = output_dir / "hasil_ready_signal_v3_3.json"
    ready_count = _count_ready(ready_file)

    run_row = {
        "schema_version": SCHEMA_VERSION,
        "producer_model": MODEL,
        "started_at": started_at.isoformat(),
        "completed_at": completed_at.isoformat(),
        "exit_code": child_rc,
        "output_dir": str(output_dir),
        "log_path": str(log_path),
        "ready_total": ready_count,
    }
    _append_jsonl(runs_path, run_row)

    cycle_ok = child_rc == 0
    status = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "execution_effect": EXECUTION_EFFECT,
        "cycle_status": "PASS" if cycle_ok else "ERROR",
        "cycle_at": completed_at.isoformat(),
        "child_exit_code": child_rc,
        "ready_total": ready_count,
        "output_dir": str(output_dir),
        "ready_file": str(ready_file),
        "runs_path": str(runs_path),
        "forward_tracker": str(producer_root / "forward_high_mover_v3335.json"),
        "producer_root": str(producer_root),
        "bootstrap_root": str(source_root),
        "bootstrapped_files": bootstrapped,
        "production_gate_change": PRODUCTION_GATE_CHANGE,
    }
    _atomic_json(status_path, status)
    if cycle_ok:
        _atomic_json(
            marker_path,
            {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "producer_root": str(producer_root),
                "last_success_at": completed_at.isoformat(),
                "last_success_output_dir": str(output_dir),
                "execution_effect": EXECUTION_EFFECT,
                "production_gate_change": PRODUCTION_GATE_CHANGE,
            },
        )
    return (0 if cycle_ok else 2), status


def _print(status: Mapping[str, Any]) -> None:
    print(MODEL)
    print("EXECUTION_EFFECT=NONE")
    print(f"CYCLE_STATUS={status.get('cycle_status')}")
    print(f"CYCLE_AT={status.get('cycle_at')}")
    print(f"CHILD_EXIT_CODE={status.get('child_exit_code')}")
    print(f"READY_TOTAL={status.get('ready_total')}")
    print("BOOTSTRAPPED_FILES=" + json.dumps(status.get("bootstrapped_files") or []))
    print(f"OUTPUT_DIR={status.get('output_dir')}")
    print(f"PRODUCER_ROOT={status.get('producer_root')}")
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="One continuous forward READY producer cycle")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--producer-root", default="")
    parser.add_argument("--bootstrap-root", default="")
    parser.add_argument("--max-symbols", type=int, default=400)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--revalidation-workers", type=int, default=6)
    args = parser.parse_args()

    target = Path(args.target)
    producer_root = Path(args.producer_root) if args.producer_root else target / "forward_runtime_v3335"
    bootstrap_root = Path(args.bootstrap_root) if args.bootstrap_root else target / "shadow_acceptance_v3335"
    try:
        rc, status = run_cycle(
            target=target,
            producer_root=producer_root,
            bootstrap_root=bootstrap_root,
            max_symbols=args.max_symbols,
            workers=args.workers,
            revalidation_workers=args.revalidation_workers,
        )
    except Exception as exc:
        print(MODEL)
        print("CYCLE_STATUS=FATAL")
        print(f"ERROR={type(exc).__name__}:{exc}")
        print("EXECUTION_EFFECT=NONE")
        print("PRODUCTION_GATE_CHANGE=NO")
        return 2
    _print(status)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
