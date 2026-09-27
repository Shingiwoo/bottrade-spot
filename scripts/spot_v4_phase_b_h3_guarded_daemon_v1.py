#!/usr/bin/env python3
from __future__ import annotations

"""Guarded yearly-shard runner for Phase-B 40 H3 historical universe.

Runs the canonical H3 reconstruction in bounded yearly shards. 2025 and 2026
include one prior closed 1H snapshot to preserve rank-delta continuity; only
the target-year Parquet is accepted into the final merge.

Research-only. No H4 auto-start and no trading authority.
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

try:
    import pyarrow.parquet as pq
except ImportError:
    pq = None

MODEL = "SPOT_V4_PHASE_B_H3_GUARDED_DAEMON_V1"
SCHEMA_VERSION = "1.0.0"
EXPECTED_COHORT_DIGEST = "46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684"
EXPECTED_SYMBOL_COUNT = 40
EXPECTED_TOTAL_SNAPSHOTS = 23952
EXPECTED_TOTAL_ROWS = EXPECTED_TOTAL_SNAPSHOTS * EXPECTED_SYMBOL_COUNT
CRITICAL_SERVICES = (
    "spot-v4-a2-incremental-refresh-v1.service",
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def epoch_ms(text: str) -> int:
    return int(datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp() * 1000)


SHARDS = (
    {
        "name": "2024",
        "target_year": 2024,
        "start_ms": epoch_ms("2024-01-01T00:59:59.999Z"),
        "end_ms": epoch_ms("2024-12-31T23:59:59.999Z"),
        "runner_snapshots": 8784,
        "target_snapshots": 8784,
    },
    {
        "name": "2025",
        "target_year": 2025,
        "start_ms": epoch_ms("2024-12-31T23:59:59.999Z"),
        "end_ms": epoch_ms("2025-12-31T23:59:59.999Z"),
        "runner_snapshots": 8761,
        "target_snapshots": 8760,
    },
    {
        "name": "2026",
        "target_year": 2026,
        "start_ms": epoch_ms("2025-12-31T23:59:59.999Z"),
        "end_ms": epoch_ms("2026-09-24T23:59:59.999Z"),
        "runner_snapshots": 6409,
        "target_snapshots": 6408,
    },
)


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def acquire_lock(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open("a+")
    try:
        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def available_memory_bytes() -> int:
    for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) * 1024
    return 0


def active_critical_services() -> list[str]:
    active: list[str] = []
    for service in CRITICAL_SERVICES:
        proc = subprocess.run(
            ["systemctl", "is-active", "--quiet", service],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            check=False,
        )
        if proc.returncode == 0:
            active.append(service)
    return active


def resource_guard(
    root: Path,
    *,
    min_free_gib: float,
    max_load1: float,
    min_available_memory_gib: float,
) -> dict[str, Any]:
    usage = shutil.disk_usage(root)
    load1 = os.getloadavg()[0]
    mem = available_memory_bytes()
    reasons: list[str] = []
    if usage.free < int(min_free_gib * 1024**3):
        reasons.append("MIN_FREE_GUARD")
    if load1 > max_load1:
        reasons.append("LOAD1_GUARD")
    if mem and mem < int(min_available_memory_gib * 1024**3):
        reasons.append("MEMORY_GUARD")
    return {
        "free_bytes": usage.free,
        "load1": load1,
        "max_load1": max_load1,
        "mem_available_bytes": mem,
        "min_available_memory_gib": min_available_memory_gib,
        "reasons": reasons,
    }


def load_cohort(path: Path) -> list[str]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if payload.get("model") != "SPOT_V4_PHASE_B_40_COHORT_V1":
        raise RuntimeError("COHORT_MODEL_INVALID")
    if payload.get("phase") != "PHASE_B_TOTAL40" or payload.get("status") != "FROZEN":
        raise RuntimeError("COHORT_NOT_FROZEN_PHASE_B")
    if payload.get("symbol_digest_sha256") != EXPECTED_COHORT_DIGEST:
        raise RuntimeError("COHORT_DIGEST_INVALID")
    if payload.get("current_pairlist_used") is not False or payload.get("current_exchangeinfo_used") is not False:
        raise RuntimeError("COHORT_CURRENT_METADATA_LEAKAGE")
    symbols = [str(x["symbol"]) for x in payload.get("symbols", [])]
    if len(symbols) != EXPECTED_SYMBOL_COUNT or len(set(symbols)) != EXPECTED_SYMBOL_COUNT:
        raise RuntimeError("COHORT_SYMBOL_COUNT_INVALID")
    return symbols


def validate_target_parquet(path: Path, shard: dict[str, Any], symbols: list[str]) -> dict[str, Any]:
    if pq is None:
        raise RuntimeError("PYARROW_REQUIRED")
    if not path.exists():
        raise RuntimeError(f"TARGET_PARQUET_MISSING:{path}")
    pf = pq.ParquetFile(path)
    expected_rows = int(shard["target_snapshots"]) * len(symbols)
    if pf.metadata.num_rows != expected_rows:
        raise RuntimeError(f"TARGET_ROW_COUNT:{path}:{pf.metadata.num_rows}:{expected_rows}")

    columns = [
        "snapshot_at_ms",
        "symbol",
        "source_1h_close_time_ms",
        "source_4h_close_time_ms",
        "source_1d_close_time_ms",
        "universe_scope",
        "full_market_parity",
        "fresh_rotation_reconstruction",
        "prior_gainer_rank_1h",
    ]
    seen: set[tuple[int, str]] = set()
    future = 0
    scopes: set[str] = set()
    parity: set[bool] = set()
    recon: set[str] = set()
    first_target_snapshot: int | None = None
    first_prior_nonnull = 0

    for batch in pf.iter_batches(batch_size=65_536, columns=columns):
        d = batch.to_pydict()
        for i in range(batch.num_rows):
            snap = int(d["snapshot_at_ms"][i])
            symbol = str(d["symbol"][i])
            key = (snap, symbol)
            if key in seen:
                raise RuntimeError(f"DUPLICATE_SNAPSHOT_SYMBOL:{shard['name']}:{key}")
            seen.add(key)
            for field in ("source_1h_close_time_ms", "source_4h_close_time_ms", "source_1d_close_time_ms"):
                value = d[field][i]
                if value is not None and int(value) > snap:
                    future += 1
            scopes.add(str(d["universe_scope"][i]))
            parity.add(bool(d["full_market_parity"][i]))
            recon.add(str(d["fresh_rotation_reconstruction"][i]))
            if first_target_snapshot is None or snap < first_target_snapshot:
                first_target_snapshot = snap
                first_prior_nonnull = 0
            if snap == first_target_snapshot and d["prior_gainer_rank_1h"][i] is not None:
                first_prior_nonnull += 1

    if len(seen) != expected_rows:
        raise RuntimeError("UNIQUE_ROW_COUNT_MISMATCH")
    if future:
        raise RuntimeError(f"FUTURE_CUTOFF_VIOLATIONS:{future}")
    if scopes != {"PHASE_B_TOTAL40"}:
        raise RuntimeError(f"UNIVERSE_SCOPE_INVALID:{scopes}")
    if parity != {False}:
        raise RuntimeError(f"FULL_MARKET_PARITY_INVALID:{parity}")
    if recon != {"CLOSED_BAR_PHASE_B_40_APPROXIMATION_V1"}:
        raise RuntimeError(f"RECONSTRUCTION_INVALID:{recon}")
    if int(shard["target_year"]) in (2025, 2026) and first_prior_nonnull == 0:
        raise RuntimeError(f"RANK_CONTINUITY_MISSING:{shard['name']}")

    return {
        "year": int(shard["target_year"]),
        "rows": expected_rows,
        "snapshots": int(shard["target_snapshots"]),
        "unique_snapshot_symbol_rows": len(seen),
        "future_cutoff_violations": future,
        "first_snapshot_prior_rank_nonnull_count": first_prior_nonnull,
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }


def validate_shard(shard_dir: Path, shard: dict[str, Any], symbols: list[str]) -> dict[str, Any] | None:
    manifest_path = shard_dir / "manifest.json"
    target = shard_dir / f"h3_phase_b_40_{shard['target_year']}.parquet"
    if not manifest_path.exists() or not target.exists():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("status") != "PASS":
            return None
        if manifest.get("phase") != "PHASE_B_TOTAL40":
            return None
        if int(manifest.get("symbol_count") or 0) != len(symbols):
            return None
        if int(manifest.get("snapshot_count") or 0) != int(shard["runner_snapshots"]):
            return None
        if manifest.get("current_pairlist_used") is not False:
            return None
        if manifest.get("current_exchangeinfo_used") is not False:
            return None
        if manifest.get("cohort_symbol_digest_sha256") != EXPECTED_COHORT_DIGEST:
            return None
        validation = validate_target_parquet(target, shard, symbols)
        validation["shard_manifest_sha256"] = sha256_file(manifest_path)
        return validation
    except Exception:
        return None


def merge_final(base: Path, shard_validations: list[dict[str, Any]], symbols: list[str], source_git_sha: str) -> dict[str, Any]:
    final = base / "final"
    final.mkdir(parents=True, exist_ok=True)
    artifacts: list[dict[str, Any]] = []
    for shard, validation in zip(SHARDS, shard_validations):
        source = base / "shards" / shard["name"] / f"h3_phase_b_40_{shard['target_year']}.parquet"
        dest = final / source.name
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        shutil.copy2(source, tmp)
        os.replace(tmp, dest)
        artifacts.append({
            **validation,
            "path": str(dest),
            "sha256": sha256_file(dest),
            "bytes": dest.stat().st_size,
        })

    total_rows = sum(int(x["rows"]) for x in artifacts)
    total_snapshots = sum(int(x["snapshots"]) for x in artifacts)
    if total_rows != EXPECTED_TOTAL_ROWS or total_snapshots != EXPECTED_TOTAL_SNAPSHOTS:
        raise RuntimeError("FINAL_TOTAL_MISMATCH")
    if sum(int(x["future_cutoff_violations"]) for x in artifacts) != 0:
        raise RuntimeError("FINAL_FUTURE_CUTOFF_VIOLATION")

    manifest = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_PHASE_B_H3_COMPLETE",
        "created_at": iso_now(),
        "source_model": "SPOT_V4_H3_HISTORICAL_UNIVERSE_V1",
        "source_git_sha": source_git_sha,
        "phase": "PHASE_B_TOTAL40",
        "symbol_count": len(symbols),
        "symbols": symbols,
        "cohort_symbol_digest_sha256": EXPECTED_COHORT_DIGEST,
        "snapshot_count": total_snapshots,
        "row_count": total_rows,
        "unique_snapshot_symbol_rows": total_rows,
        "future_cutoff_violations": 0,
        "current_pairlist_used": False,
        "current_exchangeinfo_used": False,
        "full_market_parity": False,
        "rank_scope": "PHASE_B_40_ALTS_EXCLUDING_BTC_REFERENCE",
        "fresh_rotation_reconstruction": "CLOSED_BAR_PHASE_B_40_APPROXIMATION_V1",
        "usdt_d_policy": "NOT_AVAILABLE_NON_BLOCKING",
        "shard_count": len(artifacts),
        "artifacts": artifacts,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "auto_h4": False,
    }
    atomic_json(final / "manifest.json", manifest)
    return manifest


def state_payload(
    *,
    status: str,
    started_at: str,
    completed_shards: list[str],
    current_shard: str | None,
    guard: dict[str, Any] | None,
    note: str | None = None,
) -> dict[str, Any]:
    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "pid": os.getpid(),
        "status": status,
        "started_at": started_at,
        "updated_at": iso_now(),
        "completed_shards": completed_shards,
        "completed_shard_count": len(completed_shards),
        "remaining_shard_count": len(SHARDS) - len(completed_shards),
        "current_shard": current_shard,
        "resource_guard": guard,
        "cohort_digest_sha256": EXPECTED_COHORT_DIGEST,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "auto_h4": False,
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
    p.add_argument("--output-root", type=Path, required=True)
    p.add_argument("--state-file", type=Path, required=True)
    p.add_argument("--lock-file", type=Path, required=True)
    p.add_argument("--stop-file", type=Path, required=True)
    p.add_argument("--guard-wait-seconds", type=float, default=30.0)
    p.add_argument("--max-load1", type=float, default=1.5)
    p.add_argument("--min-free-gib", type=float, default=120.0)
    p.add_argument("--min-available-memory-gib", type=float, default=3.0)
    p.add_argument("--shard-timeout-sec", type=int, default=1200)
    args = p.parse_args()

    lock = acquire_lock(args.lock_file)
    if lock is None:
        print(json.dumps({"model": MODEL, "status": "SKIP_DAEMON_LOCKED"}, sort_keys=True))
        return 0

    if pq is None:
        raise SystemExit("PYARROW_REQUIRED_IN_DAEMON_ENV")
    if not args.python_bin.exists():
        raise SystemExit("PYTHON_BIN_MISSING")
    runner = args.repo_root / "scripts" / "spot_v4_h3_historical_universe_v1.py"
    if not runner.exists():
        raise SystemExit("H3_RUNNER_MISSING")
    symbols = load_cohort(args.cohort)
    nice = shutil.which("nice")
    ionice = shutil.which("ionice")
    if not nice or not ionice:
        raise SystemExit("NICE_OR_IONICE_MISSING")

    started_at = iso_now()
    shards_root = args.output_root / "shards"
    shards_root.mkdir(parents=True, exist_ok=True)

    while True:
        validations: list[dict[str, Any]] = []
        completed: list[str] = []
        next_shard: dict[str, Any] | None = None

        for shard in SHARDS:
            val = validate_shard(shards_root / shard["name"], shard, symbols)
            if val is None:
                next_shard = shard
                break
            completed.append(str(shard["name"]))
            validations.append(val)

        if next_shard is None:
            manifest = merge_final(args.output_root, validations, symbols, args.source_git_sha)
            atomic_json(args.state_file, state_payload(
                status="COMPLETE",
                started_at=started_at,
                completed_shards=completed,
                current_shard=None,
                guard=None,
                note="TERMINAL_PHASE_B_H3_COMPLETE_NO_AUTO_H4",
            ))
            print(json.dumps(manifest, sort_keys=True))
            return 0

        if args.stop_file.exists():
            atomic_json(args.state_file, state_payload(
                status="STOPPED_BY_STOP_FILE",
                started_at=started_at,
                completed_shards=completed,
                current_shard=str(next_shard["name"]),
                guard=None,
                note=str(args.stop_file),
            ))
            return 0

        guard = resource_guard(
            args.root,
            min_free_gib=args.min_free_gib,
            max_load1=args.max_load1,
            min_available_memory_gib=args.min_available_memory_gib,
        )
        active = active_critical_services()
        if active:
            guard = dict(guard)
            guard["active_critical_services"] = active
            guard["reasons"] = list(guard["reasons"]) + ["CRITICAL_SERVICE_ACTIVE"]
        if guard["reasons"]:
            atomic_json(args.state_file, state_payload(
                status="WAIT_GUARD",
                started_at=started_at,
                completed_shards=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
            ))
            time.sleep(args.guard_wait_seconds)
            continue

        shard_dir = shards_root / str(next_shard["name"])
        if shard_dir.exists():
            shutil.rmtree(shard_dir)
        shard_dir.mkdir(parents=True, exist_ok=True)

        atomic_json(args.state_file, state_payload(
            status="RUNNING",
            started_at=started_at,
            completed_shards=completed,
            current_shard=str(next_shard["name"]),
            guard=guard,
        ))

        cmd = [
            ionice, "-c2", "-n7",
            nice, "-n", "10",
            str(args.python_bin), str(runner),
            "--root", str(args.root),
            "--cohort", str(args.cohort),
            "--output", str(shard_dir),
            "--start-ms", str(next_shard["start_ms"]),
            "--end-ms", str(next_shard["end_ms"]),
        ]
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(args.repo_root),
                text=True,
                capture_output=True,
                timeout=args.shard_timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            atomic_json(args.state_file, state_payload(
                status="HALT_SHARD_TIMEOUT",
                started_at=started_at,
                completed_shards=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
                note=str(exc),
            ))
            return 4

        if proc.returncode != 0:
            atomic_json(args.state_file, state_payload(
                status="HALT_SHARD_RUNNER_ERROR",
                started_at=started_at,
                completed_shards=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
                note=f"returncode={proc.returncode};stderr={proc.stderr[-1000:]}",
            ))
            return 5

        val = validate_shard(shard_dir, next_shard, symbols)
        if val is None:
            atomic_json(args.state_file, state_payload(
                status="HALT_SHARD_VALIDATION_ERROR",
                started_at=started_at,
                completed_shards=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
            ))
            return 6


if __name__ == "__main__":
    raise SystemExit(main())
