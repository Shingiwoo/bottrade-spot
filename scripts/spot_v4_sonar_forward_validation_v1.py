#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import time
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.sonar_forward_validation_v1 import (
    MODEL,
    build_forward_snapshot,
)

RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
STATE_ROOT = RUNTIME_ROOT / "research" / "spot_v4_sonar_forward_validation_v1"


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
            json.dumps(
                value,
                ensure_ascii=False,
                separators=(",", ":"),
                default=str,
            )
            + "\n",
            encoding="utf-8",
        )
        os.replace(temp, path)
    finally:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass


def append_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True, default=str) + "\n")


def main() -> int:
    decision_path = (
        RUNTIME_ROOT
        / "research"
        / "spot_v4_sonar_entry_decision_v1"
        / "latest.json"
    )
    micro_path = (
        RUNTIME_ROOT
        / "research"
        / "spot_v4_micro_sonar_observer_v1"
        / "latest.json"
    )
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    events_path = STATE_ROOT / "events.jsonl"
    summary_latest_path = STATE_ROOT / "summary_latest.json"

    decisions = load_json(decision_path)
    micro = load_json(micro_path)
    if not decisions or not micro:
        print("ERROR=DECISION_OR_MICRO_SOURCE_UNAVAILABLE")
        return 2

    snapshot, state, events = build_forward_snapshot(
        decisions,
        micro,
        prior_state=load_json(state_path) or None,
    )
    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    append_jsonl(events_path, events)

    summary = snapshot["summary"]
    atomic_json(
        summary_latest_path,
        {
            "model": f"{MODEL}_SUMMARY_V1",
            "schema_version": snapshot.get("schema_version"),
            "evaluated_at": snapshot.get("evaluated_at"),
            "calibration_version": snapshot.get("calibration_version"),
            "summary": summary,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "paper_mutation": False,
            "ready_mutation": False,
            "live_order_change": False,
        },
    )
    print(f"MODEL={MODEL}")
    print(f"REGISTERED={summary['registered_episodes']}")
    print(f"RESOLVED_180M={summary['resolved_180m']}")
    print(f"ACTIONABLE_RESOLVED={summary['actionable_resolved_180m']}")
    print(f"PROMOTION_STATUS={summary['promotion_status']}")
    print("AUTOMATIC_PROMOTION=FALSE")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    print(f"LATEST={latest_path}")
    print(f"SUMMARY_LATEST={summary_latest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
