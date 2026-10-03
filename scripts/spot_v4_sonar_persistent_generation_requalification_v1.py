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

from screener_v33.spot_v4.sonar_persistent_generation_requalification_v1 import (
    MODEL,
    build_requalification_snapshot,
)

RESEARCH_ROOT = Path(
    os.environ.get(
        "SPOT_V4_RESEARCH_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research",
    )
)
STATE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_SONAR_PERSISTENT_GENERATION_REQUALIFICATION_ROOT",
        str(RESEARCH_ROOT / "spot_v4_sonar_persistent_generation_requalification_v1"),
    )
)
S2_ROOT = RESEARCH_ROOT / "spot_v4_sonar_evidence_lineage_v1"
PHASE4_ROOT = RESEARCH_ROOT / "spot_v4_unified_generation_requalification_v1"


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
            json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False) + "\n",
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
            handle.write(
                json.dumps(dict(row), separators=(",", ":"), sort_keys=True, ensure_ascii=False)
                + "\n"
            )


def main() -> int:
    s2 = load_json(S2_ROOT / "latest.json")
    phase4 = load_json(PHASE4_ROOT / "latest.json")
    if not s2:
        print("ERROR=S3_S2_SOURCE_UNAVAILABLE")
        return 2
    if not phase4:
        print("ERROR=S3_PHASE4_SOURCE_UNAVAILABLE")
        return 2

    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    summary_path = STATE_ROOT / "summary_latest.json"
    events_path = STATE_ROOT / "events.jsonl"

    prior = load_json(state_path) or None
    try:
        snapshot, state, events = build_requalification_snapshot(
            s2_snapshot=s2,
            phase4_snapshot=phase4,
            prior_state=prior,
        )
    except ValueError as exc:
        print(f"ERROR={exc}")
        return 2

    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    append_jsonl(events_path, events)
    atomic_json(
        summary_path,
        {
            "model": f"{MODEL}_SUMMARY_V1",
            "schema_version": snapshot.get("schema_version"),
            "evaluated_at": snapshot.get("evaluated_at"),
            "activation_watermark": snapshot.get("activation_watermark"),
            "summary": snapshot.get("summary") or {},
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "automatic_promotion": False,
            "market_request": False,
            "creates_generation": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    )

    summary = snapshot.get("summary") or {}
    print(f"MODEL={MODEL}")
    print(f"ACTIVATION_WATERMARK={snapshot.get('activation_watermark')}")
    print(f"S2_LINEAGES={summary.get('s2_lineage_count', 0)}")
    print(f"OPPORTUNITY_GROUPS={summary.get('current_opportunity_group_count', 0)}")
    print(f"EXACT_PHASE4_JOINS={summary.get('exact_phase4_join_count', 0)}")
    print(f"CANONICAL_GENERATION_GROUPS={summary.get('canonical_generation_group_count', 0)}")
    print(
        "OPPORTUNITY_WITHOUT_CANONICAL_GENERATION="
        f"{summary.get('opportunity_without_canonical_generation_group_count', 0)}"
    )
    print(f"NEW_GENERATION_CHALLENGERS={summary.get('new_generation_challenger_count', 0)}")
    print(
        "PHASE4_ACTIVE_WITHOUT_GENERATION_ID="
        f"{summary.get('phase4_active_research_without_generation_id_count', 0)}"
    )
    print(f"S3_GATE_STATUS={summary.get('gate_status')}")
    print(f"WAIT_RETEST={summary.get('wait_retest_count', 0)}")
    print(f"WAIT_REQUALIFICATION={summary.get('wait_requalification_count', 0)}")
    print(f"IDENTITY_COLLISIONS={summary.get('identity_collision_count', 0)}")
    print(f"VERDICT={summary.get('verdict')}")
    print("CREATES_GENERATION=FALSE")
    print("AUTOMATIC_PROMOTION=FALSE")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
