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

from screener_v33.spot_v4.sonar_generation_entry_timing_v1 import (
    MODEL,
    build_s4_snapshot,
)

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
RESEARCH_ROOT = Path(
    os.environ.get("SPOT_V4_RESEARCH_ROOT", str(APP_ROOT / "research"))
)
STATE_ROOT = Path(
    os.environ.get(
        "SPOT_V4_SONAR_S4_ROOT",
        str(RESEARCH_ROOT / "spot_v4_sonar_generation_entry_timing_v1"),
    )
)

S3_PATH = RESEARCH_ROOT / "spot_v4_sonar_persistent_generation_requalification_v1/latest.json"
S2_PATH = RESEARCH_ROOT / "spot_v4_sonar_evidence_lineage_v1/latest.json"
PHASE4_PATH = RESEARCH_ROOT / "spot_v4_unified_generation_requalification_v1/latest.json"
PHASE5_PATH = RESEARCH_ROOT / "spot_v4_final_entry_policy_v1/latest.json"
BRIDGE_PATH = RESEARCH_ROOT / "spot_v4_early_evidence_bridge_v1/latest.json"
EXTERNAL_LATEST = RESEARCH_ROOT / "spot_v4_external_intelligence_shadow_v1/latest.json"
EXTERNAL_EVENTS = RESEARCH_ROOT / "spot_v4_external_intelligence_shadow_v1/events.jsonl"


def load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return value if isinstance(value, dict) else {}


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


def _needed_anchor_event_ids(
    *,
    s3: Mapping[str, Any],
    s2: Mapping[str, Any],
    bridge: Mapping[str, Any],
    prior: Mapping[str, Any],
) -> set[str]:
    s2_index = {
        str(row.get("persistent_opportunity_lineage_id") or ""): row
        for row in s2.get("rows") or []
        if isinstance(row, Mapping) and row.get("persistent_opportunity_lineage_id")
    }
    bridge_index = {
        str(row.get("episode_id") or ""): row
        for row in bridge.get("episodes") or []
        if isinstance(row, Mapping) and row.get("episode_id")
    }
    needed: set[str] = set()
    for row in s3.get("rows") or []:
        if not isinstance(row, Mapping):
            continue
        if not row.get("challenger_candidate") and not row.get("canonical_generation_id"):
            continue
        for lineage_id in row.get("persistent_opportunity_lineage_ids") or []:
            s2_row = s2_index.get(str(lineage_id))
            if not isinstance(s2_row, Mapping):
                continue
            episode = bridge_index.get(str(s2_row.get("episode_id") or ""))
            if not isinstance(episode, Mapping):
                continue
            identity = episode.get("episode_identity")
            if not isinstance(identity, Mapping):
                continue
            event_id = str(identity.get("anchor_source_event_id") or "")
            if event_id:
                needed.add(event_id)
    return needed


def _cached_anchor_events(prior: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    found: dict[str, Mapping[str, Any]] = {}
    for row in (prior.get("tracked") or {}).values():
        if not isinstance(row, Mapping):
            continue
        anchor = row.get("sonar_anchor")
        if not isinstance(anchor, Mapping):
            continue
        event_id = str(anchor.get("anchor_source_event_id") or "")
        if not event_id:
            continue
        found[event_id] = {
            "event_id": event_id,
            "symbol": row.get("symbol"),
            "observed_at": anchor.get("anchor_observed_at"),
            "price": anchor.get("anchor_price"),
            "source_key": anchor.get("anchor_source"),
            "event_type": anchor.get("anchor_event_type"),
        }
    return found


def _load_anchor_events(
    *,
    latest: Mapping[str, Any],
    events_path: Path,
    needed: set[str],
    cached: Mapping[str, Mapping[str, Any]] | None = None,
) -> dict[str, Mapping[str, Any]]:
    found: dict[str, Mapping[str, Any]] = {
        event_id: row
        for event_id, row in (cached or {}).items()
        if event_id in needed
    }
    for row in latest.get("events") or []:
        if not isinstance(row, Mapping):
            continue
        event_id = str(row.get("event_id") or "")
        if event_id in needed:
            found[event_id] = row
    missing = needed - set(found)
    if missing and events_path.is_file():
        with events_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                if not missing:
                    break
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(row, Mapping):
                    continue
                event_id = str(row.get("event_id") or "")
                if event_id in missing:
                    found[event_id] = row
                    missing.remove(event_id)
    return found


def main() -> int:
    s3 = load_json(S3_PATH)
    s2 = load_json(S2_PATH)
    phase4 = load_json(PHASE4_PATH)
    phase5 = load_json(PHASE5_PATH)
    bridge = load_json(BRIDGE_PATH)
    external = load_json(EXTERNAL_LATEST)
    if not all((s3, s2, phase4, phase5, bridge, external)):
        print("ERROR=S4_REQUIRED_SOURCE_UNAVAILABLE")
        return 2

    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    summary_path = STATE_ROOT / "summary_latest.json"
    events_path = STATE_ROOT / "events.jsonl"
    prior = load_json(state_path)

    needed = _needed_anchor_event_ids(
        s3=s3,
        s2=s2,
        bridge=bridge,
        prior=prior,
    )
    anchor_events = _load_anchor_events(
        latest=external,
        events_path=EXTERNAL_EVENTS,
        needed=needed,
        cached=_cached_anchor_events(prior),
    )

    try:
        snapshot, state, events = build_s4_snapshot(
            s3_snapshot=s3,
            s2_snapshot=s2,
            phase4_snapshot=phase4,
            phase5_snapshot=phase5,
            bridge_snapshot=bridge,
            anchor_events=anchor_events,
            prior_state=prior or None,
        )
    except ValueError as exc:
        print(f"ERROR={exc}")
        return 2

    atomic_json(latest_path, snapshot)
    atomic_json(state_path, state)
    append_jsonl(events_path, events)
    summary = {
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
        "creates_entry": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    atomic_json(summary_path, summary)

    out = snapshot.get("summary") or {}
    print(f"MODEL={MODEL}")
    print(f"ACTIVATION_WATERMARK={snapshot.get('activation_watermark')}")
    print(f"TRACKED_GENERATIONS={out.get('tracked_generation_count', 0)}")
    print(f"CHALLENGERS={out.get('challenger_generation_count', 0)}")
    print(f"CANONICAL_COMPARISONS={out.get('canonical_comparison_generation_count', 0)}")
    print(f"ENTRYABLE_FORWARD={out.get('entryable_forward_count', 0)}")
    print(f"PLUS4_OBJECTIVE_OBSERVED={out.get('plus4_objective_observed_count', 0)}")
    print(f"IDENTITY_FAILURES={out.get('identity_failure_count', 0)}")
    print(f"VERDICT={out.get('verdict')}")
    print("NEW_SCHEDULER=FALSE")
    print("MARKET_REQUEST=FALSE")
    print("CREATES_ENTRY=FALSE")
    print("AUTOMATIC_PROMOTION=FALSE")
    print("DECISION_AUTHORITY=NONE")
    print("EXECUTION_EFFECT=NONE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
