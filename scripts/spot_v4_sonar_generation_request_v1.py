from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile
from typing import Any, Mapping

from screener_v33.spot_v4.sonar_generation_request_v1 import (
    MODEL,
    build_generation_request_registry,
)

RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_DECISION = (
    RUNTIME_ROOT / "research" / "spot_v4_sonar_entry_decision_v1" / "fresh_registry.json"
)
DEFAULT_STRENGTH = (
    RUNTIME_ROOT / "research" / "spot_v4_fast_strength_ingress_v1" / "latest.json"
)
DEFAULT_OPPORTUNITY = (
    RUNTIME_ROOT / "research" / "spot_v4_unified_opportunity_v1" / "latest.json"
)
DEFAULT_STATE_ROOT = (
    RUNTIME_ROOT / "research" / "spot_v4_sonar_canonical_generation_bridge_v1"
)


def _read(path: Path) -> Mapping[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _read_optional(path: Path) -> Mapping[str, Any] | None:
    try:
        return _read(path)
    except (OSError, json.JSONDecodeError, ValueError):
        return None


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}.",
        suffix=".tmp",
        delete=False,
    ) as handle:
        json.dump(dict(payload), handle, ensure_ascii=False, sort_keys=True, indent=2)
        handle.write("\n")
        temp = Path(handle.name)
    os.replace(temp, path)


def _append_events(path: Path, events: list[Mapping[str, Any]]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(dict(event), ensure_ascii=False, sort_keys=True))
            handle.write("\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=MODEL)
    parser.add_argument("--decision", type=Path, default=DEFAULT_DECISION)
    parser.add_argument("--fast-strength", type=Path, default=DEFAULT_STRENGTH)
    parser.add_argument("--opportunity", type=Path, default=DEFAULT_OPPORTUNITY)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    args = parser.parse_args()

    latest_path = args.state_root / "latest.json"
    state_path = args.state_root / "state.json"
    events_path = args.state_root / "events.jsonl"

    snapshot, state, events = build_generation_request_registry(
        decision_payload=_read(args.decision),
        fast_strength_payload=_read(args.fast_strength),
        opportunity_payload=_read(args.opportunity),
        prior_state=_read_optional(state_path),
    )
    _atomic_json(latest_path, snapshot)
    _atomic_json(state_path, state)
    _append_events(events_path, events)

    print(
        json.dumps(
            {
                "status": "PASS",
                "model": MODEL,
                "latest": str(latest_path),
                "events_emitted": len(events),
                "generation_requests_ready": snapshot["counts"][
                    "generation_requests_ready"
                ],
                "creates_generation": False,
                "creates_ready": False,
                "creates_paper_signal": False,
                "live_order_change": False,
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
