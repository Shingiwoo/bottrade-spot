#!/usr/bin/env python3
from __future__ import annotations

"""Rescore frozen Candidate V4 plans with successor-anchored TP1 geometry.

This script never reruns planner selection. It consumes an existing candidate
artifact and preserves its successor plan fields byte-for-value at row level,
while replacing only outcome scoring for executable plans.

Target contract:
    TP1 distance = max(4%, 2 * successor structural risk)
    TP1 anchor   = actual successor entry

Outcome horizon remains the historical Candidate V4 contract:
    decision_at + 24h

RESEARCH ONLY.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from screener_v33.client import BinancePublicClient

from spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v3 import (
    HORIZON_HOURS,
    SAFETY as V3_SAFETY,
    score_successor,
    successor_target,
)
from spot_v4_replay_integrity_guard_v1 import (
    ClosedCandleClient,
    ReplayHorizonIncomplete,
    require_complete_horizon,
    utc_timestamp,
)

MODEL = "SPOT_V4_CANDIDATE_V4_FROZEN_PLAN_TARGET_RESCORE_V1"
SCHEMA_VERSION = "1.0.0"


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, Mapping):
        raise ValueError(f"not object: {path}")
    return dict(value)


def canonical_sha(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def baseline_from_signal(signal: Mapping[str, Any]) -> str:
    tp = int(signal.get("highest_tp_hit") or 0)
    if tp >= 1:
        return "TP1_FIRST"
    if str(signal.get("state") or "") == "INVALID":
        return "STOP_FIRST"
    return "INCOMPLETE"


def run(
    *,
    candidate_path: Path,
    signal_dir: Path,
    output_path: Path,
    observed_at: Any,
    client: Any | None = None,
) -> dict[str, Any]:
    source = load_json(candidate_path)
    observed = utc_timestamp(observed_at)
    raw_client = client or BinancePublicClient()
    guarded = ClosedCandleClient(raw_client, observed)

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for source_row in source.get("rows") or []:
        if not isinstance(source_row, Mapping):
            continue
        row = dict(source_row)
        sid = str(row.get("signal_id") or "")
        signal_path = signal_dir / f"{sid}.json"
        if not signal_path.is_file():
            errors.append({"signal_id": sid, "error": "SIGNAL_FILE_MISSING"})
            continue
        signal = load_json(signal_path)

        decision = utc_timestamp(signal.get("decision_at"))
        try:
            horizon_end = require_complete_horizon(
                decision_at=decision,
                horizon_hours=HORIZON_HOURS,
                observed_at=observed,
            )
        except ReplayHorizonIncomplete as exc:
            errors.append({
                "signal_id": sid,
                "error": "OUTCOME_HORIZON_INCOMPLETE",
                "detail": str(exc),
            })
            continue

        row["legacy_successor_outcome"] = row.get("successor_outcome")
        row["legacy_successor_first_at"] = row.get("successor_first_at")
        row["legacy_successor_mfe_pct"] = row.get("successor_mfe_pct")
        row["legacy_successor_mae_pct"] = row.get("successor_mae_pct")

        if row.get("successor_state") == "EXECUTABLE":
            entry = float(row["successor_entry_price"])
            stop = float(row["successor_invalidation"])
            risk_pct = float(row["successor_risk_pct"])
            target_info = successor_target(entry=entry, risk_pct=risk_pct)
            scored = score_successor(
                client=guarded,
                symbol=str(row.get("symbol") or signal.get("symbol") or "").upper(),
                entry_at=row["successor_entry_at"],
                entry=entry,
                stop=stop,
                target=target_info["successor_tp1"],
                horizon_end=horizon_end,
            )
            row.update(target_info)
            row.update(scored)

            baseline = str(row.get("baseline_outcome") or baseline_from_signal(signal))
            if baseline == "TP1_FIRST":
                row["positive_control_retained"] = (
                    scored["successor_outcome"] == "TP1_FIRST"
                )
            elif baseline == "STOP_FIRST":
                row["defect_closed"] = (
                    scored["successor_outcome"] == "TP1_FIRST"
                )
        else:
            row["successor_tp1"] = None
            row["successor_tp1_distance_pct"] = None
            row["successor_tp1_floor_pct"] = 4.0
            row["successor_tp1_rr_floor_pct"] = None

        row["target_geometry_contract"] = "MAX_4PCT_OR_2R_FROM_SUCCESSOR_ENTRY"
        row["replay_observed_at"] = observed.isoformat().replace("+00:00", "Z")
        row["outcome_horizon_end"] = horizon_end.isoformat().replace("+00:00", "Z")
        rows.append(row)

    good = [r for r in rows if r.get("integrity") == "PASS"]
    executable = [r for r in good if r.get("successor_state") == "EXECUTABLE"]

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "observed_at": observed.isoformat().replace("+00:00", "Z"),
        "source_candidate_path": str(candidate_path),
        "source_candidate_model": source.get("model"),
        "source_candidate_snapshot_sha256": source.get("snapshot_sha256"),
        "source_row_count": len(source.get("rows") or []),
        "replay_row_count": len(rows),
        "integrity_pass_count": len(good),
        "integrity_fail_count": len(rows) - len(good),
        "successor_executable_count": len(executable),
        "successor_archetype_counts": dict(Counter(
            str(r.get("successor_archetype") or "NO_TRADE") for r in good
        )),
        "legacy_successor_outcome_counts": dict(Counter(
            str(r.get("legacy_successor_outcome") or "UNKNOWN") for r in good
        )),
        "successor_outcome_counts": dict(Counter(
            str(r.get("successor_outcome") or "UNKNOWN") for r in good
        )),
        "plan_selection_rerun": False,
        "plan_fields_preserved": True,
        "target_geometry_contract": {
            "formula": "max(4%, 2 * successor_structural_risk_pct)",
            "entry_anchor": "SUCCESSOR_ENTRY_PRICE",
            "horizon_anchor": "UNCHANGED_DECISION_PLUS_24H",
        },
        "errors": errors,
        "rows": rows,
        **V3_SAFETY,
    }
    summary["snapshot_sha256"] = canonical_sha({
        k: v for k, v in summary.items() if k != "snapshot_sha256"
    })
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(summary, indent=2, sort_keys=True, default=str) + "\n")
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", type=Path, required=True)
    ap.add_argument("--signal-dir", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--observed-at", required=True)
    args = ap.parse_args()
    result = run(
        candidate_path=args.candidate,
        signal_dir=args.signal_dir,
        output_path=args.output,
        observed_at=args.observed_at,
    )
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2, sort_keys=True))
    return 0 if not result["errors"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
