#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.sonar_clean_forward_cohort_v2 import (
    MODEL,
    update_clean_forward_cohort,
)

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")


def load_json(path: Path) -> Mapping[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, Mapping) else {}


ATOMIC_TEMP_STALE_SECONDS = 30


def _pid_is_running(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _cleanup_stale_atomic_temps(path: Path) -> int:
    """Remove only dead-PID temp files created by this exact atomic target."""
    prefix = f".{path.name}."
    suffix = ".tmp"
    now = time.time()
    removed = 0
    for temp in path.parent.glob(f".{path.name}.*.tmp"):
        name = temp.name
        if not (name.startswith(prefix) and name.endswith(suffix)):
            continue
        raw_pid = name[len(prefix):-len(suffix)]
        try:
            pid = int(raw_pid)
        except ValueError:
            continue
        if pid == os.getpid() or _pid_is_running(pid):
            continue
        try:
            age = now - temp.stat().st_mtime
        except FileNotFoundError:
            continue
        if age < ATOMIC_TEMP_STALE_SECONDS:
            continue
        try:
            temp.unlink()
            removed += 1
        except FileNotFoundError:
            pass
    return removed


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    _cleanup_stale_atomic_temps(path)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        temp.write_text(
            json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8",
        )
        os.replace(temp, path)
    finally:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass


def main() -> int:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    p.add_argument("--state-root", type=Path)
    args = p.parse_args()

    root = args.runtime_root
    state_root = args.state_root or root / "research" / "spot_v4_sonar_clean_forward_cohort_v2"
    precursor = load_json(root / "research" / "spot_v4_major_mover_precursor_v1" / "latest.json")
    decision = load_json(root / "research" / "spot_v4_sonar_entry_decision_v1" / "latest.json")
    micro = load_json(root / "research" / "spot_v4_micro_sonar_observer_v1" / "latest.json")
    if not micro:
        print("ERROR=MICRO_SOURCE_UNAVAILABLE")
        return 2

    state_path = state_root / "state.json"
    latest_path = state_root / "latest.json"
    snapshot, state = update_clean_forward_cohort(
        precursor,
        decision,
        micro,
        prior_state=load_json(state_path) or None,
        activation_git_sha=os.environ.get("SPOT_V4_DEPLOY_SHA") or os.environ.get("GIT_SHA"),
    )
    atomic_json(state_path, state)
    atomic_json(latest_path, snapshot)

    print(f"MODEL={MODEL}")
    print(f"ACTIVATION_AT={snapshot['activation_at']}")
    print("HISTORICAL_BACKFILL=FALSE")
    print("OUTCOME_FEEDBACK_TO_SELECTION=FALSE")
    print(f"DETECTOR_REGISTRATIONS={snapshot['detector']['counts']['registrations']}")
    print(f"DECISION_REGISTRATIONS={snapshot['decision']['counts']['registrations']}")
    print(f"DETECTOR_RETRO_REJECTED={snapshot['retroactive_rejected']['detector']}")
    print(f"DECISION_RETRO_REJECTED={snapshot['retroactive_rejected']['decision']}")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    print(f"LATEST={latest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
