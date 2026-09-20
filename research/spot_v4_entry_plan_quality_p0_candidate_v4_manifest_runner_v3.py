#!/usr/bin/env python3
from __future__ import annotations

"""Candidate V4 manifest runner V3 — successor-target geometry repair.

V3 preserves the exact recovered Candidate V4 *planner* and changes only
research outcome scoring for executable successor plans.

Why:
Candidate V4 historically scored a later successor entry against the frozen
baseline signal TP1. When successor entry is materially later/higher, that
target can be <4% away or even below the actual successor entry.

Correct research scoring contract:
    tp1_distance_pct = max(4%, 2 * successor_structural_risk_pct)
    successor_tp1 = successor_entry * (1 + tp1_distance_pct/100)

The historical decision+24h outcome horizon is intentionally unchanged so this
repair isolates target geometry only.

RESEARCH ONLY. No READY, strategy, Telegram, paper/live execution or BE
authority.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

import pandas as pd
from screener_v33.client import BinancePublicClient

import spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1 as recovered
from spot_v4_replay_integrity_guard_v1 import (
    ClosedCandleClient,
    ReplayHorizonIncomplete,
    require_complete_horizon,
    utc_timestamp,
)

MODEL = "SPOT_V4_ENTRY_PLAN_QUALITY_P0_CANDIDATE_V4_MANIFEST_RUNNER_V3"
SCHEMA_VERSION = "3.0.0"
TP1_MIN_DISTANCE_PCT = 4.0
MIN_RR = 2.0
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
    "outcome_scoring_change": True,
    "target_geometry_recomputed_from_successor_entry": True,
    "closed_candle_guard": True,
    "complete_horizon_required": True,
    "outcome_horizon_anchor_change": False,
}


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, Mapping):
        raise ValueError(f"not object: {path}")
    return dict(value)


def canonical_sha(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def successor_target(*, entry: float, risk_pct: float) -> dict[str, float]:
    if entry <= 0:
        raise ValueError("SUCCESSOR_ENTRY_MUST_BE_POSITIVE")
    if risk_pct <= 0:
        raise ValueError("SUCCESSOR_RISK_MUST_BE_POSITIVE")
    distance_pct = max(TP1_MIN_DISTANCE_PCT, MIN_RR * risk_pct)
    tp1 = entry * (1.0 + distance_pct / 100.0)
    return {
        "successor_tp1": tp1,
        "successor_tp1_distance_pct": distance_pct,
        "successor_tp1_floor_pct": TP1_MIN_DISTANCE_PCT,
        "successor_tp1_rr_floor_pct": MIN_RR * risk_pct,
    }


def score_successor(
    *,
    client: Any,
    symbol: str,
    entry_at: Any,
    entry: float,
    stop: float,
    target: float,
    horizon_end: Any,
) -> dict[str, Any]:
    start = utc_timestamp(entry_at)
    end = utc_timestamp(horizon_end)
    if start > end:
        return {
            "successor_outcome": "NO_DATA",
            "successor_first_at": None,
            "successor_mfe_pct": None,
            "successor_mae_pct": None,
        }
    frame = client.get_klines_between(
        symbol,
        "5m",
        start,
        end,
        limit=1000,
    )
    if frame is None or frame.empty:
        return {
            "successor_outcome": "NO_DATA",
            "successor_first_at": None,
            "successor_mfe_pct": None,
            "successor_mae_pct": None,
        }

    data = frame.copy()
    for column in ("high", "low"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    data["open_time"] = pd.to_datetime(data["open_time"], utc=True)
    data["close_time"] = pd.to_datetime(data["close_time"], utc=True)
    data = data.loc[
        (data["open_time"] >= start)
        & (data["close_time"] <= end)
    ].dropna(subset=["high", "low"]).sort_values("open_time")

    if data.empty:
        return {
            "successor_outcome": "NO_DATA",
            "successor_first_at": None,
            "successor_mfe_pct": None,
            "successor_mae_pct": None,
        }

    outcome = "HORIZON"
    first_at = None
    for _, bar in data.iterrows():
        tp_hit = float(bar["high"]) >= target
        sl_hit = float(bar["low"]) <= stop
        if tp_hit and sl_hit:
            outcome = "AMBIGUOUS_SAME_5M"
            first_at = pd.Timestamp(bar["close_time"]).isoformat()
            break
        if sl_hit:
            outcome = "STOP_FIRST"
            first_at = pd.Timestamp(bar["close_time"]).isoformat()
            break
        if tp_hit:
            outcome = "TP1_FIRST"
            first_at = pd.Timestamp(bar["close_time"]).isoformat()
            break

    return {
        "successor_outcome": outcome,
        "successor_first_at": first_at,
        "successor_mfe_pct": round((float(data["high"].max()) / entry - 1.0) * 100.0, 6),
        "successor_mae_pct": round((float(data["low"].min()) / entry - 1.0) * 100.0, 6),
    }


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
            rows.append({
                "symbol": signal.get("symbol"),
                "signal_id": sid,
                "integrity": "FAIL",
                "errors": [f"{type(exc).__name__}:{exc}"],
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
                client=guarded_client,
                symbol=str(signal.get("symbol") or "").upper(),
                entry_at=row["successor_entry_at"],
                entry=entry,
                stop=stop,
                target=target_info["successor_tp1"],
                horizon_end=horizon_end,
            )
            row.update(target_info)
            row.update(scored)

            baseline = str(row.get("baseline_outcome") or "")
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
            row["successor_tp1_floor_pct"] = TP1_MIN_DISTANCE_PCT
            row["successor_tp1_rr_floor_pct"] = None

        row["replay_observed_at"] = observed.isoformat().replace("+00:00", "Z")
        row["outcome_horizon_end"] = horizon_end.isoformat().replace("+00:00", "Z")
        row["closed_candle_guard"] = True
        row["target_geometry_contract"] = "MAX_4PCT_OR_2R_FROM_SUCCESSOR_ENTRY"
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
        "legacy_successor_outcome_counts": dict(Counter(
            str(row.get("legacy_successor_outcome") or "UNKNOWN")
            for row in good
        )),
        "target_geometry_contract": {
            "tp1_min_distance_pct": TP1_MIN_DISTANCE_PCT,
            "minimum_rr": MIN_RR,
            "formula": "max(4%, 2 * successor_structural_risk_pct)",
            "entry_anchor": "SUCCESSOR_ENTRY_PRICE",
            "horizon_anchor": "UNCHANGED_DECISION_PLUS_24H",
        },
        "errors": errors,
        "rows": rows,
        "recovery_provenance": recovered.AUDIT_PROVENANCE,
        **SAFETY,
    }
    payload["snapshot_sha256"] = canonical_sha({
        key: value for key, value in payload.items()
        if key != "snapshot_sha256"
    })
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n"
    )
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
    print(json.dumps(
        {k: v for k, v in result.items() if k != "rows"},
        indent=2,
        sort_keys=True,
    ))
    return 0 if not result["errors"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
