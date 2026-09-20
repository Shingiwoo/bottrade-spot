#!/usr/bin/env python3
from __future__ import annotations

"""Research-only reconciliation for Macro Scalp TP1 tick normalization."""

import argparse
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from screener_v33.spot_v4.multi_strategy_paper import normalize_price_to_tick

MODEL = "SPOT_V4_MACRO_TARGET_GEOMETRY_RECONCILIATION_V1"
SCHEMA_VERSION = "1.0.0"
CURRENT_POLICY_VERSION = "2.1.0"
CURRENT_STRATEGY_VERSION = "1.2.1-paper"
MIN_TP1_EDGE_PCT = 4.0
MIN_RR = 2.0

SAFETY = {
    "authority": "RESEARCH_ONLY",
    "strategy_mutation": False,
    "ready_mutation": False,
    "paper_execution_mutation": False,
    "live_order_change": False,
    "be_authority_change": False,
    "historical_signal_mutation": False,
    "outcome_used_for_selection": False,
}


def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha(value: Any) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def fnum(value: Any) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def load(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text())
    if not isinstance(raw, Mapping):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return dict(raw)


def audit_row(signal: Mapping[str, Any]) -> dict[str, Any]:
    provenance = signal.get("provenance")
    provenance = provenance if isinstance(provenance, Mapping) else {}
    policy_version = str(provenance.get("execution_policy_version") or "")
    raw_entry = fnum(provenance.get("raw_entry_reference"))
    raw_stop = fnum(provenance.get("raw_invalid_below"))
    raw_tp1 = fnum(provenance.get("raw_tp1"))
    tick = fnum(provenance.get("price_tick_size"))

    row = {
        "signal_id": signal.get("signal_id"),
        "symbol": signal.get("symbol"),
        "decision_at": signal.get("decision_at"),
        "emitted_strategy_version": signal.get("strategy_version"),
        "policy_version": policy_version,
        "eligible_current_policy_repair": policy_version == CURRENT_POLICY_VERSION,
        "raw_geometry_available": all(v is not None for v in (raw_entry, raw_stop, raw_tp1, tick)),
    }
    if not row["raw_geometry_available"]:
        row["status"] = "LEGACY_OR_INCOMPLETE_RAW_GEOMETRY"
        return row

    assert raw_entry is not None and raw_stop is not None and raw_tp1 is not None and tick is not None
    entry = normalize_price_to_tick(raw_entry, tick, role="ENTRY")
    stop = normalize_price_to_tick(raw_stop, tick, role="STOP")
    tp1_floor = normalize_price_to_tick(raw_tp1, tick, role="TARGET")
    tp1_ceil = normalize_price_to_tick(raw_tp1, tick, role="TARGET_MINIMUM")

    risk_pct = (entry - stop) / entry * 100.0
    required_edge_pct = max(MIN_TP1_EDGE_PCT, MIN_RR * risk_pct)
    floor_edge_pct = (tp1_floor / entry - 1.0) * 100.0
    ceil_edge_pct = (tp1_ceil / entry - 1.0) * 100.0
    raw_risk_pct = (raw_entry - raw_stop) / raw_entry * 100.0
    raw_required_edge_pct = max(MIN_TP1_EDGE_PCT, MIN_RR * raw_risk_pct)
    raw_edge_pct = (raw_tp1 / raw_entry - 1.0) * 100.0

    current_entry = fnum(signal.get("entry_reference"))
    current_stop = fnum(signal.get("invalid_below"))
    targets = signal.get("targets") if isinstance(signal.get("targets"), list) else []
    current_tp1 = fnum(targets[0].get("price")) if targets and isinstance(targets[0], Mapping) else None

    row.update(
        {
            "status": "CURRENT_POLICY" if policy_version == CURRENT_POLICY_VERSION else "LEGACY_POLICY",
            "raw_entry": raw_entry,
            "raw_stop": raw_stop,
            "raw_tp1": raw_tp1,
            "tick_size": tick,
            "normalized_entry": entry,
            "normalized_stop": stop,
            "current_tp1": current_tp1,
            "candidate_tp1_floor": tp1_floor,
            "candidate_tp1_min_ceil": tp1_ceil,
            "entry_unchanged": current_entry == entry,
            "stop_unchanged": current_stop == stop,
            "raw_edge_pct": round(raw_edge_pct, 9),
            "raw_required_edge_pct": round(raw_required_edge_pct, 9),
            "raw_contract_pass": raw_edge_pct + 1e-9 >= raw_required_edge_pct,
            "normalized_risk_pct": round(risk_pct, 9),
            "normalized_required_edge_pct": round(required_edge_pct, 9),
            "floor_edge_pct": round(floor_edge_pct, 9),
            "ceil_edge_pct": round(ceil_edge_pct, 9),
            "floor_contract_pass": floor_edge_pct + 1e-9 >= required_edge_pct,
            "ceil_contract_pass": ceil_edge_pct + 1e-9 >= required_edge_pct,
            "tp1_delta_ticks": round((tp1_ceil - tp1_floor) / tick, 9),
            "tp1_uplift_pct_of_entry": round((tp1_ceil - tp1_floor) / entry * 100.0, 9),
        }
    )
    return row


def run(*, v32_fixture: Path, signal_dir: Path, observed_at: str | None = None) -> dict[str, Any]:
    v32_bytes = v32_fixture.read_bytes()
    v32 = json.loads(v32_bytes)
    signal_ids = [
        str(row.get("signal_id"))
        for row in v32.get("owner_plan_rows") or []
        if isinstance(row, Mapping)
        and row.get("plan_namespace") == "CANONICAL_MSP_MACRO_SCALP"
        and row.get("signal_id")
    ]
    rows = []
    signal_manifest = []
    for sid in sorted(signal_ids):
        path = signal_dir / f"{sid}.json"
        if not path.is_file():
            raise ValueError(f"MACRO_SIGNAL_MISSING:{sid}")
        raw = path.read_bytes()
        signal_manifest.append({"name": path.name, "sha256": hashlib.sha256(raw).hexdigest()})
        rows.append(audit_row(json.loads(raw)))

    policy_counts = Counter(str(row.get("policy_version")) for row in rows)
    current = [row for row in rows if row.get("eligible_current_policy_repair")]
    legacy = [row for row in rows if not row.get("eligible_current_policy_repair")]

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "observed_at": observed_at or datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "v32_source": {
            "dataset_sha256": v32.get("dataset_sha256"),
            "file_sha256": hashlib.sha256(v32_bytes).hexdigest(),
        },
        "signal_manifest": {
            "file_count": len(signal_manifest),
            "manifest_sha256": sha(signal_manifest),
        },
        "summary": {
            "macro_plan_count": len(rows),
            "policy_version_counts": dict(sorted(policy_counts.items())),
            "current_policy_row_count": len(current),
            "legacy_policy_row_count": len(legacy),
            "current_policy_raw_contract_pass": sum(bool(r.get("raw_contract_pass")) for r in current),
            "current_policy_floor_contract_pass": sum(bool(r.get("floor_contract_pass")) for r in current),
            "current_policy_min_ceil_contract_pass": sum(bool(r.get("ceil_contract_pass")) for r in current),
            "current_policy_entry_unchanged": sum(bool(r.get("entry_unchanged")) for r in current),
            "current_policy_stop_unchanged": sum(bool(r.get("stop_unchanged")) for r in current),
            "current_policy_one_tick_or_less": sum(float(r.get("tp1_delta_ticks") or 0) <= 1.0 + 1e-9 for r in current),
            "current_policy_max_tp1_uplift_pct_of_entry": max((float(r.get("tp1_uplift_pct_of_entry") or 0) for r in current), default=None),
            "emitted_strategy_versions": dict(sorted(Counter(str(r.get("emitted_strategy_version")) for r in rows).items())),
            "candidate_strategy_version": CURRENT_STRATEGY_VERSION,
        },
        "verdict": {
            "current_policy_tick_floor_root_cause_confirmed": (
                len(current) > 0
                and all(bool(r.get("raw_contract_pass")) for r in current)
                and not all(bool(r.get("floor_contract_pass")) for r in current)
                and all(bool(r.get("ceil_contract_pass")) for r in current)
            ),
            "repair_scope": "FUTURE_MACRO_SCALP_POLICY_2_1_SIGNAL_FORMATION_ONLY",
            "legacy_signal_rewrite": False,
            "entry_change": False,
            "stop_change": False,
            "profile_change": False,
        },
        "rows": rows,
        **SAFETY,
    }
    if len(rows) != 209:
        raise ValueError(f"MACRO_DENOMINATOR_CHANGED:{len(rows)}")
    if len(current) != 163:
        raise ValueError(f"CURRENT_POLICY_DENOMINATOR_CHANGED:{len(current)}")
    if not result["verdict"]["current_policy_tick_floor_root_cause_confirmed"]:
        raise ValueError("TICK_FLOOR_ROOT_CAUSE_NOT_CONFIRMED")
    result["dataset_sha256"] = sha({k: v for k, v in result.items() if k != "dataset_sha256"})
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v32-fixture", type=Path, required=True)
    ap.add_argument("--signal-dir", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--observed-at")
    args = ap.parse_args()
    result = run(v32_fixture=args.v32_fixture, signal_dir=args.signal_dir, observed_at=args.observed_at)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"model": result["model"], "dataset_sha256": result["dataset_sha256"], "summary": result["summary"], "verdict": result["verdict"]}, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
