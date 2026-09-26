#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, Iterable, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.unified_attention_sonar_v1 import (
    MODEL,
    build_snapshot,
    summarize_legacy_monitoring,
    summarize_mover_registrations,
)


def load_json(path: Path | None) -> Mapping[str, Any]:
    if path is None or not path.is_file():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    return value if isinstance(value, Mapping) else {}


def load_jsonl(path: Path | None) -> Iterable[Mapping[str, Any]]:
    if path is None or not path.is_file():
        return []
    rows: list[Mapping[str, Any]] = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(value, Mapping):
                rows.append(value)
    return rows


def atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temp.write_text(
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(temp, path)


def append_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
            count += 1
    return count


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--unified-latest", type=Path, required=True)
    p.add_argument("--state", type=Path, required=True)
    p.add_argument("--latest", type=Path, required=True)
    p.add_argument("--events", type=Path, required=True)
    p.add_argument("--legacy-events", type=Path)
    p.add_argument("--mover-registrations", type=Path)
    p.add_argument("--audit-output", type=Path)
    return p


def main() -> int:
    args = parser().parse_args()
    unified = load_json(args.unified_latest)
    if not unified:
        print("ERROR=UNIFIED_OPPORTUNITY_UNAVAILABLE")
        return 2

    prior_state = load_json(args.state)
    snapshot, state, events = build_snapshot(
        unified,
        prior_state=prior_state or None,
    )

    atomic_json(args.latest, snapshot)
    atomic_json(args.state, state)
    event_count = append_jsonl(args.events, events)

    audit = {
        "model": f"{MODEL}_EVIDENCE_AUDIT",
        "schema_version": "1.0.0",
        "evaluated_at": snapshot["evaluated_at"],
        "legacy_monitoring": (
            summarize_legacy_monitoring(load_jsonl(args.legacy_events))
            if args.legacy_events
            else {"status": "NOT_PROVIDED"}
        ),
        "market_mover_forward": (
            summarize_mover_registrations(load_json(args.mover_registrations))
            if args.mover_registrations
            else {"status": "NOT_PROVIDED"}
        ),
        "limitations": [
            "LEGACY_STAGE_EVENTS_HAVE_NO_FORWARD_10PCT_20PCT_MAGNITUDE_FIELDS",
            "RESEARCH_V0_WEIGHTS_ARE_NOT_PROMOTION_AUTHORITY",
            "NO_CANONICAL_READY_OR_ADMISSION_MUTATION",
        ],
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    if args.audit_output:
        atomic_json(args.audit_output, audit)

    print(f"MODEL={MODEL}")
    print(f"ROWS={snapshot['counts']['total']}")
    print(f"WATCH={snapshot['counts']['watch']}")
    print(f"BUILDING={snapshot['counts']['building']}")
    print(f"ARMED={snapshot['counts']['armed']}")
    print(f"IGNITION={snapshot['counts']['ignition']}")
    print(f"NEW_TRIGGER_EVENTS={event_count}")
    print(f"LATEST={args.latest}")
    print(f"STATE={args.state}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
