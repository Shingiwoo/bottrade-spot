#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.sonar_entry_decision_v1 import (
    MODEL,
    build_decision_snapshot,
    build_fresh_registry,
)

RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
STATE_ROOT = RUNTIME_ROOT / "research" / "spot_v4_sonar_entry_decision_v1"


def load_json(path: Path) -> Mapping[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, Mapping) else {}


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def append_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(dict(row), ensure_ascii=False, sort_keys=True, default=str) + "\n")


def main() -> int:
    qualification_path = (
        RUNTIME_ROOT
        / "research"
        / "spot_v4_sonar_fast_qualification_v1"
        / "latest.json"
    )
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    events_path = STATE_ROOT / "events.jsonl"
    fresh_registry_path = STATE_ROOT / "fresh_registry.json"

    qualification = load_json(qualification_path)
    if not qualification:
        print("ERROR=FAST_QUALIFICATION_SOURCE_UNAVAILABLE")
        return 2

    snapshot, state, events = build_decision_snapshot(
        qualification,
        prior_state=load_json(state_path) or None,
    )
    fresh_registry = build_fresh_registry(
        snapshot,
        prior_registry=load_json(fresh_registry_path) or None,
    )
    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    atomic_json(fresh_registry_path, fresh_registry)
    append_jsonl(events_path, events)

    print(f"MODEL={MODEL}")
    print(f"DECISIONS={snapshot['counts']['decisions_this_cycle']}")
    print(f"ACTIONABLE={snapshot['counts']['actionable_this_cycle']}")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    print(f"LATEST={latest_path}")
    print(f"FRESH_REGISTRY={fresh_registry_path}")
    print(f"FRESH_DECISIONS={fresh_registry['counts']['fresh_decisions']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
