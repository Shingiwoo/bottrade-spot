#!/usr/bin/env python3
"""Prospective forward observer for Spot V4 candidate→trigger/promotion shadow V1.

Read-only with respect to canonical producer state. It scans completed discovery
runs, converts contemporaneous discovery facts into the V1 shadow classifier
contract, and appends observer evidence to a dedicated JSONL stream.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

from spot_v4_candidate_trigger_promotion_shadow_v1 import MODEL as CLASSIFIER_MODEL, classify_candidate

MODEL = "SPOT_V4_CANDIDATE_TRIGGER_PROMOTION_FORWARD_OBSERVER_V1"
SOURCE_FILES = (
    "hasil_screener_v3_3.json",
    "hasil_screener_blocked_trade_plan_v3_3.json",
    "hasil_screener_blocked_v3_3.json",
)
TRIGGER_STAGE_STATUSES = {"WAIT_TRIGGER", "WAIT_RETEST", "READY", "ARMED", "CONFIRMED"}


def _rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    obj = json.loads(path.read_text())
    if isinstance(obj, list):
        return [r for r in obj if isinstance(r, dict)]
    if isinstance(obj, dict):
        for key in ("rows", "data", "items"):
            if isinstance(obj.get(key), list):
                return [r for r in obj[key] if isinstance(r, dict)]
    return []


def _candidate_rows(run_dir: Path) -> Iterable[tuple[str, dict[str, Any]]]:
    seen: set[str] = set()
    for source in SOURCE_FILES:
        for row in _rows(run_dir / source):
            symbol = str(row.get("symbol") or "")
            if not symbol or symbol in seen:
                continue
            seen.add(symbol)
            yield source, row


def _trigger_stage(row: Mapping[str, Any], pre: Mapping[str, Any]) -> bool:
    candidates = [
        row.get("status"), row.get("best_status"), row.get("execution_stage"),
        pre.get("status"), pre.get("execution_stage"),
    ]
    if any(str(v or "").upper() in TRIGGER_STAGE_STATUSES for v in candidates):
        return True
    lanes = row.get("lane_results") or {}
    if isinstance(lanes, Mapping):
        for lane in lanes.values():
            if isinstance(lane, Mapping) and bool(lane.get("eligible")):
                if str(lane.get("status") or "").upper() in TRIGGER_STAGE_STATUSES:
                    return True
    return False


def build_classifier_row(row: Mapping[str, Any]) -> dict[str, Any]:
    pre = row.get("pre_pump_structure") or {}
    smc = row.get("smc_confluence") or {}
    support = row.get("support_resistance") or {}
    if not isinstance(pre, Mapping):
        pre = {}
    if not isinstance(smc, Mapping):
        smc = {}
    if not isinstance(support, Mapping):
        support = {}

    direction_gate = smc.get("ready_direction_gate") or {}
    direction_pass = bool(direction_gate.get("passed", direction_gate.get("pass", False))) if isinstance(direction_gate, Mapping) else False
    support_pass = bool(pre.get("support_maturity_gate_pass", support.get("support_maturity_gate_pass", False)))
    room_pass = bool(pre.get("room_gate_pass", support.get("room_gate_pass", False)))
    fresh_setup = bool(pre.get("eligible"))
    geometry_valid = bool(fresh_setup and direction_pass and support_pass and room_pass)

    readiness = pre.get("execution_readiness_score", smc.get("execution_readiness_score", 0))
    try:
        readiness = int(readiness or 0)
    except (TypeError, ValueError):
        readiness = 0

    blockers: list[str] = []
    for source in (row.get("plan_blockers"), pre.get("blockers"), row.get("blockers")):
        if isinstance(source, list):
            blockers.extend(str(x) for x in source)
    blockers = list(dict.fromkeys(blockers))

    return {
        "symbol": row.get("symbol"),
        "geometry_valid": geometry_valid,
        "execution_readiness_score": readiness,
        "trigger_stage": _trigger_stage(row, pre),
        "blockers": blockers,
        "snapshot_as_of": row.get("snapshot_as_of"),
        "best_mode": row.get("best_mode"),
        "source_status": row.get("status"),
        "room_pct": pre.get("room_pct", support.get("nearest_resistance_room_pct")),
        "support_maturity_gate_pass": support_pass,
        "ready_direction_gate_pass": direction_pass,
        "pre_pump_eligible": fresh_setup,
        "room_gate_pass": room_pass,
    }


def observe_run(run_dir: Path) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for source, raw in _candidate_rows(run_dir):
        candidate = build_classifier_row(raw)
        decision = classify_candidate(candidate)
        if decision.action == "NO_SHADOW":
            continue
        out.append({
            "observer_model": MODEL,
            "classifier_model": CLASSIFIER_MODEL,
            "run_id": run_dir.name,
            "source_file": source,
            **candidate,
            "decision": decision.action,
            "decision_reason": decision.reason,
            "canonical_ready_allowed": decision.canonical_ready_allowed,
            "execution_effect": decision.execution_effect,
            "outcome_used_for_selection": decision.outcome_used_for_selection,
        })
    return out


def run(discovery_root: Path, state_dir: Path) -> dict[str, Any]:
    state_dir.mkdir(parents=True, exist_ok=True)
    cursor_path = state_dir / "cursor.json"
    evidence_path = state_dir / "events.jsonl"
    latest_path = state_dir / "latest.json"
    cursor: dict[str, Any] = {}
    if cursor_path.exists():
        try:
            cursor = json.loads(cursor_path.read_text())
        except Exception:
            cursor = {}
    last_run = str(cursor.get("last_run") or "")

    runs = sorted(p for p in discovery_root.glob("run_*") if p.is_dir() and p.name > last_run)
    written = 0
    decision_counts: dict[str, int] = {}
    latest_records: list[dict[str, Any]] = []
    with evidence_path.open("a", encoding="utf-8") as fh:
        for run_dir in runs:
            records = observe_run(run_dir)
            latest_records = records
            for record in records:
                fh.write(json.dumps(record, sort_keys=True) + "\n")
                written += 1
                d = record["decision"]
                decision_counts[d] = decision_counts.get(d, 0) + 1
            last_run = run_dir.name

    cursor_path.write_text(json.dumps({"last_run": last_run}, indent=2) + "\n")
    summary = {
        "model": MODEL,
        "processed_runs": len(runs),
        "last_run": last_run,
        "records_written": written,
        "decision_counts": decision_counts,
        "latest_records": latest_records,
        "canonical_ready_mutation": False,
        "execution_mutation": False,
    }
    latest_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--discovery-root", type=Path, required=True)
    ap.add_argument("--state-dir", type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(run(args.discovery_root, args.state_dir), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
