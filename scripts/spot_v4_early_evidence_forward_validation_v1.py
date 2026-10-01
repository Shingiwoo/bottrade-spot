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

from screener_v33.spot_v4.early_evidence_forward_validation_v1 import (
    MODEL,
    build_forward_snapshot,
)

RESEARCH_ROOT = Path(
    os.environ.get(
        "SPOT_V4_RESEARCH_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research",
    )
)
STATE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_EARLY_EVIDENCE_FORWARD_ROOT",
        str(RESEARCH_ROOT / "spot_v4_early_evidence_forward_validation_v1"),
    )
)
BRIDGE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_EARLY_EVIDENCE_ROOT",
        str(RESEARCH_ROOT / "spot_v4_early_evidence_bridge_v1"),
    )
)
EXTERNAL_ROOT = Path(
    os.environ.get(
        "SPOT_V4_EXTERNAL_INTEL_ROOT",
        str(RESEARCH_ROOT / "spot_v4_external_intelligence_shadow_v1"),
    )
)
MICRO_ROOT = Path(
    os.environ.get(
        "SPOT_V4_MICRO_SONAR_ROOT",
        str(RESEARCH_ROOT / "spot_v4_micro_sonar_observer_v1"),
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
    try:
        temp.write_text(
            json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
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
            handle.write(json.dumps(dict(row), sort_keys=True, ensure_ascii=False) + "\n")


def main() -> int:
    bridge = load_json(BRIDGE_ROOT / "latest.json")
    external = load_json(EXTERNAL_ROOT / "state.json")
    micro = load_json(MICRO_ROOT / "latest.json")
    if not bridge or not external or not micro:
        print("ERROR=EARLY_FORWARD_SOURCE_UNAVAILABLE")
        return 2
    if (
        bridge.get("model") != "SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1"
        or str(bridge.get("schema_version") or "") != "1.1.0"
    ):
        print("ERROR=EARLY_FORWARD_BRIDGE_CONTRACT_MISMATCH")
        return 2

    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    summary_path = STATE_ROOT / "summary_latest.json"
    events_path = STATE_ROOT / "events.jsonl"

    snapshot, state, events = build_forward_snapshot(
        bridge,
        external,
        micro,
        prior_state=load_json(state_path) or None,
    )
    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    append_jsonl(events_path, events)

    summary = snapshot.get("summary") or {}
    atomic_json(
        summary_path,
        {
            "model": f"{MODEL}_SUMMARY_V1",
            "schema_version": snapshot.get("schema_version"),
            "evaluated_at": snapshot.get("evaluated_at"),
            "activation_watermark": snapshot.get("activation_watermark"),
            "summary": summary,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "automatic_promotion": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    )

    print(f"MODEL={MODEL}")
    print(f"ACTIVATION_WATERMARK={snapshot.get('activation_watermark')}")
    print(f"EXTERNAL_DETECTION_COUNT={summary.get('external_detection_count', 0)}")
    print(f"RESOLVED_2H={summary.get('resolved_2h_count', 0)}")
    print(f"RESOLVED_6H={summary.get('resolved_6h_count', 0)}")
    print(f"FALSE_ATTENTION_RATE={summary.get('false_attention_rate')}")
    print(f"VERDICT={summary.get('verdict')}")
    print(f"VERDICT_REASON={summary.get('verdict_reason')}")
    print("AUTOMATIC_PROMOTION=FALSE")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
