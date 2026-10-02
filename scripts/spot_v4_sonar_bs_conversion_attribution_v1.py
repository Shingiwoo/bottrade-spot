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

from screener_v33.spot_v4.sonar_bs_conversion_attribution_v1 import (
    MODEL,
    build_conversion_snapshot,
)

RESEARCH_ROOT = Path(
    os.environ.get(
        "SPOT_V4_RESEARCH_ROOT",
        "/home/coin_screener_v4_0_0_rc1_1/research",
    )
)
STATE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_SONAR_BS_CONVERSION_ROOT",
        str(RESEARCH_ROOT / "spot_v4_sonar_bs_conversion_attribution_v1"),
    )
)
BRIDGE_ROOT = RESEARCH_ROOT / "spot_v4_early_evidence_bridge_v1"
FORWARD_ROOT = RESEARCH_ROOT / "spot_v4_early_evidence_forward_validation_v1"
ENTRY_ROOT = RESEARCH_ROOT / "spot_v4_final_entry_policy_v1"
QUALIFICATION_ROOT = RESEARCH_ROOT / "spot_v4_unified_final_qualification_v1"
READY_ROOT = RESEARCH_ROOT / "spot_v4_canonical_bs_plan_ready_v1"
PAPER_ROOT = RESEARCH_ROOT / "spot_v4_signal_dev_paper_v1"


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
            json.dumps(value, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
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
            handle.write(
                json.dumps(dict(row), separators=(",", ":"), sort_keys=True, ensure_ascii=False)
                + "\n"
            )


def ready_signal_ids(ready: Mapping[str, Any], activation_watermark: str | None) -> list[str]:
    ids: list[str] = []
    activation = activation_watermark or ""
    for row in ready.get("contexts") or []:
        if not isinstance(row, Mapping):
            continue
        if row.get("canonical_ready") is not True:
            continue
        ready_at = str(row.get("ready_at") or row.get("decision_at") or "")
        if activation and ready_at and ready_at < activation:
            continue
        sid = str(row.get("signal_id") or "")
        if sid:
            ids.append(sid)
    return list(dict.fromkeys(ids))


def load_signal_files(
    ready: Mapping[str, Any],
    prior_state: Mapping[str, Any] | None,
) -> dict[str, Mapping[str, Any]]:
    activation = str((prior_state or {}).get("activation_watermark") or "")
    result: dict[str, Mapping[str, Any]] = {}
    signal_root = PAPER_ROOT / "signals"
    for sid in ready_signal_ids(ready, activation):
        row = load_json(signal_root / f"{sid}.json")
        if row:
            result[sid] = row
    return result


def main() -> int:
    bridge = load_json(BRIDGE_ROOT / "latest.json")
    forward = load_json(FORWARD_ROOT / "state.json")
    entry = load_json(ENTRY_ROOT / "latest.json")
    qualification = load_json(QUALIFICATION_ROOT / "latest.json")
    ready = load_json(READY_ROOT / "latest.json")
    paper = load_json(PAPER_ROOT / "latest_status.json")

    required = {
        "bridge": bridge,
        "forward": forward,
        "entry": entry,
        "qualification": qualification,
        "ready": ready,
    }
    missing = [name for name, value in required.items() if not value]
    if missing:
        print("ERROR=P1_5_SOURCE_UNAVAILABLE:" + ",".join(sorted(missing)))
        return 2

    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    summary_path = STATE_ROOT / "summary_latest.json"
    events_path = STATE_ROOT / "events.jsonl"

    prior = load_json(state_path) or None
    paper_signal_files = load_signal_files(ready, prior)

    try:
        snapshot, state, events = build_conversion_snapshot(
            bridge_snapshot=bridge,
            forward_state=forward,
            entry_snapshot=entry,
            qualification_snapshot=qualification,
            ready_snapshot=ready,
            paper_status=paper,
            paper_signal_files=paper_signal_files,
            prior_state=prior,
        )
    except ValueError as exc:
        print(f"ERROR={exc}")
        return 2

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
            "market_request": False,
            "ready_mutation": False,
            "paper_mutation": False,
            "telegram_mutation": False,
            "be_mutation": False,
            "live_order_change": False,
        },
    )

    print(f"MODEL={MODEL}")
    print(f"ACTIVATION_WATERMARK={snapshot.get('activation_watermark')}")
    print(f"COHORT_COUNT={summary.get('cohort_count', 0)}")
    print(f"RESOLVED_6H_COUNT={summary.get('resolved_6h_count', 0)}")
    print(f"OPPORTUNITY_SEEN={summary.get('opportunity_seen_count', 0)}")
    print(f"GENERATION_SEEN={summary.get('generation_seen_count', 0)}")
    print(f"ENTRYABLE_SEEN={summary.get('entryable_seen_count', 0)}")
    print(f"QUALIFIED_SEEN={summary.get('qualified_seen_count', 0)}")
    print(f"CANONICAL_READY_SEEN={summary.get('canonical_ready_seen_count', 0)}")
    print(f"PAPER_ADMITTED_SEEN={summary.get('paper_admitted_seen_count', 0)}")
    print(f"PAPER_SUPPRESSED_SEEN={summary.get('paper_suppressed_seen_count', 0)}")
    print(f"VERDICT={summary.get('verdict')}")
    print("MARKET_REQUEST=FALSE")
    print("AUTOMATIC_PROMOTION=FALSE")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
