#!/usr/bin/env python3
from __future__ import annotations

"""Persistent guarded monthly Phase-B H4 causal replay runner.

Runs the canonical H4 replay over non-overlapping monthly shards with strict
checkpoint continuity. Each shard has a hard runtime cap. When all shards pass,
the canonical H4 shard merger freezes the full Phase-B artifact.

Research-only. No H5 auto-start and no trading authority.
"""

import argparse
import calendar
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

MODEL = "SPOT_V4_PHASE_B_H4_GUARDED_DAEMON_V1"
SCHEMA_VERSION = "1.0.0"
H4_MODEL = "SPOT_V4_H4_HISTORICAL_CAUSAL_REPLAY_V1"
H4_MERGE_MODEL = "SPOT_V4_H4_HISTORICAL_CAUSAL_REPLAY_MERGE_V1"
PHASE = "PHASE_B_TOTAL40"
EXPECTED_H3_DIGEST = "46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684"
EXPECTED_H3_MANIFEST_SHA256 = "769e2f5dd74d10e5577bb3b6ea6aa194c8815993361cf57d2c278633d59063ce"
EXPECTED_TOTAL_SNAPSHOTS = 23952
CRITICAL_SERVICES = (
    "spot-v4-a2-incremental-refresh-v1.service",
    "spot-v4-unified-bs-v1.service",
    "spot-v4-canonical-signal-dev-paper-v1.service",
)


def iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def epoch_ms(year: int, month: int, day: int, hour: int = 0) -> int:
    dt = datetime(year, month, day, hour, 59, 59, 999000, tzinfo=UTC)
    return int(dt.timestamp() * 1000)


def build_shards() -> list[dict[str, Any]]:
    shards: list[dict[str, Any]] = []
    for year in (2024, 2025, 2026):
        last_month = 9 if year == 2026 else 12
        for month in range(1, last_month + 1):
            days = 24 if (year, month) == (2026, 9) else calendar.monthrange(year, month)[1]
            start_ms = epoch_ms(year, month, 1, 0)
            end_ms = epoch_ms(year, month, days, 23)
            shards.append(
                {
                    "name": f"{year:04d}-{month:02d}",
                    "year": year,
                    "month": month,
                    "start_ms": start_ms,
                    "end_ms": end_ms,
                    "expected_snapshots": days * 24,
                }
            )
    if sum(int(x["expected_snapshots"]) for x in shards) != EXPECTED_TOTAL_SNAPSHOTS:
        raise RuntimeError("H4_SHARD_SNAPSHOT_MATH_INVALID")
    return shards


SHARDS = tuple(build_shards())


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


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
    active = active_critical_services()
    if active:
        reasons.append("CRITICAL_SERVICE_ACTIVE")
    return {
        "free_bytes": usage.free,
        "load1": load1,
        "max_load1": max_load1,
        "mem_available_bytes": mem,
        "min_available_memory_gib": min_available_memory_gib,
        "active_critical_services": active,
        "reasons": reasons,
    }


def validate_h3_root(h3_root: Path) -> dict[str, Any]:
    manifest_path = h3_root / "manifest.json"
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    if sha256_file(manifest_path) != EXPECTED_H3_MANIFEST_SHA256:
        raise RuntimeError("H4_H3_MANIFEST_SHA_MISMATCH")
    if payload.get("status") != "PASS_PHASE_B_H3_COMPLETE":
        raise RuntimeError("H4_H3_NOT_COMPLETE")
    if payload.get("phase") != PHASE:
        raise RuntimeError("H4_H3_PHASE_MISMATCH")
    if payload.get("cohort_symbol_digest_sha256") != EXPECTED_H3_DIGEST:
        raise RuntimeError("H4_H3_COHORT_DIGEST_MISMATCH")
    if int(payload.get("snapshot_count") or 0) != EXPECTED_TOTAL_SNAPSHOTS:
        raise RuntimeError("H4_H3_SNAPSHOT_COUNT_MISMATCH")
    if payload.get("current_pairlist_used") is not False or payload.get("current_exchangeinfo_used") is not False:
        raise RuntimeError("H4_H3_CURRENT_METADATA_LEAKAGE")
    return payload


def line_count(path: Path) -> int:
    if not path.is_file():
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8") as fh:
        return sum(1 for line in fh if line.strip())


def validate_shard(
    shard_dir: Path,
    shard: dict[str, Any],
    *,
    prior_checkpoint: Path | None,
) -> dict[str, Any] | None:
    manifest_path = shard_dir / "manifest.json"
    checkpoint = shard_dir / "checkpoint.json"
    anchors = shard_dir / "historical_causal_anchors.jsonl"
    decisions = shard_dir / "decision_ledger.jsonl"
    if not all(p.is_file() for p in (manifest_path, checkpoint, anchors, decisions)):
        return None
    try:
        m = json.loads(manifest_path.read_text(encoding="utf-8"))
        cp = json.loads(checkpoint.read_text(encoding="utf-8"))
        if m.get("model") != H4_MODEL or m.get("status") != "PASS" or m.get("phase") != PHASE:
            return None
        if cp.get("model") != H4_MODEL or cp.get("phase") != PHASE:
            return None
        if int(m.get("source_snapshot_count") or 0) != int(shard["expected_snapshots"]):
            return None
        future_cutoff_violations = m.get("future_cutoff_violations")
        if future_cutoff_violations is None or int(future_cutoff_violations) != 0:
            return None
        if m.get("current_pairlist_used") is not False:
            return None
        if m.get("future_source_read") is not False or m.get("outcome_source_read") is not False:
            return None
        if m.get("h3_source_phase") != PHASE:
            return None
        if m.get("h3_source_cohort_digest_sha256") != EXPECTED_H3_DIGEST:
            return None
        if str(m.get("checkpoint_out")) != str(checkpoint):
            return None
        if sha256_file(checkpoint) != m.get("checkpoint_out_sha256"):
            return None
        expected_in = str(prior_checkpoint) if prior_checkpoint is not None else None
        if m.get("checkpoint_in") != expected_in:
            return None
        if line_count(anchors) != int(m.get("historical_causal_anchor_count") or 0):
            return None
        if line_count(decisions) != int(m.get("decision_rows") or 0):
            return None
        return {
            "name": shard["name"],
            "manifest_sha256": sha256_file(manifest_path),
            "checkpoint_sha256": sha256_file(checkpoint),
            "source_snapshot_count": int(m.get("source_snapshot_count") or 0),
            "processed_snapshot_count": int(m.get("processed_snapshot_count") or 0),
            "decision_rows": int(m.get("decision_rows") or 0),
            "anchor_count": int(m.get("historical_causal_anchor_count") or 0),
            "future_cutoff_violations": int(m.get("future_cutoff_violations") or 0),
        }
    except Exception:
        return None


def state_payload(
    *,
    status: str,
    started_at: str,
    completed: list[dict[str, Any]],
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
        "completed_shard_count": len(completed),
        "remaining_shard_count": len(SHARDS) - len(completed),
        "completed_shards": completed,
        "current_shard": current_shard,
        "resource_guard": guard,
        "h3_manifest_sha256": EXPECTED_H3_MANIFEST_SHA256,
        "h3_cohort_digest_sha256": EXPECTED_H3_DIGEST,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "auto_h5": False,
    }
    if note is not None:
        payload["note"] = note
    return payload


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--repo-root", type=Path, required=True)
    p.add_argument("--data-root", type=Path, required=True)
    p.add_argument("--h3-root", type=Path, required=True)
    p.add_argument("--python-bin", type=Path, required=True)
    p.add_argument("--pyarrow-site", type=Path, required=True)
    p.add_argument("--source-git-sha", required=True)
    p.add_argument("--output-root", type=Path, required=True)
    p.add_argument("--state-file", type=Path, required=True)
    p.add_argument("--daemon-lock-file", type=Path, required=True)
    p.add_argument("--h4-run-lock-file", type=Path, required=True)
    p.add_argument("--stop-file", type=Path, required=True)
    p.add_argument("--guard-wait-seconds", type=float, default=30.0)
    p.add_argument("--max-load1", type=float, default=1.5)
    p.add_argument("--min-free-gib", type=float, default=120.0)
    p.add_argument("--min-available-memory-gib", type=float, default=3.0)
    p.add_argument("--shard-timeout-sec", type=int, default=1200)
    args = p.parse_args()

    daemon_lock = acquire_lock(args.daemon_lock_file)
    if daemon_lock is None:
        print(json.dumps({"model": MODEL, "status": "SKIP_DAEMON_LOCKED"}, sort_keys=True))
        return 0

    validate_h3_root(args.h3_root)
    if not args.python_bin.exists() or not args.pyarrow_site.exists():
        raise SystemExit("H4_RUNTIME_DEPENDENCY_PATH_MISSING")

    runner = args.repo_root / "research" / "spot_v4_h4_historical_causal_replay_v1.py"
    merger = args.repo_root / "research" / "spot_v4_h4_merge_shards_v1.py"
    if not runner.exists() or not merger.exists():
        raise SystemExit("H4_RUNNER_OR_MERGER_MISSING")
    nice = shutil.which("nice")
    ionice = shutil.which("ionice")
    if not nice or not ionice:
        raise SystemExit("NICE_OR_IONICE_MISSING")

    env = os.environ.copy()
    old_pp = env.get("PYTHONPATH")
    env["PYTHONPATH"] = f"{args.repo_root}:{args.pyarrow_site}" + (f":{old_pp}" if old_pp else "")

    started_at = iso_now()
    shards_root = args.output_root / "shards"
    final_root = args.output_root / "final"
    shards_root.mkdir(parents=True, exist_ok=True)

    while True:
        completed: list[dict[str, Any]] = []
        prior_checkpoint: Path | None = None
        next_shard: dict[str, Any] | None = None

        for shard in SHARDS:
            shard_dir = shards_root / str(shard["name"])
            val = validate_shard(shard_dir, shard, prior_checkpoint=prior_checkpoint)
            if val is None:
                next_shard = shard
                break
            completed.append(val)
            prior_checkpoint = shard_dir / "checkpoint.json"

        if next_shard is None:
            final_manifest = final_root / "manifest.json"
            if not final_manifest.exists():
                cmd = [
                    str(args.python_bin), str(merger),
                    *sum((["--shard", str(shards_root / str(x["name"]))] for x in SHARDS), []),
                    "--output", str(final_root),
                ]
                proc = subprocess.run(
                    cmd,
                    cwd=str(args.repo_root),
                    env=env,
                    text=True,
                    capture_output=True,
                    timeout=300,
                    check=False,
                )
                if proc.returncode != 0:
                    atomic_json(args.state_file, state_payload(
                        status="HALT_MERGE_ERROR",
                        started_at=started_at,
                        completed=completed,
                        current_shard=None,
                        guard=None,
                        note=f"returncode={proc.returncode};stderr={proc.stderr[-1200:]}",
                    ))
                    return 7

            merged = json.loads(final_manifest.read_text(encoding="utf-8"))
            if (
                merged.get("model") != H4_MERGE_MODEL
                or merged.get("status") != "PASS"
                or merged.get("phase") != PHASE
                or int(merged.get("source_snapshot_count") or 0) != EXPECTED_TOTAL_SNAPSHOTS
                or merged.get("future_cutoff_violations") is None
                or int(merged.get("future_cutoff_violations")) != 0
                or merged.get("current_pairlist_used") is not False
                or merged.get("future_source_read") is not False
                or merged.get("outcome_source_read") is not False
                or merged.get("h3_source_cohort_digest_sha256") != EXPECTED_H3_DIGEST
            ):
                atomic_json(args.state_file, state_payload(
                    status="HALT_FINAL_MANIFEST_INVALID",
                    started_at=started_at,
                    completed=completed,
                    current_shard=None,
                    guard=None,
                ))
                return 8

            atomic_json(args.state_file, state_payload(
                status="COMPLETE",
                started_at=started_at,
                completed=completed,
                current_shard=None,
                guard=None,
                note="TERMINAL_PHASE_B_H4_COMPLETE_NO_AUTO_H5",
            ))
            return 0

        if args.stop_file.exists():
            atomic_json(args.state_file, state_payload(
                status="STOPPED_BY_STOP_FILE",
                started_at=started_at,
                completed=completed,
                current_shard=str(next_shard["name"]),
                guard=None,
                note=str(args.stop_file),
            ))
            return 0

        guard = resource_guard(
            args.data_root,
            min_free_gib=args.min_free_gib,
            max_load1=args.max_load1,
            min_available_memory_gib=args.min_available_memory_gib,
        )
        if guard["reasons"]:
            atomic_json(args.state_file, state_payload(
                status="WAIT_GUARD",
                started_at=started_at,
                completed=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
            ))
            time.sleep(args.guard_wait_seconds)
            continue

        shard_dir = shards_root / str(next_shard["name"])
        if shard_dir.exists():
            shutil.rmtree(shard_dir)
        shard_dir.mkdir(parents=True, exist_ok=True)
        checkpoint_out = shard_dir / "checkpoint.json"

        atomic_json(args.state_file, state_payload(
            status="RUNNING",
            started_at=started_at,
            completed=completed,
            current_shard=str(next_shard["name"]),
            guard=guard,
        ))

        cmd = [
            ionice, "-c2", "-n7",
            nice, "-n", "10",
            str(args.python_bin), str(runner),
            "--data-root", str(args.data_root),
            "--h3-root", str(args.h3_root),
            "--output", str(shard_dir),
            "--start-ms", str(next_shard["start_ms"]),
            "--end-ms", str(next_shard["end_ms"]),
            "--checkpoint-out", str(checkpoint_out),
            "--lock-file", str(args.h4_run_lock_file),
        ]
        if prior_checkpoint is not None:
            cmd.extend(["--checkpoint-in", str(prior_checkpoint)])

        try:
            proc = subprocess.run(
                cmd,
                cwd=str(args.repo_root),
                env=env,
                text=True,
                capture_output=True,
                timeout=args.shard_timeout_sec,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            atomic_json(args.state_file, state_payload(
                status="HALT_SHARD_TIMEOUT",
                started_at=started_at,
                completed=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
                note=f"hard cap {args.shard_timeout_sec}s; {exc}",
            ))
            return 4

        if proc.returncode != 0:
            atomic_json(args.state_file, state_payload(
                status="HALT_SHARD_RUNNER_ERROR",
                started_at=started_at,
                completed=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
                note=f"returncode={proc.returncode};stderr={proc.stderr[-1200:]}",
            ))
            return 5

        val = validate_shard(shard_dir, next_shard, prior_checkpoint=prior_checkpoint)
        if val is None:
            atomic_json(args.state_file, state_payload(
                status="HALT_SHARD_VALIDATION_ERROR",
                started_at=started_at,
                completed=completed,
                current_shard=str(next_shard["name"]),
                guard=guard,
            ))
            return 6


if __name__ == "__main__":
    raise SystemExit(main())
