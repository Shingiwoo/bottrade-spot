#!/usr/bin/env python3
from __future__ import annotations

"""Persistent guarded Phase-B H2.3 normalize/derive daemon.

Seeds already-complete H2.3 manifests, processes at most one missing symbol per
cycle through the canonical H2.3 runner, and exits when all frozen Phase-B 40
symbols satisfy the H2.3 completion contract.

RESEARCH_ONLY. No H3 auto-start and no trading authority.
"""

import argparse
from datetime import UTC, datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

MODEL = "SPOT_V4_PHASE_B_H2_3_GUARDED_DAEMON_V1"
SCHEMA_VERSION = "1.0.0"
EXPECTED_TARGET_TOTAL = 40
EXPECTED_COHORT_DIGEST = "46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684"
EXPECTED_ROWS_1M = 998 * 1440
EXPECTED_FIRST_OPEN_MS = 1704067200000
EXPECTED_LAST_OPEN_MS = 1790294340000
EXPECTED_INTERVAL_ROWS = {
    "5m": 287424,
    "15m": 95808,
    "1h": 23952,
    "4h": 5988,
    "1d": 998,
    "W1": 142,
}


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def symbols_digest(symbols: list[str]) -> str:
    return hashlib.sha256(("\n".join(symbols) + "\n").encode("utf-8")).hexdigest()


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


def load_cohort(path: Path) -> tuple[dict[str, Any], list[str]]:
    cohort = json.loads(path.read_text(encoding="utf-8"))
    if cohort.get("model") != "SPOT_V4_PHASE_B_40_COHORT_V1":
        raise RuntimeError("COHORT_MODEL_INVALID")
    if cohort.get("status") != "FROZEN":
        raise RuntimeError("COHORT_NOT_FROZEN")
    if int(cohort.get("target_total") or 0) != EXPECTED_TARGET_TOTAL:
        raise RuntimeError("COHORT_TARGET_TOTAL_INVALID")
    rows = cohort.get("symbols")
    if not isinstance(rows, list) or len(rows) != EXPECTED_TARGET_TOTAL:
        raise RuntimeError("COHORT_ROWS_INVALID")
    symbols = [str(x.get("symbol")) for x in rows if isinstance(x, dict)]
    if len(symbols) != EXPECTED_TARGET_TOTAL or len(set(symbols)) != EXPECTED_TARGET_TOTAL:
        raise RuntimeError("COHORT_SYMBOL_IDENTITY_INVALID")
    digest = symbols_digest(symbols)
    if cohort.get("symbol_digest_sha256") != digest:
        raise RuntimeError("COHORT_DIGEST_SELF_MISMATCH")
    if digest != EXPECTED_COHORT_DIGEST:
        raise RuntimeError("COHORT_DIGEST_EXPECTED_MISMATCH")
    return cohort, symbols


def manifest_reasons(payload: dict[str, Any], *, symbol: str) -> list[str]:
    reasons: list[str] = []
    if payload.get("model") != "SPOT_V4_H2_3_NORMALIZE_DERIVE_V1":
        reasons.append("MODEL")
    if payload.get("status") != "PASS":
        reasons.append("STATUS")
    if payload.get("symbol") != symbol:
        reasons.append("SYMBOL")
    if payload.get("source_checksum_verified") is not True:
        reasons.append("CHECKSUM")
    if int(payload.get("row_count") or 0) != EXPECTED_ROWS_1M:
        reasons.append("ROW_COUNT")
    if int(payload.get("first_open_time") or 0) != EXPECTED_FIRST_OPEN_MS:
        reasons.append("FIRST_OPEN")
    if int(payload.get("last_open_time") or 0) != EXPECTED_LAST_OPEN_MS:
        reasons.append("LAST_OPEN")

    stats = payload.get("derived_stats")
    if not isinstance(stats, dict):
        reasons.append("DERIVED_STATS")
        return reasons
    if int(stats.get("missing_1m_bars", -1)) != 0:
        reasons.append("MISSING_1M")

    intervals = stats.get("intervals")
    if not isinstance(intervals, dict):
        reasons.append("INTERVALS")
        return reasons

    for interval, expected in EXPECTED_INTERVAL_ROWS.items():
        row = intervals.get(interval)
        if not isinstance(row, dict):
            reasons.append(f"{interval}_MISSING")
            continue
        if int(row.get("complete_rows", -1)) != expected:
            reasons.append(f"{interval}_ROWS")
        expected_partial = 1 if interval == "W1" else 0
        if int(row.get("incomplete_buckets_skipped", -1)) != expected_partial:
            reasons.append(f"{interval}_PARTIAL")

    for field in ("ready_mutation", "paper_mutation", "telegram_mutation", "be_mutation", "live_order_change"):
        if payload.get(field) is not False:
            reasons.append(field.upper())

    normalized = payload.get("normalized_files")
    derived = payload.get("derived_files")
    if not isinstance(normalized, list) or len(normalized) != 33:
        reasons.append("NORMALIZED_FILE_COUNT")
    if not isinstance(derived, list) or len(derived) != 33 * len(EXPECTED_INTERVAL_ROWS):
        reasons.append("DERIVED_FILE_COUNT")
    return reasons


def read_valid_manifests(root: Path, symbols: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    base = root / "market/binance/spot/manifests/h2_3_normalize_derive_v1"
    valid: list[str] = []
    invalid: dict[str, list[str]] = {}
    for symbol in symbols:
        path = base / f"{symbol}.json"
        if not path.exists():
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
            reasons = manifest_reasons(payload, symbol=symbol)
        except Exception as exc:
            reasons = [f"READ:{type(exc).__name__}:{exc}"]
        if reasons:
            invalid[symbol] = reasons
        else:
            valid.append(symbol)
    return valid, invalid


def parse_last_json(stdout: str) -> dict[str, Any]:
    for line in reversed(stdout.splitlines()):
        text = line.strip()
        if not text:
            continue
        payload = json.loads(text)
        if not isinstance(payload, dict):
            raise RuntimeError("H2_3_OUTPUT_NOT_OBJECT")
        return payload
    raise RuntimeError("H2_3_OUTPUT_EMPTY")


def state_payload(
    *,
    status: str,
    started_at: str,
    cycles: int,
    completed: list[str],
    invalid: dict[str, list[str]],
    current_symbol: str | None,
    runner_status: str | None,
    note: str | None = None,
) -> dict[str, Any]:
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "pid": os.getpid(),
        "status": status,
        "started_at": started_at,
        "updated_at": iso_now(),
        "cycles": cycles,
        "completed_count": len(completed),
        "remaining_count": EXPECTED_TARGET_TOTAL - len(completed),
        "completed_symbols": completed,
        "invalid_manifests": invalid,
        "current_symbol": current_symbol,
        "runner_status": runner_status,
        "cohort_digest_sha256": EXPECTED_COHORT_DIGEST,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "auto_h3": False,
    }
    if note is not None:
        payload["note"] = note
    return payload


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo-root", type=Path, required=True)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--cohort", type=Path, required=True)
    p.add_argument("--python-bin", type=Path, required=True)
    p.add_argument("--source-git-sha", required=True)
    p.add_argument("--daemon-state-file", type=Path, required=True)
    p.add_argument("--daemon-lock-file", type=Path, required=True)
    p.add_argument("--stop-file", type=Path, required=True)
    p.add_argument("--guard-wait-seconds", type=float, default=30.0)
    p.add_argument("--pass-wait-seconds", type=float, default=5.0)
    p.add_argument("--symbol-timeout-sec", type=int, default=1800)
    p.add_argument("--max-load1", type=float, default=1.5)
    p.add_argument("--min-free-gib", type=float, default=120.0)
    p.add_argument("--dataset-budget-gib", type=float, default=60.0)
    p.add_argument("--min-available-memory-gib", type=float, default=3.0)
    args = p.parse_args()

    daemon_lock = acquire_lock(args.daemon_lock_file)
    if daemon_lock is None:
        print(json.dumps({"model": MODEL, "status": "SKIP_DAEMON_LOCKED"}, sort_keys=True))
        return 0

    if not args.python_bin.exists():
        raise SystemExit(f"PYTHON_BIN_MISSING:{args.python_bin}")

    _cohort, symbols = load_cohort(args.cohort)
    runner = args.repo_root / "scripts" / "spot_v4_h2_3_normalize_derive_v1.py"
    if not runner.exists():
        raise SystemExit(f"H2_3_RUNNER_MISSING:{runner}")

    nice = shutil.which("nice")
    ionice = shutil.which("ionice")
    if not nice or not ionice:
        raise SystemExit("NICE_OR_IONICE_MISSING")

    started_at = iso_now()
    cycles = 0

    while True:
        completed, invalid = read_valid_manifests(args.root, symbols)
        completed_set = set(completed)
        ordered_completed = [s for s in symbols if s in completed_set]
        remaining = [s for s in symbols if s not in completed_set]

        if invalid:
            # Existing invalid manifests are a data/provenance integrity issue.
            atomic_json(args.daemon_state_file, state_payload(
                status="HALT_INVALID_EXISTING_MANIFEST",
                started_at=started_at,
                cycles=cycles,
                completed=ordered_completed,
                invalid=invalid,
                current_symbol=None,
                runner_status=None,
            ))
            return 3

        if not remaining:
            atomic_json(args.daemon_state_file, state_payload(
                status="COMPLETE",
                started_at=started_at,
                cycles=cycles,
                completed=ordered_completed,
                invalid={},
                current_symbol=None,
                runner_status="COMPLETE",
                note="TERMINAL_H2_3_COMPLETE_NO_AUTO_H3",
            ))
            return 0

        if args.stop_file.exists():
            atomic_json(args.daemon_state_file, state_payload(
                status="STOPPED_BY_STOP_FILE",
                started_at=started_at,
                cycles=cycles,
                completed=ordered_completed,
                invalid={},
                current_symbol=remaining[0],
                runner_status=None,
                note=str(args.stop_file),
            ))
            return 0

        symbol = remaining[0]
        cmd = [
            ionice, "-c2", "-n7",
            nice, "-n", "10",
            str(args.python_bin), str(runner),
            "--root", str(args.root),
            "--cohort", str(args.cohort),
            "--symbols", symbol,
            "--max-symbols", "1",
            "--source-git-sha", args.source_git_sha,
            "--min-free-gib", str(args.min_free_gib),
            "--dataset-budget-gib", str(args.dataset_budget_gib),
            "--max-load1", str(args.max_load1),
            "--min-available-memory-gib", str(args.min_available_memory_gib),
        ]

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(args.repo_root),
                text=True,
                capture_output=True,
                timeout=args.symbol_timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            atomic_json(args.daemon_state_file, state_payload(
                status="HALT_SYMBOL_TIMEOUT",
                started_at=started_at,
                cycles=cycles,
                completed=ordered_completed,
                invalid={},
                current_symbol=symbol,
                runner_status=None,
                note=str(exc),
            ))
            return 4

        cycles += 1
        try:
            result = parse_last_json(proc.stdout)
        except Exception as exc:
            atomic_json(args.daemon_state_file, state_payload(
                status="HALT_RUNNER_OUTPUT_ERROR",
                started_at=started_at,
                cycles=cycles,
                completed=ordered_completed,
                invalid={},
                current_symbol=symbol,
                runner_status=None,
                note=f"returncode={proc.returncode};{type(exc).__name__}:{exc};stderr={proc.stderr[-500:]}",
            ))
            return 5

        runner_status = str(result.get("status") or "")

        if runner_status in {"SKIP_RESOURCE_GUARD", "SKIP_CRITICAL_WORKLOAD", "SKIP_LOCKED"} and proc.returncode == 0:
            atomic_json(args.daemon_state_file, state_payload(
                status="WAIT_GUARD",
                started_at=started_at,
                cycles=cycles,
                completed=ordered_completed,
                invalid={},
                current_symbol=symbol,
                runner_status=runner_status,
            ))
            time.sleep(args.guard_wait_seconds)
            continue

        if runner_status == "PASS" and proc.returncode == 0:
            manifest_path = args.root / "market/binance/spot/manifests/h2_3_normalize_derive_v1" / f"{symbol}.json"
            if not manifest_path.exists():
                atomic_json(args.daemon_state_file, state_payload(
                    status="HALT_MANIFEST_MISSING_AFTER_PASS",
                    started_at=started_at,
                    cycles=cycles,
                    completed=ordered_completed,
                    invalid={},
                    current_symbol=symbol,
                    runner_status=runner_status,
                ))
                return 6
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            reasons = manifest_reasons(payload, symbol=symbol)
            if reasons:
                atomic_json(args.daemon_state_file, state_payload(
                    status="HALT_MANIFEST_INVALID_AFTER_PASS",
                    started_at=started_at,
                    cycles=cycles,
                    completed=ordered_completed,
                    invalid={symbol: reasons},
                    current_symbol=symbol,
                    runner_status=runner_status,
                ))
                return 7

            completed_after = ordered_completed + [symbol]
            atomic_json(args.daemon_state_file, state_payload(
                status="RUNNING",
                started_at=started_at,
                cycles=cycles,
                completed=completed_after,
                invalid={},
                current_symbol=symbol,
                runner_status=runner_status,
            ))
            time.sleep(args.pass_wait_seconds)
            continue

        atomic_json(args.daemon_state_file, state_payload(
            status="HALT_RUNNER_ERROR",
            started_at=started_at,
            cycles=cycles,
            completed=ordered_completed,
            invalid={},
            current_symbol=symbol,
            runner_status=runner_status,
            note=f"returncode={proc.returncode};stderr={proc.stderr[-500:]}",
        ))
        return 8


if __name__ == "__main__":
    raise SystemExit(main())
