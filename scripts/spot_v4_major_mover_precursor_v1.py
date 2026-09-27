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

from screener_v33.spot_v4.major_mover_precursor_v1 import MODEL, build_snapshot

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")


def load_json(path: Path | None) -> Mapping[str, Any]:
    if path is None or not path.is_file():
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


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    p.add_argument("--state-root", type=Path)
    p.add_argument("--context-latest", type=Path)
    return p


def main() -> int:
    args = parser().parse_args()
    runtime_root = args.runtime_root
    state_root = args.state_root or (
        runtime_root / "research" / "spot_v4_major_mover_precursor_v1"
    )
    sonar_path = (
        runtime_root / "research" / "spot_v4_unified_attention_sonar_v1" / "latest.json"
    )
    micro_path = (
        runtime_root / "research" / "spot_v4_micro_sonar_observer_v1" / "latest.json"
    )
    default_context = (
        runtime_root / "research" / "spot_v4_major_mover_context_v1" / "latest.json"
    )
    context_path = args.context_latest or default_context

    sonar = load_json(sonar_path)
    micro = load_json(micro_path)
    context = load_json(context_path)

    if not sonar and not micro:
        print("ERROR=SONAR_AND_MICRO_SOURCE_UNAVAILABLE")
        return 2

    snapshot = build_snapshot(
        sonar,
        micro,
        context_payload=context or None,
    )
    latest = state_root / "latest.json"
    atomic_json(latest, snapshot)

    counts = snapshot["counts"]
    print(f"MODEL={MODEL}")
    print(f"ROWS={counts['total']}")
    print(f"PRE_HYPER_WATCH={counts['pre_hyper_watch']}")
    print(f"HYPER_ARMED={counts['hyper_armed']}")
    print(f"IGNITION_READY={counts['ignition_ready']}")
    print(f"IGNITION_ACTIVE={counts['ignition_active']}")
    print(f"OPTIONAL_CONTEXT_AVAILABLE={bool(context)}")
    print("NORMAL_10_20_30PCT_PATH_PRESERVED=YES")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    print(f"LATEST={latest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
