#!/usr/bin/env python3
from __future__ import annotations

"""Closed-candle-safe manifest runner for recovered Candidate V4.

V1 is preserved unchanged for historical provenance. V2 adds only replay
integrity:
- explicit observed_at;
- full 24h outcome horizon required before scoring;
- all Binance kline data clipped to candles closed by observed_at.

Candidate V4 planner logic remains the exact recovered replay_v4().
"""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from screener_v33.client import BinancePublicClient

import spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1 as recovered
from spot_v4_replay_integrity_guard_v1 import (
    ClosedCandleClient,
    ReplayHorizonIncomplete,
    require_complete_horizon,
    utc_timestamp,
)

MODEL = "SPOT_V4_ENTRY_PLAN_QUALITY_P0_CANDIDATE_V4_MANIFEST_RUNNER_V2"
SCHEMA_VERSION = "2.0.0"
HORIZON_HOURS = float(recovered.m.POLICY["outcome_horizon_hours"])

SAFETY = {
    "execution_effect": "NONE",
    "authority": "RESEARCH_ONLY",
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "selection_uses_outcome": False,
    "planner_logic_change": False,
    "intake_bridge_only": True,
    "closed_candle_guard": True,
    "complete_horizon_required": True,
}


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, Mapping):
        raise ValueError(f"not object: {path}")
    return dict(value)


def canonical_sha(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def run_manifest(
    *,
    manifest_path: Path,
    signal_dir: Path,
    output_path: Path,
    observed_at: Any,
    client: Any | None = None,
) -> dict[str, Any]:
    manifest = load_json(manifest_path)
    observed = utc_timestamp(observed_at)
    raw_client = client or BinancePublicClient()
    guarded_client = ClosedCandleClient(raw_client, observed)

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for item in manifest.get("rows") or []:
        sid = str(item.get("signal_id") or "")
        signal_path = signal_dir / f"{sid}.json"
        if not signal_path.is_file():
            errors.append({"signal_id": sid, "error": "SIGNAL_FILE_MISSING"})
            continue
        signal = load_json(signal_path)
        baseline_now = recovered.m.baseline_outcome(signal)
        baseline_frozen = str(item.get("baseline_outcome") or "")
        if baseline_now != baseline_frozen:
            errors.append({
                "signal_id": sid,
                "error": "BASELINE_OUTCOME_MUTATED",
                "manifest": baseline_frozen,
                "current": baseline_now,
            })
            continue

        decision = recovered.m.ts(signal.get("decision_at"))
        if decision is None:
            errors.append({"signal_id": sid, "error": "DECISION_AT_MISSING"})
            continue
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

        try:
            row = recovered.replay_v4(signal, guarded_client)
        except Exception as exc:
            row = {
                "symbol": signal.get("symbol"),
                "signal_id": sid,
                "integrity": "FAIL",
                "errors": [f"{type(exc).__name__}:{exc}"],
            }
        row["replay_observed_at"] = observed.isoformat().replace("+00:00", "Z")
        row["outcome_horizon_end"] = horizon_end.isoformat().replace("+00:00", "Z")
        row["closed_candle_guard"] = True
        rows.append(row)

    good = [row for row in rows if row.get("integrity") == "PASS"]
    defects = [row for row in good if row.get("baseline_outcome") == "STOP_FIRST"]
    controls = [row for row in good if row.get("baseline_outcome") == "TP1_FIRST"]
    executable = [row for row in good if row.get("successor_state") == "EXECUTABLE"]

    payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed.isoformat().replace("+00:00", "Z"),
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "manifest_path": str(manifest_path),
        "manifest_sha256": manifest.get("manifest_sha256"),
        "manifest_row_count": manifest.get("row_count"),
        "replay_row_count": len(rows),
        "integrity_pass_count": len(good),
        "integrity_fail_count": len(rows) - len(good),
        "baseline_stop_first_count": len(defects),
        "baseline_tp1_first_count": len(controls),
        "successor_executable_count": len(executable),
        "successor_no_trade_count": len(good) - len(executable),
        "successor_archetype_counts": dict(Counter(
            str(row.get("successor_archetype") or "NO_TRADE") for row in good
        )),
        "successor_outcome_counts": dict(Counter(
            str(row.get("successor_outcome") or "UNKNOWN") for row in good
        )),
        "errors": errors,
        "rows": rows,
        "recovery_provenance": recovered.AUDIT_PROVENANCE,
        **SAFETY,
    }
    payload["snapshot_sha256"] = canonical_sha({
        key: value for key, value in payload.items() if key != "snapshot_sha256"
    })
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n")
    return payload


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("--signal-dir", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--observed-at", required=True)
    args = ap.parse_args()
    result = run_manifest(
        manifest_path=args.manifest,
        signal_dir=args.signal_dir,
        output_path=args.output,
        observed_at=args.observed_at,
    )
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2, sort_keys=True))
    return 0 if not result["errors"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
