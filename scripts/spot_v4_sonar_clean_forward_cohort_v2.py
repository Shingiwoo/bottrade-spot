#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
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


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temp, path)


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
