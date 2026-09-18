#!/usr/bin/env python3
from __future__ import annotations

"""Finalize the pre-registered P2.2 independent forward cohort.

Fail-closed contract:
- before evaluation_not_before, do not inspect baseline outcome fields;
- membership is determined only by the frozen selector;
- after the gate opens, baseline decisive labels may be frozen into a manifest;
- no successor/profile outcome is evaluated by this script.
"""

import argparse
from datetime import UTC, datetime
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

from screener_v33.config import is_excluded_spot_symbol


def _load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text())
    if not isinstance(value, Mapping):
        raise ValueError(f"not object: {path}")
    return dict(value)


def _ts(value: Any) -> pd.Timestamp:
    stamp = pd.Timestamp(value)
    return stamp.tz_localize("UTC") if stamp.tzinfo is None else stamp.tz_convert("UTC")


def _sha(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), default=str).encode()
    return hashlib.sha256(raw).hexdigest()


def _baseline_outcome(signal: Mapping[str, Any]) -> str:
    tp = int(signal.get("highest_tp_hit") or 0)
    if tp >= 1:
        return "TP1_FIRST"
    if str(signal.get("state") or "") == "INVALID":
        return "STOP_FIRST"
    return "INCOMPLETE"


def finalize(
    *,
    prereg_path: Path,
    signal_dir: Path,
    output_path: Path,
    observed_at: Any,
) -> dict[str, Any]:
    prereg = _load(prereg_path)
    observed = _ts(observed_at)
    not_before = _ts(prereg["evaluation_not_before"])

    # Critical ordering: fail before opening any signal file outcome fields.
    if observed < not_before:
        raise RuntimeError(
            "PREREGISTRATION_EVALUATION_NOT_OPEN:"
            f"observed_at={observed.isoformat()};"
            f"not_before={not_before.isoformat()}"
        )

    selector = prereg["selector"]
    start = _ts(selector["decision_at_gte"])
    end = _ts(selector["decision_at_lt"])
    strategy_id = str(selector["strategy_id"])
    strategy_version = str(selector["strategy_version"])
    decisive_required = bool(selector.get("baseline_decisive_required", False))

    rows: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    incomplete: list[dict[str, Any]] = []

    for path in sorted(signal_dir.glob("*.json")):
        try:
            signal = _load(path)
        except Exception:
            continue

        if str(signal.get("strategy_id") or "") != strategy_id:
            continue
        if str(signal.get("strategy_version") or "") != strategy_version:
            continue
        decision_raw = signal.get("decision_at")
        if decision_raw in (None, ""):
            continue
        decision = _ts(decision_raw)
        if not (start <= decision < end):
            continue

        symbol = str(signal.get("symbol") or "").upper()
        if is_excluded_spot_symbol(symbol):
            excluded.append({
                "signal_id": signal.get("signal_id"),
                "symbol": symbol,
                "decision_at": signal.get("decision_at"),
            })
            continue

        baseline = _baseline_outcome(signal)
        item = {
            "signal_id": signal.get("signal_id"),
            "symbol": symbol,
            "decision_at": signal.get("decision_at"),
            "baseline_outcome": baseline,
        }
        if baseline == "INCOMPLETE" and decisive_required:
            incomplete.append(item)
            continue
        rows.append(item)

    manifest = {
        "model": "SPOT_V4_P2_FORWARD_COHORT_MANIFEST_V1",
        "schema_version": "1.0.0",
        "finalized_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "replay_observed_at": observed.isoformat().replace("+00:00", "Z"),
        "preregistration_path": str(prereg_path),
        "preregistration_sha256": prereg["preregistration_sha256"],
        "selector": selector,
        "profile": prereg["profile"],
        "replay": prereg["replay"],
        "acceptance": prereg["acceptance"],
        "row_count": len(rows),
        "stop_first_count": sum(r["baseline_outcome"] == "STOP_FIRST" for r in rows),
        "tp1_first_count": sum(r["baseline_outcome"] == "TP1_FIRST" for r in rows),
        "incomplete_excluded_count": len(incomplete),
        "canonical_excluded_count": len(excluded),
        "incomplete_excluded": incomplete,
        "canonical_excluded": excluded,
        "rows": rows,
        "successor_outcome_inspected": False,
        "profile_outcome_inspected": False,
        "production_promotion_allowed": False,
        "p3_implementation_allowed": False,
    }
    manifest["manifest_sha256"] = _sha({
        k: v for k, v in manifest.items() if k != "manifest_sha256"
    })
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, default=str) + "\n"
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--prereg", type=Path, required=True)
    parser.add_argument("--signal-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--observed-at", required=True)
    args = parser.parse_args()

    result = finalize(
        prereg_path=args.prereg,
        signal_dir=args.signal_dir,
        output_path=args.output,
        observed_at=args.observed_at,
    )
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
