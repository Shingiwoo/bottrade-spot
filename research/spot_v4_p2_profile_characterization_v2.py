#!/usr/bin/env python3
from __future__ import annotations

"""Spot V4 P2 Profile Characterization V2.

Refines the strongest existing P2 archetype using a causal profile-specific
blocker:

    CONFIRMED_HL_BOS_CONTINUATION
    + current CONTINUATION_V4 contract
    + impulse_phase != POST_PUMP_RETRACE

The impulse phase is reconstructed from closed 15m Binance Spot candles strictly
before successor entry. Outcome is used only after profile identity is frozen
for research scoring.

This script does not create READY, mutate strategy, or authorize execution.
"""

import argparse
from collections import Counter
from datetime import UTC, datetime, timedelta
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Mapping

import pandas as pd

for _root in (
    Path(__file__).resolve().parents[1],
    Path("/home/coin_screener_v4_0_0_rc1_1/app"),
):
    if (_root / "screener_v33" / "config.py").is_file():
        if str(_root) not in sys.path:
            sys.path.insert(0, str(_root))
        break

from screener_v33.client import BinancePublicClient
from screener_v33.indicators import recent_impulse_phase

MODEL = "SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2"
SCHEMA_VERSION = "1.0.0"
PROFILE = "CONFIRMED_HL_BOS_CONTINUATION"
BLOCKER = "POST_PUMP_RETRACE"
CURRENT_STRATEGY_ID = "CONTINUATION_V4"
CURRENT_STRATEGY_VERSION = "4.0.0-rc1-paper"

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "production_profile_classifier": False,
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "telegram_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "selection_uses_outcome": False,
    "profile_blocker_scope": "CONFIRMED_HL_BOS_CONTINUATION_ONLY",
    "global_blocker_promotion": False,
}


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, Mapping):
        raise ValueError(path)
    return dict(value)


def _atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(dict(payload), indent=2, sort_keys=True, default=str) + "\n")
    tmp.replace(path)


def _sha(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode()).hexdigest()


def _ts(value: Any) -> pd.Timestamp | None:
    if value in (None, ""):
        return None
    try:
        stamp = pd.Timestamp(value)
    except (TypeError, ValueError):
        return None
    if pd.isna(stamp):
        return None
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _signals(signal_dir: Path) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for path in sorted(signal_dir.glob("*.json")):
        try:
            value = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(value, Mapping) and value.get("signal_id"):
            out[str(value["signal_id"])] = dict(value)
    return out


def _p1_rows(path: Path) -> dict[str, dict[str, Any]]:
    payload = _load(path)
    return {
        str(row["signal_id"]): dict(row)
        for row in payload.get("rows") or []
        if isinstance(row, Mapping) and row.get("signal_id")
    }


def _current_contract(signal: Mapping[str, Any]) -> bool:
    return (
        str(signal.get("strategy_id") or "") == CURRENT_STRATEGY_ID
        and str(signal.get("strategy_version") or "") == CURRENT_STRATEGY_VERSION
    )


def classify_phase(phase: str | None) -> dict[str, Any]:
    phase = str(phase or "UNKNOWN")
    blocked = phase == BLOCKER
    return {
        "impulse_phase": phase,
        "profile_specific_blocked": blocked,
        "profile_specific_blocker": BLOCKER if blocked else None,
        "profile_match": not blocked,
        "production_eligible": False,
    }


def _phase_at(
    client: BinancePublicClient,
    *,
    symbol: str,
    entry_at: pd.Timestamp,
) -> str:
    frame = client.get_klines_between(
        symbol,
        "15m",
        entry_at - timedelta(hours=36),
        entry_at,
        limit=220,
    )
    if frame is None or frame.empty:
        return "UNKNOWN"
    data = frame.copy()
    data["close_time"] = pd.to_datetime(data["close_time"], utc=True)
    for column in ("open", "high", "low", "close", "volume"):
        data[column] = pd.to_numeric(data[column], errors="coerce")
    # Strict point-in-time contract: only fully closed 15m candles that existed
    # before the successor entry are visible to the classifier.
    data = data.loc[data["close_time"] < entry_at].copy()
    if data.empty:
        return "UNKNOWN"
    result = recent_impulse_phase(data)
    return str(result.get("phase") or "UNKNOWN")


def run(
    *,
    candidate_path: Path,
    signal_dir: Path,
    p1_path: Path,
    output: Path,
    client: BinancePublicClient | None = None,
) -> dict[str, Any]:
    candidate = _load(candidate_path)
    signals = _signals(signal_dir)
    p1 = _p1_rows(p1_path)
    client = client or BinancePublicClient()

    rows: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []

    for raw in candidate.get("rows") or []:
        if not isinstance(raw, Mapping):
            continue
        if raw.get("successor_archetype") != PROFILE:
            continue
        sid = str(raw.get("signal_id") or "")
        signal = signals.get(sid)
        if not signal or not _current_contract(signal):
            continue
        entry_at = _ts(raw.get("successor_entry_at"))
        if entry_at is None:
            errors.append({"signal_id": sid, "symbol": raw.get("symbol"), "error": "MISSING_SUCCESSOR_ENTRY_AT"})
            continue
        try:
            phase = _phase_at(client, symbol=str(raw.get("symbol") or ""), entry_at=entry_at)
        except Exception as exc:
            errors.append({"signal_id": sid, "symbol": raw.get("symbol"), "error": f"{type(exc).__name__}:{exc}"})
            continue

        classified = classify_phase(phase)
        p1_row = p1.get(sid) or {}
        rows.append(
            {
                "signal_id": sid,
                "symbol": raw.get("symbol"),
                "strategy_id": signal.get("strategy_id"),
                "strategy_version": signal.get("strategy_version"),
                "decision_at": signal.get("decision_at"),
                "successor_entry_at": raw.get("successor_entry_at"),
                "successor_archetype": raw.get("successor_archetype"),
                "baseline_outcome": raw.get("baseline_outcome"),
                "successor_outcome": raw.get("successor_outcome"),
                "p1_research_class": p1_row.get("research_class"),
                **classified,
                "phase_source": "CLOSED_BINANCE_SPOT_15M_BEFORE_SUCCESSOR_ENTRY",
                "selection_uses_outcome": False,
            }
        )

    matched = [row for row in rows if row["profile_match"] is True]
    blocked = [row for row in rows if row["profile_specific_blocked"] is True]
    tp1 = [row for row in matched if row.get("successor_outcome") == "TP1_FIRST"]
    controls = [row for row in matched if row.get("baseline_outcome") == "TP1_FIRST"]
    retained = [row for row in controls if row.get("successor_outcome") == "TP1_FIRST"]
    defects = [row for row in matched if row.get("p1_research_class") == "ENTRY_GEOMETRY_DEFECT"]
    repaired = [row for row in defects if row.get("successor_outcome") == "TP1_FIRST"]

    routed = len(matched)
    tp_rate = len(tp1) / routed if routed else 0.0
    retention = len(retained) / len(controls) if controls else 0.0
    repair_rate = len(repaired) / len(defects) if defects else 0.0
    p2_pass = (
        routed >= 5
        and tp_rate >= 0.80
        and len(controls) > 0
        and retention >= 0.80
    )

    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "source_candidate_model": candidate.get("model"),
        "source_candidate_path": str(candidate_path),
        "profile": PROFILE,
        "profile_specific_blocker": BLOCKER,
        "current_contract": {
            "strategy_id": CURRENT_STRATEGY_ID,
            "strategy_version": CURRENT_STRATEGY_VERSION,
        },
        "current_contract_archetype_count": len(rows),
        "profile_specific_blocked_count": len(blocked),
        "profile_specific_blocked_symbols": [row["symbol"] for row in blocked],
        "profile_routed_count": routed,
        "successor_tp1_first_count": len(tp1),
        "successor_tp1_rate": round(tp_rate, 6),
        "positive_control_count": len(controls),
        "positive_control_retained_count": len(retained),
        "positive_control_retention_rate": round(retention, 6) if controls else None,
        "entry_geometry_defect_count": len(defects),
        "entry_geometry_repaired_count": len(repaired),
        "entry_geometry_repair_rate": round(repair_rate, 6) if defects else None,
        "phase_counts": dict(Counter(str(row.get("impulse_phase")) for row in rows)),
        "matched_outcome_counts": dict(Counter(str(row.get("successor_outcome")) for row in matched)),
        "errors": errors,
        "acceptance": {
            "minimum_routed_sample": 5,
            "minimum_successor_tp1_rate": 0.80,
            "minimum_positive_control_retention_rate": 0.80,
            "p2_profile_candidate_pass": p2_pass,
            "p2_verdict": "P3_RESEARCH_CANDIDATE_AVAILABLE" if p2_pass else "HOLD_PROFILE_SPECIFIC_ENTRY_IMPLEMENTATION",
            "p3_implementation_allowed": False,
            "independent_historical_holdout_required_before_p3": True,
            "production_promotion_allowed": False,
        },
        "rows": rows,
        **SAFETY,
    }
    summary["snapshot_sha256"] = _sha({k: v for k, v in summary.items() if k != "snapshot_sha256"})
    _atomic_json(output, summary)
    return summary


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidate", type=Path, required=True)
    ap.add_argument("--signal-dir", type=Path, required=True)
    ap.add_argument("--p1", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    result = run(candidate_path=args.candidate, signal_dir=args.signal_dir, p1_path=args.p1, output=args.output)
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
