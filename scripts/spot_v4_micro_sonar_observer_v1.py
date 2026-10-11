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

from screener_v33.spot_v4.micro_sonar_observer_v1 import MODEL, build_live_snapshot

STATE_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1"
)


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
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-root", type=Path, default=STATE_ROOT)
    args = parser.parse_args(argv)
    state_path = args.state_root / "state.json"
    latest_path = args.state_root / "latest.json"
    snapshot, state = build_live_snapshot(
        prior_state=load_json(state_path) or None,
    )
    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)

    counts = snapshot.get("counts") or {}
    print(f"MODEL={MODEL}")
    print(f"SYMBOLS={counts.get('total', 0)}")
    print(f"MICRO_WATCH={counts.get('micro_watch', 0)}")
    print(f"BUILDING={counts.get('building', 0)}")
    print(f"EARLY_ARMED={counts.get('early_armed', 0)}")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
