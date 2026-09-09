#!/usr/bin/env python3
from __future__ import annotations

"""Export Spot paper-research signals as a simulation-only feed.

This adapter deliberately does not export paper outcomes.  It consumes the
existing ``SPOT_PAPER_SIGNAL_RESEARCH_V1`` state, whitelists only fields that
were fixed at signal creation time, and emits an explicit RESEARCH envelope:

- signal_plane=RESEARCH
- signal_eligibility=RESEARCH
- execution_mode_eligibility=[SIMULATE]
- execution_effect=NONE
- canonical_execution_eligible=false

The existing canonical READY feed remains a separate contract and is not
modified by this adapter.
"""

import argparse
import copy
import json
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_RESEARCH_SIGNAL_FEED_V1"
SCHEMA_VERSION = "1.0.0"
SOURCE_MODEL = "SPOT_PAPER_SIGNAL_RESEARCH_V1"

FORBIDDEN_SOURCE_KEYS = {
    "outcome",
    "terminal_reason",
    "highest_tp_hit",
    "first_unreached_tp",
    "mfe_pct",
    "mae_pct",
    "last_checked_at",
    "terminal_at",
}


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"RESEARCH_STATE_READ_FAILED:{path}:{type(exc).__name__}") from exc


def _atomic_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)


def _targets_present(targets: Any) -> bool:
    if not isinstance(targets, list) or not targets:
        return False
    for target in targets:
        if isinstance(target, Mapping):
            if target.get("price") in (None, ""):
                return False
        elif target in (None, ""):
            return False
    return True


def adapt_research_signal(signal: Mapping[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    """Create one safe research envelope from a paper-research signal.

    Only a fixed whitelist is copied.  The mutable ``outcome`` object and the
    broad ``source_signal_snapshot`` are intentionally excluded so that future
    backend consumers cannot accidentally receive post-entry information.
    """

    source_signal_id = str(signal.get("signal_id") or "").strip()
    symbol = str(signal.get("symbol") or "").upper().strip()
    signal_at = signal.get("ready_at")
    entry_reference = signal.get("entry_reference")
    entry_zone = signal.get("entry_zone")
    invalid_below = signal.get("invalid_below")
    targets = signal.get("extended_targets")

    if not source_signal_id:
        return None, "SOURCE_SIGNAL_ID_REQUIRED"
    if not symbol:
        return None, "SYMBOL_REQUIRED"
    if signal_at in (None, ""):
        return None, "SIGNAL_AT_REQUIRED"
    if entry_reference in (None, "") or invalid_below in (None, ""):
        return None, "RESEARCH_GEOMETRY_INCOMPLETE"
    if not isinstance(entry_zone, list) or len(entry_zone) != 2:
        return None, "ENTRY_ZONE_REQUIRED"
    if not _targets_present(targets):
        return None, "RESEARCH_TARGETS_REQUIRED"

    generation_id = str(
        signal.get("plan_generation_id")
        or signal.get("episode_id")
        or f"SIGNAL-{source_signal_id}"
    )

    row = {
        "adapter_model": MODEL,
        "adapter_schema_version": SCHEMA_VERSION,
        "signal_plane": "RESEARCH",
        "signal_eligibility": "RESEARCH",
        "execution_mode_eligibility": ["SIMULATE"],
        "execution_effect": "NONE",
        "canonical_execution_eligible": False,
        "signal_id": f"RESEARCH::{source_signal_id}",
        "source_signal_id": source_signal_id,
        "generation_id": generation_id,
        "symbol": symbol,
        "side": str(signal.get("side") or "LONG").upper(),
        "signal_at": copy.deepcopy(signal_at),
        "source_ready_at": copy.deepcopy(signal_at),
        "lane": copy.deepcopy(signal.get("lane")),
        "best_mode": copy.deepcopy(signal.get("best_mode")),
        "entry_reference": copy.deepcopy(entry_reference),
        "entry_zone": copy.deepcopy(entry_zone),
        "invalid_below": copy.deepcopy(invalid_below),
        "targets": copy.deepcopy(targets),
        "target_count": int(signal.get("target_count") or len(targets)),
        "target_ladder_model": copy.deepcopy(signal.get("target_ladder_model")),
        "canonical_tp1_preserved": bool(signal.get("canonical_tp1_preserved")),
        "research_extension_used": bool(signal.get("research_extension_used")),
        "risk_pct": copy.deepcopy(signal.get("risk_pct")),
        "trigger_timeframe": copy.deepcopy(signal.get("trigger_timeframe")),
        "trigger_closed_at": copy.deepcopy(signal.get("trigger_closed_at")),
        "plan_generation_id": copy.deepcopy(signal.get("plan_generation_id")),
        "episode_id": copy.deepcopy(signal.get("episode_id")),
        "source_model": SOURCE_MODEL,
    }

    if any(key in row for key in FORBIDDEN_SOURCE_KEYS):
        raise RuntimeError("RESEARCH_FEED_FORBIDDEN_FIELD_INTERNAL_ERROR")
    return row, None


def build_feed(state_payload: Mapping[str, Any]) -> dict[str, Any]:
    if str(state_payload.get("model") or "") != SOURCE_MODEL:
        raise RuntimeError("RESEARCH_STATE_MODEL_MISMATCH")

    raw_signals = state_payload.get("signals")
    if not isinstance(raw_signals, Mapping):
        raise RuntimeError("RESEARCH_STATE_SIGNALS_NOT_MAPPING")

    rows: list[dict[str, Any]] = []
    rejected: dict[str, int] = {}
    for raw in raw_signals.values():
        if not isinstance(raw, Mapping):
            rejected["SIGNAL_NOT_MAPPING"] = rejected.get("SIGNAL_NOT_MAPPING", 0) + 1
            continue
        row, reason = adapt_research_signal(raw)
        if row is None:
            key = reason or "UNKNOWN_REJECT"
            rejected[key] = rejected.get(key, 0) + 1
            continue
        rows.append(row)

    rows.sort(key=lambda row: (str(row.get("signal_at") or ""), str(row.get("signal_id") or "")))
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_model": SOURCE_MODEL,
        "signal_plane": "RESEARCH",
        "execution_mode_eligibility": ["SIMULATE"],
        "execution_effect": "NONE",
        "canonical_execution_eligible": False,
        "source_signal_count": len(raw_signals),
        "research_signal_count": len(rows),
        "rejected_reason_counts": dict(sorted(rejected.items())),
        "rows": rows,
        "canonical_ready_feed_mutation": "NO",
        "production_gate_change": "NO",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Export Spot V4 simulation-only research signal feed")
    parser.add_argument("--paper-state", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--summary-out", default=None, type=Path)
    args = parser.parse_args()

    payload = _load_json(args.paper_state)
    if not isinstance(payload, Mapping):
        raise RuntimeError("RESEARCH_STATE_ROOT_NOT_MAPPING")
    report = build_feed(payload)

    _atomic_json(args.output, report["rows"])
    if args.summary_out is not None:
        _atomic_json(args.summary_out, report)

    print(MODEL)
    print("SIGNAL_PLANE=RESEARCH")
    print("EXECUTION_MODE_ELIGIBILITY=SIMULATE")
    print("EXECUTION_EFFECT=NONE")
    print("CANONICAL_EXECUTION_ELIGIBLE=FALSE")
    print(f"SOURCE_SIGNAL_COUNT={report['source_signal_count']}")
    print(f"RESEARCH_SIGNAL_COUNT={report['research_signal_count']}")
    print("REJECTED_REASON_COUNTS=" + json.dumps(report["rejected_reason_counts"], sort_keys=True))
    print(f"FEED_OUTPUT={args.output}")
    print("CANONICAL_READY_FEED_MUTATION=NO")
    print("PRODUCTION_GATE_CHANGE=NO")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
