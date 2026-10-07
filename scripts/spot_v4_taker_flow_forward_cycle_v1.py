#!/usr/bin/env python3
from __future__ import annotations

"""Bounded research-only cycle for taker-flow causal collection + evaluation."""

import argparse
from datetime import UTC, datetime
import fcntl
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

MODEL = "SPOT_V4_TAKER_FLOW_FORWARD_CYCLE_V1"
SCHEMA_VERSION = "1.0.0"

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_FORWARD_ROOT = (
    DEFAULT_RUNTIME_ROOT / "research" / "spot_v4_taker_flow_forward_cohort_v1"
)

SAFETY = {
    "research_only": True,
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "new_market_endpoint": False,
    "a2_owner_changed": False,
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


def _iso_now() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def _read_text(path: Path) -> str:
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        raise ValueError(f"EMPTY_REQUIRED_FILE:{path}")
    return value


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _atomic_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def build_commands(
    *,
    app_root: Path,
    forward_root: Path,
    activation_at: str,
    source_git_sha: str,
    max_signals: int,
    runtime_max_sec: int,
    sleep_seconds: float,
    request_timeout: float,
) -> tuple[list[str], list[str]]:
    py = sys.executable
    causal = [
        py,
        str(app_root / "scripts" / "spot_v4_causal_feature_snapshot_v1.py"),
        "--state-root", str(forward_root / "causal"),
        "--incremental",
        "--activation-at", activation_at,
        "--selection-order", "oldest",
        "--max-signals", str(max_signals),
        "--runtime-max-sec", str(runtime_max_sec),
        "--request-timeout", str(request_timeout),
        "--sleep", str(sleep_seconds),
        "--source-git-sha", source_git_sha,
    ]
    evaluator = [
        py,
        str(app_root / "scripts" / "spot_v4_taker_flow_forward_evaluator_v1.py"),
        "--causal-snapshots", str(forward_root / "causal" / "feature_snapshots.jsonl"),
        "--a2-outcomes",
        str(
            DEFAULT_RUNTIME_ROOT
            / "research"
            / "spot_v4_multi_horizon_outcome_dataset_v1"
            / "dataset.jsonl"
        ),
        "--state-root", str(forward_root / "evaluator"),
        "--activation-at", activation_at,
        "--source-git-sha", source_git_sha,
    ]
    return causal, evaluator


def main() -> int:
    p = argparse.ArgumentParser(description="Run bounded taker-flow forward research cycle.")
    p.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    p.add_argument("--forward-root", type=Path, default=DEFAULT_FORWARD_ROOT)
    p.add_argument("--source-git-sha", required=True)
    p.add_argument("--max-signals", type=int, default=20)
    p.add_argument("--runtime-max-sec", type=int, default=180)
    p.add_argument("--sleep", type=float, default=0.05)
    p.add_argument("--request-timeout", type=float, default=8.0)
    args = p.parse_args()

    app_root = args.runtime_root / "app"
    activation_at = _read_text(args.forward_root / "activation_at.txt")
    state_root = args.forward_root / "cycle"
    state_root.mkdir(parents=True, exist_ok=True)
    lock_path = state_root / "cycle.lock"

    with lock_path.open("a+") as lock:
        try:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print(json.dumps({"model": MODEL, "status": "SKIP_LOCK_HELD"}))
            return 0

        started_at = _iso_now()
        causal_cmd, eval_cmd = build_commands(
            app_root=app_root,
            forward_root=args.forward_root,
            activation_at=activation_at,
            source_git_sha=args.source_git_sha,
            max_signals=max(0, args.max_signals),
            runtime_max_sec=max(0, args.runtime_max_sec),
            sleep_seconds=max(0.0, args.sleep),
            request_timeout=max(1.0, args.request_timeout),
        )

        causal = subprocess.run(causal_cmd, text=True, capture_output=True)
        if causal.returncode != 0:
            result = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "status": "CAUSAL_COLLECTION_FAILED",
                "started_at": started_at,
                "finished_at": _iso_now(),
                "source_git_sha": args.source_git_sha,
                "causal_returncode": causal.returncode,
                "causal_stderr": causal.stderr[-4000:],
                **SAFETY,
            }
            _atomic_json(state_root / "latest_cycle.json", result)
            print(json.dumps(result, indent=2, sort_keys=True))
            return causal.returncode

        evaluator = subprocess.run(eval_cmd, text=True, capture_output=True)
        if evaluator.returncode != 0:
            result = {
                "model": MODEL,
                "schema_version": SCHEMA_VERSION,
                "status": "EVALUATOR_FAILED",
                "started_at": started_at,
                "finished_at": _iso_now(),
                "source_git_sha": args.source_git_sha,
                "evaluator_returncode": evaluator.returncode,
                "evaluator_stderr": evaluator.stderr[-4000:],
                **SAFETY,
            }
            _atomic_json(state_root / "latest_cycle.json", result)
            print(json.dumps(result, indent=2, sort_keys=True))
            return evaluator.returncode

        causal_summary = _read_json(args.forward_root / "causal" / "latest_summary.json")
        eval_summary = _read_json(args.forward_root / "evaluator" / "latest_summary.json")
        result = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "PASS",
            "started_at": started_at,
            "finished_at": _iso_now(),
            "source_git_sha": args.source_git_sha,
            "activation_at": activation_at,
            "causal": {
                "snapshot_row_count": causal_summary.get("snapshot_row_count"),
                "new_snapshot_count": causal_summary.get("new_snapshot_count"),
                "remaining_missing_count": causal_summary.get("remaining_missing_count"),
                "errors": causal_summary.get("errors"),
            },
            "evaluator": {
                "status": eval_summary.get("status"),
                "joined_row_count": eval_summary.get("joined_row_count"),
                "exclusions": eval_summary.get("exclusions"),
                "review_gate": eval_summary.get("review_gate"),
            },
            **SAFETY,
        }
        _atomic_json(state_root / "latest_cycle.json", result)
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
