#!/usr/bin/env python3
from __future__ import annotations

"""Low-impact H2.2 archive auto-collector for a frozen anchor cohort."""

import argparse
from datetime import UTC, datetime
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any, Mapping

MODEL = "SPOT_V4_H2_2_ARCHIVE_AUTOCOLLECTOR_V1"
SCHEMA_VERSION = "1.1.0"
ALLOWED_COHORT_MODELS = frozenset({"SPOT_V4_H2_2_ANCHOR_COHORT_V1", "SPOT_V4_PHASE_B_40_COHORT_V1"})

DEFAULT_ROOT = Path("/mnt/bottrade-data")
DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_COHORT = DEFAULT_RUNTIME_ROOT / "app/config/spot_v4_h2_2_anchor_cohort_v1.json"
DEFAULT_DOWNLOADER = DEFAULT_RUNTIME_ROOT / "app/scripts/spot_v4_h2_2_binance_spot_1m_archive_v1.py"
DEFAULT_STATE = DEFAULT_ROOT / "market/binance/spot/manifests/h2_2_autocollector_v1"

DEFAULT_MAX_SYMBOLS_PER_CYCLE = 2
DEFAULT_MAX_FILES_PER_SYMBOL = 64
DEFAULT_SLEEP_BETWEEN_SYMBOLS = 30.0
DEFAULT_RUNTIME_MAX_SEC = 1500
DEFAULT_MIN_FREE_GIB = 120.0
DEFAULT_MAX_LOAD1 = 1.5
DEFAULT_MIN_AVAILABLE_MEMORY_GIB = 3.0
CRITICAL_SERVICES = (
    "spot-v4-a2-incremental-refresh-v1.service",
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)


def _iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _symbols_sha256(symbols: list[str]) -> str:
    return hashlib.sha256(("\n".join(symbols) + "\n").encode("utf-8")).hexdigest()


def _atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _append_jsonl(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(value, sort_keys=True) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise RuntimeError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _classify_downloader_result(code: int, payload: Mapping[str, Any] | None) -> str:
    """Classify one bounded downloader invocation without treating progress as failure."""
    if code != 0 or not payload or payload.get("status") != "PASS":
        return "ERROR"
    counts = payload.get("counts")
    if not isinstance(counts, Mapping):
        return "ERROR"
    try:
        error_count = int(counts.get("ERROR", -1))
        planned = int(payload.get("planned_files", -1))
        visited = int(payload.get("visited_files", -1))
        work_attempted = int(payload.get("work_attempted_files", -1))
    except (TypeError, ValueError):
        return "ERROR"
    if error_count != 0 or planned < 0 or visited < 0 or work_attempted < 0:
        return "ERROR"
    if visited == planned:
        return "COMPLETE"
    if visited < planned and work_attempted > 0:
        return "IN_PROGRESS_BOUNDED"
    return "ERROR"


def _cohort_target_total(cohort: Mapping[str, Any]) -> int:
    value = cohort.get("target_total_now")
    if value is None:
        value = cohort.get("target_total")
    try:
        return int(value)
    except (TypeError, ValueError):
        raise RuntimeError("COHORT_TARGET_TOTAL_INVALID")


def _available_memory_bytes() -> int:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    except OSError:
        return 0
    return 0


def _resource_guard(
    root: Path,
    *,
    min_free_gib: float,
    max_load1: float,
    min_available_memory_gib: float,
) -> tuple[bool, dict[str, Any]]:
    disk = shutil.disk_usage(root)
    load1 = os.getloadavg()[0]
    available = _available_memory_bytes()
    reasons: list[str] = []
    min_free = int(min_free_gib * 1024**3)
    min_mem = int(min_available_memory_gib * 1024**3)
    if disk.free < min_free:
        reasons.append("DISK_BELOW_GUARD")
    if load1 > max_load1:
        reasons.append("LOAD1_ABOVE_GUARD")
    if available and available < min_mem:
        reasons.append("MEMORY_BELOW_GUARD")
    return (not reasons), {
        "free_bytes": disk.free,
        "load1": load1,
        "mem_available_bytes": available,
        "min_free_gib": min_free_gib,
        "max_load1": max_load1,
        "min_available_memory_gib": min_available_memory_gib,
        "reasons": reasons,
    }


def _active_critical_services() -> list[str]:
    active: list[str] = []
    for service in CRITICAL_SERVICES:
        try:
            proc = subprocess.run(
                ["systemctl", "is-active", "--quiet", service],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=3,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if proc.returncode == 0:
            active.append(service)
    return active


def _parse_receipt(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return out
    for line in lines:
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        out[key.strip()] = value.strip()
    return out


def _seed_completed(
    archive_state: Path,
    *,
    cohort_symbols: list[str],
    target_end: str,
) -> dict[str, dict[str, Any]]:
    allowed = set(cohort_symbols)
    completed: dict[str, dict[str, Any]] = {}
    for path in sorted(archive_state.glob("*.receipt.txt")):
        rec = _parse_receipt(path)
        symbol = rec.get("SYMBOL")
        if symbol not in allowed:
            continue
        final = rec.get("FINAL_STATUS", "")
        end = rec.get("RANGE_END") or rec.get("BTC_ARCHIVE_COVERAGE_COMPLETE_THROUGH") or rec.get(
            "ETH_ARCHIVE_COVERAGE_COMPLETE_THROUGH"
        ) or rec.get("BNB_ARCHIVE_COVERAGE_COMPLETE_THROUGH") or rec.get(
            "SOL_ARCHIVE_COVERAGE_COMPLETE_THROUGH"
        )
        if "ARCHIVE_COMPLETE" not in final or end != target_end:
            continue
        completed[symbol] = {
            "status": "COMPLETE",
            "target_end": target_end,
            "source": "EXISTING_H2_2_RECEIPT",
            "receipt": str(path),
            "seeded_at": _iso_now(),
        }
    return completed


def _load_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"completed": {}, "failures": {}, "cycles": 0}
    value = _read_json(path)
    value.setdefault("completed", {})
    value.setdefault("failures", {})
    value.setdefault("cycles", 0)
    return value


def _run_downloader(
    *,
    python_bin: str,
    downloader: Path,
    root: Path,
    start: str,
    end: str,
    symbol: str,
    max_files: int,
    min_free_gib: float,
    source_git_sha: str,
    timeout_sec: int,
) -> tuple[int, dict[str, Any] | None, str]:
    cmd = [
        python_bin,
        str(downloader),
        "--root",
        str(root),
        "--start",
        start,
        "--end",
        end,
        "--symbols",
        symbol,
        "--max-files",
        str(max_files),
        "--min-free-gib",
        str(min_free_gib),
        "--source-git-sha",
        source_git_sha,
    ]
    proc = subprocess.run(
        cmd,
        text=True,
        capture_output=True,
        timeout=timeout_sec,
        check=False,
    )
    payload = None
    stdout = proc.stdout.strip()
    if stdout:
        try:
            parsed = json.loads(stdout.splitlines()[-1])
            if isinstance(parsed, dict):
                payload = parsed
        except json.JSONDecodeError:
            payload = None
    tail = (proc.stdout + "\n" + proc.stderr)[-5000:]
    return proc.returncode, payload, tail


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    p.add_argument("--cohort", type=Path, default=DEFAULT_COHORT)
    p.add_argument("--downloader", type=Path, default=DEFAULT_DOWNLOADER)
    p.add_argument("--state-root", type=Path, default=DEFAULT_STATE)
    p.add_argument("--source-git-sha", required=True)
    p.add_argument("--max-symbols-per-cycle", type=int, default=DEFAULT_MAX_SYMBOLS_PER_CYCLE)
    p.add_argument("--max-files-per-symbol", type=int, default=DEFAULT_MAX_FILES_PER_SYMBOL)
    p.add_argument("--sleep-between-symbols", type=float, default=DEFAULT_SLEEP_BETWEEN_SYMBOLS)
    p.add_argument("--runtime-max-sec", type=int, default=DEFAULT_RUNTIME_MAX_SEC)
    p.add_argument("--min-free-gib", type=float, default=DEFAULT_MIN_FREE_GIB)
    p.add_argument("--max-load1", type=float, default=DEFAULT_MAX_LOAD1)
    p.add_argument("--min-available-memory-gib", type=float, default=DEFAULT_MIN_AVAILABLE_MEMORY_GIB)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    cohort = _read_json(args.cohort)
    if cohort.get("model") not in ALLOWED_COHORT_MODELS:
        raise SystemExit("COHORT_MODEL_INVALID")
    audit_window = cohort.get("audit_window")
    if not isinstance(audit_window, dict):
        raise SystemExit("COHORT_AUDIT_WINDOW_INVALID")
    start = str(audit_window.get("start") or "")
    end = str(audit_window.get("end") or "")
    rows = cohort.get("symbols")
    if not isinstance(rows, list) or not rows:
        raise SystemExit("COHORT_SYMBOLS_INVALID")
    symbols = [str(row.get("symbol")) for row in rows if isinstance(row, dict) and row.get("symbol")]
    if len(symbols) != _cohort_target_total(cohort):
        raise SystemExit("COHORT_COUNT_MISMATCH")
    if len(set(symbols)) != len(symbols):
        raise SystemExit("COHORT_DUPLICATE_SYMBOL")
    cohort_symbols_sha256 = _symbols_sha256(symbols)

    args.state_root.mkdir(parents=True, exist_ok=True)
    lock_path = args.state_root / "collector.lock"
    state_path = args.state_root / "state.json"
    summary_path = args.state_root / "latest_summary.json"
    events_path = args.state_root / "events.jsonl"
    lock = lock_path.open("a+")
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(json.dumps({"model": MODEL, "status": "SKIP_LOCKED", "at": _iso_now()}))
        return 0

    started_monotonic = time.monotonic()
    cycle_started = _iso_now()
    try:
        state = _load_state(state_path)
        archive_state = args.root / "market/binance/spot/manifests/h2_2_archive_v1"
        seeded = _seed_completed(archive_state, cohort_symbols=symbols, target_end=end)
        for symbol, evidence in seeded.items():
            state["completed"].setdefault(symbol, evidence)

        guard_ok, guard = _resource_guard(
            args.root,
            min_free_gib=args.min_free_gib,
            max_load1=args.max_load1,
            min_available_memory_gib=args.min_available_memory_gib,
        )
        remaining = [s for s in symbols if s not in state["completed"]]
        selected = remaining[: max(0, args.max_symbols_per_cycle)]
        active_critical = _active_critical_services()

        if args.dry_run:
            summary = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "status": "DRY_RUN",
                "cohort_phase": cohort.get("phase"),
                "cohort_symbols_sha256": cohort_symbols_sha256,
                "target_total_now": len(symbols),
                "target_total_later": cohort.get("target_total_later"),
                "target_end": end,
                "completed_count": len(state["completed"]),
                "remaining_count": len(remaining),
                "selected_symbols": selected,
                "resource_guard": guard,
                "resource_guard_pass": guard_ok,
                "active_critical_services": active_critical,
                "decision_authority": "NONE",
            }
            _atomic_json(summary_path, summary)
            print(json.dumps(summary, sort_keys=True))
            return 0

        if active_critical:
            summary = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "status": "SKIP_CRITICAL_WORKLOAD",
                "cycle_started_at": cycle_started,
                "cohort_phase": cohort.get("phase"),
                "cohort_symbols_sha256": cohort_symbols_sha256,
                "completed_count": len(state["completed"]),
                "remaining_count": len(remaining),
                "active_critical_services": active_critical,
                "decision_authority": "NONE",
            }
            _atomic_json(summary_path, summary)
            print(json.dumps(summary, sort_keys=True))
            return 0

        if not guard_ok:
            summary = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "status": "SKIP_RESOURCE_GUARD",
                "cycle_started_at": cycle_started,
                "cohort_phase": cohort.get("phase"),
                "completed_count": len(state["completed"]),
                "remaining_count": len(remaining),
                "resource_guard": guard,
                "decision_authority": "NONE",
            }
            _atomic_json(summary_path, summary)
            print(json.dumps(summary, sort_keys=True))
            return 0

        cycle_results: list[dict[str, Any]] = []
        if not remaining:
            summary = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "status": "COMPLETE",
                "cycle_started_at": cycle_started,
                "cohort_phase": cohort.get("phase"),
                "cohort_symbols_sha256": cohort_symbols_sha256,
                "target_total_now": len(symbols),
                "target_total_later": cohort.get("target_total_later"),
                "completed_symbols": symbols,
                "completed_count": len(symbols),
                "remaining_count": 0,
                "resource_guard": guard,
                "decision_authority": "NONE",
            }
            _atomic_json(summary_path, summary)
            print(json.dumps(summary, sort_keys=True))
            return 0

        for index, symbol in enumerate(selected):
            elapsed = time.monotonic() - started_monotonic
            if elapsed >= args.runtime_max_sec:
                cycle_results.append({"symbol": symbol, "status": "DEFER_RUNTIME_LIMIT"})
                break

            guard_ok, current_guard = _resource_guard(
                args.root,
                min_free_gib=args.min_free_gib,
                max_load1=args.max_load1,
                min_available_memory_gib=args.min_available_memory_gib,
            )
            if not guard_ok:
                cycle_results.append(
                    {"symbol": symbol, "status": "DEFER_RESOURCE_GUARD", "resource_guard": current_guard}
                )
                break

            per_symbol_timeout = max(120, min(900, args.runtime_max_sec - int(elapsed)))
            try:
                code, payload, tail = _run_downloader(
                    python_bin=sys.executable,
                    downloader=args.downloader,
                    root=args.root,
                    start=start,
                    end=end,
                    symbol=symbol,
                    max_files=args.max_files_per_symbol,
                    min_free_gib=args.min_free_gib,
                    source_git_sha=args.source_git_sha,
                    timeout_sec=per_symbol_timeout,
                )
            except subprocess.TimeoutExpired as exc:
                result = {"symbol": symbol, "status": "ERROR_TIMEOUT", "error": str(exc)[:1000]}
                state["failures"][symbol] = result
                cycle_results.append(result)
                _append_jsonl(events_path, {"at": _iso_now(), **result})
                break

            result: dict[str, Any] = {
                "symbol": symbol,
                "returncode": code,
                "downloader_status": payload.get("status") if payload else None,
                "counts": payload.get("counts") if payload else None,
            }
            classification = _classify_downloader_result(code, payload)
            result["status"] = classification
            if payload:
                result["planned_files"] = payload.get("planned_files")
                result["visited_files"] = payload.get("visited_files")
                result["work_attempted_files"] = payload.get("work_attempted_files")
            if classification == "COMPLETE":
                state["completed"][symbol] = {
                    "status": "COMPLETE",
                    "completed_at": _iso_now(),
                    "target_end": end,
                    "planned_files": payload.get("planned_files"),
                    "counts": payload.get("counts"),
                    "bytes_downloaded": payload.get("bytes_downloaded"),
                    "run_id": payload.get("run_id"),
                }
                state["failures"].pop(symbol, None)
            elif classification == "IN_PROGRESS_BOUNDED":
                state["failures"].pop(symbol, None)
            else:
                result["output_tail"] = tail
                state["failures"][symbol] = result
            cycle_results.append(result)
            _append_jsonl(events_path, {"at": _iso_now(), **result})
            _atomic_json(state_path, state)

            if result["status"] != "COMPLETE":
                break
            if index + 1 < len(selected) and args.sleep_between_symbols > 0:
                time.sleep(args.sleep_between_symbols)

        state["cycles"] = int(state.get("cycles", 0)) + 1
        _atomic_json(state_path, state)
        remaining_after = [s for s in symbols if s not in state["completed"]]
        cycle_errors = [r for r in cycle_results if str(r.get("status", "")).startswith("ERROR")]
        status = "PASS" if not cycle_errors else "PARTIAL_ERROR"
        if not remaining_after and not cycle_errors:
            status = "COMPLETE"
        summary = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": status,
            "cycle_started_at": cycle_started,
            "finished_at": _iso_now(),
            "runtime_seconds": round(time.monotonic() - started_monotonic, 3),
            "source_git_sha": args.source_git_sha,
            "cohort_model": cohort.get("model"),
            "cohort_phase": cohort.get("phase"),
            "cohort_symbols_sha256": cohort_symbols_sha256,
            "target_total_now": len(symbols),
            "target_total_later": cohort.get("target_total_later"),
            "target_start": start,
            "target_end": end,
            "selected_symbols": selected,
            "cycle_results": cycle_results,
            "completed_symbols": [s for s in symbols if s in state["completed"]],
            "completed_count": len(state["completed"]),
            "remaining_symbols": remaining_after,
            "remaining_count": len(remaining_after),
            "resource_guard": guard,
            "max_symbols_per_cycle": args.max_symbols_per_cycle,
            "max_files_per_symbol": args.max_files_per_symbol,
            "sleep_between_symbols": args.sleep_between_symbols,
            "runtime_max_sec": args.runtime_max_sec,
            "decision_authority": "NONE",
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        }
        _atomic_json(summary_path, summary)
        print(json.dumps(summary, sort_keys=True))
        return 0 if not cycle_errors else 2
    finally:
        fcntl.flock(lock.fileno(), fcntl.LOCK_UN)
        lock.close()


if __name__ == "__main__":
    raise SystemExit(main())
