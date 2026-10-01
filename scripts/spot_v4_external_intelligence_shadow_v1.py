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

from screener_v33.spot_v4.external_intelligence_shadow_v1 import MODEL, build_snapshot

STATE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_EXTERNAL_INTEL_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_external_intelligence_shadow_v1",
    )
)
RESEARCH_ROOT = Path(
    os.environ.get(
        "SPOT_V4_RESEARCH_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research",
    )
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


def append_jsonl(path: Path, rows: list[Mapping[str, Any]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")


def main() -> int:
    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    events_path = STATE_ROOT / "events.jsonl"

    snapshot, state, new_events = build_snapshot(
        prior_state=load_json(state_path) or None,
        research_root=RESEARCH_ROOT,
    )
    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    append_jsonl(events_path, new_events)

    counts = snapshot.get("counts") or {}
    print(f"MODEL={MODEL}")
    print(f"SOURCES_FRESH={counts.get('sources_fresh', 0)}")
    print(f"SOURCES_ERROR={counts.get('sources_error', 0)}")
    print(f"EVENTS_NEW={counts.get('events_new', 0)}")
    print(f"EVENTS_15M={counts.get('events_15m', 0)}")
    print(f"SYMBOLS_15M={counts.get('symbols_15m', 0)}")
    print(f"INTERNAL_MATCHED={counts.get('internal_matched', 0)}")
    print(f"EXTERNAL_LED_INTERNAL={counts.get('external_led_internal', 0)}")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
