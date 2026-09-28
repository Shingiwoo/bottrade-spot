#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from screener_v33.spot_v4.fast_strength_ingress_v1 import (
    build_fast_strength_ingress,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
DEFAULT_SONAR = APP_ROOT / "research/spot_v4_unified_attention_sonar_v1/latest.json"
DEFAULT_MICRO = APP_ROOT / "research/spot_v4_micro_sonar_observer_v1/latest.json"
DEFAULT_FRESH = Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_STATE_ROOT = APP_ROOT / "research/spot_v4_fast_strength_ingress_v1"


def _read_optional(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, dict) else {}


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
        handle.write("\n")
        temp = Path(handle.name)
    os.replace(temp, path)
    path.chmod(0o644)


def _append_events(path: Path, events: list[dict[str, Any]]) -> None:
    if not events:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n")
    path.chmod(0o644)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sonar-latest", type=Path, default=DEFAULT_SONAR)
    parser.add_argument("--micro-latest", type=Path, default=DEFAULT_MICRO)
    parser.add_argument("--fresh-rotation", type=Path, default=DEFAULT_FRESH)
    parser.add_argument("--state-root", type=Path, default=DEFAULT_STATE_ROOT)
    args = parser.parse_args()

    prior = _read_optional(args.state_root / "state.json")
    snapshot, state, events = build_fast_strength_ingress(
        sonar_payload=_read_optional(args.sonar_latest),
        micro_payload=_read_optional(args.micro_latest),
        fresh_rotation=_read_optional(args.fresh_rotation),
        prior_state=prior,
    )
    _atomic_json(args.state_root / "latest.json", snapshot)
    _atomic_json(args.state_root / "state.json", state)
    _append_events(args.state_root / "events.jsonl", events)
    _atomic_json(
        args.state_root / "latest_summary.json",
        {
            "model": snapshot["model"],
            "schema_version": snapshot["schema_version"],
            "evaluated_at": snapshot["evaluated_at"],
            "counts": snapshot["counts"],
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "strategy_mutation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    )
    print(json.dumps(_read_optional(args.state_root / "latest_summary.json"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
